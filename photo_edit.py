"""Local, non-destructive photo edits. Only affected pages are recomposed."""
import argparse
import copy
import json
import os
import tempfile
import shutil
from pathlib import Path

import album
import editorial
import layout_choices
import nine
import review
from PIL import Image


def assignments(pages):
    return {s['id']:(i,j) for i,p in enumerate(pages) for j,s in enumerate(p['slots'])}


def _validate(pages,assets):
    ids=set();groups=set();hashes=set()
    if len(pages)!=9:raise ValueError('需要九页')
    for i,page in enumerate(pages):
        if not page['slots'] or sum(bool(s['lead']) for s in page['slots'])!=1:
            raise ValueError('每页至少一张照片且有一个主图')
        for s in page['slots']:
            a=assets[s['id']]
            if (a['exclude'] or a['page'] not in (0,i+1) or a['id'] in ids
                or a['group'] in groups or a['hash'] in hashes):
                raise ValueError('重复、禁用或锁页冲突：'+a['id'])
            ids.add(a['id']);groups.add(a['group']);hashes.add(a['hash'])


def _slot(a,lead=False,caption=None):
    return dict(id=a['id'],caption=a['caption'] if caption is None else caption,
                lead=lead,swatch=a.get('swatch','#abadad'))


def _remove(page,pos):
    old=page['slots'].pop(pos)
    if not page['slots']:
        raise ValueError('不能移除本页最后一张照片')
    if old['lead']:
        page['slots'][0]['lead']=True
    return old


def _reflow(page,assets):
    # Preserve authored layout/text rather than silently discarding manual work.
    # caption-only edits on non-auto pages are also intentionally blocked here.
    if page.get('note') or page.get('credit') or page.get('footer') or (
        page.get('edition')==3 and (not page.get('auto_sections') or any(
          b.get('title') or b.get('note') or b.get('badge') for b in page['sections']))):
        raise ValueError('含手工分区或独立注释，请先手动精修该页')
    if page['style'] in (1,2):
        def key(s):
            date=assets[s['id']].get('date')
            return date.replace(':','-') if date else 'ZZ'
        page['slots'].sort(key=key)
    if page.get('edition')==3 or len(page['slots'])>7:
        if len(page['slots'])==1:
            # A one-photo page has no meaningful panel preference.
            page.pop('layout_preference',None)
        try:
            album.configure(page,assets)
        except ValueError:
            # Do not silently switch an explicitly chosen composition.
            raise ValueError('原版式无法容纳新照片，请先改为智能推荐版式')
    else:
        editorial.compose(page,assets)


def _make(pages,assets,op):
    pages=copy.deepcopy(pages)
    action=op['action'];a=op.get('photo');b=op.get('other')
    used=assignments(pages)
    affected=set()
    def locate(id):
        if id not in used:raise ValueError('照片未在草稿中：'+str(id))
        i,j=used[id];affected.add(i)
        return i,j
    def unused(id):
        if id not in assets or id in used:raise ValueError('请选择未使用的照片')
        return assets[id]
    def page_number():
        n=op.get('page')
        if type(n)!=int or not 1<=n<=9:raise ValueError('页码应为1–9')
        affected.add(n-1);return n-1
    if action=='replace':
        i,j=locate(a)
        old=pages[i]['slots'][j]
        pages[i]['slots'][j]=_slot(unused(b),old['lead'])
        if 'frame_style' in old:pages[i]['slots'][j]['frame_style']=old['frame_style']
    elif action=='add':
        i=page_number()
        pages[i]['slots'].append(_slot(unused(a)))
    elif action=='remove':
        i,j=locate(a);_remove(pages[i],j)
    elif action=='move':
        i,j=locate(a);k=page_number()
        if i==k:raise ValueError('照片已在目标页')
        old=_remove(pages[i],j)
        pages[k]['slots'].append(_slot(assets[a],False,old['caption']))
        if 'frame_style' in old:pages[k]['slots'][-1]['frame_style']=old['frame_style']
    elif action=='swap':
        i,j=locate(a);k,l=locate(b)
        if a==b:raise ValueError('请选择不同照片')
        if i==k and pages[i]['style'] in (1,2):
            raise ValueError('时间线按日期排列，请使用其他页面')
        first,second=pages[i]['slots'][j],pages[k]['slots'][l]
        pages[i]['slots'][j]=_slot(assets[b],first['lead'],second['caption'])
        pages[k]['slots'][l]=_slot(assets[a],second['lead'],first['caption'])
        if 'frame_style' in second:pages[i]['slots'][j]['frame_style']=second['frame_style']
        if 'frame_style' in first:pages[k]['slots'][l]['frame_style']=first['frame_style']
    elif action=='caption':
        i,j=locate(a);caption=op.get('caption','')
        if not isinstance(caption,str) or len(caption)>72:raise ValueError('图片说明最多72字符')
        pages[i]['slots'][j]['caption']=caption
    else:raise ValueError('unknown photo edit')
    _validate(pages,assets)
    for i in sorted(affected):
        _reflow(pages[i],assets)
    return pages,sorted(affected)


