"""Meaningful visual grouping using actual dates, places, events or labels.

Rebuild only the chosen page, never reshuffle the other eight. Data labels
come from explicitly entered or approved metadata, not imagined life events.
"""
import argparse
import copy
import json
from collections import Counter,defaultdict
from pathlib import Path
import album
import aspect_export
import discoveries
import layout_choices
import nine
import review
import smart
import story

SEASON_PAPER={'春':'#dcebd2','夏':'#fff0b9','秋':'#f6d9c6','冬':'#dce8f3','日期待补':'#eee9df'}
LABELS={'seasons':'四季手账','places':'地点记忆','events':'事件片段','contrast':'生活的不同面','ungroup':'恢复普通构图'}


def group(page,assets,mode,hemisphere):
    groups=defaultdict(list)
    for slot in page['slots']:
        key=slot['id'];a=assets[key]
        if mode=='seasons':
            d=story.valid_month(a)
            if d:
                label=discoveries.MONTH_SEASON[int(d[5:7])]
                if hemisphere=='south':label=discoveries.SEASONS[(discoveries.SEASONS.index(label)+2)%4]
            else:label='日期待补'
        elif mode=='places':label=story.clean(a.get('city')) or '地点待补'
        elif mode=='events':label=story.clean(a.get('event')) or '事件待补'
        else:
            approved=smart.visual_labels(a)
            if a.get('people') and 'person' not in approved:approved=['person']+approved
            order=['study_work','activity','food','city','nature','home','milestone','person','animal','object']
            first=next((k for k in order if k in approved),approved[0] if approved else None)
            label=discoveries.LABELS.get(first,first) if first else '类别待补'
        groups[label].append(copy.deepcopy(slot))
    if mode=='seasons':
        keys=[s for s in (*discoveries.SEASONS,'日期待补') if s in groups]
    else:
        # Stable order of source photos, no fabricated geographical route.
        keys=list(groups)
        keys.sort(key=lambda k:('待补' in k,))
    if len(keys)<2:raise ValueError('本页缺少两个有区分度的分组，可先补充相关照片日期/地点/事件或已审核类别。')
    if len(keys)>8:raise ValueError('本页分组太多；建议拆页或选择较少的照片。')
    if all('待补' in k for k in keys):raise ValueError('缺少有效分组依据')
    return [(k,groups[k]) for k in keys]


def evidence_fingerprint(page,assets,mode,legacy=False):
    byid={a['id']:a for a in assets} if isinstance(assets,list) else assets
    evidence=[]
    for key in sorted(s['id'] for s in page['slots']):
        a=byid[key]
        entry=[key]
        if mode=='seasons':entry.extend([story.valid_date(a),a.get('event')] if legacy else [story.valid_date(a),story.valid_month(a),a.get('event')])
        elif mode=='places':entry.extend([a.get('city'),a.get('event')])
        elif mode=='events':entry.append(a.get('event'))
        elif mode=='contrast':entry.extend([smart.visual_labels(a),bool(a.get('people'))])
        evidence.append(entry)
    return nine.digest(json.dumps(evidence,ensure_ascii=False).encode())


def validate_active(pages,assets):
    for i,p in enumerate(pages,1):
        marker=p.get('narrative_layout')
        if marker and marker.get('source_basis')!=evidence_fingerprint(p,assets,marker['mode']):
            byid={a['id']:a for a in assets} if isinstance(assets,list) else assets
            month_only=any(story.valid_month(byid[s['id']]) and not story.valid_date(byid[s['id']]) for s in p['slots'])
            if marker['mode']=='seasons' and not month_only and marker.get('source_basis')==evidence_fingerprint(p,assets,'seasons',legacy=True):
                continue # P19 exact-date plans keep their existing verified grouping.
            raise ValueError(f'第{i}页叙事分组的日期/地点/事件依据已变化，请重新分组。')


