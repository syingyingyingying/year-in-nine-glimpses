"""Dense album pages, with editable sections and complete, tilted prints."""
from functools import lru_cache
from math import ceil, cos, radians, sin, sqrt
import random
import copy

from PIL import Image, ImageDraw, ImageFilter, ImageOps
from editorial import star
import visual_styles
import photo_crop
import typography
import style_packs

# Paper, ink, accent, alternate. Titles use local fonts with the engine fallback.
PALETTE = [
    ('#fff2d7','#173632','#c23f35','#ffd05b'),
    ('#fff8e8','#243f39','#a84332','#b8dfbc'),
    ('#143948','#fff5d8','#ffcf59','#184250'),
    ('#fff2cf','#163e4b','#ad3c2c','#cde4da'),
    ('#fff8e1','#223e37','#aa382d','#f4c3d1'),
    ('#fff0de','#502536','#a72c4e','#ffb4b3'),
    ('#fffbed','#161935','#293fa9','#f2ef65'),
    ('#ffefd5','#522621','#a43223','#e78745'),
    ('#23263e','#fff9e6','#def683','#c6e0ed')]
PAPERS = ['#fff4db','#dcead2','#ffdfad','#fbd7d6','#d3e9ee','#e6dff3']
FACES = ['STHUPO.TTF','STXINWEI.TTF','msyhbd.ttc','simhei.ttf','STHUPO.TTF',
         'msyhbd.ttc','msyhbd.ttc','STZHONGS.TTF','simhei.ttf']
TOP = 183
END = 1845


def configure(page, assets):
    style = page['style']
    page.update(edition=3,footer='',sections=[],credit='',auto_sections=True,layout_revision=2)
    for s in page['slots']:
        a=assets[s['id']]
        s['weight']=3.0 if s['lead'] else (1.55 if a['people'] else 1)
    count=len(page['slots'])
    # A section accommodates up to six prints. No per-page cap.
    n=min(count,max(2,ceil(count/4))) if page.get('layout_preference')=='gallery' else min(count,max(4 if style==4 else 3,ceil(count/6)))
    for i in range(n):
        start=round(count*i/n)
        stop=round(count*(i+1)/n)
        page['sections'].append(dict(box=[32,TOP,1016,1],start=start,count=stop-start,
                                    title='',note='',paper=PAPERS[(style+i)%6]))
    rebalance(page,assets)


def _predicted_sizes(page,assets):
    values=[]
    for s in page['slots']:
        pad=visual_styles.pad_for([6,5,3,8,4,6,4,3,4][page['style']],page,s)
        a=assets[s['id']]
        ratio=photo_crop.ratio(a)
        _,_,w,h=s['box']
        r=abs(radians(s['angle']));ca,sa=cos(r),sin(r)
        fit=min((w-2*pad-2)/(ratio*ca+sa),
                (h-(34 if s.get('caption') else 0)-2*pad-2)/(ca+ratio*sa))
        values.append((min(ratio,1)*fit,ratio*fit*fit,s.get('lead',False)))
    return values


def _predicted(page,assets):
    values=_predicted_sizes(page,assets)
    biggest=max(z[1] for z in values)
    hero=max(z[1] for z in values if z[2])
    return min(z[0] for z in values),sum(z[1] for z in values),hero/biggest


