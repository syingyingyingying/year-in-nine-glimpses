"""Preview the real sticker placement first; never cover photos or text."""
import argparse
import copy
from pathlib import Path
import layout_choices
import nine
import review
import stickers


def preview(project,op):
    project=Path(project);basis,rows,pages=layout_choices.snapshot(project)
    n=op['page']
    if type(n)!=int or not 1<=n<=9:raise ValueError('页码无效')
    p=copy.deepcopy(pages[n-1]);action=op['action']
    if p.get('edition') not in (2,3):raise ValueError('旧版请先选择新版构图')
    items=p.setdefault('stickers',[])
    if action=='add':items.append(stickers.normalize(op['sticker']))
    elif action=='remove':
        i=op.get('index')
        if type(i)!=int or not 0<=i<len(items):raise ValueError('请选择已存在的贴纸')
        items.pop(i)
    elif action=='clear':items.clear()
    else:raise ValueError('未知贴纸操作')
    if not items:p.pop('stickers',None)
    im,q=nine.poster(project,p,n,{a['id']:a for a in rows})
    if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化，请重新预览')
    result=q.get('stickers',[])
    warnings=['部分贴纸缩小以避免覆盖内容。'] if any(r['actual_size']!=r['size'] for r in result) else []
    return dict(format='ying-sticker-1',basis=basis,operation=op,image_sha=nine.digest(im.tobytes()),
                stickers=result,warnings=warnings),im,p


def apply(project,manifest):
    project=Path(project);basis,_,pages=layout_choices.snapshot(project)
    if manifest.get('format')!='ying-sticker-1' or manifest.get('basis')!=basis:
        raise ValueError('草稿已变化，请重新预览')
    expected,_,p=preview(project,manifest['operation'])
    if expected!=manifest:raise ValueError('预览不一致，请重新预览')
    n=manifest['operation']['page']-1
    if p==pages[n]:return pages
    if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化')
    target=project/'board_plan.json';data=target.read_bytes()
    backup=project/('draft-'+nine.digest(data)[:16]+'.json')
    if not backup.exists():backup.write_bytes(data)
    pages[n]=p;review._atomic(target,pages)
    return pages


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    c=sub.add_parser('preview');c.add_argument('project');c.add_argument('operation');c.add_argument('output')
    a=sub.add_parser('apply');a.add_argument('project');a.add_argument('manifest');a.add_argument('--approved',action='store_true',required=True)
    args=parser.parse_args()
    if args.command=='preview':
        m,im,_=preview(args.project,nine.read(Path(args.operation)));out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
        im.save(out/'preview.png');nine.save(out/'sticker.json',m);print(m['stickers'])
    else:apply(args.project,nine.read(Path(args.manifest)));print('贴纸已保存')


if __name__=='__main__':main()
