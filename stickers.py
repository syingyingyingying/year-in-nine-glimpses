"""Small original vector-style marks, safely placed in genuine paper space."""
from PIL import Image,ImageDraw
import math

KINDS={'heart':'爱心','spark':'星芒','plane':'纸飞机','pin':'定位针','ticket':'车票',
       'cap':'学士帽','camera':'相机','cup':'咖啡杯','flower':'小花','leaf':'叶子','note':'音符'}
ANCHORS={'auto':'自动找空白','ul':'左上','ur':'右上','ml':'左中','mr':'右中','ll':'左下','lr':'右下'}
COLORS=['#dc6474','#e8b94e','#58a58c','#5e91c1','#9a79b6']


def normalize(value):
    if not isinstance(value,dict) or set(value)!={'kind','anchor','size'}:
        raise ValueError('无效贴纸参数')
    k,a,s=value['kind'],value['anchor'],value['size']
    if k not in KINDS or a not in ANCHORS or type(s)!=int or not 36<=s<=112:
        raise ValueError('请选择有效贴纸、位置、大小（36–112px）')
    return dict(kind=k,anchor=a,size=s)


def rect_intersects(a,b):
    return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]


def blocked_rects(page,report,canvas_size):
    w,h=canvas_size
    rects=[]
    for r in report['photos']:
        x,y,pw,ph=r['pixels'];pad=13
        rects.append((max(0,x-pad),max(0,y-pad),min(w,x+pw+pad),min(h,y+ph+pad)))
    for _,(x,y,r,b),_ in report['text']:
        rects.append((max(0,x-9),max(0,y-9),min(w,r+9),min(h,b+9)))
    # Reserve all heading artwork (including non-text icons and year blocks).
    if page.get('edition')==2:
        y=page['heading_y'];rects.append((0,y,w,y+252))
    else:rects.append((0,0,w,181))
    return rects


def position(page,report,canvas_size,spec,prior):
    w,h=canvas_size
    blocked=blocked_rects(page,report,canvas_size)+prior
    anchor=spec['anchor']
    target={
        'ul':(.18,.21),'ur':(.82,.21),'ml':(.18,.52),'mr':(.82,.52),
        'll':(.18,.82),'lr':(.82,.82),'auto':(.5,.53)
    }[anchor]
    # Check full sticker and padding. Try a smaller actual sticker only when
    # needed, never silently omit it or paint over an image/caption.
    sizes=list(range(spec['size'],35,-8))
    if 36 not in sizes:sizes.append(36)
    for size in sizes:
        best=None
        for y in range(12,h-size-11,12):
            for x in range(12,w-size-11,12):
                bounds=(x,y,x+size,y+size)
                if any(rect_intersects(bounds,b) for b in blocked):continue
                cx,cy=x+size/2,y+size/2
                target_dist=((cx/w-target[0])**2+(cy/h-target[1])**2)
                # Auto prefers small, naturally useful internal gaps instead
                # of outermost slivers. Explicit anchors are approximate.
                if best is None or target_dist<best[0]:best=(target_dist,bounds)
        if best:return best[1],size
    raise ValueError('本页留白不足以放置贴纸；缩小贴纸、换比例或调整布局。未遮住任何照片。')


