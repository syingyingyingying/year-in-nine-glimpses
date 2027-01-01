"""Compare real appearance packs. Content, source, and manual choices are retained."""
import argparse
import copy
from pathlib import Path
import layout_choices
import nine
import review
import style_packs

LABELS={'current':'当前效果','native':'原版风格',**{k:v['label'] for k,v in style_packs.PACKS.items()}}


def candidate(page,mode):
    p=copy.deepcopy(page)
    if mode=='current':return p
    if p.get('edition') not in (2,3):raise ValueError('旧版请先使用新版构图')
    if mode=='native':p.pop('style_pack',None)
    elif mode in style_packs.PACKS:p['style_pack']=mode
    else:raise ValueError('未知风格')
    return p


def render_option(root,page,index,assets,mode):
    p=candidate(page,mode);im,q=nine.poster(root,p,index+1,assets)
    # All actual content and individual overrides remain byte-equivalent.
    if p['slots']!=page['slots']:raise ValueError('照片位置或内容改变')
    records=q.get('typography',[])
    low=[r for r in records if r['contrast'] is not None and r['contrast']<2]
    if low and mode not in ('current','native'):
        raise ValueError('现有自定义文字与新背景对比度过低；请换色或恢复默认')
    warnings=[]
    if any(r['contrast'] is not None and r['contrast']<3 for r in records):warnings.append('部分字色对比度偏低')
    if any(r['size']<r['requested_size']*.9 for r in records):warnings.append('部分文字自动缩小')
    if any(r['actual_size']<r['size'] for r in q.get('stickers',[])):warnings.append('部分贴纸自动缩小')
    return p,im,dict(label=LABELS[mode],image_sha=nine.digest(im.tobytes()),coverage=q['coverage'],warnings=warnings)


def compare(root,index):
    root=Path(root);basis,rows,pages=layout_choices.snapshot(root)
    if type(index)!=int or not 0<=index<9:raise ValueError('page')
    assets={a['id']:a for a in rows};page=pages[index]
    images={};choices={};unavailable={};seen=set()
    for mode in LABELS:
        try:
            _,im,info=render_option(root,page,index,assets,mode)
            if info['image_sha'] in seen:continue
            seen.add(info['image_sha']);images[mode]=im;choices[mode]=info
        except ValueError as e:
            if mode=='current':raise
            unavailable[mode]=str(e)
    if layout_choices.snapshot(root)[0]!=basis:raise ValueError('草稿已变化，请重新预览')
    return dict(format='ying-pack-1',basis=basis,index=index,choices=choices,unavailable=unavailable),images


def apply(root,manifest,mode):
    root=Path(root);basis,rows,pages=layout_choices.snapshot(root)
    if manifest.get('format')!='ying-pack-1' or manifest.get('basis')!=basis:
        raise ValueError('草稿已变化，请重新预览')
    if mode not in manifest.get('choices',{}) or mode not in LABELS:raise ValueError('风格不可用')
    i=manifest['index']
    if type(i)!=int or not 0<=i<9:raise ValueError('页码无效')
    p,_,info=render_option(root,pages[i],i,{a['id']:a for a in rows},mode)
    if info!=manifest['choices'][mode]:raise ValueError('预览不一致，请重新预览')
    if layout_choices.snapshot(root)[0]!=basis:raise ValueError('草稿已变化')
    if p==pages[i]:return pages
    target=root/'board_plan.json';raw=target.read_bytes()
    backup=root/('draft-'+nine.digest(raw)[:16]+'.json')
    if not backup.exists():backup.write_bytes(raw)
    pages[i]=p;review._atomic(target,pages)
    return pages


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    c=sub.add_parser('compare');c.add_argument('project');c.add_argument('page',type=int);c.add_argument('output')
    a=sub.add_parser('apply');a.add_argument('project');a.add_argument('manifest');a.add_argument('mode',choices=LABELS);a.add_argument('--approved',action='store_true',required=True)
    args=parser.parse_args()
    if args.command=='compare':
        m,images=compare(args.project,args.page-1);out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
        for k,im in images.items():im.save(out/(k+'.png'))
        nine.save(out/'packs.json',m);print(m['unavailable'])
    else:apply(args.project,nine.read(Path(args.manifest)),args.mode);print('已保存组合风格')


if __name__=='__main__':main()
