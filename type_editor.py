"""Preview/approve one role's typography. Only the current page changes."""
import argparse
import copy
from pathlib import Path
import layout_choices
import nine
import typography
import visual_styles
import review


def available_roles(page):
    roles=['title']
    if page.get('subtitle'):roles.append('subtitle')
    if any(s.get('caption') for s in page['slots']):roles.append('caption')
    if page.get('edition')!=3 or page.get('year') or any(b.get('badge') for b in page.get('sections',[])):
        roles.append('label')
    if any(b.get('title') for b in page.get('sections',[])):roles.append('section')
    if page.get('note') or page.get('credit') or page.get('footer') or any(b.get('note') for b in page.get('sections',[])):
        roles.append('note')
    return roles


def preview(project,op):
    project=Path(project)
    basis,rows,pages=layout_choices.snapshot(project)
    assets={a['id']:a for a in rows}
    n=op['page'];role=op['role']
    if type(n)!=int or not 1<=n<=9:raise ValueError('页码无效')
    page=copy.deepcopy(pages[n-1])
    if page.get('edition') not in (2,3):raise ValueError('旧版请先选择新版构图')
    if role not in available_roles(page):raise ValueError('本页没有对应文字')
    style=op['spec']
    overrides=page.setdefault('text_styles',{})
    if style is None:
        overrides.pop(role,None)
    else:
        if not isinstance(style,dict) or set(style)-{'font','font_file','color','size_pct','align'}:
            raise ValueError('无效样式')
        spec=copy.deepcopy(style)
        font=spec.get('font','default')
        if font=='custom':
            file=Path(spec.get('font_file') or '')
            if file.suffix.lower() not in ('.ttf','.otf','.ttc') or not file.is_file() or file.stat().st_size>64*2**20:
                raise ValueError('请选择有效的字体文件')
            spec.update(font_file=str(file.resolve()),font_sha=nine.digest(file.read_bytes()))
        else:spec.pop('font_file',None)
        overrides[role]=spec
        typography.resolve(page,role,None,'black',40,False)
    if not overrides:page.pop('text_styles',None)
    im,report=nine.poster(project,page,n,assets)
    actual=[r for r in report.get('typography',[]) if r['role']==role]
    if style is not None and not actual:raise ValueError('该文字在当前版式中未显示，无法预览')
    warnings=[]
    if any(r['contrast'] is not None and r['contrast']<3 for r in actual):
        warnings.append('选择的文字颜色在部分背景上对比度偏低，建议换色。')
    if any(r['size']<r['requested_size']*.90 for r in actual):
        warnings.append('部分文字已自动缩小以防溢出，建议缩短文案或调小字号。')
    if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化，请重新预览')
    return dict(format='ying-type-1',basis=basis,operation=op,image_sha=nine.digest(im.tobytes()),
                actual=actual,warnings=warnings),im,page


def apply(project,manifest):
    project=Path(project)
    basis,_,pages=layout_choices.snapshot(project)
    if manifest.get('format')!='ying-type-1' or manifest.get('basis')!=basis:
        raise ValueError('草稿已变化，请重新预览')
    expected,_,p=preview(project,manifest['operation'])
    if expected!=manifest:raise ValueError('预览不一致，请重新生成')
    i=manifest['operation']['page']-1
    if p==pages[i]:return pages
    if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化')
    target=project/'board_plan.json';raw=target.read_bytes()
    backup=project/('draft-'+nine.digest(raw)[:16]+'.json')
    if not backup.exists():backup.write_bytes(raw)
    pages[i]=p;review._atomic(target,pages)
    return pages


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    c=sub.add_parser('preview');c.add_argument('project');c.add_argument('operation');c.add_argument('output')
    a=sub.add_parser('apply');a.add_argument('project');a.add_argument('manifest');a.add_argument('--approved',action='store_true',required=True)
    args=parser.parse_args()
    if args.action=='preview':
        m,im,_=preview(args.project,nine.read(Path(args.operation)));out=Path(args.output)
        out.mkdir(parents=True,exist_ok=False);im.save(out/'preview.png');nine.save(out/'type.json',m)
        print(m['warnings'])
    else:apply(args.project,nine.read(Path(args.manifest)));print('已保存文字样式')


if __name__=='__main__':main()
