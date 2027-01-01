"""Aspect-aware poster composition. Boxes include the frame and caption."""
from itertools import combinations
from math import sin, cos, pi
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
import visual_styles
import photo_crop
import style_packs
import font_config

# left inset, right inset, heading position (number of preceding bands), title face
DESIGNS = [
    (34, 34, 0, 'msyhbd.ttc'), (78, 38, 0, 'simkai.ttf'),
    (64, 64, 0, 'simhei.ttf'), (44, 44, 0, 'Dengb.ttf'),
    (38, 38, 1, 'simsun.ttc'), (34, 34, 1, 'msyhbd.ttc'),
    (32, 32, 0, 'msyhbd.ttc'), (56, 56, 0, 'simsun.ttc'),
    (44, 44, 0, 'simhei.ttf')]
PADS = [10, 8, 2, 13, 0, 10, 0, 5, 6]
GAP = 18
CAP = 51
HEAD = 252


def partitions(n):
    for rows in range(1, min(5, n)+1):
        for ends in combinations(range(1,n),rows-1):
            cuts = (0, *ends, n)
            if all(b-a <= 3 for a,b in zip(cuts,cuts[1:])):
                yield [list(range(a,b)) for a,b in zip(cuts,cuts[1:])]


def compose(page, assets):
    style = page['style']
    left,right,header_after,_ = DESIGNS[style]
    width = 1080-left-right
    slots = page['slots']
    ratios = [photo_crop.ratio(assets[s['id']]) for s in slots]
    hero = next(i for i,s in enumerate(slots) if s['lead'])
    pad = max(visual_styles.pad_for(PADS[style],page,s) for s in slots)
    height = 1806-HEAD
    # A tall image can sit next to a stack of landscape prints.
    def band(ids):
        tall = [i for i in ids if ratios[i]<.9]
        if len(ids)==3 and len(tall)==1:
            k = tall[0]
            rest = [i for i in ids if i!=k]
            r = 1/sum(1/ratios[i] for i in rest)
            w = round((width-GAP)*ratios[k]/(ratios[k]+r))
            side = width-w-GAP
            split = ratios[rest[1]] / sum(ratios[i] for i in rest)
            h = (side-2*pad)/r+2*CAP+GAP+4*pad
            if k==ids[0]:
                big,small = left,left+w+GAP
            else:
                small,big = left,left+side+GAP
            return h, [(k,big,w,0,1),(rest[0],small,side,0,split),
                       (rest[1],small,side,split,1)]
        h = (width-GAP*(len(ids)-1)-2*pad*len(ids))/sum(ratios[i] for i in ids)
        x = left
        cells = []
        for i in ids:
            w = round(h*ratios[i])+2*pad
            cells.append((i,x,w,0,1))
            x += w+GAP
        return h+CAP+2*pad,cells

    def candidate(rows,boost):
        bands = [band(row) for row in rows]
        budget = height-GAP*(len(rows)-1)
        weights = [boost if hero in row else 1 for row in rows]
        scale = budget/sum(h*k for (h,_),k in zip(bands,weights))
        y = 34
        boxes = {}
        areas = {}
        header = None
        for b,(h,cells) in enumerate(bands):
            if b==min(header_after,len(rows)-1):
                header = y
                y += HEAD
            h = round(h*scale*weights[b])
            for i,x,w,start,end in cells:
                offset = round(h*start)+(GAP if start else 0)
                high = round(h*end)-offset
                boxes[i] = [x,y+offset,w,high]
                avail = high-2*pad-(CAP if slots[i]['caption'] else 0)
                if min(w-2*pad,avail)<105:
                    return None
                areas[i] = min(w-2*pad,avail*ratios[i])**2/ratios[i]
            y += h+GAP
        # Give the lead a clear advantage, then maximize actual visible pixels.
        runner = max((a for i,a in areas.items() if i!=hero), default=0)
        score = sum(areas.values()) + .38*areas[hero] - 1.5*max(0,runner*1.35-areas[hero])
        score += min(areas.values())*.5
        if style==5:
            # Reserve a second large print for the next group shot.
            score += .65*runner
        if style==2 and len(rows)==len(slots):
            score += 90000
        return areas[hero] >= runner,score,header,boxes

    options = [v for rows in partitions(len(slots)) for boost in (1,1.12,1.25) if (v:=candidate(rows,boost))]
    if not options:
        raise ValueError('Aspect ratios need manual layout. Try fewer photos on this page.')
    _,_,header,boxes = max(options,key=lambda v:v[:2])
    page.update(heading_y=header,credit='',edition=2)
    for i,s in enumerate(slots):
        s['box'] = boxes[i]
        if style==2 and len(slots)==3:
            s['cue']=str(i+1).zfill(2)


