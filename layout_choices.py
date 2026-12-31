"""Preview and explicitly accept one alternate composition without changing other pages."""
import argparse
import copy
import json
from pathlib import Path

import album
import nine
import review

LABELS={'current':'当前版式','auto':'智能推荐','rows':'横向画册',
        'paired':'错落双栏','hero':'主图放大','gallery':'均衡相册'}


def snapshot(project):
    root=Path(project)
    af,pf=root/'assets.json',root/'board_plan.json'
    a,p=af.read_bytes(),pf.read_bytes()
    return nine.digest(a+b'\0'+p),json.loads(a),json.loads(p)


def _layout(page,assets,mode):
    page=copy.deepcopy(page)
    if mode=='current':
        return page
    # Never discard a manually placed note, footer, credit or titled section.
    if page.get('note') or page.get('credit') or page.get('footer') or (
        page.get('edition')==3 and (not page.get('auto_sections') or any(
            b.get('title') or b.get('note') or b.get('badge') for b in page['sections']))):
        raise ValueError('含手工分区或独立注释，保留原版式')
    if len(page['slots'])<2:
        raise ValueError('单张照片不需要切换版式')
    previous=page.get('layout_preference')
    page['layout_preference']=mode
    if page.get('edition')!=3 or mode=='gallery' or previous=='gallery':
        album.configure(page,assets)
    else:
        page['layout_revision']=2
        album.rebalance(page,assets)
    return page


def photo_identity(page):
    return [(s['id'],s['caption'],s['lead']) for s in page['slots']]


def compare(project,index):
    """Return genuine rendered choices and a manifest; do not write project files."""
    project=Path(project)
    basis,assets_list,pages=snapshot(project)
    if not 0<=index<len(pages):raise ValueError('page out of range')
    assets={a['id']:a for a in assets_list}
    original=pages[index]
    alternatives={}
    images={}
    errors={}
    seen=set()
    for mode in LABELS:
        try:
            p=_layout(original,assets,mode)
            if photo_identity(p)!=photo_identity(original):
                raise ValueError('photo identity or caption changed')
            im,report=nine.poster(project,p,index+1,assets)
            # Skip exact visual duplicates, not just identical metadata.
            sig=nine.digest(im.tobytes())
            if sig in seen:
                errors[mode]='与已有预览相同'
                continue
            seen.add(sig)
            alternatives[mode]=dict(label=LABELS[mode],page=p,image_sha=sig,
                coverage=report['coverage'],lead_is_largest=report['lead_is_largest'],
                min_photo_side=min(min(r.get('photo_size',r['pixels'][2:])) for r in report['photos']))
            images[mode]=im
        except ValueError as e:
            if mode=='current':
                raise
            errors[mode]=str(e)
    if snapshot(project)[0]!=basis:
        raise ValueError('草稿已变化，请重新生成版式对比')
    return dict(format='ying-layout-choices-1',basis=basis,index=index,choices=alternatives,unavailable=errors),images


def apply(project,manifest,mode):
    """Freshly re-render the chosen option. Reject stale or modified manifests."""
    project=Path(project)
    basis,_,pages=snapshot(project)
    if manifest.get('format')!='ying-layout-choices-1' or manifest.get('basis')!=basis:
        raise ValueError('草稿已变化，请重新生成版式对比')
    if mode not in LABELS or mode not in manifest.get('choices',{}):
        raise ValueError('该版式不可用')
    index=manifest['index']
    if not isinstance(index,int) or not 0<=index<len(pages):
        raise ValueError('page out of range')
    # Recompute only the chosen layout; no opaque imported boxes are trusted.
    assets={a['id']:a for a in nine.read(project/'assets.json')}
    original=pages[index]
    candidate=_layout(original,assets,mode)
    im,_=nine.poster(project,candidate,index+1,assets)
    expected=manifest['choices'][mode]
    if candidate!=expected['page'] or nine.digest(im.tobytes())!=expected['image_sha']:
        raise ValueError('版式预览与当前结果不一致，请重新生成对比')
    if snapshot(project)[0]!=basis:
        raise ValueError('草稿已变化，请重新生成版式对比')
    if candidate==original:return pages
    target=project/'board_plan.json'
    data=target.read_bytes()
    backup=project/('draft-'+nine.digest(data)[:16]+'.json')
    if not backup.exists():backup.write_bytes(data)
    pages[index]=candidate
    review._atomic(target,pages)
    return pages


def save_comparison(project,page,out):
    manifest,images=compare(project,page-1)
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    for mode,im in images.items():
        im.save(out/(mode+'.png'))
    nine.save(out/'choices.json',manifest)
    return manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    c=sub.add_parser('compare');c.add_argument('project');c.add_argument('page',type=int);c.add_argument('output')
    a=sub.add_parser('apply');a.add_argument('project');a.add_argument('manifest');a.add_argument('mode',choices=LABELS);a.add_argument('--approved',action='store_true',required=True)
    args=p.parse_args()
    if args.command=='compare':
        m=save_comparison(args.project,args.page,args.output)
        print(json.dumps({'available':list(m['choices']),'unavailable':m['unavailable']},ensure_ascii=False))
    else:
        apply(args.project,nine.read(Path(args.manifest)),args.mode)
        print('已保存选择；原成品未覆盖。')


if __name__=='__main__':
    main()
