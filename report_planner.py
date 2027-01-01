"""Propose a coherent nine-view story from the user's actual photo evidence.

This is a non-destructive whole-report headline planner. It does not move
photos, change visual designs, or fill missing life experiences with fiction.
"""
import argparse
import copy
import json
from pathlib import Path

import discoveries
import nine
import review
import story


def propose(project,voice='playful',hemisphere='north',focus='balanced'):
    r=discoveries.build(project,voice,hemisphere,focus)
    _,pages,basis=story.state(project)
    if basis!=r['basis']:raise ValueError('草稿已变化，请刷新')
    ids=[{s['id'] for s in p['slots']} for p in pages]
    priority=discoveries.FOCUS_ORDER.get(focus,[])
    groups={}
    for c in r['cards']:
        groups.setdefault(c['kind'],[]).append(c)
    # Match distinct lenses to distinct pages. Optimize breadth first, then
    # chosen values and strength of local evidence. No unsupported match.
    states={0:(0,[])}
    for kind,cards in groups.items():
        nxt=dict(states)
        for mask,(score,choices) in states.items():
            for c in cards:
                evidence=set(c['evidence_ids'])
                for i,local in enumerate(ids):
                    n=len(local&evidence)
                    if mask&(1<<i) or not n:continue
                    if (kind=='archive' and i!=0) or (kind!='archive' and i==0):continue
                    if kind=='contrast' and n!=len(evidence):continue
                    if kind=='seasons':
                        seasons=sum(bool(local&set(s['evidence_ids'])) for s in r['seasons'])
                        if seasons<2:continue
                    weight=10000+(len(priority)-priority.index(kind))*100 if kind in priority else 10000
                    weight+=round(100*n/len(local))+min(n,20)*2+int(i+1==c['target_page'])
                    newmask=mask|(1<<i);value=score+weight
                    if newmask not in nxt or value>nxt[newmask][0]:
                        nxt[newmask]=(value,choices+[(i,c,n)])
        states=nxt
    _,choices=max(states.values(),key=lambda x:x[0])
    matched={i:(c,n) for i,c,n in choices}
    rows=[]
    for i,p in enumerate(pages):
        old=dict(title=p['title'],subtitle=p['subtitle'])
        pair=matched.get(i)
        if pair:
            c,n=pair
            rows.append(dict(page=i+1,old=old,proposal=dict(title=c['title'],subtitle=c['subtitle']),
                kind=c['kind'],label=c['label'],card_id=c['id'],local_ids=sorted(ids[i]&set(c['evidence_ids'])),
                all_evidence_count=len(c['evidence_ids']),detail=c['detail']))
        else:
            rows.append(dict(page=i+1,old=old,proposal=None,kind=None,label='保留原页',card_id=None,
                local_ids=[],all_evidence_count=0,detail='没有足够且不重复的本页故事依据，保留原有内容。'))
    return dict(format='ying-report-plan-1',basis=basis,voice=voice,hemisphere=hemisphere,focus=focus,
        rows=rows,matched=len(choices),photo_count=sum(map(len,ids)),
        unmatched_cards=[c['label'] for c in r['cards'] if c['id'] not in {c['id'] for _,c,_ in choices}])


def preview(project,plan,selected):
    root=Path(project)
    if propose(root,plan['voice'],plan['hemisphere'],plan['focus'])!=plan:
        raise ValueError('策划已变化，请重新生成')
    if any(type(n)!=int or not 1<=n<=9 for n in selected):raise ValueError('无效页码')
    selected=sorted(set(selected))
    if not selected:raise ValueError('至少选择一个建议页')
    assets,pages,basis=story.state(root)
    r=discoveries.build(root,plan['voice'],plan['hemisphere'],plan['focus'])
    if basis!=plan['basis'] or r['basis']!=basis:raise ValueError('草稿已变化')
    cards={c['id']:c for c in r['cards']}
    byid={a['id']:a for a in assets}
    result=copy.deepcopy(pages);images={};hashes={}
    for n in selected:
        if type(n)!=int or not 1<=n<=9:raise ValueError('无效页码')
        row=plan['rows'][n-1]
        if not row['proposal']:raise ValueError('该页无可用建议')
        c=cards[row['card_id']];p=result[n-1]
        p.update(row['proposal'])
        p['insight']=dict(id=c['id'],source_basis=r['source_basis'],title=c['title'],subtitle=c['subtitle'],
            evidence_ids=c['evidence_ids'],voice=plan['voice'],hemisphere=plan['hemisphere'],focus=plan['focus'])
        im,q=nine.poster(root,p,n,byid)
        hashes[str(n)]=nine.digest(im.tobytes());images[n]=im
    if story.state(root)[2]!=basis:raise ValueError('草稿已变化')
    return dict(format='ying-report-preview-1',plan=plan,selected=selected,image_sha=hashes),images,result


def apply(project,manifest):
    root=Path(project)
    expected,images,pages=preview(root,manifest['plan'],manifest['selected'])
    if expected!=manifest:raise ValueError('预览与确认不一致')
    if story.state(root)[2]!=manifest['plan']['basis']:raise ValueError('草稿已变化')
    target=root/'board_plan.json';raw=target.read_bytes()
    saved=root/('draft-'+nine.digest(raw)[:16]+'.json')
    if not saved.exists():saved.write_bytes(raw)
    review._atomic(target,pages)
    return pages,images


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project');p.add_argument('--voice',choices=discoveries.VOICES,default='playful')
    p.add_argument('--hemisphere',choices=('north','south'),default='north')
    p.add_argument('--focus',choices=discoveries.FOCUSES,default='balanced')
    a=p.parse_args();print(json.dumps(propose(a.project,a.voice,a.hemisphere,a.focus),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