def preview(project,op):
    project=Path(project)
    basis,alist,before=layout_choices.snapshot(project)
    assets={a['id']:a for a in alist}
    pages,affected=_make(before,assets,op)
    images={};hashes={};stats={}
    for i in affected:
        im,q=nine.poster(project,pages[i],i+1,assets)
        images[i+1]=im
        hashes[str(i+1)]=nine.digest(im.tobytes())
        stats[str(i+1)]=dict(photos=len(q['photos']),coverage=q['coverage'],lead_is_largest=q['lead_is_largest'])
    if layout_choices.snapshot(project)[0]!=basis:
        raise ValueError('草稿已变化，请重新预览')
    return dict(format='ying-photo-edit-1',basis=basis,operation=op,affected=[i+1 for i in affected],
                hashes=hashes,stats=stats),images,pages


def apply(project,manifest):
    project=Path(project)
    basis,alist,before=layout_choices.snapshot(project)
    if manifest.get('format')!='ying-photo-edit-1' or manifest.get('basis')!=basis:
        raise ValueError('草稿已变化，请重新预览')
    computed,_,pages=preview(project,manifest['operation'])
    if computed!=manifest:raise ValueError('预览不一致，请重新预览')
    if pages==before:return before
    if layout_choices.snapshot(project)[0]!=basis:
        raise ValueError('草稿已变化，请重新预览')
    target=project/'board_plan.json'
    backup=project/('draft-'+nine.digest(target.read_bytes())[:16]+'.json')
    if not backup.exists():backup.write_bytes(target.read_bytes())
    # Save a reversible local transaction, bound to the whole updated manifest.
    after_bytes=json.dumps(pages,ensure_ascii=False,indent=2).replace('\n',os.linesep).encode('utf8')
    future=nine.digest((project/'assets.json').read_bytes()+b'\0'+after_bytes)
    record=project/('photo-edit-'+future[:16]+'.json')
    review._atomic(record,dict(after=future,before=basis,backup=backup.name,pages=before))
    review._atomic(target,pages)
    return pages


def undo(project):
    project=Path(project)
    basis,_,pages=layout_choices.snapshot(project)
    record=project/('photo-edit-'+basis[:16]+'.json')
    if not record.exists():raise ValueError('没有可撤回的最近照片精修，或草稿已继续修改')
    data=nine.read(record)
    if data.get('after')!=basis:raise ValueError('撤回记录与当前草稿不一致')
    assets={a['id']:a for a in nine.read(project/'assets.json')}
    before=data['pages']
    _validate(before,assets)
    # Validate the restore before writing. Never touch original photos/exports.
    for i,p in enumerate(before):
        if p!=pages[i]:nine.poster(project,p,i+1,assets)
    if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化')
    backup_name=data.get('backup','')
    if not backup_name.startswith('draft-') or Path(backup_name).name!=backup_name:
        raise ValueError('无效的撤回记录')
    raw=(project/backup_name).read_bytes()
    if nine.digest((project/'assets.json').read_bytes()+b'\0'+raw)!=data.get('before') or json.loads(raw)!=before:
        raise ValueError('旧草稿快照不一致')
    fd,temp=tempfile.mkstemp(prefix='.photo-undo-',suffix='.json',dir=project)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw)
        os.replace(temp,project/'board_plan.json')
    finally:
        if os.path.exists(temp):os.unlink(temp)
    return before


