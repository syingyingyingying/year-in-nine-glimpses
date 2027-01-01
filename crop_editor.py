"""Preview and apply an explicit crop without touching any source image."""
import argparse
import copy
from pathlib import Path
import album
import editorial
import layout_choices
import nine
import photo_crop
import photo_edit
import review


def preview(project,op):
    project=Path(project)
    basis,rows,oldpages=layout_choices.snapshot(project)
    pages=copy.deepcopy(oldpages)
    n=op['page'];key=op['photo']
    if type(n)!=int or not 1<=n<=9:raise ValueError('页码无效')
    p=pages[n-1]
    if not any(s['id']==key for s in p['slots']):raise ValueError('照片不在本页')
    if p.get('edition') not in (2,3):raise ValueError('旧版草稿请先使用新版构图')
    assets={a['id']:a for a in rows};old=assets[key]
    revised=copy.deepcopy(old)
    box=photo_crop.validate(revised,op['box'])
    if box is None:revised.pop('crop_box',None)
    else:revised['crop_box']=box
    assets[key]=revised
    photo_edit._validate(pages,assets)
    # Hand-positioned notes and section rectangles remain unchanged. The
    # contained print can still change; automatic pages adapt to new aspect.
    if revised!=old:
        if p.get('edition')==3:
            if p.get('auto_sections') and not any(b.get('title') or b.get('note') or b.get('badge') for b in p['sections']):
                album.rebalance(p,assets)
            else:album.arrange(p,assets)
        elif not (p.get('note') or p.get('credit') or p.get('footer')):
            editorial.compose(p,assets)
    im,report=nine.poster(project,p,n,assets)
    if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化，请重新预览')
    rec=next(r for r in report['photos'] if r['id']==key)
    manifest=dict(format='ying-crop-1',basis=basis,operation=op,
            image_sha=nine.digest(im.tobytes()),coverage=report['coverage'],
            crop_box=box,source_size=[old['width'],old['height']],
            visible_size=rec.get('photo_size',rec['pixels'][2:]),lead_is_largest=report['lead_is_largest'])
    return manifest,im,pages,[assets[a['id']] for a in rows]


def apply(project,manifest):
    project=Path(project)
    basis,oldassets,oldpages=layout_choices.snapshot(project)
    if manifest.get('format')!='ying-crop-1' or manifest.get('basis')!=basis:
        raise ValueError('草稿已变化，请重新预览')
    expected,_,pages,assets=preview(project,manifest['operation'])
    if expected!=manifest:raise ValueError('裁剪预览不一致，请重新预览')
    if pages==oldpages and assets==oldassets:return pages,assets
    if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化，请重新预览')
    af,pf=project/'assets.json',project/'board_plan.json'
    # Reuse review snapshots (both original records). Originals never modified.
    backup=project/('review-'+nine.digest(af.read_bytes()+pf.read_bytes())[:16]+'.json')
    if not backup.exists():review._atomic(backup,dict(assets=oldassets,pages=oldpages))
    try:
        review._atomic(af,assets);review._atomic(pf,pages)
    except Exception:
        review._atomic(af,oldassets);review._atomic(pf,oldpages);raise
    return pages,assets


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    c=sub.add_parser('preview');c.add_argument('project');c.add_argument('operation');c.add_argument('output')
    a=sub.add_parser('apply');a.add_argument('project');a.add_argument('manifest');a.add_argument('--approved',action='store_true',required=True)
    args=parser.parse_args()
    if args.action=='preview':
        m,im,_,_=preview(args.project,nine.read(Path(args.operation)))
        out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
        im.save(out/'preview.png');nine.save(out/'crop.json',m)
    else:apply(args.project,nine.read(Path(args.manifest)));print('已保存裁剪')


if __name__=='__main__':main()
