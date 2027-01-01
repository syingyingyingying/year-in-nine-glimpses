"""Optional evidence-led regrouping of a nine-page album, without photo loss.

Only explicitly chosen pages can change. Swaps retain page capacities,
original captions, explicit page locks, favorite photos and existing covers.
The user previews real old/new pages before applying one reversible transaction.
"""
import argparse
from collections import Counter
import copy
import os
import json
from pathlib import Path

import album
import discoveries
import nine
import narrative_layout
import photo_edit
import review
import story
import smart


def protected(page,index):
    if index==1:return '封面保留'
    if page.get('insight') or page.get('narrative_layout'):return '已有故事或分组已确认'
    if any(page.get(k) for k in ('note','credit','footer','stickers','layout_preference','text_styles','title_font')):
        return '含独立文案或手工版式'
    if page.get('edition')==3 and (not page.get('auto_sections') or
            any(b.get('title') or b.get('note') or b.get('badge') for b in page['sections'])):
        return '手工分区保留'
    if len(page['slots'])<2:return '单张主图保留'
    return ''


def _movable(slot,assets):
    a=assets[slot['id']]
    return not slot['lead'] and not a.get('page') and not a.get('priority')


def _measure(ids,card,seasons):
    if not card:return 0,False,0
    n=len(ids&set(card['evidence_ids']))
    if card['kind']=='seasons':
        groups=sum(bool(ids & s) for s in seasons)
        return n,groups>=2,groups
    # Paired contrasts are meaningful only with the entire pair on the page.
    if card['kind']=='contrast':return n,n==len(card['evidence_ids']),0
    return n,n>=min(2,len(card['evidence_ids'])),0


def _utility(ids,card,seasons,priority):
    n,valid,groups=_measure(ids,card,seasons)
    if not card:return 0
    # Focus is an explicit choice, not a guessed personality.
    weight=1 if card['kind']=='color' else 3 if card['kind'] in priority else 2
    return weight*(25*valid+4*n+4*groups)


