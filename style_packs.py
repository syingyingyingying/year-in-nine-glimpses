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
 'memory_wall':dict(label='友情相片墙',palette=('#f2dfc2','#532f27','#a13f36','#f7c9a8'),frame='white',font='hand',caption='hand',panel='#fdf2df'),
 'quest_log':dict(label='人生存档卡',palette=('#122b3d','#f6f8e9','#d9e780','#2c4559'),frame='fine',font='display',caption='sans',panel='#23394b'),
 'menu':dict(label='觅食小票',palette=('#fff2d9','#503329','#9b392a','#f8d9a5'),frame='white',font='display',caption='hand',panel='#fffaf0'),
 'season_album':dict(label='四季色卡',palette=('#f9f5e7','#244c3d','#8d4831','#dae9d6'),frame='fine',font='hand',caption='serif',panel='#f2efe8'),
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
    elif key=='memory_wall':
        # Tiny pin marks on margins, warm textured paper.
        for x in range(9,w,26):
            for y in range(8,h,28):
                if x<37 or x>w-37 or y<68:d.ellipse((x,y,x+2,y+2),'#d8b995')
        d.polygon([(0,0),(w*.74,0),(w*.5,h*.11),(0,h*.16)],'#fbe9d1')
        for x,y in ((23,160),(w-24,254),(23,h-120),(w-24,h-88)):
            d.ellipse((x-8,y-8,x+8,y+8),fill='#ba6250',outline='#8a463b',width=2)
    elif key=='quest_log':
        # Original game-log chrome, no fabricated progress bars.
        for y in range(22,h,52):d.line((9,y,w-9,y),'#19384c',1)
        d.line((15,15,w-15,15),c,3);d.line((15,h-15,w-15,h-15),c,3)
        for x in (16,w-17):
            for y in (35,h-35):d.rectangle((x-4,y-4,x+4,y+4),fill=c)
        d.polygon([(0,h*.79),(w,h*.55),(w,h),(0,h)],alt)
    elif key=='menu':
        for y in range(14,h,34):
            d.line((9,y,25,y),'#e2c69e',2);d.line((w-25,y,w-9,y),'#e2c69e',2)
        d.rectangle((0,0,w,13),'#b24a36')
        for x in range(0,w,34):d.ellipse((x,h-9,x+19,h+9),fill='#e3bb83')
        d.line((28,19,w-28,19),'#9b392a',2)
    elif key=='season_album':
        colors=('#dcebd2','#fff0b9','#f6d9c6','#dce8f3')
        for i,col in enumerate(colors):
            x0=round(i*w/4);x1=round((i+1)*w/4)
            d.rectangle((x0,0,x1,14),col)
            d.rectangle((x0,h-14,x1,h),col)
        d.polygon([(0,0),(w*.7,0),(w*.28,h*.12),(0,h*.10)],'#e6edd9')
        for y in range(24,h,34):d.ellipse((15,y,17,y+2),fill='#d8d7cc')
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
    elif key=='memory_wall':
        draw.rounded_rectangle((x-35,y-25,x+17,y+28),4,fill='#fffaf0',outline=c,width=3)
        draw.rounded_rectangle((x-14,y-31,x+36,y+22),4,fill='#fffaf0',outline=c,width=3)
        draw.ellipse((x+5,y-19,x+19,y-5),fill=alt)
        draw.polygon([(x-8,y+10),(x+7,y-3),(x+30,y+10)],fill=alt)
    elif key=='quest_log':
        draw.polygon([(x,y-36),(x+32,y-18),(x+27,y+15),(x,y+34),(x-27,y+15),(x-32,y-18)],outline=c,fill=alt)
        draw.line((x-14,y,x-3,y+11,x+17,y-13),fill=c,width=5)
    elif key=='menu':
        draw.rounded_rectangle((x-31,y-33,x+31,y+33),5,outline=c,width=3)
        for dy in (-15,0,15):draw.line((x-19,y+dy,x+19,y+dy),fill=c,width=3)
    elif key=='season_album':
        for dx,dy,col in [(-10,-10,'#a9c7a2'),(10,-10,'#e7c36d'),(-10,10,'#dca380'),(10,10,'#8eb5d7')]:
            draw.ellipse((x+dx-15,y+dy-15,x+dx+15,y+dy+15),fill=col)
        draw.ellipse((x-6,y-6,x+6,y+6),fill=c)
    else:
        draw.line((x-28,y,x+28,y),c,3);draw.ellipse((x-5,y-5,x+5,y+5),c)
