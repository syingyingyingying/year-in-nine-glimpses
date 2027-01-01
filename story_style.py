"""Evidence-guided visual direction: distinct styles, optional true story grouping.

Uses confirmed discoveries, confirmed narrative grouping, or currently supported
P21 suggestions. User controls the affected pages and whether to adopt copy.
No upload, automatic guessing, photo movement between pages or asset edits.
"""
import argparse
import copy
import json
import os
from pathlib import Path

import album
import discoveries
import narrative_layout
import nine
import photo_edit
import report_planner
import review
import story
import style_packs

PROFILES={
    'archive':('scrapbook',None,'相册序章：手账纸与照片边角'),
    'places':('airmail','places','旅途明信片：按明确填写的地点分组'),
    'seasons':('season_album','seasons','四季画册：真实月份对应四季色卡'),
    'friendship':('memory_wall','events','珍藏相片墙：仅按已经填写的活动分组'),
    'first':('quest_log','events','人生存档：纪念明确标记的首次体验'),
    'reward':('quest_log','events','奖励自己的存档卡：保留本人标注'),
    'food':('menu','places','觅食记忆：菜单与小票风，仅采用已填写地点'),
    'contrast':('pop','contrast','反差杂志：已审核的不同生活画面'),
    'month':('cinema',None,'时间胶片：已有日期记录，不编造月份'),
    'color':('pop',None,'色彩杂志：相册主色，不推断心情'),
    'quote':('minimal',None,'留白画册：让真实原话成为视线焦点'),
    'events':('memory_wall','events','事件相片墙：用本人填写的事件组织照片'),
}


def _kind(page):
    claim=page.get('insight')
    if claim:return claim['id'].split('-',1)[0]
    marker=page.get('narrative_layout')
    return marker.get('mode') if marker else None


def recommend(project,voice='playful',hemisphere='north',focus='balanced'):
    root=Path(project);assets,pages,basis=story.state(root)
    discoveries.validate_active(root,pages,assets)
    narrative_layout.validate_active(pages,assets)
    fallback=report_planner.propose(root,voice,hemisphere,focus)
    if fallback['basis']!=basis:raise ValueError('草稿已变化')
    rows=[]
    for i,p in enumerate(pages,1):
        kind=_kind(p);suggestion=fallback['rows'][i-1]
        source='已确认故事' if kind else '当前证据建议'
        if not kind:kind=suggestion['kind']
        row=dict(page=i,title=p['title'],kind=kind,source=source,pack=None,group=None,
                 reason='没有足够证据，保留原风格',copy=None,card_id=None)
        if kind in PROFILES:
            pack,group,reason=PROFILES[kind]
            row.update(pack=pack,group=group,reason=reason)
            # A chosen visual pack is an explicit preference, not expendable.
            if p.get('style_pack') and p['style_pack']!=pack:
                row.update(pack=None,group=None,reason='已有手动或先前确认的组合风格，保留')
            elif p.get('edition') not in (2,3):
                row.update(pack=None,group=None,reason='旧版构图，先保留')
            else:
                # A grouped or manually composed page may change the paper only.
                manual=bool(p.get('narrative_layout') or p.get('layout_preference') or
                    p.get('note') or p.get('credit') or p.get('footer') or p.get('stickers') or
                    (p.get('edition')==3 and (not p.get('auto_sections') or
                    any(b.get('title') or b.get('note') or b.get('badge') for b in p['sections']))))
                if manual:row['group']=None
                if source=='当前证据建议':
                    row['copy']=suggestion['proposal'];row['card_id']=suggestion['card_id']
                if p.get('style_pack')==pack and not row['group'] and not row['copy']:
                    row.update(pack=None,reason='已是匹配的故事风格')
        rows.append(row)
    if story.state(root)[2]!=basis:raise ValueError('草稿已变化')
    return dict(format='ying-story-style-plan-1',basis=basis,voice=voice,hemisphere=hemisphere,focus=focus,rows=rows)


def _identity(page):
    return sorted((s['id'],s['caption'],bool(s['lead']),s.get('frame_style')) for s in page['slots'])


