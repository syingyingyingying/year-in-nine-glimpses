"""Non-destructive, ratio-specific reflow of the approved nine-page draft.

Never resizes a rendered poster. Reuses the original upright image, frame,
caption, lead and source order. The export is separate from the 9:16 versions.
"""
import copy
import itertools
import json
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw
import album
import nine
import visual_styles
import style_packs
import date_info

RATIOS={'3:4':1440,'4:5':1350,'1:1':1080}


def ratio_height(ratio):
    if ratio not in RATIOS:
        raise ValueError('支持的独立导出比例：3:4、4:5、1:1。')
    return RATIOS[ratio]


def footer_lines(p):
    note=p.get('note') or {}
    return [str(v) for v in (note.get('text'),p.get('footer'),p.get('credit')) if v]


def content_end(p,height):
    return height-28-42*len(footer_lines(p))


def background(canvas,p,line):
    """Draw the new artwork directly at the requested canvas geometry."""
    d=ImageDraw.Draw(canvas);w,h=canvas.size;st=p['style']
    bg,ink,accent,alt=style_packs.palette(p,album.PALETTE[st])
    d.rectangle((0,0,w,h),bg)
    if style_packs.paper(canvas,p):pass
    elif st==0:
        d.polygon([(0,0),(w,0),(w,h*.30),(0,h*.13)],'#ffda85')
        d.polygon([(740,0),(w,0),(w,h*.23)],'#f49f9f')
        d.polygon([(0,h*.72),(w,h*.88),(w,h),(0,h)],'#c7e3cd')
    elif st==1:
        for y in range(0,h,39):d.line((0,y,w,y),'#dcd6bc',1)
        d.rectangle((0,0,w,168),alt)
    elif st==2:
        d.polygon([(0,h*.27),(w,0),(w,h),(0,h)],'#0e2933')
        d.polygon([(0,h*.94),(w,h*.63),(w,h),(0,h)],'#914d43')
    elif st==3:
        for y in range(0,h,68):d.arc((-700,y-490,1600,y+300),12,169,'#d5bf92',2)
        for x in range(0,w,60):d.polygon([(x,0),(x+32,0),(x+19,14),(x-13,14)],accent if x%120 else ink)
    elif st in (5,6):
        d.rectangle((0,0,w,168),alt)
        if st==6:d.polygon([(w*.84,168),(w,168),(w,h),(w*.76,h)],'#f2ef65')
    elif st==7:
        for x in range(0,w,34):
            for y in range(0,h,34):
                if (x+y)%68:d.rectangle((x,y,x+33,y+33),'#efd1a3')
        d.rectangle((12,12,w-13,167),'#fffcec')
    elif st==8:
        for x in range(28,w-40,48):d.rounded_rectangle((x,155,x+38,166),4,accent)
    # Preserve user text, year and chosen title family. Use compact heading,
    # never burn an old title into a stretched bitmap.
    face=visual_styles.title_face(p, ['@display','@hand','msyhbd.ttc','@serif','@display','@hand','msyhbd.ttc','@serif','msyhbd.ttc'][st])
    year=str(p.get('year',''));left=34
    if year:
        if len(year)!=4 or not year.isdigit():raise ValueError('four-digit year required')
        for i,ch in enumerate(year):
            x=34+56*i;y=28+(i%2)*7
            d.rounded_rectangle((x,y,x+53,y+69),5,'#fff9e7')
            line(ch,(x+6,y+5,42,59),65,['#cc493c','#275997','#c9812b','#2c7455'][i],True,'impact.ttf',role='label')
        left=270
    line(p['title'],(left,30,925-left,76),76,ink,True,face,role='title')
    if p.get('subtitle'):line(p['subtitle'],(36,111,1004,40),37,ink,False,'STKAITI.TTF',role='subtitle')
    if style_packs.get(p):style_packs.motif(d,p,990,70)
    else:album.icon(d,['camera','cap','plane','plane','flower','heart','star','cup','game'][st],990,70,accent,ink)
    # The sparse editorial edition has a printed English label; retain it.
    if p.get('_original_edition')!=3 and p.get('label'):
        line(p['label'],(35,3,890,25),26,accent,True,'arialbd.ttf',role='label')
    for j,value in enumerate(footer_lines(p)):
        y=content_end(p,h)+8+j*42
        line(value,(36,y,1008,37),32,ink,False,'STKAITI.TTF',role='note')


