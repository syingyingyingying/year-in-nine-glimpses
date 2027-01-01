"""Source-grounded annual story brief and explicitly approved page copy."""
from collections import Counter
from datetime import date
from pathlib import Path
import argparse
import copy
import re
import nine
import review
import smart

BRIEF = 'yin-story-brief-1'
DRAFT = 'yin-story-draft-1'

def clean(v):
    return str(v or '').strip()

def valid_date(a):
    """Accept a real ISO date or valid EXIF date, not a file timestamp."""
    raw=clean(a.get('date'))
    m=re.fullmatch(r'(\d{4})[-:](\d{2})[-:](\d{2})(?:[ T]\d{2}:\d{2}:\d{2})?',raw)
    if not m:return None
    try:return date(*(int(x) for x in m.groups())).isoformat()
    except ValueError:return None

def tags(a):
    t=a.get('tags') or []
    if isinstance(t,str): t=re.split(r'[,;，；|]',t)
    return sorted(set(clean(x) for x in t if clean(x)))

def state(project):
    root=Path(project)
    a,p=root/'assets.json',root/'board_plan.json'
    ab,pb=a.read_bytes(),p.read_bytes()
    return nine.read(a),nine.read(p),nine.digest(ab+b'\x00'+pb)

def groups(rows,key):
    out={}
    for a in rows:
        for v in dict.fromkeys(key(a)):
            if v:out.setdefault(v,[]).append(a['id'])
    return [{'value':v,'photo_count':len(ids),'photo_ids':ids}
            for v,ids in sorted(out.items(),key=lambda kv:(-len(kv[1]),kv[0]))]

def build_brief(project):
    assets,pages,basis=state(project)
    byid={a['id']:a for a in assets}
    ids=[s['id'] for p in pages for s in p['slots']]
    if len(ids)!=len(set(ids)) or len(pages)!=9:raise ValueError('invalid nine-page plan')
    rows=[byid[i] for i in ids]
    if any(a.get('exclude') for a in rows) or len({a['group'] for a in rows})!=len(rows):raise ValueError('invalid selected photos')
    counts=groups(rows,lambda a:[valid_date(a)[:7]] if valid_date(a) else [])
    months=sorted(counts,key=lambda x:x['value'])
    firsts=groups(rows,lambda a:[t for t in tags(a)+[clean(a.get('event'))]
                                  if t.startswith(('首次','第一次','first:')) and len(t)>3])
    # We describe the photos in the current selection, never claim the entire year's activity.
    dates=[a for a in rows if valid_date(a)]
    explicit=[a for a in dates if a.get('date_source')=='notes']
    missing=[a['id'] for a in rows if not valid_date(a)]
    seats=[]
    for i,p in enumerate(pages,1):
        page_ids=[s['id'] for s in p['slots']]
        local=[byid[id] for id in page_ids]
        seats.append(dict(page=i,title=p['title'],subtitle=p['subtitle'],photo_ids=page_ids,
            cities=groups(local,lambda a:[clean(a.get('city'))]),
            events=groups(local,lambda a:[clean(a.get('event'))]),
            keywords=groups(local,tags),
            months=sorted(groups(local,lambda a:[valid_date(a)[:7]] if valid_date(a) else []),key=lambda x:x['value']),
            unknown_dates=[a['id'] for a in local if not valid_date(a)],
            captions=[dict(id=a['id'],text=clean(a.get('caption'))) for a in local if clean(a.get('caption'))],
            approved_visual=groups(local,smart.visual_labels),
            colors=groups(local,lambda a:[clean((a.get('visual') or {}).get('tone'))])))
    return dict(format=BRIEF,basis=basis,scope='current selected unique photos, not all life experiences',
        privacy='Local only. Captions, dates, and places are personal; share with an external agent only with explicit permission.',
        totals=dict(imported=len(assets),selected=len(rows),excluded=sum(bool(a.get('exclude')) for a in assets),
                    unselected_other=len(assets)-len(rows)-sum(bool(a.get('exclude')) for a in assets),
                    dated=len(dates),date_from_notes=len(explicit),other_metadata_dates=len(dates)-len(explicit),
                    unknown_dates=len(missing)),
        months=months, most_photographed_months=[m for m in months if m['photo_count']==counts[0]['photo_count']] if counts else [],
        cities=groups(rows,lambda a:[clean(a.get('city'))]), events=groups(rows,lambda a:[clean(a.get('event'))]),
        keywords=groups(rows,tags),first_experience_labels=firsts,
        approved_visual_categories=groups(rows,smart.visual_labels),colors=groups(rows,lambda a:[clean((a.get('visual') or {}).get('tone'))]),
        unknown_date_ids=missing,pages=seats,
        caveats=['Most photographed month is not happiest or busiest month.',
                 'Cities/events/tags are user-supplied labels; counts are photos, not trips, people or experiences.',
                 'Visual labels describe approved image categories, not identity, location or weather.',
                 'Colors describe pixels, not moods. Firsts must have an explicit user-supplied event or tag.'])