def candidate(page,assets,mode,hemisphere,adopt_headline):
    p=copy.deepcopy(page)
    if mode not in LABELS or hemisphere not in ('north','south'):raise ValueError('未知叙事排版')
    if p.get('note') or p.get('credit'):
        raise ValueError('含独立手工备注，先保留或调整它，避免重排覆盖')
    old_sections=p.get('sections',[])
    if (old_sections and not p.get('narrative_layout') and
        (not p.get('auto_sections') or any(x.get('title') or x.get('note') or x.get('badge') for x in old_sections))):
        raise ValueError('本页有用户手工分区，不能自动覆盖')
    if mode=='ungroup':
        if not p.get('narrative_layout'):raise ValueError('本页未使用叙事分组')
        p.pop('narrative_layout',None)
        p.pop('layout_preference',None)
        footer=p.get('footer','');album.configure(p,assets);p['footer']=footer
        return [(0,p)]
    grouped=group(p,assets,mode,hemisphere)
    p.update(edition=3,auto_sections=False,layout_revision=2,sections=[],
             narrative_layout=dict(mode=mode,hemisphere=hemisphere,source_basis=evidence_fingerprint(p,assets,mode)))
    p.pop('layout_preference',None);p.pop('layout_recipe',None)
    original=p['slots'];slots=[]
    for j,(label,items) in enumerate(grouped):
        if mode=='seasons':
            items.sort(key=lambda s:story.valid_date(assets[s['id']]) or story.valid_month(assets[s['id']]) or '9999')
        events=Counter(story.clean(assets[s['id']].get('event')) for s in items if assets[s['id']].get('event'))
        note=''
        if mode in ('seasons','places') and events:
            note=discoveries.clip(next(iter(events.most_common(1)))[0],12)
        section=dict(box=[32,album.TOP,1016,1],start=len(slots),count=len(items),
                       title=discoveries.clip(label,14),note=note,paper=SEASON_PAPER[label] if mode=='seasons' else album.PAPERS[(p['style']+j)%6])
        p['sections'].append(section)
        slots.extend(items)
    for s in slots:
        s['weight']=3.0 if s['lead'] else 1.55 if assets[s['id']].get('people') else 1.0
    p['slots']=slots
    if adopt_headline:
        titles={'seasons':'四季都有故事','places':'地图这么大，慢慢走','events':'把这些时刻记下来','contrast':'生活不止一种打开方式'}
        if mode=='seasons':
            caption=' · '.join(b['note'] or f"{b['title']} {b['count']}张" for b in p['sections'])
            p.update(title=titles[mode] if {label for label,_ in grouped}>={'春','夏','秋','冬'} else '季节里的故事',subtitle=discoveries.clip(caption,54))
        elif mode=='places':p.update(title=titles[mode],subtitle='相册里的已填写地点')
        elif mode=='events':p.update(title=titles[mode],subtitle='每个片段，都有自己的说明')
        else:p.update(title=titles[mode],subtitle='已审核类别中的不同画面')
        p.pop('insight',None)
    # Validate all identities, captions, lead flags, overrides survived.
    def identity(s):return (s['id'],s['caption'],s['lead'],s.get('frame_style'))
    if sorted(map(identity,original))!=sorted(map(identity,slots)):
        raise ValueError('叙事重排改变照片或原有批注')
    variants=[]
    recipes=aspect_export.row_recipes(len(grouped))
    for recipe in recipes:
        for boost in (1.,1.35,1.75):
            q=copy.deepcopy(p)
            try:
                album._place_sections(q,recipe,boost,True)
                album.arrange(q,assets)
                small,area,hero=album._predicted(q,assets)
                if small<60:continue
                # Prefer genuine four-quadrant seasonal composition when
                # comparable to alternatives, not at the expense of readability.
                bonus=.12*area if mode=='seasons' and recipe==(2,2) else 0
                score=(hero>=.999,area+bonus+.2*small*1000)
                variants.append((score,q))
            except (ValueError,ZeroDivisionError):continue
    if not variants:raise ValueError('当前照片与分组过密，无法安全排版')
    return sorted(variants,key=lambda x:x[0],reverse=True)


def preview(project,op):
    project=Path(project);basis,rows,pages=layout_choices.snapshot(project)
    n=op['page']
    if type(n)!=int or not 1<=n<=9:raise ValueError('页码无效')
    assets={a['id']:a for a in rows}
    errors=[]
    for _,p in candidate(pages[n-1],assets,op['mode'],op.get('hemisphere','north'),bool(op.get('headline',True))):
        try:im,q=nine.poster(project,p,n,assets)
        except ValueError as e:errors.append(str(e));continue
        if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化，请重新预览')
        info=dict(format='ying-narrative-layout-1',basis=basis,operation=op,image_sha=nine.digest(im.tobytes()),
             groups=[dict(title=b['title'],note=b['note'],count=b['count']) for b in p.get('sections',[])],
             coverage=q['coverage'],lead_is_largest=q['lead_is_largest'])
        return info,im,p
    raise ValueError('无法安全展示分组：'+(errors[0] if errors else '请调整照片数量或说明。'))


def apply(project,manifest):
    project=Path(project);basis,rows,pages=layout_choices.snapshot(project)
    if manifest.get('format')!='ying-narrative-layout-1' or manifest.get('basis')!=basis:
        raise ValueError('草稿已变化，请重新预览')
    expected,_,p=preview(project,manifest['operation'])
    if expected!=manifest:raise ValueError('分组预览不一致')
    n=manifest['operation']['page']-1
    if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化')
    target=project/'board_plan.json';raw=target.read_bytes()
    saved=project/('draft-'+nine.digest(raw)[:16]+'.json')
    if not saved.exists():saved.write_bytes(raw)
    pages[n]=p;review._atomic(target,pages)
    return pages


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    c=sub.add_parser('preview');c.add_argument('project');c.add_argument('operation');c.add_argument('output')
    a=sub.add_parser('apply');a.add_argument('project');a.add_argument('manifest');a.add_argument('--approved',action='store_true',required=True)
    args=parser.parse_args()
    if args.cmd=='preview':
        m,im,_=preview(args.project,nine.read(Path(args.operation)));out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
        im.save(out/'preview.png');nine.save(out/'narrative.json',m)
    else:apply(args.project,nine.read(Path(args.manifest)));print('已保存叙事分组')