def preview(project,plan,selected,*,group=True,adopt_copy=False):
    root=Path(project)
    if recommend(root,plan['voice'],plan['hemisphere'],plan['focus'])!=plan:
        raise ValueError('策划已变化，请重新生成')
    if any(type(n)!=int or not 1<=n<=9 for n in selected):raise ValueError('无效页码')
    selected=sorted(set(selected))
    if not selected:raise ValueError('请勾选至少一页')
    assets,pages,basis=story.state(root)
    if basis!=plan['basis']:raise ValueError('草稿已变化')
    byid={a['id']:a for a in assets}
    r=discoveries.build(root,plan['voice'],plan['hemisphere'],plan['focus'])
    if r['basis']!=basis:raise ValueError('草稿已变化')
    cards={c['id']:c for c in r['cards']}
    result=copy.deepcopy(pages);images={};old_images={};details={};skipped={}
    for n in selected:
        rec=plan['rows'][n-1];old=pages[n-1]
        if not rec['pack']:raise ValueError(f'第{n}页无风格建议')
        old_im,old_q=nine.poster(root,old,n,byid)
        base=copy.deepcopy(old);base['style_pack']=rec['pack']
        if adopt_copy and rec['copy']:
            c=cards[rec['card_id']]
            base.update(rec['copy'])
            base['insight']=dict(id=c['id'],source_basis=r['source_basis'],title=c['title'],subtitle=c['subtitle'],
                evidence_ids=c['evidence_ids'],voice=plan['voice'],hemisphere=plan['hemisphere'],focus=plan['focus'])
        variants=[];fallback_reason=''
        compact=None
        if len(base['slots'])>=8 and not base.get('frame_style') and style_packs.PACKS[rec['pack']]['frame']!='fine':
            # A dense sheet can use a restrained border while keeping the
            # theme's paper and icon. Individual frame overrides remain intact.
            compact=copy.deepcopy(base)
            compact['frame_style']='fine'
        if group and rec['group'] and not old.get('narrative_layout'):
            hemisphere=old.get('insight',{}).get('hemisphere',plan['hemisphere'])
            for option in (base,compact):
                if option is None:continue
                try:
                    variants.extend((q,True,option is compact) for _,q in
                        narrative_layout.candidate(option,byid,rec['group'],hemisphere,False))
                except ValueError as e:fallback_reason=str(e)
        variants.append((base,False,False))
        if compact:
            # No geometry change unless the original auto-sections are free to
            # recompose. Preserve any authored grouping or preferred layout.
            if compact.get('edition')==3 and compact.get('auto_sections') and not compact.get('layout_preference'):
                try:
                    q=copy.deepcopy(compact);album.rebalance(q,byid);variants.append((q,False,True))
                except ValueError:pass
            variants.append((compact,False,True))
        errors=[]
        for p,grouped,compact_frame in variants:
            try:
                if _identity(p)!=_identity(old):raise ValueError('照片、相框或原说明改变')
                if p==old:raise ValueError('当前效果已匹配')
                trial=list(result);trial[n-1]=p
                discoveries.validate_active(root,trial,assets)
                narrative_layout.validate_active(trial,assets)
                im,q=nine.poster(root,p,n,byid)
                if old_q['lead_is_largest'] and not q['lead_is_largest']:
                    raise ValueError('不缩小原有主图视觉优先级')
                allowed_drop=.12 if grouped else .08
                if q['coverage']<old_q['coverage']-allowed_drop:
                    raise ValueError('新风格导致照片占比下降过多')
                if any(x['contrast'] is not None and x['contrast']<3 for x in q.get('typography',[])):
                    raise ValueError('文字与背景对比度不足')
                if any(x['actual_size']<x['size'] for x in q.get('stickers',[])):
                    raise ValueError('现有贴纸需要缩小，保留原样')
                details[str(n)]=dict(pack=rec['pack'],label=style_packs.PACKS[rec['pack']]['label'],
                    title=p['title'],old_title=old['title'],subtitle=p['subtitle'],old_subtitle=old['subtitle'],
                    grouped=grouped,compact_frame=compact_frame,groups=[dict(title=b.get('title'),count=b['count']) for b in p.get('sections',[]) if b.get('title')],
                    fallback= '' if grouped or not (group and rec['group']) else fallback_reason or '; '.join(errors[:1]),
                    coverage=q['coverage'],previous_coverage=old_q['coverage'],hero=q['lead_is_largest'],
                    image_sha=nine.digest(im.tobytes()))
                result[n-1]=p;images[n]=im;old_images[n]=old_im
                break
            except ValueError as e:errors.append(str(e))
        else:skipped[str(n)]=errors[-1] if errors else '无法安全预览'
    if story.state(root)[2]!=basis:raise ValueError('草稿已变化')
    if not images:raise ValueError('没有安全且有变化的风格：'+('; '.join(skipped.values()) or '请另选故事'))
    photo_edit._validate(result,byid)
    return dict(format='ying-story-style-preview-1',plan=plan,selected=selected,group=bool(group),
       adopt_copy=bool(adopt_copy),affected=sorted(images),details=details,skipped=skipped),old_images,images,result


def apply(project,manifest):
    root=Path(project);plan=manifest['plan']
    if story.state(root)[2]!=plan['basis']:raise ValueError('草稿已变化，请重新预览')
    computed,_,images,pages=preview(root,plan,manifest['selected'],group=manifest['group'],adopt_copy=manifest['adopt_copy'])
    if computed!=manifest:raise ValueError('预览已变化')
    _,before,basis=story.state(root)
    if basis!=plan['basis']:raise ValueError('草稿已变化')
    target=root/'board_plan.json';raw=target.read_bytes()
    backup=root/('draft-'+nine.digest(raw)[:16]+'.json')
    if not backup.exists():backup.write_bytes(raw)
    after=json.dumps(pages,ensure_ascii=False,indent=2).replace('\n',os.linesep).encode('utf8')
    future=nine.digest((root/'assets.json').read_bytes()+b'\0'+after)
    review._atomic(root/('photo-edit-'+future[:16]+'.json'),dict(after=future,before=basis,backup=backup.name,pages=before))
    review._atomic(target,pages)
    return pages,images


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('project')
    a.add_argument('--voice',choices=discoveries.VOICES,default='playful')
    a.add_argument('--focus',choices=discoveries.FOCUSES,default='balanced')
    a.add_argument('--hemisphere',choices=('north','south'),default='north')
    args=a.parse_args();print(json.dumps(recommend(args.project,args.voice,args.hemisphere,args.focus),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
