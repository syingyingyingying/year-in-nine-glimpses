"""Current-draft, actual-render visual QA and reversible layout proposals.

Heuristics are practical viewing reminders, not a claim of good taste or WCAG
certification. Never removes/crops a photo, changes a caption, or silently
edits a user's page. A new layout is offered only for measurable improvement.
"""
import argparse
from collections import Counter
import copy
import json
import os
from pathlib import Path

import discoveries
import layout_choices
import narrative_layout
import nine
import photo_edit
import review
import story


def metrics(report):
    photographs=report['photos']
    sizes={r['id']:r.get('photo_size',r['pixels'][2:]) for r in photographs}
    short={k:min(v) for k,v in sizes.items()}
    areas={k:v[0]*v[1] for k,v in sizes.items()}
    lead=max((areas[r['id']] for r in photographs if r['lead']),default=0)
    measured=report.get('text_quality')
    if measured is None:measured=[x for x in report.get('typography',[]) if x.get('contrast') is not None]
    low=[x for x in measured if x['contrast']<(3.0 if x['size']>=36 else 4.5)]
    all_sizes=[x[2] for x in report.get('text',[]) if x[0].strip()]
    return dict(count=len(short),min_photo_side=min(short.values()),small_photo_ids=sorted(k for k,v in short.items() if v<120),
        tiny_photo_ids=sorted(k for k,v in short.items() if v<80),
        coverage=round(report['coverage'],4),hero_is_largest=bool(report['lead_is_largest']),
        hero_relative=round(lead/max(areas.values()),4),min_text_size=min(all_sizes) if all_sizes else None,
        small_text_count=sum(x<28 for x in all_sizes),measured_text_count=len(measured),low_contrast_count=len(low),
        min_contrast=round(min((x['contrast'] for x in measured),default=0),2) if measured else None,
        sticker_shrunk=sum(x['actual_size']<x['size'] for x in report.get('stickers',[])))


def findings(m):
    result=[]
    def ids(keys):return '（编号 '+ '、'.join(keys[:4])+(' 等' if len(keys)>4 else '')+'）'
    if m['tiny_photo_ids']:result.append(dict(code='tiny',label=f"{len(m['tiny_photo_ids'])} 张照片短边低于80px"+ids(m['tiny_photo_ids']),action='建议将密集图分到别页，或选更高比例；先预览不删照片。'))
    elif m['small_photo_ids']:result.append(dict(code='small',label=f"{len(m['small_photo_ids'])} 张照片短边低于120px"+ids(m['small_photo_ids']),action='可对比更紧凑的相册构图，保持全部照片。'))
    if not m['hero_is_largest']:result.append(dict(code='hero',label='选定主图不是最大照片',action='可尝试主图放大版式；不是把人物硬裁大。'))
    if m['coverage']<.45:result.append(dict(code='space',label=f"照片面积 {m['coverage']:.0%}，可检查留白",action='想要更密集时可尝试错落或相册布局。留白也可以是有意选择。'))
    if m['small_text_count']:result.append(dict(code='text_size',label=f"{m['small_text_count']} 处实际字号低于28px",action='可缩短说明或在文字设计中调整字号。'))
    if m['low_contrast_count']:result.append(dict(code='contrast',label=f"{m['low_contrast_count']} 处估算文字对比偏低",action='检查文字颜色和背景；需要时在文字设计或组合风格中调整。'))
    if m['sticker_shrunk']:result.append(dict(code='stickers',label=f"{m['sticker_shrunk']} 枚贴纸自动缩小",action='可检查贴纸位置或尺寸，避免压图。'))
    return result


def _state(root):
    rows,pages,basis=story.state(root)
    assets={a['id']:a for a in rows}
    photo_edit._validate(pages,assets)
    return rows,pages,basis,assets


def scan(project):
    root=Path(project);rows,pages,basis,assets=_state(root)
    blockers=[]
    for check in (lambda:discoveries.validate_active(root,pages,rows),lambda:narrative_layout.validate_active(pages,rows)):
        try:check()
        except (ValueError,KeyError,TypeError) as exc:blockers.append(str(exc))
    result=[];images={}
    for i,p in enumerate(pages,1):
        try:
            im,q=nine.poster(root,p,i,assets)
            m=metrics(q);im.thumbnail((340,605));images[i]=im
            result.append(dict(page=i,title=p['title'],rendered=True,metrics=m,findings=findings(m)))
        except (ValueError,OSError,KeyError,TypeError) as e:
            result.append(dict(page=i,title=p['title'],rendered=False,metrics=None,
                findings=[dict(code='render',label=str(e),action='先修正本页素材、字体或构图，再重新预览。')]))
    if story.state(root)[2]!=basis:raise ValueError('草稿已变化，请重新体检')
    return dict(format='ying-visual-qa-1',basis=basis,pages=result,blockers=blockers,
                issue_pages=sum(bool(r['findings']) for r in result),
                rendered_pages=sum(r['rendered'] for r in result),
                criteria='9:16真实渲染；120px短边约为360px宽手机上的40px。面积与对比等为建议阈值，不能替代审美、事实和隐私检查。'),images


def _safe(old,new):
    # Keep prior strengths: no meaningful deterioration just to satisfy a
    # single metric. Already-designed pages can remain as they are.
    return (new['min_photo_side']>=old['min_photo_side']-5 and
            len(new['small_photo_ids'])<=len(old['small_photo_ids']) and
            len(new['tiny_photo_ids'])<=len(old['tiny_photo_ids']) and
            new['coverage']>=old['coverage']-.025 and
            (not old['hero_is_largest'] or new['hero_is_largest']) and
            new['hero_relative']>=old['hero_relative']-.05 and
            new['small_text_count']<=old['small_text_count'] and
            new['low_contrast_count']<=old['low_contrast_count'] and
            new['sticker_shrunk']<=old['sticker_shrunk'])


