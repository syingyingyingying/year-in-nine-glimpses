"""Offline poster workflow. All coordinates are pixels in upright images."""
import csv
import hashlib
import json
import os
import shutil
import sys
import zipfile
from pathlib import Path, PurePosixPath
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps
import editorial
import album
import smart
import photo_insights
import visual_styles
import photo_crop
import typography
import style_packs
import stickers
import font_config
import date_info
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIF_SUPPORTED=True
except (ImportError,OSError):
    HEIF_SUPPORTED=False

def check(ok, message):
    if not ok:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf8')

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def font(size, bold=False):
    return font_config.default_font(size,bold)

def sources(source):
    if source.is_dir():
        for p in sorted(source.rglob('*')):
            if p.is_file() and p.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.bmp','.tif','.tiff','.heic','.heif'):
                yield p.relative_to(source).as_posix(), p
    else:
        with zipfile.ZipFile(source) as z:
            entries = z.infolist()
            check(len(entries)<=5000 and sum(i.file_size for i in entries)<=2**31,'ZIP too large')
            for i in sorted(entries,key=lambda i:i.filename):
                name = i.filename
                check(not name.startswith('/') and '..' not in PurePosixPath(name).parts
                      and ':' not in name and chr(92) not in name and i.file_size<=64*2**20,'unsafe ZIP')
                if not i.is_dir():
                    with z.open(i) as stream:
                        yield name, stream

def ingest(root, source, notes=None):
    check(not root.resolve().is_relative_to(source.resolve()),'keep project outside album')
    root.mkdir(parents=True)
    (root/'images').mkdir()
    rows = {}
    if notes:
        with notes.open(encoding='utf-8-sig',newline='') as f:
            rows = read(notes) if notes.suffix.lower()=='.json' else {r['file']:r for r in csv.DictReader(f)}
    assets, errors, fingerprints = [], [], {}
    for name, path in sources(source):
        try:
            if PurePosixPath(name).suffix.lower() in ('.heic','.heif') and not HEIF_SUPPORTED:
                raise ValueError('HEIC: optional pillow-heif dependency unavailable; convert to JPEG or enable HEIC support')
            data = path.read_bytes() if isinstance(path,Path) else path.read()
            original = digest(data)
            with Image.open(BytesIO(data)) as raw:
                check(raw.width*raw.height<=50000000,'pixel limit')
                exif = raw.getexif()
                date = exif.get_ifd(34665).get(36867) or exif.get(36867)
                im = ImageOps.exif_transpose(raw).convert('RGB')
                im.info.clear()
        except (OSError,ValueError,Image.DecompressionBombError) as e:
            errors.append([name,str(e)])
            continue
        key = f'{len(assets)+1:04}'
        target = root/'images'/f'{key}.png'
        im.save(target,compress_level=1)
        sha = digest(target.read_bytes())
        sample = im.resize((16,16)).tobytes()
        group = next((g for g,s in fingerprints.items() if
                      sum(abs(a-b) for a,b in zip(s,sample)) < 768*3),key)
        fingerprints[group] = sample
        row = rows.get(name,{})
        assets.append(dict(swatch='#%02x%02x%02x'%im.resize((1,1)).getpixel((0,0)),id=key,file=name,source_hash=original,
                      hash=sha,group=group,width=im.width,height=im.height,orientation=exif.get(274,1),
                      visual=photo_insights.inspect(im),
                      exif=date,date=row.get('date') or date,date_source='notes' if row.get('date') else 'EXIF' if date else 'unknown',caption=row.get('caption',''),
                      priority=int(row.get('priority') or 0),page=int(row.get('page') or 0),
                      people=row.get('people') in ('1',True),exclude=row.get('exclude') in ('1',True),
                      tags=row.get('tags',[]),city=row.get('city',''),event=row.get('event',''),
                      redact=row.get('redact',[])))
        if row.get('date_month'):
            month=date_info.normalize_month(row['date_month'])
            exact=date_info.valid_date(assets[-1])
            check(not exact or exact[:7]==month,'date and date_month conflict: '+name)
            if not exact:assets[-1]['date_month']=month
    save(root/'errors.json',errors)
    check(not rows.keys()-{a['file'] for a in assets},'unmatched notes, review errors.json and filenames')
    save(root/'assets.json',assets)
    for start in range(0,len(assets),60):
        sheet = Image.new('RGB',(1200,2000),'white')
        for j,a in enumerate(assets[start:start+60]):
            x,y = j%6*200,j//6*200
            with Image.open(root/'images'/(a['id']+'.png')) as im:
                im.thumbnail((194,160))
                sheet.paste(im,(x,y))
            ImageDraw.Draw(sheet).text((x,y+160),a['id'],font=font(24),fill='black')
        sheet.save(root/f'contact-{start//60+1}.jpg')

