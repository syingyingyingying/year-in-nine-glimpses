"""Original geometric landscapes and still lifes, MIT."""
from PIL import Image,ImageDraw
from nine import save
from pathlib import Path
import random
import sys

root=Path(sys.argv[1])
album=root/'photos'
album.mkdir(parents=True)
rng=random.Random(75)
notes={}
titles=['日落收集员','十二个月的天光','入夜以前','山海来信','花开的颜色','一起看海','白天与黑夜','甜点大赏','解锁新山峰']
lines=['把第一张留给橘子色的太阳','一月，山顶还有雪','从午后一直拍到星星出现','第一站，在红色灯塔下','先从一朵粉色的花开始','三个人，一片海','同一座山，两种光线','草莓蛋糕打头阵','最后一面旗，插在山顶']
colors=['ff825a ffd873 903458 462449','99dafa fffbe0 599cba 284564','594d91 ffbe69 bd5273 231f47','53bdda fff1a9 168294 124765','ffa7bd fff3b2 b75d83 425134','ffd39e fff0cd 56afb8 15496e','fac752 fff6de ee5648 342e48','ffacc4 fff4cc df514b 712439','80c8ec effbb2 558575 243952']
for i in range(60):
    page=i%9
    j=i//9
    w,h=(960,600) if j==0 else (600,780)
    sky,sun,hill,deep=['#'+v for v in colors[page].split()]
    if page==6 and j%2 or page==2 and j>=3:
        sky,deep=deep,'#12142a'
    im=Image.new('RGB',(w,h),sky)
    d=ImageDraw.Draw(im)
    x=rng.randint(130,w-130)
    y=rng.randint(115,245)
    d.ellipse((x-105,y-105,x+105,y+105),sun)
    for k in range(23):
        u,v=rng.randrange(w),rng.randrange(340)
        d.ellipse((u,v,u+5,v+5),sun)
    for k in range(4):
        u=rng.randrange(w)
        v=rng.randint(174,350)
        d.polygon([(u-410,h),(u,v),(u+410,h)],hill)
        d.polygon([(u-58,v+(h-v)*58/410),(u,v),(u+58,v+(h-v)*58/410)],sun)
    d.ellipse((-220,h-220,w+340,h+500),deep)
    x=w//2+rng.randint(-90,90)
    if page==3:
        d.polygon([(x-62,h-92),(x-35,202),(x+35,202),(x+62,h-92)],'white')
        for v in (223,313):
            d.rectangle((x-39,v,x+39,v+42),'#ed4933')
        d.polygon([(x-65,202),(x,130),(x+65,202)],deep)
    if page==4:
        import math
        d.line((x,298,x,h-56),deep,18)
        for a in range(6):
            u=x+94*math.cos(a*math.pi/3)
            v=298+94*math.sin(a*math.pi/3)
            d.ellipse((u-68,v-68,u+68,v+68),rng.choice(['#f25466','#ff8556','#fff3ea']))
        d.ellipse((x-62,236,x+62,360),'#ffc032')
    if page==5:
        for k in (-1,0,1):
            u=x+122*k
            v=h-280+rng.randint(-48,48)
            d.rounded_rectangle((u-59,v,u+59,h-52),45,['#ed553f','#ffe356','#298998'][k])
            d.ellipse((u-47,v-70,u+47,v+24),deep)
    if page==7:
        d.ellipse((x-192,h-158,x+192,h-52),sun)
        d.rectangle((x-135,h-289,x+135,h-103),'#ffdf8c')
        for v in (h-286,h-201):
            d.rectangle((x-135,v,x+135,v+35),'white')
        for u in range(x-96,x+121,64):
            d.ellipse((u-28,h-336,u+28,h-278),hill)
    if page==8:
        d.line((x,88,x,h-140),deep,10)
        d.polygon([(x,88),(x+139,129),(x,172)],'#f64636')
    name=f'{i+1:02}.jpg'
    exif=Image.Exif()
    exif[274]=6 if i==0 else 1
    if i==0:
        im=im.transpose(Image.Transpose.ROTATE_90)
    im.save(album/name,quality=94,exif=exif)
    month=i//5+1
    notes[name]=dict(page=page+1,date=f'2026-{month:02}-{i%5+1:02}',priority=10 if not j else 0,
                     caption=lines[page] if not j else f'{month:02} 月   /   {i+1:02}')
save(root/'notes.json',notes)
save(root/'titles.json',titles)