def typeface(size,name,bold=False):
    env = 'NINE_BOLD' if bold else 'NINE_FONT'
    if name.startswith('@file:'):
        try:return ImageFont.truetype(name[6:],size)
        except OSError:raise ValueError('无法读取指定字体文件')
    # Optional local display families for newly generated editorial pages.
    # Fonts are not bundled, downloaded, or required for the offline workflow.
    profiles={
        '@serif':('NINE_SERIF', [('simsun.ttc',0),('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',2)]),
        '@hand':('NINE_HAND', [('STKAITI.TTF',0),('simkai.ttf',0),('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',2)]),
        '@display':('NINE_DISPLAY', [('STHUPO.TTF',0),('simhei.ttf',0)]),
    }
    if name in profiles:
        custom, choices=profiles[name]
        if os.getenv(custom):
            choices=[(os.environ[custom],0)]
        for path,index in choices:
            try:
                return ImageFont.truetype(path,size,index=index)
            except OSError:
                pass
        name='msyhbd.ttc' if bold else 'msyh.ttc'
    try:
        return ImageFont.truetype(os.environ.get(env,name),size)
    except OSError:
        return font_config.default_font(size,bold)


def intersects(a,b):
    return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]


def star(draw,x,y,r,color):
    points=[]
    for n in range(8):
        a=n*pi/4
        length=r if n%2==0 else r*.27
        points.append((x+length*cos(a),y+length*sin(a)))
    draw.polygon(points,color)


def paper(canvas,page):
    if style_packs.paper(canvas,page):return
    d=ImageDraw.Draw(canvas)
    st=page['style']
    accent=page['accent']
    if st==0:
        d.polygon([(0,430),(1080,130),(1080,1160),(0,1510)],'#ffb29e')
        d.polygon([(0,1460),(1080,1680),(1080,1920),(0,1920)],'#b8e2cd')
    if st==1:
        for y in range(0,1920,44):
            d.line((0,y,1080,y),'#dcded2',1)
        d.line((58,0,58,1920),'#d99382',2)
        for y in range(80,1910,120):
            d.ellipse((14,y,38,y+24),'#ab9c85')
    if st==2:
        for x in (12,1036):
            for y in range(30,1880,58):
                d.rounded_rectangle((x,y,x+31,y+24),4,'#f7e6c9')
    if st==3:
        for y in range(0,1920,70):
            d.arc((-950,y-400,2000,y+330),20,163,'#b1d2d3',2)
        for x in range(0,1080,68):
            for y in (0,1904):
                d.polygon([(x,y),(x+32,y),(x+20,y+16),(x-12,y+16)],
                          accent if x%136 else page['ink'])
    if st==5:
        d.polygon([(0,980),(1080,660),(1080,1920),(0,1920)],'#ffdee0')
    if st==6:
        d.polygon([(590,0),(1080,0),(1080,1920),(490,1920)],'#ffe09e')
    if st==7:
        for x in (0,24,1032,1056):
            for y in range(0,1920,24):
                if (x+y)%48:
                    d.rectangle((x,y,x+23,y+23),accent)
    if st==8:
        for x in range(20,1080,32):
            for y in range(20,1920,32):
                d.point((x,y),'#788692')