styles = [
 ('年度选集','这一年的主打照片','ffe356','251c46','a52f22','CUT OUT'),
 ('日历手记','翻到有照片的那一天','fff5df','28392d','a43927','DIARY'),
 ('连续放映','按下快门的先后','191921','fff4da','eab747','CINEMA'),
 ('沿途收集','把风景寄回来','cde6ef','153864','9d3128','AIR MAIL'),
 ('色彩样本','从相册里取色','f9efe5','47253d','bf385b','PALETTE'),
 ('相纸墙','这一组，留在墙上','ffd3bc','412232','994637','STUDIO'),
 ('两面看','把不同的画面放在一起','faf9ef','13131b','a42a21','A / B'),
 ('今日精选','相册里的私房菜单','fff4cf','652522','b03020','MENU'),
 ('年度存档','照片收集进度','192244','e1ffc2','75efb6','SAVE FILE')]

def build_plan(assets):
    pages = [dict(style=i,title=t,subtitle=s,bg='#'+b,ink='#'+k,accent='#'+c,label=l,
                  slots=[]) for i,(t,s,b,k,c,l) in enumerate(styles)]
    for p,bucket in zip(pages,smart.allocate(assets)):
        p['slots']=[dict(id=a['id'],caption=a['caption']) for a in bucket]
    by_id={a['id']:a for a in assets}
    for p in pages:
        slots = p['slots']
        check(slots,'need more unique eligible photos or adjust page locks')
        for pos,slot in enumerate(slots):
            slot['lead']=pos==0
            slot['swatch']=by_id[slot['id']].get('swatch','#abadad')
        if p['style'] in (1,2):
            def date_key(slot):
                a=by_id[slot['id']]
                return date_info.sort_key(a)
            slots.sort(key=date_key)
        if p['style'] in (1,2) and not all(date_info.valid_month(by_id[s['id']]) for s in slots):
            p['subtitle']='日期待核'
            if p['style']==1:
                p['title']='相册手记'
            if not any(date_info.valid_month(by_id[s['id']]) for s in slots) and any(smart.visual_labels(by_id[s['id']]) for s in slots):
                p['title']='日常手记' if p['style']==1 else '活动放映室'
                p['subtitle']='按画面标签归类 · 日期待补'
        lead=next(s for s in slots if s['lead'])
        if lead['caption'] and not (p['style'] in (1,2) and
                                    not all(date_info.valid_month(by_id[s['id']]) for s in slots)):
            p['subtitle']=lead['caption']
            lead['caption']=''
        elif p['style'] not in (1,2):
            p['subtitle']=lead['caption'] or p['subtitle']
            lead['caption']=''
        if p['style'] not in (1,2) and len(slots)>=4:
            # Vary the entry point without breaking a timeline.
            position={3:2,4:2,5:0,7:2,8:2}.get(p['style'],0)
            slots.insert(position,slots.pop(0))
        if len(slots)>7:
            album.configure(p,by_id)
        else:
            editorial.compose(p,by_id)
        if p['style']==0:
            years={(date_info.valid_month(by_id[slot['id']]) or '')[:4] for slot in slots}
            if len(years)==1 and next(iter(years)).isdigit():
                p['year']=years.pop()
        if p['style']==6 and any(smart.visual_labels(by_id[s['id']]) for s in slots) and not any(by_id[s['id']].get('caption') for s in slots):
            p['title']='生活百宝箱';p['subtitle']='日常小物与看见的生活'
        # Generic fallback is not a claim that unlabeled images depict a theme.
        if p['style'] in (3,7) and not any(smart.score(by_id[s['id']],p['style']+1)>0 for s in slots) and not all(by_id[s['id']]['page'] for s in slots):
            p['subtitle']='照片主题待确认'
    return pages

def write_plan(root,assets,pages):
    by_id={a['id']:a for a in assets}
    target=root/'board_plan.json'
    if target.exists():
        backup=root/('draft-'+digest(target.read_bytes())[:16]+'.json')
        if not backup.exists():
            shutil.copyfile(target,backup)
    save(target,pages)
    save(root/'plan_diagnostics.json',dict(
        strategy='metadata-assisted; no image-content recognition; unknown facts not inferred',
        pages=[dict(page=i+1,selected=len(p['slots']),
          explicit_locks=sum(bool(by_id[s['id']].get('page')) for s in p['slots']),
          known_dates=sum(bool(by_id[s['id']].get('date')) for s in p['slots']),
          theme_evidence=sum(smart.score(by_id[s['id']],i+1)>0 for s in p['slots']),
          visual_labels=sum(bool(smart.visual_labels(by_id[s['id']])) for s in p['slots']),
          visual_theme_matches=sum(smart.theme_match(by_id[s['id']],i+1) for s in p['slots']))
          for i,p in enumerate(pages)],
        unknown_date_ids=[a['id'] for a in assets if not date_info.valid_month(a)],
        month_only_ids=[a['id'] for a in assets if date_info.valid_month(a) and not date_info.valid_date(a)]))