def _fallback(p,assets,voice,used):
    labels=Counter(k for slot in p['slots'] for k in smart.visual_labels(assets[slot['id']]))
    count=len(p['slots'])
    names={'food':'餐桌上的画面','nature':'看见的风景','city':'街巷与途中','person':'镜头里的人',
           'activity':'活动的片段','study_work':'学习与工作','milestone':'阶段记忆','home':'日常的角落',
           'animal':'镜头里的小动物','object':'日常小物'}
    for key,n in labels.most_common():
        title=names.get(key)
        if title and title not in used and n>=max(2,(count+1)//2):
            return title,f'本页有{n}张已确认的{discoveries.LABELS[key]}照片'
    options={'playful':['随手留下的画面','生活也有花絮','相册里还有这些','快门没闲着'],
             'warm':['另一页生活片段','一些值得留存的画面','把这些瞬间留下','相册里的小记忆'],
             'plain':['生活记录','相册片段','照片选集','日常画面']}[voice]
    return next((t for t in options if t not in used),f'照片选集 · {p["style"]+1:02}'),f'本页保留{count}张照片'


def propose(project,selected,voice='playful',hemisphere='north',focus='balanced', *, max_swaps=40):
    root=Path(project);rows,before,basis=story.state(root)
    assets={a['id']:a for a in rows};photo_edit._validate(before,assets)
    if any(type(n)!=int or not 2<=n<=9 for n in selected):
        raise ValueError('只能选择第2–9页')
    selected=sorted(set(selected))
    if len(selected)<2:raise ValueError('请至少选择两页参与重排')
    for n in selected:
        reason=protected(before[n-1],n)
        if reason:raise ValueError(f'第{n}页：{reason}')
    report=discoveries.build(root,voice,hemisphere,focus,snapshot=(rows,before,basis))
    season_sets=[set(s['evidence_ids']) for s in report['seasons']]
    priority=discoveries.FOCUS_ORDER.get(focus,[])
    pages=copy.deepcopy(before);local={n:{s['id'] for s in pages[n-1]['slots']} for n in selected}
    movable={n:[j for j,s in enumerate(pages[n-1]['slots']) if _movable(s,assets)] for n in selected}
    pool={pages[n-1]['slots'][j]['id'] for n in selected for j in movable[n]}
    if not pool:raise ValueError('选中页没有可移动照片（主图、锁页与优先照片受保护）')
    themes={};used=set()
    # First pick distinct stories that have sufficient potential local support.
    # Prefer existing support and the report's suggested page, not a fixed template.
    for c in report['cards']:
        if c['kind']=='archive' or c['kind'] in used:continue
        if c['kind']=='color' and focus not in ('balanced','daily'):continue
        candidates=[]
        for n in selected:
            if n in themes:continue
            possible=local[n]|pool
            count,valid,groups=_measure(possible,c,season_sets)
            if not valid:continue
            existing,ok,existing_groups=_measure(local[n],c,season_sets)
            free=len(movable[n])
            if c['kind']=='contrast' and len(set(c['evidence_ids'])-local[n])>free:continue
            if not ok and not free:continue
            candidates.append((int(ok),existing_groups,existing, min(free,count),int(n==c['target_page']),-n,n))
        if candidates:
            n=max(candidates)[-1];themes[n]=c;used.add(c['kind'])
    if not themes:raise ValueError('选中页没有足够可核实的故事依据')
    initial={n:set(ids) for n,ids in local.items()}
    score=lambda n,ids:_utility(ids,themes.get(n),season_sets,priority)
    touched=set()
    # Keep the exact count on each page. Only improving pairwise swaps, and
    # each photo moves once maximum. No arbitrary insertion or deletion.
    for _ in range(min(len(pool)//2,max_swaps)):
        best=None
        for i,n in enumerate(selected):
            for m in selected[i+1:]:
                old=score(n,local[n])+score(m,local[m])
                for j in movable[n]:
                    a=pages[n-1]['slots'][j]['id']
                    if a in touched:continue
                    for k in movable[m]:
                        b=pages[m-1]['slots'][k]['id']
                        if b in touched:continue
                        ln=(local[n]-{a})|{b};lm=(local[m]-{b})|{a}
                        gain=score(n,ln)+score(m,lm)-old
                        if gain>0 and (best is None or gain>best[0]):
                            best=(gain,n,m,j,k,a,b,ln,lm)
        if best is None:break
        _,n,m,j,k,a,b,ln,lm=best
        pages[n-1]['slots'][j],pages[m-1]['slots'][k]=pages[m-1]['slots'][k],pages[n-1]['slots'][j]
        local[n],local[m]=ln,lm;touched.update((a,b))
    affected=[n for n in selected if local[n]!=initial[n]]
    if not affected:
        raise ValueError('已有选片较适合当前故事，未发现值得调整的交换。可改回顾角度或补充备注。')
    for n in affected:photo_edit._reflow(pages[n-1],assets)
    # Generate facts again against the candidate itself (never edit the live
    # project merely to calculate a preview). Claims bind to actual new groups.
    fresh=discoveries.build(root,voice,hemisphere,focus,snapshot=(rows,pages,basis))
    new_seasons=[set(s['evidence_ids']) for s in fresh['seasons']]
    plan_rows=[]
    used_titles={p["title"] for i,p in enumerate(before,1) if i not in affected}
    for n in affected:
        old=before[n-1];p=pages[n-1];desired=themes.get(n)
        candidates=[c for c in fresh['cards'] if desired and c['kind']==desired['kind']
                    and _measure(local[n],c,new_seasons)[1]]
        if candidates:
            c=max(candidates,key=lambda c:(_measure(local[n],c,new_seasons)[0],c['id']==desired['id']))
            p.update(title=c['title'],subtitle=c['subtitle'])
            p['insight']=dict(id=c['id'],source_basis=fresh['source_basis'],title=c['title'],subtitle=c['subtitle'],
                evidence_ids=c['evidence_ids'],voice=voice,hemisphere=hemisphere,focus=focus)
            label=c['label'];new_hits=len(local[n]&set(c['evidence_ids']))
            old_hits=len(initial[n]&set(c['evidence_ids']))
        else:
            title,subtitle=_fallback(p,assets,voice,used_titles)
            p.update(title=title,subtitle=subtitle)
            label='保留其余生活记录';new_hits=old_hits=0
        used_titles.add(p['title'])
        if old.get('year') is not None:p['year']=old['year']
        plan_rows.append(dict(page=n,label=label,old_title=old['title'],old_subtitle=old['subtitle'],
            title=p['title'],subtitle=p['subtitle'],before_hits=old_hits,after_hits=new_hits,
            departed=sorted(initial[n]-local[n]),arrived=sorted(local[n]-initial[n]),count=len(local[n])))
    photo_edit._validate(pages,assets)
    # Check the invariant explicitly, including slot-level user edits.
    def identity(ps):
        return {s['id']:(s.get('caption'),s.get('lead'),s.get('frame_style')) for p in ps for s in p['slots']}
    if identity(before)!=identity(pages):raise ValueError('照片或原说明不一致')
    discoveries.validate_active(root,pages,rows)
    narrative_layout.validate_active(pages,rows)
    if story.state(root)[2]!=basis:raise ValueError('草稿已变化')
    gain=sum(score(n,local[n])-score(n,initial[n]) for n in selected)
    return dict(format='ying-story-replan-1',basis=basis,selected=selected,voice=voice,hemisphere=hemisphere,
        focus=focus,affected=affected,moved=len(touched),rows=plan_rows,photo_count=len(identity(before)),evidence_score_gain=gain),pages


def preview(project,selected,voice='playful',hemisphere='north',focus='balanced'):
    root=Path(project)
    assets,before,basis=story.state(root)
    byid={a['id']:a for a in assets};old_images={};old_stats={}
    last_error=None
    # If a swap produces a weaker layout, try hero-preserving composition,
    # then smaller deterministic subsets. Never silently return a bad page.
    for budget in (40,12,4,1):
        try:
            plan,pages=propose(root,selected,voice,hemisphere,focus,max_swaps=budget)
            if plan['basis']!=basis:raise ValueError('草稿已变化')
            images={};hashes={};stats={}
            for n in plan['affected']:
                if n not in old_images:
                    old_images[n],old_stats[n]=nine.poster(root,before[n-1],n,byid)
                p=pages[n-1];prior=old_stats[n]
                im,q=nine.poster(root,p,n,byid)
                def safe(q):
                    return ((not prior['lead_is_largest'] or q['lead_is_largest']) and
                            q['coverage']>=prior['coverage']-.12)
                if not safe(q):
                    p['layout_preference']='hero';album.configure(p,byid)
                    im,q=nine.poster(root,p,n,byid)
                if not safe(q):raise ValueError(f'第{n}页主图或照片面积退步')
                images[n]=im;hashes[str(n)]=nine.digest(im.tobytes())
                stats[str(n)]=dict(count=len(q['photos']),coverage=q['coverage'],
                                   previous_coverage=prior['coverage'],lead_is_largest=q['lead_is_largest'])
            if story.state(root)[2]!=basis:raise ValueError('草稿已变化')
            return dict(format='ying-story-replan-preview-1',plan=plan,hashes=hashes,stats=stats),{n:old_images[n] for n in images},images,pages
        except ValueError as e:
            if '草稿已变化' in str(e):raise
            last_error=e
    raise ValueError('未找到安全且有收益的重排：'+str(last_error))


def apply(project,manifest):
    root=Path(project);p=manifest['plan']
    if story.state(root)[2]!=p['basis']:raise ValueError('草稿已变化，请重新预览')
    computed,_,images,pages=preview(root,p['selected'],p['voice'],p['hemisphere'],p['focus'])
    if computed!=manifest:raise ValueError('预览不一致，请重新预览')
    _,before,basis=story.state(root)
    if basis!=p['basis']:raise ValueError('草稿已变化')
    # Same undo record format as the existing photo editor.
    target=root/'board_plan.json';raw=target.read_bytes()
    backup=root/('draft-'+nine.digest(raw)[:16]+'.json')
    if not backup.exists():backup.write_bytes(raw)
    after=json.dumps(pages,ensure_ascii=False,indent=2).replace('\n',os.linesep).encode('utf8')
    future=nine.digest((root/'assets.json').read_bytes()+b'\0'+after)
    review._atomic(root/('photo-edit-'+future[:16]+'.json'),dict(after=future,before=basis,backup=backup.name,pages=before))
    review._atomic(target,pages)
    return pages,images


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('project');a.add_argument('pages',nargs='+',type=int)
    a.add_argument('--voice',choices=discoveries.VOICES,default='playful')
    a.add_argument('--hemisphere',choices=('north','south'),default='north')
    a.add_argument('--focus',choices=discoveries.FOCUSES,default='balanced')
    args=a.parse_args();plan,_=propose(args.project,args.pages,args.voice,args.hemisphere,args.focus)
    print(json.dumps(plan,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