def short(s,limit):
    s=clean(s)
    return s if len(s)<=limit else s[:limit-1]+'…'

def draft(project,voice='playful'):
    brief=build_brief(project)
    if voice not in ('playful','plain','warm'):raise ValueError('unknown voice')
    styles={
      'playful':['这一年，存档成功','快门日记','生活继续加载','坐标收集计划','色彩收集进度','相纸先别删','生活不止一个频道','嚼嚼者的相册','下次见，新的存档'],
      'plain':['年度精选','日常记录','活动记录','照片中的地点','相册色彩记录','人物与活动','生活百宝箱','美食记录','年度存档'],
      'warm':['留住这一年的画面','那些日子的光','沿途的片段','一路走过的画面','一年有许多颜色','珍藏的相纸','生活的几种模样','餐桌上的记忆','下一页，继续写']}
    # Text proposals are optional and grounded only in current page evidence.
    result=[]
    for p in brief['pages']:
        n=p['page']; title=p['title']; subtitle=p['subtitle']; evidence=[]
        events=p['events']; cities=p['cities']; caps=[c for c in p['captions'] if not re.fullmatch(r'[\d\s年月日/.:\-]+',c['text'])]; cats=p['approved_visual']; months=p['months']
        def countline(key,items):
            out=f'{key}：'
            for j,x in enumerate(items[:3]):
                part=(' / ' if j else '')+x['value']
                if len(out+part)>34:break
                out+=part
            return out if out!=f'{key}：' else short(items[0]['value'],34)
        if n==1:
            title=styles[voice][0]; subtitle=f"{brief['totals']['selected']} 张照片，一个年度存档"; evidence=p['photo_ids']
        elif n==4 and cities:
            title=styles[voice][3]; subtitle=countline('坐标' if voice=='playful' else '地点',cities)
            evidence=[i for x in cities[:3] for i in x['photo_ids']]
        elif n==5 and p['colors']:
            title=styles[voice][4];subtitle=countline('色卡',p['colors']);evidence=[i for x in p['colors'][:3] for i in x['photo_ids']]
        elif n==6 and any(x['value']=='person' for x in cats):
            title=styles[voice][5]; subtitle=short(caps[0]['text'],26) if caps else '人物画面，留给这一页'
            evidence=([caps[0]['id']] if caps else next(x['photo_ids'] for x in cats if x['value']=='person'))
        elif n==8 and any(x['value']=='food' for x in cats):
            title=styles[voice][7]; subtitle=short(caps[0]['text'],26) if caps else '相册里的美食画面'
            evidence=([caps[0]['id']] if caps else next(x['photo_ids'] for x in cats if x['value']=='food'))
        elif events:
            event=events[0]['value']; linked=next((c for c in caps if c['id'] in events[0]['photo_ids']),None)
            if event.startswith(('first:','首次','第一次')):
                title='首次体验，已解锁' if voice=='playful' else '第一次体验';subtitle=short(event.removeprefix('first:').strip(),32)
            else:
                title=short(event,22);subtitle=short(linked['text'],32) if linked else '这一组，值得留下'
            evidence=events[0]['photo_ids']+([linked['id']] if linked else [])
        elif caps and not (n in (2,3) and p['unknown_dates']):
            title=styles[voice][n-1] if n in (2,3,7,9) else title
            subtitle=short(caps[0]['text'],26);evidence=[caps[0]['id']]
        elif n in (2,3) and months and not p['unknown_dates']:
            title=styles[voice][n-1];subtitle=' / '.join(x['value'] for x in months[:3]);evidence=[i for m in months[:3] for i in m['photo_ids']]
        elif n==9:
            title=styles[voice][8];subtitle=f'{len(p["photo_ids"])} 张照片，留给这一页';evidence=p['photo_ids']
        result.append(dict(page=n,title=title,subtitle=subtitle,evidence_ids=list(dict.fromkeys(evidence))))
    return dict(format=DRAFT,basis=brief['basis'],voice=voice,pages=result,
                note='Draft, not verified biography. Review all words and facts before approval.')

