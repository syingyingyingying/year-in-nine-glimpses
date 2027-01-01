"""Explicit non-destructive crops in upright source pixel coordinates."""
def validate(asset,box):
    w,h=asset['width'],asset['height']
    if box is None:return None
    if not isinstance(box,(tuple,list)) or len(box)!=4 or any(type(v)!=int for v in box):
        raise ValueError('裁剪区域必须为四个整数像素坐标')
    x,y,r,b=box
    if not (0<=x<r<=w and 0<=y<b<=h):
        raise ValueError('裁剪区域超出原图')
    if [x,y,r,b]==[0,0,w,h]:return None
    if min(r-x,b-y)<min(24,w,h):
        raise ValueError('选区太小，请扩大裁剪范围')
    return [x,y,r,b]


def dimensions(asset):
    box=validate(asset,asset.get('crop_box'))
    if box is None:return asset['width'],asset['height']
    return box[2]-box[0],box[3]-box[1]


def ratio(asset):
    w,h=dimensions(asset)
    return w/h


def extract(im,asset):
    box=validate(asset,asset.get('crop_box'))
    if box is None:return im
    if im.size!=(asset['width'],asset['height']):
        raise ValueError('原图尺寸已变化，不能使用旧裁剪')
    return im.crop(box)


def report(asset):
    box=validate(asset,asset.get('crop_box'))
    return dict(crop_box=box,source_size=[asset['width'],asset['height']]) if box else {}


def drag_to_box(start,end,display,source):
    """Canvas-relative drag, clipped to displayed image. Return upright pixel box."""
    dw,dh=display;w,h=source
    if min(dw,dh,w,h)<=0:raise ValueError('invalid image dimensions')
    x1,x2=sorted((start[0],end[0]));y1,y2=sorted((start[1],end[1]))
    clip=lambda x,high:max(0,min(high,round(x)))
    return [clip(x1*w/dw,w),clip(y1*h/dh,h),clip(x2*w/dw,w),clip(y2*h/dh,h)]
