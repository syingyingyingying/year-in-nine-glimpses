"""Original vector-like borders rendered entirely within safe photo padding."""
from PIL import Image,ImageDraw,ImageOps
from pathlib import Path
import hashlib
import style_packs

FRAMES={'native':'原版','white':'白色相纸','stamp':'邮票齿孔','film':'复古胶片',
        'color':'彩色撞色','tape':'手账胶带','fine':'极简细线'}
FONTS={'default':('默认字体',None),'sans':('清晰黑体','msyhbd.ttc'),
       'serif':('宋体 / 衬线','@serif'),'hand':('手写 / 楷体','@hand'),
       'display':('展示字体','@display'),'custom':('本地字体文件',None)}
PADDING={'white':14,'stamp':18,'film':18,'color':12,'tape':14,'fine':5}
COLOR=['#e96c67','#e3bb52','#6ab6a1','#728cc4','#c282a5']


def frame_choice(page,slot=None):
    pack=style_packs.get(page)
    key=(slot or {}).get('frame_style',page.get('frame_style',pack['frame'] if pack else 'native'))
    if key not in FRAMES:raise ValueError('unknown frame style')
    return key


def pad_for(default,page,slot=None):
    key=frame_choice(page,slot)
    return default if key=='native' else PADDING[key]


def title_face(page,default):
    # Role-level overrides apply later in the renderer. A stale legacy
    # custom-font file is not needed when the role explicitly replaces it.
    override=page.get('text_styles',{}).get('title',{}).get('font','default')
    if override!='default':return default
    name=page.get('title_font','default')
    if name not in FONTS:raise ValueError('unknown title font')
    if name=='custom':
        path=page.get('title_font_file')
        if not path:raise ValueError('未选择本地字体文件')
        source=Path(path)
        if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest()!=page.get('title_font_sha'):
            raise ValueError('本地字体文件已变化或不可读，请重新选择字体')
        return '@file:'+path
    return FONTS[name][1] or default


def frame(pic,pad,key,accent,index):
    """Photo pixels remain untouched. No ornaments extend into the photo."""
    base='#fffdf5'
    if key=='film':base='#25212b'
    elif key=='color':base=COLOR[index%len(COLOR)]
    elif key=='fine':base=accent
    layer=ImageOps.expand(pic,border=pad,fill=base).convert('RGBA')
    d=ImageDraw.Draw(layer);w,h=layer.size
    if key=='stamp':
        for x in range(8,w-5,16):
            d.ellipse((x-4,-4,x+4,4),fill=(0,0,0,0))
            d.ellipse((x-4,h-5,x+4,h+3),fill=(0,0,0,0))
        for y in range(8,h-5,16):
            d.ellipse((-4,y-4,4,y+4),fill=(0,0,0,0))
            d.ellipse((w-5,y-4,w+3,y+4),fill=(0,0,0,0))
        d.rectangle((pad-4,pad-4,w-pad+3,h-pad+3),outline='#d8c39b',width=2)
    elif key=='film':
        for x in range(5,w-8,20):
            d.rounded_rectangle((x,4,x+11,11),2,fill='#fff0d5')
            d.rounded_rectangle((x,h-12,x+11,h-5),2,fill='#fff0d5')
    elif key=='tape':
        mid=w//2
        for x in (mid-44,mid+17):
            d.rectangle((max(0,x),1,min(w-1,x+40),pad-2),fill=COLOR[index%len(COLOR)])
            for xx in range(max(0,x),min(w-1,x+40),9):
                d.line((xx,pad-2,min(w-1,xx+8),1),fill='#fff9df',width=2)
    elif key=='white':
        d.rectangle((2,2,w-3,h-3),outline='#e4d9c5',width=2)
    # Re-paste, so even a tiny/odd print never has edge pixels overwritten.
    layer.paste(pic,(pad,pad))
    return layer
