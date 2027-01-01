"""Preview and apply local visual controls without changing the selected photos."""
import argparse
import copy
from pathlib import Path

import editorial
import layout_choices
import nine
import review
import visual_styles


def preview(project,op):
    project=Path(project)
    basis,rows,pages=layout_choices.snapshot(project)
    assets={a['id']:a for a in rows}
    n=op['page']
    if type(n)!=int or not 1<=n<=len(pages):raise ValueError('页码无效')
    page=copy.deepcopy(pages[n-1])
    if page.get('edition') not in (2,3):raise ValueError('旧版计划请先选择新版构图')
    border=op.get('frame');font=op.get('font')
    scope=op.get('photo')
    if border is not None:
        if scope:
            slot=next((s for s in page['slots'] if s['id']==scope),None)
            if slot is None:raise ValueError('照片不在本页')
            if border=='inherit':slot.pop('frame_style',None)
            elif border in visual_styles.FRAMES:slot['frame_style']=border
            else:raise ValueError('未知相框')
        elif border in visual_styles.FRAMES:
            page['frame_style']=border
            for slot in page['slots']:slot.pop('frame_style',None)
        else:raise ValueError('未知相框')
    if font is not None:
        if font not in visual_styles.FONTS:raise ValueError('未知字体')
        page['title_font']=font
        # The original title-font picker remains effective after role edits;
        # keep the role's color/size/alignment, replacing only the font.
        role=page.get('text_styles',{}).get('title')
        if role:
            for field in ('font','font_file','font_sha'):role.pop(field,None)
        if font=='custom':
            file=Path(op.get('font_file') or '')
            if file.suffix.lower() not in ('.ttf','.otf','.ttc') or not file.is_file() or file.stat().st_size>64*2**20:
                raise ValueError('请选择有效的本地 TTF/OTF/TTC 字体文件')
            page['title_font_file']=str(file.resolve())
            page['title_font_sha']=nine.digest(file.read_bytes())
        else:
            page.pop('title_font_file',None);page.pop('title_font_sha',None)
    im,q=nine.poster(project,page,n,assets)
    if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化，请重新预览')
    actual=None
    if font and font!='default':
        face=visual_styles.title_face(page,'msyhbd.ttc')
        actual=' / '.join(editorial.typeface(40,face,True).getname())
    return dict(format='ying-style-edit-1',basis=basis,operation=op,
                hash=nine.digest(im.tobytes()),coverage=q['coverage'],actual_font=actual),im,page


def apply(project,manifest):
    project=Path(project)
    basis,_,pages=layout_choices.snapshot(project)
    if manifest.get('format')!='ying-style-edit-1' or manifest.get('basis')!=basis:
        raise ValueError('草稿已变化，请重新预览')
    expected,_,page=preview(project,manifest['operation'])
    if expected!=manifest:raise ValueError('预览不一致，请重新预览')
    i=manifest['operation']['page']-1
    if page==pages[i]:return pages
    if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化')
    target=project/'board_plan.json';raw=target.read_bytes()
    backup=project/('draft-'+nine.digest(raw)[:16]+'.json')
    if not backup.exists():backup.write_bytes(raw)
    pages[i]=page;review._atomic(target,pages)
    return pages


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    c=sub.add_parser('preview');c.add_argument('project');c.add_argument('operation');c.add_argument('output')
    a=sub.add_parser('apply');a.add_argument('project');a.add_argument('manifest');a.add_argument('--approved',required=True,action='store_true')
    args=p.parse_args()
    if args.command=='preview':
        m,im,_=preview(args.project,nine.read(Path(args.operation)))
        dest=Path(args.output);dest.mkdir(parents=True,exist_ok=False)
        im.save(dest/'preview.png');nine.save(dest/'style.json',m)
        print(m)
    else:
        apply(args.project,nine.read(Path(args.manifest)));print('已保存本页风格')


if __name__=='__main__':main()
