"""Original coordinated paper, palette, frame and type defaults.

A pack is a visual layer, not a template that replaces the user's content.
Individual page/slot choices take precedence; selecting none restores native
appearance and leaves the prior refinements intact.
"""
from PIL import ImageDraw
import math

PACKS={
 'scrapbook':dict(label='奶油手账',palette=('#fbf1dd','#423829','#93463d','#dfebd0'),frame='tape',font='hand',caption='hand',panel='#f5e7ce'),
 'cinema':dict(label='复古胶片',palette=('#24232b','#fff5df','#f5bc70','#40353c'),frame='film',font='sans',caption='serif',panel='#332f38'),
 'airmail':dict(label='邮票旅行',palette=('#f6f2df','#173f4d','#a23b36','#d8e8e4'),frame='stamp',font='serif',caption='hand',panel='#eaf1e7'),
 'pop':dict(label='撞色杂志',palette=('#fff4ce','#34244a','#a33463','#f6b9aa'),frame='color',font='display',caption='sans',panel='#fff0d9'),
 'minimal':dict(label='极简画册',palette=('#faf8f4','#292e2d','#53695c','#e8e8df'),frame='fine',font='serif',caption='sans',panel='#f1efe9'),
}


def get(page):
    key=page.get('style_pack')
    if key is None:return None
    if key not in PACKS:raise ValueError('未知视觉风格')
    return PACKS[key]


def palette(page,default):
    pack=get(page)
    return pack['palette'] if pack else default


def role_defaults(page,role):
    pack=get(page)
    if not pack:return {}
    bg,ink,accent,_=pack['palette']
    if role=='title':
        # Keep a previously chosen P10 title family.
        return dict(font=pack['font'] if page.get('title_font','default')=='default' else 'default',
                    color=ink,size_pct=105,align='center' if page['style'] in (0,4,5,8) else 'left')
    if role=='subtitle':
        return dict(font='serif' if page['style'] in (0,3,4,5) else 'sans',color=ink,align='center' if page['style'] in (0,4,5,8) else 'left')
    if role=='caption':return dict(font=pack['caption'],color=ink,align='center')
    if role in ('section','note'):return dict(font='serif' if role=='section' else pack['caption'],color=ink)
    return {} # Preserve the contrast-specific year numbers / badges.


def paper(canvas,page):
    """Paint original procedural artwork directly in the target geometry."""
    pack=get(page)
    if not pack:return False
    key=page['style_pack'];st=page['style'];w,h=canvas.size
    bg,ink,c,alt=pack['palette'];d=ImageDraw.Draw(canvas)
    d.rectangle((0,0,w,h),bg)
    if key=='scrapbook':
        # Dotted notebook and irregular paper swatches.
        for x in range(14,w,30):
            for y in range(16,h,30):d.ellipse((x,y,x+2,y+2),'#ded1b7')
        d.polygon([(0,0),(w*.64,0),(w*.48,h*.17),(0,h*.12)],'#f5dfb7')
        d.polygon([(0,h*.82),(w,h*.70),(w,h),(0,h)],alt)
        d.line((18,0,18,h),'#dbc9a6',2)
    elif key=='cinema':
        d.polygon([(0,h*.42),(w*.9,h*.12),(w,h*.64),(0,h*.85)],alt)
        for x in (5,w-23):
            for y in range(18,h-18,52):d.rounded_rectangle((x,y,x+17,y+25),3,'#d7c8b0')
        d.line((31,0,31,h),'#685260',2);d.line((w-31,0,w-31,h),'#685260',2)
        # Narrow warm contact-strip stripes survive in margins.
        d.line((44,8,w-44,8),c,4);d.line((44,h-9,w-44,h-9),c,4)
    elif key=='airmail':
        for y in range(0,h,66):d.arc((-650,y-490,w+650,y+330),15,166,'#d7daca',2)
        for x in range(0,w,50):
            col=c if x%100==0 else '#397286'
            for y in (0,h-14):d.polygon([(x,y),(x+28,y),(x+17,y+14),(x-11,y+14)],col)
        d.polygon([(0,h*.84),(w,h*.70),(w,h),(0,h)],alt)
        # Small concentric route marks, kept to outside paper corners.
        for x,y in [(w-42,h-45)]:
            d.ellipse((x-17,y-17,x+17,y+17),outline='#a3b8ad',width=2)
    elif key=='pop':
        # Asymmetric high-energy color blocks, deliberately not a fixed grid.
        variant=st%3
        colors=['#ffd979','#f6b6be','#b9e4d3']
        d.polygon([(0,0),(w,0),(w*.65,h*.34),(0,h*.21)],colors[variant])
        d.polygon([(w,0),(w,h*.49),(w*.6,h*.29)],colors[(variant+1)%3])
        d.polygon([(0,h*.73),(w,h*.58),(w,h),(0,h)],colors[(variant+2)%3])
        for x in range(22,w-10,24):d.ellipse((x,h-24,x+5,h-19),'#d193a7')
    else:
        d.line((32,17,w-32,17),'#c5cec1',2)
        d.line((32,h-18,w-32,h-18),'#c5cec1',2)
        d.rectangle((0,0,12,h),alt)
        d.rectangle((w-12,0,w,h),alt)
    return True


def motif(draw,page,x,y):
    """A small original mark in existing safe header icon space."""
    pack=get(page)
    if not pack:return
    _,ink,c,alt=pack['palette'];key=page['style_pack']
    if key=='cinema':
        draw.rounded_rectangle((x-42,y-29,x+42,y+29),6,outline=c,width=4)
        for i in (-28,2):draw.rectangle((x+i,y-23,x+i+9,y-14),c)
        draw.polygon([(x-13,y-10),(x-13,y+14),(x+16,y+2)],c)
    elif key=='airmail':
        draw.ellipse((x-35,y-35,x+35,y+35),outline=c,width=3)
        draw.polygon([(x-29,y+3),(x+29,y-24),(x+5,y+28),(x-2,y+7)],c)
    elif key=='scrapbook':
        draw.polygon([(x-31,y-19),(x+22,y-26),(x+31,y+16),(x-23,y+25)],alt)
        draw.line((x-20,y+2,x+16,y-5),c,3)
        draw.line((x-16,y+12,x+20,y+5),c,3)
    elif key=='pop':
        for r,col in [(31,c),(15,alt)]:
            pts=[(x+math.cos(i*math.pi/4)*(r if i%2==0 else r*.3),y+math.sin(i*math.pi/4)*(r if i%2==0 else r*.3)) for i in range(8)]
            draw.polygon(pts,col)
    else:
        draw.line((x-28,y,x+28,y),c,3);draw.ellipse((x-5,y-5,x+5,y+5),c)