def row_recipes(n):
    """Bounded alternatives, preserving row-major ordering without packing
    all pages into one uniform grid."""
    if n==1:return [(1,)]
    result=[(1,)*n]
    for width in (2,3):
        result.append((width,)*(n//width)+((n%width,) if n%width else ()))
    if n>=3:
        result.extend([(1,)+(2,)*((n-1)//2)+((1,) if (n-1)%2 else ()),
                       (2,)*((n-1)//2)+((1,) if (n-1)%2 else ())+(1,)])
    return list(dict.fromkeys(r for r in result if sum(r)==n))


def candidates(page,assets,height):
    p=copy.deepcopy(page)
    p['_original_edition']=page.get('edition',1)
    p['edition']=3;p['layout_revision']=2
    st=p['style'];n=len(p['slots'])
    if n==0:raise ValueError('empty page')
    for s in p['slots']:
        s.setdefault('weight',3.0 if s['lead'] else 1.55 if assets[s['id']].get('people') else 1.0)
    end=content_end(p,height)
    if end-album.TOP<300:raise ValueError('页面文案过多，无法安全重排')
    orig_sections=p.get('sections',[])
    # Any manually named/annotated block survives intact. For unnamed
    # automatically generated groups, adapt the group count to this canvas.
    manual=bool(orig_sections) and (not p.get('auto_sections') or any(
       b.get('title') or b.get('note') or b.get('badge') for b in orig_sections))
    counts=[len(orig_sections)] if manual else sorted(set([max(1,(n+6)//7),max(1,(n+4)//5)]))
    options=[]
    for groups in counts:
        if groups>n:continue
        base=copy.deepcopy(p)
        if not manual:
            base['auto_sections']=True
            base['sections']=[dict(box=[32,album.TOP,1016,1],start=round(n*j/groups),
              count=round(n*(j+1)/groups)-round(n*j/groups),title='',note='',
              paper=album.PAPERS[(st+j)%6]) for j in range(groups)]
        for rows,boost in itertools.product(row_recipes(groups),(1.,1.4,1.9)):
            q=copy.deepcopy(base)
            # Keep all content, not the old fixed geometry. For reflow the
            # user can still choose the 9:16 master's exact hand layout.
            try:
                album._place_sections(q,rows,boost,True,end_y=end)
                album.arrange(q,assets)
                sm,area,hero=album._predicted(q,assets)
                if sm<60:continue
                score=(hero>=.999,area+.25*sm*1000+.15*area*min(hero,1))
                options.append((score,q))
            except (ValueError,ZeroDivisionError):continue
    if not options:
        raise ValueError('照片太密或比例过窄；减少本页照片或选择更高的比例。原稿未修改。')
    return sorted(options,key=lambda item:item[0],reverse=True)


def render_page(root,page,index,assets,ratio):
    height=ratio_height(ratio)
    errors=[]
    for _,q in candidates(page,assets,height):
        try:
            im,report=nine.poster(root,q,index,assets,height=height,
                                   background_fn=background,end_y=content_end(q,height))
            if not all(min(r['photo_size'])>=56 for r in report['photos']):
                raise ValueError('photo too small')
            shortest=min(min(r['photo_size']) for r in report['photos'])
            report['min_photo_side']=shortest
            report['warnings']=([f'最小照片边长 {shortest}px；手机上可能较小，可选择较高比例。'] if shortest<120 else [])
            if any(r['actual_size']<r['size'] for r in report.get('stickers',[])):
                report['warnings'].append('部分贴纸缩小以适应当前比例。')
            if not report['lead_is_largest']:
                report['warnings'].append('主图并非本页最大，建议检查布局。')
            return im,report,q
        except ValueError as exc:
            errors.append(str(exc))
    raise ValueError('无法安全重排：'+(errors[0] if errors else '照片太密。')+'；请选择更高比例或调整文案/照片。')


def snapshot(root):
    raw=(root/'board_plan.json').read_bytes()
    source=(root/'assets.json').read_bytes()
    pages=json.loads(raw.decode('utf-8-sig'))
    assets={a['id']:a for a in json.loads(source.decode('utf-8-sig'))}
    nine.check(len(pages)==9,'nine pages required')
    if any(p.get('insight') for p in pages):
        import discoveries
        discoveries.validate_active(root,pages,assets)
    if any(p.get('narrative_layout') for p in pages):
        import narrative_layout
        narrative_layout.validate_active(pages,assets)
    ids=set();groups=set();hashes=set()
    for i,p in enumerate(pages,1):
        nine.check(p['slots'] and sum(bool(s.get('lead')) for s in p['slots'])==1,'empty page or invalid lead')
        for s in p['slots']:
            a=assets[s['id']]
            nine.check(not a['exclude'] and a['page'] in (0,i) and a['group'] not in groups
                and a['hash'] not in hashes and a['id'] not in ids,'blocked or duplicate '+a['id'])
            ids.add(a['id']);groups.add(a['group']);hashes.add(a['hash'])
    return raw,source,pages,assets,ids,groups


def preview(root,index,ratio):
    root=Path(root)
    raw,source,pages,assets,_,_=snapshot(root)
    nine.check(1<=index<=9,'page')
    im,report,_=render_page(root,pages[index-1],index,assets,ratio)
    return nine.digest(raw+source),im,report


def export(root,ratio,expected_basis=None):
    root=Path(root);height=ratio_height(ratio)
    raw,source,pages,assets,selected,groups=snapshot(root)
    basis=nine.digest(raw+source)
    nine.check(expected_basis is None or basis==expected_basis,'草稿已变化，请重新预览')
    # Separate version history. Regular v0001 exports remain untouched.
    folder=root/'ratios'/ratio.replace(':','x');folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder,prefix='.pending-') as staging:
        tmp=Path(staging)/'result';tmp.mkdir();(tmp/'png').mkdir()
        reports={};layouts=[]
        thumb_h=height//3
        sheet=Image.new('RGB',(1080,thumb_h*3))
        for i,p in enumerate(pages,1):
            try:im,record,layout=render_page(root,p,i,assets,ratio)
            except ValueError as exc:raise ValueError(f'第 {i} 页：{exc}') from exc
            name=f'{i:02}.png';dest=tmp/'png'/name
            im.save(dest);layouts.append(layout)
            with Image.open(dest) as check:
                check.load();nine.check(check.size==(1080,height) and not check.info,'bad export')
            nine.check([r['id'] for r in record['photos']]==[s['id'] for s in p['slots']],'photo assignment changed')
            reports[name]=dict(record,sha256=nine.digest(dest.read_bytes()))
            sheet.paste(im.resize((360,thumb_h),Image.Resampling.LANCZOS),((i-1)%3*360,(i-1)//3*thumb_h))
        nine.check((root/'board_plan.json').read_bytes()==raw and (root/'assets.json').read_bytes()==source,
                   '导出过程中草稿已变化，请重新预览')
        sheet.save(tmp/'preview.png')
        nine.save(tmp/'qa.json',dict(ratio=ratio,size=[1080,height],basis=basis,pages=reports,
          unused={k:'excluded' if a['exclude'] else 'duplicate' if a['group'] in groups else 'not selected'
                 for k,a in assets.items() if k not in selected},
          unknown_dates=[k for k,a in assets.items() if not date_info.valid_month(a)],
          month_only=[k for k,a in assets.items() if date_info.valid_month(a) and not date_info.valid_date(a)],manual=['privacy','facts','visual review']))
        (tmp/'board_plan.json').write_bytes(raw);(tmp/'assets.json').write_bytes(source)
        nine.save(tmp/'ratio_layout.json',layouts)
        n=max([int(p.name[1:]) for p in folder.glob('v[0-9][0-9][0-9][0-9]')]+[0])+1
        out=folder/f'v{n:04}'
        nine.check(not out.exists(),'export version already exists')
        tmp.rename(out)
    print(out)
    return out