def heading(canvas,p,line,index):
    d=ImageDraw.Draw(canvas)
    st=p['style']
    left,right,_,face=DESIGNS[st]
    face=visual_styles.title_face(p,face)
    y=p['heading_y']
    ink,accent=p['ink'],p['accent']
    w=1080-left-right
    if p.get('note'):
        note=p['note']
        x,t,width,height=note['box']
        if min(x,t)<20 or x+width>1060 or t+height>1848:
            raise ValueError('unsafe note')
        line(note['text'],note['box'],46,ink,False,'simkai.ttf',role='note')
    if st==0 and p.get('year'):
        if len(str(p['year']))!=4 or not str(p['year']).isdigit():
            raise ValueError('expected a four-digit year')
        for k,ch in enumerate(str(p['year'])):
            x=left+85*k
            y0=y+12+(k%2)*12
            d.rounded_rectangle((x+4,y0+6,x+83,y0+109),8,'#c09c61')
            d.rounded_rectangle((x,y0,x+79,y0+103),8,'#fff9e7')
            line(ch,(x+13,y0+11,61,87),91,
                 ['#cc3a28','#184992','#e07b2a','#156852'][k],True,'impact.ttf',role='label')
    themed=style_packs.get(p)
    if themed:style_packs.motif(d,p,975,y+75)
    if not themed and st==0 and p.get('motif')=='orbit':
        # Printed orbit and satellite in the cover margin.
        d.ellipse((810,y+9,1035,y+125),outline=ink,width=4)
        d.ellipse((866,y+5,980,y+119),accent)
        d.arc((810,y+9,1035,y+125),3,172,ink,4)
        star(d,1022,y+30,22,ink)
    if not themed and st==1:
        d.rectangle((left-6,y+5,1044,y+144),'#cae6ca')
        for x in range(868,1021,62):
            d.ellipse((x,y+30,x+44,y+74),accent)
            d.ellipse((x+8,y+38,x+36,y+66),'#cae6ca')
    if not themed and st==2:
        d.polygon([(930,y+42),(930,y+125),(1000,y+84)],accent)
        d.line((left,y+154,1014,y+154),accent,2)
    if not themed and st==3:
        for r in (67,56):
            d.ellipse((950-r,y+73-r,950+r,y+73+r),outline=accent,width=3)
        d.polygon([(902,y+82),(998,y+33),(965,y+117),(945,y+86)],accent)
        d.line((944,y+86,998,y+33),p['bg'],3)
    if not themed and st==4:
        for i,s in enumerate(p['slots']):
            x=1014-i*30
            d.rectangle((x,y+64,x+28,y+126),s['swatch'])
    if not themed and st==5:
        for x in (896,970):
            star(d,x,y+80 if x==896 else y+48,48 if x==896 else 24,accent)
    if not themed and st==6:
        d.polygon([(898,y+12),(1020,y+12),(953,y+130),(837,y+130)],accent)
        star(d,929,y+71,43,'white')
    if not themed and st==7 and p.get('motif')=='pizza':
        d.line((left,y+149,1080-right,y+149),accent,4)
        d.polygon([(870,y+26),(1012,y+58),(902,y+137)],'#efa926')
        for x,v in ((902,58),(956,66),(914,98)):
            d.ellipse((x-12,y+v-12,x+12,y+v+12),accent)
        d.line((870,y+26,1012,y+58),'#994328',11)
    if not themed and st==8:
        for k in range(9):
            x=left+k*111
            d.rectangle((x,y+219,x+94,y+235),accent if k<index else '#646c86')
        for j,row in enumerate(('0110110','1111111','1111111','0111110','0011100','0001000')):
            for i,v in enumerate(row):
                if v=='1':
                    x,t=891+i*16,y+22+j*16
                    d.rectangle((x,t,x+15,t+15),'#ff6774')
    if st==0 and p.get('year'):
        line(p['label'],(left+359,y+3,400,35),33,accent,True,'arialbd.ttf',role='label')
        line(p['title'],(left+351,y+48,414,95),88,ink,True,face,role='title')
    else:
        line(p['label'],(left+2,y,710,38),34,accent,True,'arialbd.ttf',role='label')
        line(p['title'],(left,y+47,728 if st==4 else 750,98),94,ink,True,face,role='title')
    if p['subtitle']:
        line(p['subtitle'],(left,y+165,w,48),40,ink,False,
             'simkai.ttf' if st in (1,5,7) else 'msyh.ttc',role='subtitle')
    if p.get('credit'):
        line(p['credit'],(left,1858,w,39),26,ink,False,'arial.ttf',role='note')


def print_photo(canvas,page,slot,pic,frame,j):
    st=page['style']
    x,y,r,b=frame
    selected=visual_styles.frame_choice(page,slot)
    if selected!='native':
        pad=visual_styles.pad_for(PADS[st],page,slot)
        layer=visual_styles.frame(pic,pad,selected,page['accent'],j)
        canvas.paste(layer,(x,y),layer)
        return
    if st in (0,1,3,5,7):
        shadow=Image.new('L',(r-x+40,b-y+40))
        ImageDraw.Draw(shadow).rectangle((20,20,r-x+20,b-y+20),78)
        canvas.paste('#332413',(x-17,y-14,r+23,b+26),shadow.filter(ImageFilter.GaussianBlur(6)))
    d=ImageDraw.Draw(canvas)
    d.rectangle(frame,page['accent'] if st==8 and slot['lead'] else '#fffdfa')
    if st==3:
        for u in range(x+7,r,20):
            for v in (y,b):
                d.ellipse((u-5,v-5,u+5,v+5),page['bg'])
        for v in range(y+7,b,20):
            for u in (x,r):
                d.ellipse((u-5,v-5,u+5,v+5),page['bg'])
    if st in (0,5,1):
        center=(x+r)//2
        c=['#f79a54','#61ae99','#e36669'][j%3]
        d.polygon([(center-56,y-6),(center+64,y-6),(center+56,y+7),(center-64,y+7)],c)
        for u in range(center-49,center+52,15):
            d.line((u,y-6,u-7,y+7),'#fff1cd',3)
    canvas.paste(pic,(x+PADS[st],y+PADS[st]))