def plan(root):
    assets=read(root/'assets.json')
    pages=build_plan(assets)
    write_plan(root,assets,pages)

def inside(box,outer):
    x,y,w,h=outer
    return x<=box[0]<box[2]<=x+w and y<=box[1]<box[3]<=y+h

def protect(im,regions):
    for rect in regions:
        check(inside(rect,(0,0,*im.size)),'invalid privacy box')
        block=im.crop(rect)
        im.paste(block.resize((1,1)).resize(block.size),rect)
    return im

def poster(root,p,index,assets, *, height=1920, background_fn=None, end_y=album.END):
    pack=style_packs.get(p)
    if pack:
        p=dict(p);p['bg'],p['ink'],p['accent'],_=pack['palette']
    style=p['style']
    ink,accent=p['ink'],p['accent']
    canvas=Image.new('RGB',(1080,height),p['bg'])
    d=ImageDraw.Draw(canvas)
    texts=[];type_records=[];text_quality=[]
    modern=p.get('edition')==2
    def line(string,area,size,color=ink,bold=False,face=None,role=None):
        x,y,w,h=area
        requested=size;align='left';override=False
        custom=role is not None and typography.is_customized(p,role)
        if custom:
            face,color,size,align,override=typography.resolve(p,role,face,color,size,bold)
            requested=size
        for pt in range(size,23,-2):
            f=editorial.typeface(pt,face,bold) if face else font(pt,bold)
            bounds=d.textbbox((0,0),string,font=f)
            if bounds[2]-bounds[0]<=w and bounds[3]-bounds[1]<=h:
                break
        else:
            raise ValueError('shorten: '+string)
        missing=bytes(f.getmask(chr(0x378)))
        for ch in set(string):
            check(ch.isprintable() and (ch==' ' or bytes(f.getmask(ch))!=missing),'missing glyph '+ch)
        advance=w-(bounds[2]-bounds[0])
        offset=advance//2 if align=='center' else advance if align=='right' else 0
        at=(x+offset-bounds[0],y-bounds[1])
        actual=d.textbbox(at,string,font=f)
        check(inside(actual,area),'text overflow')
        check(not any(editorial.intersects(actual,t[1]) for t in texts),'overlapping text')
        measured=typography.contrast_warning(canvas,actual,color) if string.strip() and actual[2]>actual[0] and actual[3]>actual[1] else None
        contrast=measured if override else None
        if measured is not None:text_quality.append(dict(role=role or 'text',size=pt,contrast=measured,box=list(actual)))
        d.text(at,string,font=f,fill=color)
        texts.append([string,actual,pt])
        if custom:
            type_records.append(dict(role=role,text=string,actual_font=' / '.join(f.getname()),
             size=pt,requested_size=requested,color=color,align=align,contrast=contrast))
    def load_photo(a):
        path=root/'images'/(a['id']+'.png')
        check(digest(path.read_bytes())==a['hash'],'changed image')
        with Image.open(path) as src:
            return photo_crop.extract(protect(src.convert('RGB'),a['redact']),a)
    if p.get('edition')==3:
        records=album.render(canvas,p,assets,load_photo,line,background_fn=background_fn or album.background,end_y=end_y)
        report=photo_report(records,texts,style,canvas.size)
        if type_records:report['typography']=type_records
        report['text_quality']=text_quality
        return canvas,stickers.decorate(canvas,p,report)
    if modern:
        editorial.paper(canvas,p)
        editorial.heading(canvas,p,line,index)
    else:
        if style==1:
            for y in range(24,1900,54):
                d.line((0,y,1080,y),'#e5ddc8',2)
            for y in range(300,1870,120):
                d.ellipse((18,y,49,y+31),'#685644')
        if style==2:
            for x in (12,1028):
                for y in range(260,1870,68):
                    d.rounded_rectangle((x,y,x+38,y+33),5,'#fff4da')
        if style==3:
            d.rectangle((18,18,1061,1901),outline=ink,width=4)
            for x in range(30,1040,64):
                d.line((x,39,x+29,25),accent,8)
        if style==7:
            for y in range(0,1920,40):
                for x in (0,40,1000,1040):
                    if (x+y)%80:
                        d.rectangle((x,y,x+39,y+39),accent)
        if style==8:
            for i in range(9):
                d.rectangle((56+i*108,1858,148+i*108,1881),accent if i<index else ink)
        right=style in (2,4,6)
        line(p['label'],(80 if right else 758,80,245,52),40,accent,True,role='label')
        line(p['title'],(374 if right else 86,55,628,112),[104,84,96,86,94,90,106,86,94][style],ink,style not in (1,4,7),role='title')
        line(p['subtitle'],(86,182,910,57),38,role='subtitle')
    records=[]
    for j,s in enumerate(p['slots']):
        a=assets[s['id']]
        im=load_photo(a)
        x,y,w,h=s['box']
        safe=(28,28,1024,1820) if modern else (28,254,1024,1610)
        check(inside((x,y,x+w,y+h),safe),'unsafe frame')
        if modern:
            header=p['heading_y']
            check(y+h<=header or y>=header+editorial.HEAD,'photo in heading')
        for old in records:
            u,v,b,c=old['box']
            check(x>=u+b+12 or u>=x+w+12 or y>=v+c+12 or v>=y+h+12,'overlap')
        pad=[6,10,3,16,5,12,2,6,9][style]
        if modern:
            pad=visual_styles.pad_for(editorial.PADS[style],p,s)
        caption=s['caption'] if modern or j else ''
        available=(w-pad*2,h-pad*2-(52 if caption else 0))
        check(min(available)>90,'small frame')
        pic=ImageOps.contain(im,available,Image.Resampling.LANCZOS)
        left=x+(w-pic.width)//2
        if modern and s.get('cue') and w-pic.width>110:
            cue_width=min(130,w-pic.width-24)
            if j%2:
                left=x+w-pic.width-pad
                cue_x=x+6
            else:
                left=x+pad
                cue_x=x+w-cue_width-8
            line(s['cue'],(cue_x,y+h//2-82,cue_width,144),120,accent,True,'impact.ttf',role='label')
        top=y+pad+(available[1]-pic.height)//2
        frame=(left-pad,top-pad,left+pic.width+pad-1,top+pic.height+pad-1)
        if modern:
            editorial.print_photo(canvas,p,s,pic,frame,j)
            if style==3 and caption:
                d.ellipse((left,y+h-39,left+24,y+h-15),accent)
                d.polygon([(left+2,y+h-21),(left+12,y+h-6),(left+22,y+h-21)],accent)
                d.ellipse((left+7,y+h-32,left+17,y+h-22),p['bg'])
            if caption:
                start=left+34 if style==3 else left
                if style==4:
                    d.rectangle((left,y+h-41,left+24,y+h-12),s['swatch'])
                    start+=36
                line(caption,(start,y+h-42,x+w-start,41),33,ink,style in (6,8),role='caption')
        else:
            d.rectangle(tuple(k+6 for k in frame),'#111629' if style in (2,8) else '#bfae99')
            d.rectangle(frame,accent if style in (0,8) and not j else 'white')
            if style==3:
                for u in range(frame[0]+6,frame[2],24):
                    d.ellipse((u-4,frame[1]-4,u+4,frame[1]+4),p['bg'])
            if style==5:
                d.rectangle((left+pic.width//2-49,top-12,left+pic.width//2+49,top-2),'#f4ad49')
            if style==4 and caption:
                d.rectangle((x,y+h-42,x+10,y+h-9),pic.resize((1,1)).getpixel((0,0)))
            canvas.paste(pic,(left,top))
            if caption:
                line(caption,(x+16,y+h-41,w-24,40),30,ink,style in (6,8),role='caption')
        records.append(dict(id=a['id'],box=s['box'],pixels=[left,top,*pic.size],
                            original_size=list(im.size),redactions=len(a['redact']),
                            lead=s.get('lead',j==0),hash=a['hash'],**photo_crop.report(a)))
    report=photo_report(records,texts,style)
    if type_records:report['typography']=type_records
    report['text_quality']=text_quality
    return canvas,stickers.decorate(canvas,p,report)

def photo_report(records,texts,style,canvas_size=(1080,1920)):
    for record in records:
        x,y,w,h=record['pixels']
        check(not any(editorial.intersects((x,y,x+w,y+h),t[1]) for t in texts),
              'photo covers text')
    sizes=[r.get('photo_size',r['pixels'][2:]) for r in records]
    areas=[w*h for w,h in sizes]
    lead_area=max((area for area,r in zip(areas,records) if r['lead']),default=0)
    return dict(photos=records,text=texts,coverage=sum(areas)/(canvas_size[0]*canvas_size[1]),
                       lead_is_largest=lead_area==max(areas),style=style)

def render(root,only=None,auto=False):
    assets={a['id']:a for a in read(root/'assets.json')}
    pages=read(root/'board_plan.json')
    if any(p.get('insight') for p in pages):
        import discoveries
        discoveries.validate_active(root,pages,assets)
    if any(p.get('narrative_layout') for p in pages):
        import narrative_layout
        narrative_layout.validate_active(pages,assets)
    check(len(pages)==9,'nine pages required')
    groups=set()
    hashes=set()
    selected=set()
    for i,p in enumerate(pages,1):
        check(p['slots'],'empty page')
        for s in p['slots']:
            a=assets[s['id']]
            check(not a['exclude'] and a['page'] in (0,i) and a['group'] not in groups
                  and a['hash'] not in hashes,'blocked or duplicate '+a['id'])
            groups.add(a['group'])
            hashes.add(a['hash'])
            selected.add(a['id'])
    runs=sorted(root.glob('v[0-9][0-9][0-9][0-9]'))
    out=root/f'v{len(runs)+1:04}'
    prev=runs[-1] if runs else None
    chosen={only} if isinstance(only,int) else set(only or ())
    check(not (auto and chosen),'choose automatic or explicit pages')
    if auto and prev:
        try:
            previous=read(prev/'qa.json')['pages']
            for i,p in enumerate(pages,1):
                name=f'{i:02}.png'
                signature=digest(json.dumps([p,[assets[s['id']] for s in p['slots']]]).encode())
                dest=prev/'png'/name
                if (previous[name]['signature']!=signature or not dest.is_file()
                    or digest(dest.read_bytes())!=previous[name]['sha256']):
                    chosen.add(i)
            if not chosen and (prev/'preview.png').is_file():
                print(prev)
                return prev
        except (OSError,ValueError,KeyError,TypeError):
            chosen=set()  # Incomplete previous QA: freshly render the full set.
    check(not chosen or chosen<=set(range(1,10)),'page')
    check(not chosen or prev,'first export must include all nine pages')
    old=read(prev/'qa.json')['pages'] if chosen else {}
    preview=Image.new('RGB',(1080,1920))
    report={}
    from uuid import uuid4
    tmp=root/('.pending-'+uuid4().hex)
    (tmp/'png').mkdir(parents=True)
    for i,p in enumerate(pages,1):
        name=f'{i:02}.png'
        dest=tmp/'png'/name
        signature=digest(json.dumps([p,[assets[s['id']] for s in p['slots']]]).encode())
        if chosen and i not in chosen:
            check(old[name]['signature']==signature,'other pages changed')
            shutil.copyfile(prev/'png'/name,dest)
            check(digest(dest.read_bytes())==old[name]['sha256'],'changed previous output')
            record=old[name]
        else:
            canvas,record=poster(root,p,i,assets)
            canvas.save(dest)
        with Image.open(dest) as im:
            im.load()
            check(im.size==(1080,1920) and not im.info,'bad export')
            preview.paste(im.resize((360,640),Image.Resampling.LANCZOS),((i-1)%3*360,(i-1)//3*640))
        report[name]=dict(record,signature=signature,sha256=digest(dest.read_bytes()))
    preview.save(tmp/'preview.png')
    save(tmp/'qa.json',dict(pages=report,unused={k:'excluded' if a['exclude'] else
         'duplicate' if a['group'] in groups else 'capacity or page constraint'
         for k,a in assets.items() if k not in selected},unknown_dates=[k for k,a in assets.items() if not date_info.valid_month(a)],
         month_only=[k for k,a in assets.items() if date_info.valid_month(a) and not date_info.valid_date(a)],
         manual=['privacy','facts','visual review']))
    for file in ('assets.json','board_plan.json'):
        shutil.copyfile(root/file,tmp/file)
    tmp.rename(out)
    print(out)
    return out

if __name__=='__main__':
    command,project,*args=sys.argv[1:]
    root=Path(project)
    if command=='import':
        ingest(root,*map(Path,args))
    elif command=='plan':
        plan(root)
    elif command=='export' and args and args[0]=='--approved':
        if len(args)==3 and args[1]=='--aspect':
            import aspect_export
            aspect_export.export(root,args[2])
        elif args[1:]==['--changed']:
            render(root,auto=True)
        else:
            render(root,[int(i) for i in args[1:]] or None)
    else:
        sys.exit('import PROJECT SOURCE [NOTES] | plan PROJECT | export PROJECT --approved [PAGE ... | --changed | --aspect 3:4|4:5|1:1]')