def validate(project,payload):
    assets,pages,basis=state(project)
    if payload.get('format')!=DRAFT or payload.get('basis')!=basis:
        raise ValueError('Draft is stale or has incorrect format. Regenerate after changing the project.')
    updates=payload.get('pages')
    if not isinstance(updates,list) or not 1<=len(updates)<=9:raise ValueError('expected 1–9 page proposals')
    seen=set()
    for x in updates:
        n=x.get('page')
        if type(n)!=int or n not in range(1,10) or n in seen:raise ValueError('invalid or duplicate page number')
        seen.add(n)
        title,subtitle=x.get('title'),x.get('subtitle')
        if not isinstance(title,str) or not title.strip() or len(title)>45 or not isinstance(subtitle,str) or len(subtitle)>65:
            raise ValueError('shorten page title/subtitle')
        if any(not c.isprintable() for c in title+subtitle):raise ValueError('invalid control character')
        local={s['id'] for s in pages[n-1]['slots']}
        ev=x.get('evidence_ids',[])
        if not isinstance(ev,list) or any(not isinstance(i,str) or i not in local for i in ev):raise ValueError('evidence must be on the proposed page')
    return assets,pages,basis

def approve(project,payload,selected=None):
    """Explicit approval commits titles/subtitles only after real render checks."""
    root=Path(project); assets,pages,basis=validate(root,payload)
    wanted=set(selected) if selected is not None else {x['page'] for x in payload['pages']}
    proposals={x['page']:x for x in payload['pages']}
    if not wanted or not wanted<=proposals.keys():raise ValueError('select valid pages')
    revised=copy.deepcopy(pages); byid={a['id']:a for a in assets}; changed=[]
    for n in sorted(wanted):
        p=revised[n-1];x=proposals[n]
        if p['title']!=x['title'].strip() or p['subtitle']!=x['subtitle'].strip():p.pop('insight',None)
        p.update(title=x['title'].strip(),subtitle=x['subtitle'].strip())
        if p!=pages[n-1]:
            nine.poster(root,p,n,byid);changed.append(n)
    if not changed:return dict(pages=pages,changed_pages=[],backup=None)
    # Recheck before changing the real plan; no image/asset modifications.
    if state(root)[2]!=basis:raise ValueError('project changed during preview; retry')
    backup=root/('story-'+nine.digest((basis+str(revised)).encode('utf8'))[:16]+'.json')
    if not backup.exists():review._atomic(backup,dict(prior=pages,after=revised,asset_sha=nine.digest((root/'assets.json').read_bytes())))
    review._atomic(root/'board_plan.json',revised)
    return dict(pages=revised,changed_pages=changed,backup=backup.name)

def restore(project,name):
    root=Path(project)
    if not re.fullmatch(r'story-[0-9a-f]{16}\.json',name):raise ValueError('invalid snapshot')
    backup=nine.read(root/name)
    if nine.read(root/'board_plan.json')!=backup['after'] or nine.digest((root/'assets.json').read_bytes())!=backup['asset_sha']:
        raise ValueError('project changed since this story edit; refusing to overwrite later work')
    review._atomic(root/'board_plan.json',backup['prior'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('brief');a.add_argument('project');a.add_argument('output')
    a=sub.add_parser('draft');a.add_argument('project');a.add_argument('output');a.add_argument('--voice',choices=['plain','playful','warm'],default='playful')
    a=sub.add_parser('approve');a.add_argument('project');a.add_argument('input');a.add_argument('--page',type=int,action='append');a.add_argument('--approved',action='store_true',required=True)
    a=sub.add_parser('restore');a.add_argument('project');a.add_argument('snapshot')
    args=p.parse_args();root=Path(args.project)
    if args.cmd in ('brief','draft'):
        out=Path(args.output)
        if out.exists():raise ValueError('choose a new output path')
        result=build_brief(root) if args.cmd=='brief' else draft(root,args.voice)
        with out.open('x',encoding='utf8') as f:
            import json
            json.dump(result,f,ensure_ascii=False,indent=2)
        print(out)
    elif args.cmd=='approve':
        r=approve(root,nine.read(Path(args.input)),args.page)
        print('changed pages:',r['changed_pages'],'backup:',r['backup'])
    else:restore(root,args.snapshot)

if __name__=='__main__':main()