def _section_rows(n, style):
    # Reading order stays row-major. Avoid a universal stack of horizontal bands.
    rows=[(1,)*n]
    if n>=3 and style in (0,3,4,5,6,7,8):
        if style in (4,7,8):
            rows.append((2,)*(n//2)+(1,)*(n%2))
        elif style in (3,5):
            rows.append((1,2)+(1,)*(n-3))
        else:
            rows.append((2,1)+(1,)*(n-3))
    return rows


def _place_sections(candidate,rows,boost,adaptive,end_y=END):
    sections=candidate['sections']
    weights=[(b['count'] if adaptive else 1.) * (boost if any(s['lead'] for s in candidate['slots'][b['start']:b['start']+b['count']]) else 1.) for b in sections]
    bands=[]; k=0
    for n in rows:
        bands.append((sections[k:k+n],weights[k:k+n]));k+=n
    total=sum(sum(ws) for _,ws in bands)
    y=TOP; accumulated=0
    for bs,ws in bands:
        accumulated+=sum(ws)
        end=TOP+round((end_y-TOP)*accumulated/total)
        x=32; offset=0
        for b,w in zip(bs,ws):
            offset+=w
            right=32+round(1016*offset/sum(ws))
            b['box']=[x,y,right-x,end-y];x=right
        y=end


def rebalance(page,assets):
    if not page.get('auto_sections'):
        arrange(page,assets)
        return
    options=[]
    revision=page.get('layout_revision',1)
    rows=_section_rows(len(page['sections']),page['style']) if revision>=2 else [(1,)*len(page['sections'])]
    preference=page.get('layout_preference','auto')
    if preference not in ('auto','rows','paired','hero','gallery'):
        raise ValueError('unknown composition preference')
    if preference=='paired' and not any(2 in recipe for recipe in rows):
        raise ValueError('paired panels unavailable for this page')
    for recipe in rows:
        for boost in ((1.,1.22,1.47,1.72,2.0,2.3) if preference=='hero' else (1.,) if preference=='gallery' else (1.,1.22,1.47,1.72)):
            candidate=copy.deepcopy(page)
            _place_sections(candidate,recipe,boost,len(set(recipe))>1 or recipe[0]>1)
            arrange(candidate,assets)
            metrics=_predicted(candidate,assets)
            options.append((candidate,metrics,recipe))
    reference=options[0][1]
    def grade(item):
        a,(small,area,hero),recipe=item
        acceptable=small>=max(57,reference[0]*.82) and area>=reference[1]*.90
        # Real photo area and smallest readable side remain the primary guardrails.
        variety=.20 if revision>=2 and 2 in recipe and area>=reference[1]*.96 else 0
        return (acceptable, hero>=.999 if acceptable else False,
                area/reference[1]+.45*min(1.,hero)+.18*small/max(1,reference[0])+variety)
    # Explicit choices may trade a little coverage for a different layout,
    # but cannot silently shrink photos below the renderer's safe minimum.
    eligible=[item for item in options if grade(item)[0]]
    if preference=='rows':
        eligible=[item for item in eligible if 2 not in item[2]]
    elif preference=='paired':
        eligible=[item for item in eligible if 2 in item[2]]
    if preference!='auto' and not eligible:
        raise ValueError('requested composition cannot fit these photos safely')
    def chosen_grade(item):
        if preference=='hero':
            hero=max(z[1] for z in _predicted_sizes(item[0],assets) if z[2])
            return (item[1][2]>=.999,hero,grade(item)[2])
        if preference=='gallery':
            return (item[1][1],item[1][0])
        return grade(item)
    winner,_,recipe=max(eligible or options,key=chosen_grade)
    page.update(sections=winner['sections'],slots=winner['slots'])
    if revision>=2:
        page['layout_recipe']='paired-panels' if 2 in recipe else 'full-width'


def mosaic(slots, assets, rect, gap, hero_focus=False, revision=1, gallery=False):
    """Compare guillotine splits. Keep a few alternatives per aspect ratio."""
    weights=[max(7.0,float(s['weight'])) if s.get('lead') else float(s['weight']) for s in slots]
    if gallery:
        weights=[1.35 if assets[s['id']].get('people') else 1. for s in slots]
    ratios=[photo_crop.ratio(assets[s['id']]) for s in slots]
    @lru_cache(None)
    def trees(a,b):
        if b-a==1:
            return [(ratios[a],0,[(a,0,0,1,1)])]
        best={}
        for cut in range(a+1,b):
            wanted=sum(weights[a:cut])/sum(weights[a:b])
            for r1,c1,t1 in trees(a,cut):
                for r2,c2,t2 in trees(cut,b):
                    for across in (True,False):
                        if across:
                            ratio=r1+r2
                            fraction=r1/ratio
                        else:
                            ratio=r1*r2/(r1+r2)
                            fraction=r2/(r1+r2)
                        cost=c1+c2+(fraction-wanted)**2*(b-a)
                        bucket=round(ratio*10) if ratio>=1 else -round(10/ratio)
                        if bucket in best and best[bucket][1]<=cost:
                            continue
                        tiles=[]
                        for child,offset,size in [(t1,0,fraction),(t2,fraction,1-fraction)]:
                            for i,x,y,w,h in child:
                                tiles.append((i,offset+x*size,y,w*size,h) if across
                                             else (i,x,offset+y*size,w,h*size))
                        best[bucket]=(ratio,cost,tiles)
        return sorted(best.values(),key=lambda t:t[1])[:46]

    x,y,w,h=rect
    def score(tree):
        ratio,cost,tiles=tree
        coverage=min(w/h/ratio,ratio*h/w)
        # Estimate actual readable image dimensions, not merely allocated boxes.
        # Penalize sub-100px photos much more strongly than modest paper margins.
        actual=[]
        areas=[]
        for i,_,_,tw,th in tiles:
            aw=max(1,tw*w-2*gap-18)
            ah=max(1,th*h-2*gap-18-(34 if slots[i].get('caption') else 0))
            r=ratios[i]
            fit=min(aw/r,ah)
            actual.append(min(r,1)*fit)
            areas.append((i,r*fit*fit))
        tiny=sum((max(0,115-a)/115)**2 for a in actual)
        lead=max((a for i,a in areas if slots[i].get('lead')),default=0)
        hero_penalty=0
        if lead and hero_focus:
            biggest=max(a for _,a in areas)
            hero_penalty=1.7*max(0,1-lead/biggest)
        visible=sum(a for _,a in areas)/(w*h)
        return coverage-.42*cost-.85*tiny+.002*min(actual)-hero_penalty+(visible*.9 if revision>=2 else 0)
    _,_,tiles=max(trees(0,len(slots)),key=score)
    for i,u,v,tw,th in tiles:
        left,top=round(u*w),round(v*h)
        right,bottom=round((u+tw)*w),round((v+th)*h)
        slots[i]['box']=[x+left+gap,y+top+gap,right-left-2*gap,bottom-top-2*gap]


def arrange(page,assets):
    rng=random.Random(155+page['style'])
    covered=[]
    for block in page['sections']:
        x,y,w,h=block['box']
        first=block['start']
        n=block['count']
        selected=page['slots'][first:first+n]
        covered.extend(range(first,first+n))
        if not n:
            continue
        top=54 if block['title'] else 5
        bottom=43 if block['note'] else 6
        if page['style']==2:
            top+=12
            bottom+=12
        rect=(x+6,y+top,w-12,h-top-bottom)
        # Split oversized user sections before the bounded tree search.
        parts=ceil(n/7)
        for j in range(parts):
            a,b=round(j*n/parts),round((j+1)*n/parts)
            rx,ry,rw,rh=rect
            mosaic(selected[a:b],assets,(rx,ry+rh*j//parts,rw,rh//parts),3,
                   bool(page.get('auto_sections')) and page.get('layout_preference')!='gallery',
                   page.get('layout_revision',1),page.get('layout_preference')=='gallery')
        for s in selected:
            angle=[3.4,2,1.1,2.5,1.6,3,1.4,1,1.5][page['style']]
            s['angle']=round(rng.choice((-1,1))*rng.uniform(.28,1)*angle,2)
    if sorted(covered)!=list(range(len(page['slots']))):
        raise ValueError('sections must partition the photos')


def icon(d,kind,x,y,c,ink):
    if kind=='cap':
        d.polygon([(x-29,y),(x+27,y),(x+26,y+22),(x,y+31),(x-29,y+22)],ink)
        d.polygon([(x-49,y-6),(x,y-26),(x+49,y-6),(x,y+11)],c)
        d.line((x+39,y-4,x+39,y+24),ink,4)
        d.ellipse((x+34,y+20,x+44,y+30),c)
    elif kind=='heart':
        d.ellipse((x-32,y-25,x+2,y+9),c)
        d.ellipse((x-2,y-25,x+32,y+9),c)
        d.polygon([(x-30,y),(x+30,y),(x,y+32)],c)
    elif kind=='plane':
        d.polygon([(x-42,y-5),(x+40,y-33),(x+6,y+34),(x-5,y+8)],c)
        d.line((x-7,y+9,x+35,y-29),ink,3)
        d.polygon([(x-5,y+11),(x-19,y+27),(x-15,y+7)],ink)
    elif kind=='camera':
        d.rounded_rectangle((x-40,y-22,x+40,y+28),9,c,ink,3)
        d.rectangle((x-22,y-31,x+3,y-21),ink)
        d.ellipse((x-18,y-16,x+18,y+21),'#fff1ce',ink,4)
        d.ellipse((x-10,y-9,x+10,y+11),ink)
        d.ellipse((x+24,y-15,x+32,y-7),'white')
    elif kind=='cup':
        d.ellipse((x+12,y-10,x+40,y+14),outline=ink,width=5)
        d.rounded_rectangle((x-30,y-13,x+24,y+23),9,c,ink,3)
        d.line((x-37,y+30,x+35,y+30),ink,4)
        for i in (-17,0,17):
            d.arc((x+i-7,y-38,x+i+8,y-18),95,265,ink,3)
    elif kind=='game':
        d.rounded_rectangle((x-46,y-25,x+46,y+25),16,c,ink,4)
        d.line((x-34,y,x-10,y),ink,6)
        d.line((x-22,y-12,x-22,y+12),ink,6)
        for u,v in [(14,6),(30,-6)]:
            d.ellipse((x+u-6,y+v-6,x+u+6,y+v+6),'#df5348')
    elif kind=='flower':
        for i in range(5):
            a=i*1.257
            u,v=x+19*cos(a),y+19*sin(a)
            d.ellipse((u-13,v-13,u+13,v+13),c)
        d.ellipse((x-11,y-11,x+11,y+11),'#ffbb35')
    else:
        star(d,x,y,34,c)


def background(canvas,p,line):
    d=ImageDraw.Draw(canvas)
    st=p['style']
    bg,ink,c,alt=style_packs.palette(p,PALETTE[st])
    if style_packs.paper(canvas,p):pass
    elif st==0:
        d.polygon([(0,0),(1080,0),(1080,690),(0,230)],'#ffda85')
        d.polygon([(730,0),(1080,0),(1080,520)],'#f49f9f')
        d.polygon([(0,970),(1080,1420),(1080,1920),(0,1920)],'#c7e3cd')
        for x in range(0,1080,39):
            d.line((x,1430,x,1920),'#adcdb9',1)
        for y in range(1430,1920,39):
            d.line((0,y,1080,y),'#adcdb9',1)
    elif st==1:
        for y in range(0,1920,39):
            d.line((0,y,1080,y),'#dcd6bc')
        d.rectangle((0,0,1080,160),alt)
        for y in range(200,1900,106):
            d.ellipse((6,y,26,y+20),'#94785e')
            d.ellipse((9,y+4,23,y+19),'#ddc4a2')
    elif st==2:
        d.polygon([(0,390),(1080,120),(1080,1920),(0,1920)],'#0e2933')
        d.polygon([(0,1730),(1080,1260),(1080,1920),(0,1920)],'#914d43')
    elif st==3:
        for y in range(0,1920,68):
            d.arc((-700,y-490,1600,y+300),12,169,'#d5bf92',2)
        for x in range(0,1080,60):
            d.polygon([(x,0),(x+32,0),(x+19,14),(x-13,14)],c if x%120 else ink)
    elif st==5:
        d.rectangle((0,0,1080,168),alt)
    elif st==6:
        d.rectangle((0,0,1080,169),alt)
    elif st==7:
        for x in range(0,1080,34):
            for y in range(0,1920,34):
                if (x+y)%68:
                    d.rectangle((x,y,x+33,y+33),'#efd1a3')
        d.rectangle((12,12,1067,166),'#fffcec')
    elif st==8:
        for x in range(28,1040,48):
            d.rounded_rectangle((x,155,x+38,166),4,c)
    title=p['title']
    face=(['@display','@hand','msyhbd.ttc','@serif','@display',
           '@hand','msyhbd.ttc','@serif','msyhbd.ttc'][st]
          if p.get('layout_revision',1)>=2 else FACES[st])
    face=visual_styles.title_face(p,face)
    year=p.get('year','')
    left=34
    if year:
        if len(str(year))!=4:raise ValueError('four-digit year required')
        for i,ch in enumerate(str(year)):
            x=32+65*i
            y=24+(i%2)*11
            swatch=['#cc493c','#275997','#c9812b','#2c7455'][i]
            if st==0:
                d.rounded_rectangle((x+3,y+5,x+67,y+88),6,'#b69463')
                d.rounded_rectangle((x,y,x+64,y+83),6,'#fff9e6')
            line(ch,(x+8,y+6,52,75),82,swatch,True,'impact.ttf',role='label')
        left=316
    if st==4 and not typography.is_customized(p,'title'):
        for i,ch in enumerate(title):
            advance=min(90,905//len(title))
            line(ch,(left+advance*i,28+i%2*8,advance-3,81),78,
                 ['#337655','#db7d2e','#334e85','#c4536d'][i%4],True,face,role='title')
    else:
        line(title,(left,26,931-left,85),84,ink,True,face,role='title')
    if p['subtitle']:
        line(p['subtitle'],(36,120,993,44 if st!=8 else 32),38,
             c if st in (1,2,5,7,8) else ink,False,'STKAITI.TTF',role='subtitle')
    if style_packs.get(p):style_packs.motif(d,p,990,69)
    else:icon(d,['camera','cap','plane','plane','flower','heart','star','cup','game'][st],
         990,69,c,ink if st!=8 else '#292d4e')
    if p.get('footer'):
        if st in (6,7) and not style_packs.get(p):
            d.rounded_rectangle((18,1853,1062,1910),12,ink if st==6 else c)
        line(p['footer'],(36,1862,1008,43),39,'#fff7da' if st in (6,7) else ink,
             True,'STXINWEI.TTF' if st in (0,3,5) else 'msyhbd.ttc',role='note')


def section(canvas,p,b,line,j):
    st=p['style']
    d=ImageDraw.Draw(canvas)
    x,y,w,h=b['box']
    right,end=x+w-1,y+h-1
    bg,ink,c,alt=style_packs.palette(p,PALETTE[st])
    paper=b['paper']
    dark=st==2
    if st==0:
        paper=None
    if dark:
        paper='#10232b'
    elif st==7:
        paper='#fffbed'
    if p.get('layout_revision',1)>=2 and p.get('auto_sections'):
        # Colored panels on color-card and contrast pages; open scrapbook
        # paper on people/travel pages, with visual motifs in the background.
        if st in (0,3,5):
            paper=None
        elif st==4:
            paper=['#dcebd1','#ffe0ae','#dedaf3','#d5e9ee'][j%4]
        elif st==6:
            paper=['#e4edf5','#ffedbf'][j%2]
    pack=style_packs.get(p)
    if pack:
        paper=pack['panel'] if st not in (0,3,5) or not p.get('auto_sections') else None
        if p.get('style_pack')=='season_album' and p.get('narrative_layout',{}).get('mode')=='seasons':
            paper=b['paper']
    if paper:
        d.rounded_rectangle((x,y,right,end),15 if st in (5,8) else 3,paper,
                            outline='#daa986' if st==8 else None,width=3)
    if st==4 and p.get('layout_revision',1)>=2:
        side=['#3b8a66','#bd722e','#785f9b','#477da3'][j%4]
        if p.get('narrative_layout',{}).get('mode')=='seasons' and not pack:
            side={'春':'#3b8a66','夏':'#c28c24','秋':'#b66b42','冬':'#477da3'}.get(b['title'],side)
        d.rounded_rectangle((x+3,y+7,x+7,end-7),2,side)
    if st==2:
        for u in range(x+11,right-22,35):
            for v in (y+3,end-10):
                d.rounded_rectangle((u,v,u+19,v+7),3,'#f8e9c8')
    if st==7:
        for u in range(x,right-17,18):
            d.polygon([(u,end),(u+9,end-6),(u+18,end)],'#e8c69b')
    if not dark and not pack:
        ink='#262336' if st==8 else ink
        c=['#b13828','#1c604a','#2a5582','#93324d'][j%4] if st in (1,4,5,6,8) else c
        if p.get('narrative_layout',{}).get('mode')=='seasons':c={'春':'#286b43','夏':'#805b18','秋':'#9e492e','冬':'#315b82'}.get(b['title'],c)
    if b['title']:
        yy=y+(18 if dark else 7)
        tx=x+14
        if b.get('badge'):
            length=min(165,31*len(b['badge'])+26)
            d.rounded_rectangle((tx,yy,tx+length,yy+41),9,'#f5c962' if dark else c)
            line(b['badge'],(tx+9,yy+4,length-14,34),32,'#183541' if dark else '#fffbeb',True,role='label')
            tx+=length+11
        if st==3:
            d.ellipse((tx,yy+4,tx+24,yy+28),c)
            d.polygon([(tx,yy+18),(tx+12,yy+40),(tx+24,yy+18)],c)
            d.ellipse((tx+6,yy+10,tx+18,yy+22),paper)
            tx+=34
        line(b['title'],(tx,yy+1,right-tx-10,41),39,ink if dark else c,True,
             ['STXINWEI.TTF','STKAITI.TTF','msyhbd.ttc','Dengb.ttf','STXINWEI.TTF',
              'msyhbd.ttc','msyhbd.ttc','STZHONGS.TTF','msyhbd.ttc'][st],role='section')
    if b['note']:
        line(b['note'],(x+15,end-(51 if dark else 40),w-29,36),32,ink,False,'simkai.ttf',role='note')



def render(canvas,p,assets,load_photo,line, *, background_fn=background,end_y=END):
    st=p['style']
    background_fn(canvas,p,line)
    sections=p['sections']
    for j,b in enumerate(sections):
        x,y,w,h=b['box']
        if x<10 or y<TOP or x+w>1070 or y+h>end_y:
            raise ValueError('section out of bounds')
        section(canvas,p,b,line,j)
    records=[]
    occupied=Image.new('L',canvas.size)
    for j,s in enumerate(p['slots']):
        a=assets[s['id']]
        im=load_photo(a)
        x,y,w,h=s['box']
        angle=s['angle']
        if not (x>=8 and x+w<=1072 and y>=TOP and y+h<=end_y and abs(angle)<=8):
            raise ValueError('unsafe print')
        pad=visual_styles.pad_for([6,5,3,8,4,6,4,3,4][st],p,s)
        selected_frame=visual_styles.frame_choice(p,s)
        caption=s['caption']
        space=34 if caption else 0
        rad=abs(radians(angle))
        ca,sa=cos(rad),sin(rad)
        # Fit the entire rotated photo inside the box. Only paper, tabs and
        # shadows can extend beyond it, never the image content.
        scale=min((w-2*pad-2)/(im.width*ca+im.height*sa),
                  (h-space-2*pad-2)/(im.height*ca+im.width*sa))
        width,height=int(im.width*scale),int(im.height*scale)
        if min(width,height)<56:
            raise ValueError('photo too small, rebalance section for '+s['id'])
        pic=im.resize((width,height),Image.Resampling.LANCZOS)
        border='#fffdf4' if st not in (2,3) else '#ffefcd'
        print_layer=ImageOps.expand(pic,border=pad,fill=border).convert('RGBA')
        deco=ImageDraw.Draw(print_layer)
        if st==3:
            for u in range(6,width+pad,14):
                for v in [0,print_layer.height-1]:
                    deco.ellipse((u-3,v-3,u+3,v+3),(0,0,0,0))
            for v in range(6,height+pad,14):
                for u in [0,print_layer.width-1]:
                    deco.ellipse((u-3,v-3,u+3,v+3),(0,0,0,0))
        if st in (0,1,5) and j%3!=1:
            mid=print_layer.width//2
            tape=['#ffa973','#f17f89','#7ab7a6','#edbf51'][j%4]
            deco.rectangle((mid-36,0,mid+36,pad-1),tape)
            for u in range(mid-30,mid+36,10):
                deco.line((u,0,u-4,pad-1),'white',2)
        if selected_frame!='native':
            print_layer=visual_styles.frame(pic,pad,selected_frame,p.get('accent','#d4a366'),j)
        tilted=print_layer.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        left=x+(w-tilted.width)//2
        top=y+(h-space-tilted.height)//2
        right,bottom=left+tilted.width,top+tilted.height
        if min(left,top)<0 or right>canvas.width or bottom>canvas.height:
            raise ValueError('print out of bounds')
        if occupied.crop((left,top,right,bottom)).getbbox():
            raise ValueError('print overlap')
        occupied.paste(255,(left,top,right,bottom))
        shadow=Image.new('L',(tilted.width+26,tilted.height+26))
        shadow.paste(tilted.getchannel('A').point(lambda k:k//3),(13,13))
        shadow=shadow.filter(ImageFilter.GaussianBlur(5))
        window=(left-10,top-8,right+16,bottom+18)
        # Keep subsequent shadows off earlier prints.
        shadow.paste(0,mask=occupied.crop(window))
        canvas.paste('#1a1112',window,shadow)
        canvas.paste(tilted,(left,top),tilted)
        if caption:
            ink=style_packs.get(p)['palette'][1] if style_packs.get(p) else '#fff6de' if st==2 else '#342523'
            line(caption,(x+2,y+h-32,w-4,31),28,ink,False,'STKAITI.TTF',role='caption')
        records.append(dict(id=a['id'],box=s['box'],pixels=[left,top,*tilted.size],
                            angle=angle,photo_size=[width,height],border=pad,
                            original_size=list(im.size),redactions=len(a['redact']),
                            lead=s['lead'],hash=a['hash'],**photo_crop.report(a)))
    return records

