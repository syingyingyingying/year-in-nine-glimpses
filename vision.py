'''Optional agent-assisted image annotation exchange; offline engine makes no network calls.'''
from pathlib import Path
import argparse
import json
from PIL import Image,ImageDraw
import nine
import review

LABELS=('person','food','nature','city','activity','study_work','home','animal','milestone','object','unknown')
FORMAT='yin-visual-1'

def contact_sheets(project,directory):
    project=Path(project);directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=False)
    assets=nine.read(project/'assets.json')
    visible=[a for a in assets if not a.get('exclude')]
    records=[]
    for start in range(0,len(visible),36):
        sheet=Image.new('RGB',(1260,1200),'#f3f2ed');d=ImageDraw.Draw(sheet)
        for j,a in enumerate(visible[start:start+36]):
            x=j%6*210;y=j//6*200
            im=review.load_photo(project,a);im.thumbnail((200,165))
            sheet.paste(im,(x+(210-im.width)//2,y+4+(165-im.height)//2))
            d.text((x+8,y+174),a['id'],font=nine.font(20,True),fill='black')
            records.append(dict(id=a['id'],hash=a['hash'],sheet=f'contact-{start//36+1:02}.jpg'))
        sheet.save(directory/f'contact-{start//36+1:02}.jpg',quality=92)
    nine.save(directory/'manifest.json',dict(format=FORMAT,allowed_labels=LABELS,items=records,
        instruction='Classify visible dominant content. Do not infer identity, relationship, location, exact date, mood, weather or life events from appearance. Use unknown when uncertain. Never upload private sheets or use outside services without user approval.'))
    return records

def validate(project,payload):
    if payload.get('format')!=FORMAT:raise ValueError('unsupported annotation format')
    assets={a['id']:a for a in nine.read(Path(project)/'assets.json')}
    seen=set();out=[]
    for item in payload.get('items',[]):
        id=item.get('id')
        if id not in assets or id in seen:raise ValueError('unknown or duplicate image id')
        if assets[id]['hash']!=item.get('hash'):raise ValueError('annotation does not match image hash')
        labels=item.get('labels')
        if not isinstance(labels,list) or not 1<=len(labels)<=3 or len(set(labels))!=len(labels) or any(t not in LABELS for t in labels):
            raise ValueError('invalid visual category')
        if 'unknown' in labels and len(labels)>1:raise ValueError('unknown must stand alone')
        confidence=item.get('confidence')
        if not isinstance(confidence,(int,float)) or isinstance(confidence,bool) or not 0<=confidence<=1:raise ValueError('invalid confidence')
        seen.add(id)
        out.append(dict(id=id,hash=item['hash'],labels=labels,confidence=float(confidence)))
    if not out:raise ValueError('empty annotation set')
    return out

def save_suggestions(project,annotation_path):
    project=Path(project)
    payload=nine.read(Path(annotation_path))
    items=validate(project,payload)
    review._atomic(project/'vision_suggestions.json',dict(format=FORMAT,items=items,
                  status='pending human/agent review before use',origin='external annotation exchange'))
    return items

def approve(project,annotation_path):
    project=Path(project)
    payload=nine.read(Path(annotation_path))
    if 'review_decisions' in payload:
        raise ValueError('This is a pending review checkpoint; open it in the model-review window and apply confirmed labels.')
    if 'asset_basis' in payload and payload['asset_basis']!=nine.digest((project/'assets.json').read_bytes()):
        raise ValueError('Photo inventory changed; rerun local suggestions before approval.')
    items=validate(project,payload)
    af,pf=project/'assets.json',project/'board_plan.json'
    originals=nine.read(af);oldpages=nine.read(pf)
    assets=nine.read(af);lookup={x['id']:x for x in items}
    for a in assets:
        x=lookup.get(a['id'])
        if x is not None:
            if a.get('exclude'):raise ValueError('Cannot apply an annotation to an excluded photo.')
            a['visual_annotation']=dict(labels=x['labels'],confidence=x['confidence'],
                                       provenance='approved annotation; not identity or confirmed life event')
    pages=nine.build_plan(assets)
    backup=project/('review-'+nine.digest(af.read_bytes()+pf.read_bytes())[:16]+'.json')
    if not backup.exists():review._atomic(backup,dict(assets=originals,pages=oldpages))
    try:
        review._atomic(af,assets);review._atomic(pf,pages);nine.write_plan(project,assets,pages)
        review._atomic(project/'vision_suggestions.json',dict(format=FORMAT,items=items,status='approved',origin='annotation exchange'))
    except Exception:
        review._atomic(af,originals);review._atomic(pf,oldpages);raise
    return dict(pages=pages,annotated=len(items),backup=backup.name)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description='Local visual annotation exchange (no API calls).')
    sub=cli.add_subparsers(dest='command',required=True)
    for cmd in ('sheets','suggest','approve'):
        p=sub.add_parser(cmd);p.add_argument('project');p.add_argument('path')
    a=cli.parse_args()
    if a.command=='sheets':print('sheets:',len(contact_sheets(a.project,a.path)),'images')
    elif a.command=='suggest':print('pending:',len(save_suggestions(a.project,a.path)))
    else:print('approved:',approve(a.project,a.path)['annotated'])
