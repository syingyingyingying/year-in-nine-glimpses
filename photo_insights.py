'''Small offline visual signals, not semantic AI labels.'''
from PIL import Image, ImageOps, ImageFilter, ImageStat
from math import log2

def inspect(im):
    '''Describe measurable pixel properties, not people, location or mood.'''
    w,h=im.size
    sample=ImageOps.contain(im.convert('RGB'),(128,128),Image.Resampling.LANCZOS)
    grey=sample.convert('L')
    hist=grey.histogram(); total=sum(hist)
    brightness=sum(i*n for i,n in enumerate(hist))/max(1,total)
    dark=sum(hist[:20])/max(1,total)
    bright=sum(hist[238:])/max(1,total)
    hsv=sample.convert('HSV')
    hue=[0]*12; saturation=0
    for hu,sa,va in hsv.getdata():
        saturation+=sa/255
        if sa>=45 and va>=35: hue[min(11,hu*12//256)]+=sa/255
    sat=saturation/max(1,total)
    names=('红','橙','黄','黄绿','绿','青绿','青','蓝','蓝紫','紫','品红','玫红')
    tone=names[max(range(12),key=hue.__getitem__)] if sum(hue)>total*.045 else '低饱和/中性'
    edge=grey.filter(ImageFilter.FIND_EDGES)
    if edge.width>4 and edge.height>4: edge=edge.crop((2,2,edge.width-2,edge.height-2))
    edge_strength=ImageStat.Stat(edge).rms[0]
    base=min(1.,log2(max(1,min(w,h))/120+1)/4)
    clipped=max(dark,bright)
    # Tie-breaker, never auto reject a flat or intentionally dark image.
    clarity=min(1.,edge_strength/36)
    quality=round(.64*base+.18*clarity+.18*(1-clipped),4)
    flags=[]
    if min(w,h)<400: flags.append('短边不足400px')
    if dark>.6: flags.append('大量接近纯黑像素')
    if bright>.6: flags.append('大量接近纯白像素')
    return dict(orientation='横图' if w>h*1.08 else '竖图' if h>w*1.08 else '近方形',
                brightness=round(brightness,1),saturation=round(sat,3),
                dark_fraction=round(dark,3),bright_fraction=round(bright,3),
                edge_strength=round(edge_strength,2),tone=tone,quality_hint=quality,
                flags=flags,method='pixels-v1; no semantic recognition')
