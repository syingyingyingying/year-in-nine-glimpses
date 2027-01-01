"""Local-first font discovery for Windows, macOS and Linux.

No download, installation or network requests. Explicit NINE_FONT/NINE_BOLD
still select exactly the user's configured file, as before.
"""
import os
from pathlib import Path
from functools import lru_cache
from PIL import ImageFont


def _has_chinese(font):
    missing=bytes(font.getmask(chr(0x378)))
    return all(bytes(font.getmask(ch))!=missing for ch in '年度回忆录简体中文')


@lru_cache(maxsize=4)
def _discover(bold):
    weight='Bold' if bold else 'Regular'
    # Prefer Windows' established default. On macOS/Linux, explicitly select
    # the simplified-Chinese face of a TTC instead of assuming index zero.
    choices=[('msyhbd.ttc' if bold else 'msyh.ttc',False),
             (str(Path(os.getenv('WINDIR','C:/Windows'))/'Fonts'/('msyhbd.ttc' if bold else 'msyh.ttc')),False),
             (f'/usr/share/fonts/opentype/noto/NotoSansCJK-{weight}.ttc',True),
             (f'/usr/share/fonts/opentype/noto/NotoSerifCJK-{weight}.ttc',True),
             ('/System/Library/Fonts/PingFang.ttc',True),
             ('/System/Library/Fonts/Supplemental/Songti.ttc',True)]
    for path,sc_only in choices:
        for index in range(12) if sc_only else (0,):
            try:font=ImageFont.truetype(path,40,index=index)
            except (OSError,ValueError):break
            family,style=font.getname()
            if sc_only and not any(x in family for x in (' SC','Simplified','简体')):continue
            if _has_chinese(font):return path,index,family,style
    raise ValueError('未找到可用的简体中文字体。请将 NINE_FONT 与 NINE_BOLD 设置为本机有授权的中文字体文件。')


def default_font(size,bold=False):
    key='NINE_BOLD' if bold else 'NINE_FONT'
    selected=os.getenv(key)
    if selected:
        try:return ImageFont.truetype(selected,size)
        except OSError as exc:raise ValueError(f'{key} 指向的字体不可读，请检查路径。') from exc
    path,index,_,_=_discover(bold)
    return ImageFont.truetype(path,size,index=index)


def probe():
    result={}
    for role,bold in (('regular',False),('bold',True)):
        try:
            f=default_font(40,bold)
            result[role]=dict(ok=_has_chinese(f),family=' / '.join(f.getname()),path=str(f.path),index=f.index)
        except (ValueError,OSError) as e:result[role]=dict(ok=False,error=str(e))
    return result