def artwork(kind,size,index):
    """Draw in a large local coordinate system, then antialias down."""
    W=140;layer=Image.new('RGBA',(W,W));d=ImageDraw.Draw(layer)
    c=COLORS[index%len(COLORS)];ink='#403746';paper='#fff8e8'
    def line(coords,color=ink,width=5):d.line(coords,fill=color,width=width,joint='curve')
    if kind=='heart':
        # White outline deliberately visible on light and dark pages.
        d.ellipse((12,19,76,83),paper);d.ellipse((64,19,128,83),paper)
        d.polygon([(13,65),(127,65),(70,128)],paper)
        d.ellipse((20,27,74,81),c);d.ellipse((66,27,120,81),c)
        d.polygon([(22,64),(118,64),(70,116)],c)
    elif kind=='spark':
        for x,y,r in [(70,70,55),(27,25,18),(110,108,18)]:
            pts=[(x+math.cos(i*math.pi/4)*(r if i%2==0 else r*.22),y+math.sin(i*math.pi/4)*(r if i%2==0 else r*.22)) for i in range(8)]
            d.polygon(pts,paper);d.line(pts+[pts[0]],c,5)
    elif kind=='plane':
        d.polygon([(7,56),(129,11),(94,127),(60,79)],paper)
        d.polygon([(17,58),(119,24),(89,112),(59,73)],c)
        line((59,73,119,24),paper,6);line((59,73,53,104),ink,4)
        line((13,100,32,94),c,4);line((2,117,18,112),c,4)
    elif kind=='pin':
        d.ellipse((30,8,110,88),paper);d.polygon([(32,54),(108,54),(70,134)],paper)
        d.ellipse((38,16,102,80),c);d.polygon([(39,54),(101,54),(70,120)],c)
        d.ellipse((57,35,83,61),paper)
    elif kind=='ticket':
        d.rounded_rectangle((7,32,133,108),10,paper,ink,4)
        for x in (7,133):d.ellipse((x-10,61,x+10,80),fill=(0,0,0,0))
        d.rectangle((22,47,99,94),c)
        for y in range(43,102,12):line((111,y,111,y+5),ink,3)
        line((33,58,83,58),paper,4);line((33,72,73,72),paper,4)
    elif kind=='cap':
        d.polygon([(15,48),(70,21),(125,48),(70,77)],paper)
        d.polygon([(24,48),(70,30),(116,48),(70,68)],c)
        d.polygon([(38,70),(70,84),(102,70),(102,94),(70,111),(38,94)],ink)
        line((116,49,116,90),ink,5);d.ellipse((111,87,121,101),c)
    elif kind=='camera':
        d.rounded_rectangle((8,38,132,110),16,paper,ink,4)
        d.rounded_rectangle((19,47,121,102),8,c)
        d.rectangle((31,25,60,39),ink)
        d.ellipse((48,43,108,105),paper,ink,4);d.ellipse((60,55,96,93),ink)
        d.ellipse((66,59,78,71),paper)
    elif kind=='cup':
        d.ellipse((93,49,132,96),paper,ink,4)
        d.rounded_rectangle((12,41,109,112),12,paper,ink,4)
        d.rounded_rectangle((20,49,101,104),8,c)
        line((12,118,117,118),ink,4)
        for x in (35,65,92):d.arc((x-10,6,x+10,34),70,260,ink,4)
    elif kind=='flower':
        for i in range(5):
            a=i*2*math.pi/5;x=70+36*math.cos(a);y=70+36*math.sin(a)
            d.ellipse((x-28,y-28,x+28,y+28),paper)
            d.ellipse((x-22,y-22,x+22,y+22),c)
        d.ellipse((51,51,89,89),'#e9b64e',paper,4)
    elif kind=='leaf':
        d.ellipse((28,8,102,116),paper)
        d.ellipse((36,16,94,108),'#6ca88b')
        line((25,125,83,34),ink,5)
        line((51,78,39,52),paper,4);line((65,55,91,50),paper,4)
    else:
        d.ellipse((17,83,62,119),paper);d.ellipse((24,89,56,113),c)
        line((58,101,58,23,115,13,115,82),ink,7)
        d.ellipse((73,67,119,103),paper);d.ellipse((80,73,112,97),c)
    return layer.resize((size,size),Image.Resampling.LANCZOS)


def decorate(canvas,page,report):
    specs=page.get('stickers',[])
    if not specs:return report
    if not isinstance(specs,list) or len(specs)>6:raise ValueError('每页最多6枚贴纸')
    results=[];prior=[]
    for i,value in enumerate(specs):
        spec=normalize(value);rect,size=position(page,report,canvas.size,spec,prior)
        layer=artwork(spec['kind'],size,i)
        canvas.paste(layer,(rect[0],rect[1]),layer)
        prior.append(rect)
        results.append(dict(**spec,actual_size=size,box=list(rect)))
    report['stickers']=results
    return report
