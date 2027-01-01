'''Photo-level edits with recoverable project snapshots.'''
from pathlib import Path
from datetime import date
import copy
import json
import os
import tempfile
import nine
import album
import editorial
import photo_insights
import date_info

EDIT_FIELDS=('date','date_month','caption','tags','city','event','people','priority','page','exclude')
STRUCTURAL=tuple(x for x in EDIT_FIELDS if x!='caption')

def _atomic(path,value):
    path=Path(path); data=json.dumps(value,ensure_ascii=False,indent=2)
    fd,temp=tempfile.mkstemp(prefix='.review-',suffix='.json',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf8') as f: f.write(data)
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def load_photo(project,asset):
    with nine.Image.open(Path(project)/'images'/(asset['id']+'.png')) as im:
        return nine.protect(im.convert('RGB'),asset['redact'])

def analyze_existing(project):
    '''Measure pixel signals without changing selected groups or plan.'''
    project=Path(project)
    assets=nine.read(project/'assets.json')
    report=[]
    for a in assets:
        visual=a.get('visual') or photo_insights.inspect(load_photo(project,a))
        report.append(dict(id=a['id'],hash=a['hash'],file=a['file'],visual=visual))
    _atomic(project/'photo_insights.json',report)
    return report

def normalize(old,changes):
    a=copy.deepcopy(old)
    if set(changes)-set(EDIT_FIELDS): raise ValueError('unsupported edit field')
    a.update(copy.deepcopy(changes))
    value=str(a.get('date') or '').strip()
    if 'date' in changes:
        if value:
            try: date.fromisoformat(value)
            except ValueError: raise ValueError('日期请填 YYYY-MM-DD，未知就留空。')
        a['date']=value or None
        a['date_source']='notes' if value else 'unknown'
        if value and 'date_month' not in changes:a.pop('date_month',None)
    if 'date_month' in changes:
        month=date_info.normalize_month(changes['date_month'])
        exact=date_info.valid_date(a)
        if exact and month and exact[:7]!=month:raise ValueError('月份与已有精确日期冲突')
        if month and not exact:a['date_month']=month
        else:a.pop('date_month',None)
    for key in ('caption','city','event'):
        a[key]=str(a.get(key) or '').strip()
    if len(a['caption'])>72:raise ValueError('图片说明太长，请缩短至72字符以内。')
    if len(a['city'])>40 or len(a['event'])>60: raise ValueError('地点或事件名称太长。')
    tags=a.get('tags') or []
    if isinstance(tags,str):tags=[x.strip() for x in tags.replace('，',',').replace('；',',').replace(';',',').split(',')]
    if len(tags)>12:raise ValueError('标签最多12个。')
    a['tags']=[str(t).strip()[:30] for t in tags if str(t).strip()]
    a['page']=int(a.get('page') or 0);a['priority']=int(a.get('priority') or 0)
    if not 0<=a['page']<=9 or not 0<=a['priority']<=1000: raise ValueError('页号 0–9，优先级 0–1000。')
    for name in ('people','exclude'):a[name]=bool(a.get(name))
    return a

def canonical(a,k):
    value=a.get(k)
    if k=='tags':
        if isinstance(value,str): return [t.strip() for t in value.replace('，',',').replace(';',',').split(',') if t.strip()]
        return value or []
    if k in ('city','event','date','date_month'):return value or ''
    if k in ('people','exclude'):return bool(value)
    return int(value or 0)

def is_structural(old,new):
    return any(canonical(old,k)!=canonical(new,k) for k in STRUCTURAL)

def picture_caption(project,pages,assets,id,caption):
    matched=[]
    for i,p in enumerate(pages):
        slot=next((s for s in p['slots'] if s['id']==id),None)
        if slot is None:continue
        matched.append(i)
        slot['caption']=caption
        if p.get('edition')==3: album.rebalance(p,assets)
        else: editorial.compose(p,assets)
        nine.poster(project,p,i+1,assets)
    if len(matched)>1:raise ValueError('duplicate photo in draft')
    return matched

def apply(project,asset_id,changes,allow_replan=False):
    project=Path(project)
    af,pf=project/'assets.json',project/'board_plan.json'
    originals=nine.read(af);oldpages=nine.read(pf)
    assets=copy.deepcopy(originals)
    old=next((a for a in assets if a['id']==asset_id),None)
    if old is None:raise ValueError('photo id not found')
    revised=normalize(old,changes)
    structural=is_structural(old,revised)
    if structural and not allow_replan:
        raise ValueError('改分类、日期、锁页或排除状态需要确认重新分配。')
    assets[assets.index(old)]=revised
    if structural:
        diagnostics=project/'photo_insights.json'
        if diagnostics.exists():
            measured={x['id']:x for x in nine.read(diagnostics)}
            for a in assets:
                m=measured.get(a['id'],{})
                if m.get('hash')==a['hash']: a['visual']=m['visual']
        pages=nine.build_plan(assets)
        changed=list(range(9))
    else:
        pages=copy.deepcopy(oldpages)
        changed=picture_caption(project,pages,{a['id']:a for a in assets},asset_id,revised['caption'])
    backup=project/('review-'+nine.digest(af.read_bytes()+pf.read_bytes())[:16]+'.json')
    if not backup.exists():_atomic(backup,dict(assets=originals,pages=oldpages))
    try:
        _atomic(af,assets);_atomic(pf,pages)
        if structural: nine.write_plan(project,assets,pages)
    except Exception:
        _atomic(af,originals);_atomic(pf,oldpages);raise
    return dict(pages=pages,changed_pages=[x+1 for x in changed],replanned=structural,backup=backup.name)


def restore(project,name):
    project=Path(project)
    if Path(name).name!=name or not name.startswith('review-') or not name.endswith('.json'):
        raise ValueError('invalid snapshot')
    data=nine.read(project/name)
    af,pf=project/'assets.json',project/'board_plan.json'
    originals=nine.read(af);oldpages=nine.read(pf)
    backup=project/('review-'+nine.digest(af.read_bytes()+pf.read_bytes())[:16]+'.json')
    if not backup.exists():_atomic(backup,dict(assets=originals,pages=oldpages))
    try:
        _atomic(af,data['assets']);_atomic(pf,data['pages'])
        nine.write_plan(project,data['assets'],data['pages'])
    except Exception:
        _atomic(af,originals);_atomic(pf,oldpages);raise
    return backup.name