def import_photos(project,files):
    """Append new local files to the unused pool, without regenerating the plan."""
    project=Path(project)
    basis,assets,_=layout_choices.snapshot(project)
    inputs=[Path(f) for f in files]
    if not inputs or len(inputs)>50:raise ValueError('每次请选择1–50张照片')
    exact={a['source_hash'] for a in assets}
    names={a['file'] for a in assets}
    skipped=[];new=[]
    with tempfile.TemporaryDirectory(prefix='.photo-import-',dir=project) as temp:
        stage=Path(temp);raw=stage/'input';raw.mkdir()
        origins={}
        for i,p in enumerate(inputs):
            if p.suffix.lower() not in ('.jpg','.jpeg','.png','.webp','.bmp','.tif','.tiff','.heic','.heif'):
                skipped.append((p.name,'不支持的图片格式'));continue
            if not p.is_file() or p.stat().st_size>64*2**20:
                skipped.append((p.name,'不可读或单文件超过64MiB'));continue
            data=p.read_bytes()
            if nine.digest(data) in exact:
                skipped.append((p.name,'原始文件已存在'));continue
            name=f'{i:03d}-'+p.name
            (raw/name).write_bytes(data);origins[name]=p.name
        if not origins:return dict(added=[],skipped=skipped)
        nine.ingest(stage/'book',raw)
        for name,reason in nine.read(stage/'book'/'errors.json'):
            skipped.append((origins.get(name,name),reason))
        incoming=nine.read(stage/'book'/'assets.json')
        if not incoming:return dict(added=[],skipped=skipped)
        # Match against the entire existing pool using the same conservative
        # near-duplicate heuristic as fresh ingest; never delete originals.
        fingerprints={}
        for a in assets:
            with Image.open(project/'images'/(a['id']+'.png')) as im:
                fingerprints.setdefault(a['group'],im.convert('RGB').resize((16,16)).tobytes())
        normalized={a['hash'] for a in assets}
        start=max([int(a['id']) for a in assets if a['id'].isdigit()]+[0])
        for a in incoming:
            old=a['id'];name=origins[a['file']]
            if a['source_hash'] in exact or a['hash'] in normalized:
                skipped.append((name,'相同照片已存在'));continue
            source=stage/'book'/'images'/(old+'.png')
            with Image.open(source) as im:sample=im.convert('RGB').resize((16,16)).tobytes()
            start+=1
            while (project/'images'/f'{start:04}.png').exists():start+=1
            key=f'{start:04}'
            group=next((g for g,other in fingerprints.items()
                        if sum(abs(x-y) for x,y in zip(sample,other))<768*3),key)
            display='added/'+name
            if display in names:display=f'added/{key}-{name}'
            a.update(id=key,file=display,group=group)
            names.add(display);exact.add(a['source_hash']);normalized.add(a['hash'])
            fingerprints.setdefault(group,sample);new.append((a,source))
        if not new:return dict(added=[],skipped=skipped)
        if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化，请重新导入')
        target=project/'assets.json';data=target.read_bytes()
        backup=project/('assets-before-import-'+nine.digest(data)[:16]+'.json')
        if not backup.exists():backup.write_bytes(data)
        created=[]
        try:
            for a,source in new:
                dest=project/'images'/(a['id']+'.png')
                # Exclusive creation, never overwrite an existing project photo.
                with dest.open('xb') as f:
                    created.append(dest)
                    with source.open('rb') as src:shutil.copyfileobj(src,f)
                if nine.digest(dest.read_bytes())!=a['hash']:raise ValueError('图像校验失败')
            if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化，请重新导入')
            review._atomic(target,assets+[a for a,_ in new])
        except Exception:
            for dest in created:dest.unlink(missing_ok=True)
            raise
    return dict(added=[a['id'] for a,_ in new],skipped=skipped)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    c=sub.add_parser('preview');c.add_argument('project');c.add_argument('operation');c.add_argument('output')
    a=sub.add_parser('apply');a.add_argument('project');a.add_argument('manifest');a.add_argument('--approved',required=True,action='store_true')
    u=sub.add_parser('undo');u.add_argument('project')
    n=sub.add_parser('import');n.add_argument('project');n.add_argument('files',nargs='+')
    args=p.parse_args()
    if args.command=='preview':
        m,images,_=preview(args.project,nine.read(Path(args.operation)))
        out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
        for i,im in images.items():im.save(out/f'{i:02}.png')
        nine.save(out/'edit.json',m);print(json.dumps(m['stats'],ensure_ascii=False))
    elif args.command=='apply':
        apply(args.project,nine.read(Path(args.manifest)));print('已保存局部精修')
    elif args.command=='import':
        print(json.dumps(import_photos(args.project,args.files),ensure_ascii=False))
    else:
        undo(args.project);print('已撤回最近照片精修')


if __name__=='__main__':main()
