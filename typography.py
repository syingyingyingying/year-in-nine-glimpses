"""Optional per-page typography, resolved without changing legacy defaults."""
from pathlib import Path
import hashlib
import re
from PIL import ImageColor
import visual_styles
import style_packs

ROLES={'title':'主标题','subtitle':'副标题','caption':'照片批注',
       'label':'英文标签 / 年份','section':'分区小标题','note':'页内注释 / 页末文字'}
ALIGNS={'left':'左对齐','center':'居中','right':'右对齐'}


def options(page,role):
    spec=page.get('text_styles',{}).get(role)
    inherited=style_packs.role_defaults(page,role)
    if spec is None:return inherited
    if not isinstance(spec,dict) or set(spec)-{'font','font_file','font_sha','color','size_pct','align'}:
        raise ValueError('无效的文字样式')
    return dict(inherited,**spec)


def resolve(page,role,face,color,size,bold):
    spec=options(page,role)
    if not spec:return face,color,size,'left',False
    name=spec.get('font','default')
    if name not in visual_styles.FONTS:raise ValueError('未知字体')
    if name=='custom':
        source=Path(spec.get('font_file') or '')
        if not source.is_file() or source.stat().st_size>64*2**20 or hashlib.sha256(source.read_bytes()).hexdigest()!=spec.get('font_sha'):
            raise ValueError('本地字体文件已变化或不可读，请重新选择字体')
        face='@file:'+str(source)
    elif name!='default':
        face=visual_styles.FONTS[name][1]
        if name=='sans' and not bold:face='msyh.ttc'
    override=spec.get('color')
    if override is not None:
        if not isinstance(override,str) or not re.fullmatch(r'#[0-9A-Fa-f]{6}',override):
            raise ValueError('文字颜色应为 #RRGGBB')
        color=override
    percent=spec.get('size_pct',100)
    if type(percent)!=int or not 80<=percent<=135:
        raise ValueError('字号比例应为80–135%')
    align=spec.get('align','left')
    if align not in ALIGNS:raise ValueError('无效对齐方式')
    return face,color,max(24,round(size*percent/100)),align,override is not None


def is_customized(page,role):
    return bool(options(page,role))


def contrast_warning(canvas,box,color):
    """Approximate contrast on the actual background immediately before ink.
    Use conservative lower percentile for patterned paper; no guarantee of
    accessibility for every pixel. Only applies to user color overrides.
    """
    rgb=ImageColor.getrgb(color)
    def luminance(rgb):
        def linear(v):
            x=v/255
            return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
        r,g,b=map(linear,rgb)
        return .2126*r+.7152*g+.0722*b
    light=luminance(rgb)
    sample=canvas.crop(box).convert('RGB').resize((8,4))
    levels=[]
    for bg in (sample.get_flattened_data() if hasattr(sample,"get_flattened_data") else sample.getdata()):
        other=luminance(bg)
        levels.append((max(light,other)+.05)/(min(light,other)+.05))
    score=sorted(levels)[3]
    return round(score,2)