def _benefit(old,new):
    return (int(not old['hero_is_largest'] and new['hero_is_largest']),
            len(old['tiny_photo_ids'])-len(new['tiny_photo_ids']),
            len(old['small_photo_ids'])-len(new['small_photo_ids']),
            old['low_contrast_count']-new['low_contrast_count'],
            old['small_text_count']-new['small_text_count'],
            int(new['min_photo_side']>=old['min_photo_side']+12),
            int(new['coverage']>=old['coverage']+.03),
            new['min_photo_side']-old['min_photo_side'],
            round(new['coverage']-old['coverage'],4))


def _addresses(old,new):
    return ((not old['hero_is_largest'] and (new['hero_is_largest'] or new['hero_relative']>=old['hero_relative']+.1)) or
            (bool(old['small_photo_ids']) and (len(new['small_photo_ids'])<len(old['small_photo_ids']) or
                len(new['tiny_photo_ids'])<len(old['tiny_photo_ids']) or new['min_photo_side']>=old['min_photo_side']+12)) or
            (old['coverage']<.45 and new['coverage']>=old['coverage']+.03) or
            new['small_text_count']<old['small_text_count'] or
            new['low_contrast_count']<old['low_contrast_count'] or
            new['sticker_shrunk']<old['sticker_shrunk'])


def _identity(p):
    # Compare all photo identity and personal content, not generated positions.
    return [(s['id'],s['caption'],s['lead'],s.get('frame_style')) for s in p['slots']]


def preview_fix(project,page):
    root=Path(project);rows,pages,basis,assets=_state(root)
    if type(page)!=int or not 1<=page<=9:raise ValueError('页码无效')
    discoveries.validate_active(root,pages,rows);narrative_layout.validate_active(pages,rows)
    original=pages[page-1];old_im,q=nine.poster(root,original,page,assets)
    old=metrics(q);old_text=Counter(x[0] for x in q.get('text',[]) if x[0].strip())
    if not findings(old):raise ValueError('本页没有达到提醒阈值；不为优化而重排。')
    errors={};best=None
    # Existing P8 variants are used; no new layout engine or opaque boxes.
    for mode in layout_choices.LABELS:
        if mode=='current':continue
        try:
            p=layout_choices._layout(original,assets,mode)
            if _identity(p)!=_identity(original) or p['title']!=original['title'] or p['subtitle']!=original['subtitle']:
                raise ValueError('原照片、说明或标题改变')
            trial=list(pages);trial[page-1]=p
            discoveries.validate_active(root,trial,rows);narrative_layout.validate_active(trial,rows)
            im,q=nine.poster(root,p,page,assets);new=metrics(q)
            new_text=Counter(x[0] for x in q.get('text',[]) if x[0].strip())
            if old_text-new_text:raise ValueError('原有可见文字减少')
            if not _safe(old,new):raise ValueError('其他可读性指标有明显退步')
            improvement=_benefit(old,new)
            if not _addresses(old,new):raise ValueError('没有改善本页提示的具体问题')
            if best is None or improvement>best[0]:
                best=(improvement,mode,p,im,new)
        except (ValueError,OSError,KeyError,TypeError) as e:errors[mode]=str(e)
    if story.state(root)[2]!=basis:raise ValueError('草稿已变化，请重新预览')
    if best is None:
        return dict(format='ying-visual-fix-1',basis=basis,page=page,mode=None,before=old,after=None,
                    reason='未找到不损害其他指标的改进。保留现有设计，可使用体检提示中的手动调整。',unavailable=errors),old_im,None,original
    _,mode,p,im,new=best
    return dict(format='ying-visual-fix-1',basis=basis,page=page,mode=mode,before=old,after=new,
                image_sha=nine.digest(im.tobytes()),unavailable=errors),old_im,im,p


def apply(project,manifest):
    root=Path(project)
    if manifest.get('mode') is None:raise ValueError('没有可应用的安全改进')
    if story.state(root)[2]!=manifest['basis']:raise ValueError('草稿已变化，请重新预览')
    expected,_,im,p=preview_fix(root,manifest['page'])
    if expected!=manifest:raise ValueError('预览结果已变化')
    _,before,basis=story.state(root)
    if basis!=manifest['basis']:raise ValueError('草稿已变化')
    pages=copy.deepcopy(before);pages[manifest['page']-1]=p
    target=root/'board_plan.json';raw=target.read_bytes()
    backup=root/('draft-'+nine.digest(raw)[:16]+'.json')
    if not backup.exists():backup.write_bytes(raw)
    data=json.dumps(pages,ensure_ascii=False,indent=2).replace('\n',os.linesep).encode('utf8')
    future=nine.digest((root/'assets.json').read_bytes()+b'\0'+data)
    review._atomic(root/('photo-edit-'+future[:16]+'.json'),dict(after=future,before=basis,backup=backup.name,pages=before))
    review._atomic(target,pages)
    return pages,im


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project')
    p.add_argument('--preview-page',type=int,help='计算某页安全建议，不写项目')
    a=p.parse_args()
    result=preview_fix(a.project,a.preview_page)[0] if a.preview_page else scan(a.project)[0]
    print(json.dumps(result,ensure_ascii=False,indent=2))
