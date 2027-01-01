"""Create a share-only copy of an already verified nine-poster export.

Never includes project assets, source filenames, notes, EXIF, or plan JSON.
Does not publish or contact any service.
"""
import argparse
import json
import re
import tempfile
import zipfile
from pathlib import Path
from PIL import Image
import nine

SIZES={'9:16':(1080,1920),'3:4':(1080,1440),'4:5':(1080,1350),'1:1':(1080,1080)}
NAMES=[f'{i:02}.png' for i in range(1,10)]


def available(project):
    root=Path(project)
    rows=[]
    choices=[('9:16',root)]
    choices.extend((r,root/'ratios'/r.replace(':','x')) for r in SIZES if r!='9:16')
    for ratio,parent in choices:
        for p in sorted(parent.glob('v[0-9][0-9][0-9][0-9]'),reverse=True):
            if p.is_dir() and (p/'qa.json').is_file():
                # Never follow a version symlink out of the intended project.
                if not p.resolve().is_relative_to(root.resolve()) or p.is_symlink():continue
                rows.append(dict(ratio=ratio,version=p.name,path=p.relative_to(root).as_posix()))
    return rows


def locate(project,version):
    root=Path(project)
    current=next((r for r in available(root) if r['path']==version),None)
    if current is None:raise ValueError('请选择项目中真实存在的九图导出版本')
    return root/Path(current['path']),current


def inspect(project,version):
    folder,row=locate(project,version)
    qpath=folder/'qa.json'
    if qpath.is_symlink():raise ValueError('核验记录不是本地普通文件')
    raw=qpath.read_bytes();data=json.loads(raw)
    pages=data.get('pages',{})
    if set(pages)!=set(NAMES):raise ValueError('版本并非完整九图')
    expected=SIZES[row['ratio']]
    if tuple(data.get('size',expected))!=expected or data.get('ratio',row['ratio'])!=row['ratio']:
        raise ValueError('版本比例与核验记录不一致')
    files=[];hashes=[]
    for name in NAMES:
        source=folder/'png'/name
        if source.is_symlink() or not source.resolve().is_relative_to(folder.resolve()):raise ValueError('非法文件路径')
        if not source.is_file():raise ValueError('缺少成品 '+name)
        b=source.read_bytes();sha=nine.digest(b)
        if sha!=pages[name].get('sha256'):raise ValueError('成品已被修改：'+name+'，请重新导出')
        with Image.open(source) as im:
            im.load()
            if im.format!='PNG' or im.mode!='RGB' or im.size!=expected or im.info:
                raise ValueError('成品尺寸、格式或元数据检查失败：'+name)
        files.append(source);hashes.append(sha)
    return row,files,hashes,nine.digest(raw+''.join(hashes).encode())


def preview(project,version):
    row,files,hashes,basis=inspect(project,version)
    w,h=SIZES[row['ratio']];thumb=(270,round(h/4))
    sheet=Image.new('RGB',(thumb[0]*3,thumb[1]*3),'#ffffff')
    for i,path in enumerate(files):
        with Image.open(path) as im:sheet.paste(im.resize(thumb,Image.Resampling.LANCZOS),((i%3)*thumb[0],(i//3)*thumb[1]))
    return dict(row=row,basis=basis,hashes=hashes),sheet


def export(project,version,fmt='png',make_zip=False,expected_basis=None):
    project=Path(project);row,files,hashes,basis=inspect(project,version)
    if expected_basis is not None and expected_basis!=basis:raise ValueError('成品预览已变化，请重新核验')
    if fmt not in ('png','jpg'):raise ValueError('格式仅支持 PNG / JPG')
    if type(make_zip)!=bool:raise ValueError('ZIP 选项必须为布尔值')
    target=project/'share'/row['ratio'].replace(':','x')/row['version']
    if not target.resolve().is_relative_to(project.resolve()):raise ValueError('分享目录不在当前项目')
    target.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.pending-',dir=target) as temp:
        staged=Path(temp)/'result';staged.mkdir()
        out=staged/'images';out.mkdir()
        for i,path in enumerate(files,1):
            name=f'{i:02}.{fmt}';dest=out/name
            raw=path.read_bytes()
            if nine.digest(raw)!=hashes[i-1]:raise ValueError('成品导出途中发生变化')
            if fmt=='png':dest.write_bytes(raw)
            else:
                with Image.open(path) as im:
                    im=im.convert('RGB');im.info.clear()
                    im.save(dest,format='JPEG',quality=93,subsampling=0,optimize=True)
            with Image.open(dest) as im:
                im.load()
                if im.size!=SIZES[row['ratio']] or im.mode!='RGB' or im.getexif():
                    raise ValueError('分享文件验证失败')
                if fmt=='jpg' and set(im.info)-{'jfif','jfif_version','jfif_unit','jfif_density','dpi'}:
                    raise ValueError('意外的 JPEG 元数据')
                if fmt=='png' and (im.info or nine.digest(dest.read_bytes())!=hashes[i-1]):
                    raise ValueError('PNG 复制验证失败')
        if make_zip:
            zpath=staged/'YING_9_images.zip'
            with zipfile.ZipFile(zpath,'w',compression=zipfile.ZIP_DEFLATED) as z:
                for p in sorted(out.iterdir()):
                    # Stable names, no original/project paths.
                    z.writestr(zipfile.ZipInfo(p.name),p.read_bytes())
            with zipfile.ZipFile(zpath) as z:
                if z.namelist()!=[f'{i:02}.{fmt}' for i in range(1,10)] or z.testzip():
                    raise ValueError('ZIP 内容不完整')
                for p in out.iterdir():
                    if z.read(p.name)!=p.read_bytes():raise ValueError('ZIP 文件不一致')
        if inspect(project,version)[3]!=basis:raise ValueError('成品已变化，请重新核验')
        count=max([int(p.name[1:]) for p in target.glob('v[0-9][0-9][0-9][0-9]')]+[0])+1
        dest=target/f'v{count:04}'
        if dest.exists():raise ValueError('分享版本已存在')
        staged.rename(dest)
    return dest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project');p.add_argument('version');p.add_argument('--format',choices=['png','jpg'],default='png')
    p.add_argument('--zip',action='store_true');p.add_argument('--approved',action='store_true',required=True)
    a=p.parse_args();print(export(a.project,a.version,a.format,a.zip))


if __name__=='__main__':main()
