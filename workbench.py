"""Local readiness and guided next actions, computed from real project files.

It never writes progress flags or pretends that missing metadata is a failure.
Historical exports remain available but are distinguished from the current draft.
"""
import argparse
import json
from pathlib import Path

import discoveries
import narrative_layout
import nine
import photo_edit
import share_export
import smart
import story


def export_state(project,version, *, snapshot=None):
    """Compare an export's saved inputs with current selected photo content.

    This is provenance/freshness, separate from the byte/size/format checks
    performed by share_export.inspect. Unselected material changes don't make
    the old *selected* composition stale.
    """
    root=Path(project)
    folder,row=share_export.locate(root,version)
    try:
        if any((folder/name).is_symlink() for name in ('assets.json','board_plan.json')):
            raise ValueError('非法快照路径')
        old_assets=nine.read(folder/'assets.json')
        old_pages=nine.read(folder/'board_plan.json')
        assets,pages,_=story.state(root) if snapshot is None else snapshot
        current={a['id']:a for a in assets};old={a['id']:a for a in old_assets}
        if pages!=old_pages:return 'stale'
        selected={s['id'] for p in pages for s in p['slots']}
        if any(current[k]!=old[k] for k in selected):return 'stale'
        return 'current'
    except (OSError,ValueError,KeyError,TypeError):
        return 'unknown'


STATUS_LABELS={'current':'对应当前草稿','stale':'历史草稿成品','unknown':'无法核对草稿版本',
               'invalid':'成品未通过完整性核验','missing':'尚未导出'}


def inspect(project,*,verify_exports=True):
    root=Path(project);assets,pages,basis=story.state(root)
    byid={a['id']:a for a in assets};blockers=[]
    try:photo_edit._validate(pages,byid)
    except (ValueError,KeyError,TypeError) as e:blockers.append('草稿照片分配：'+str(e))
    selected={s['id'] for p in pages for s in p['slots']}
    rows=[byid[k] for k in selected if k in byid]
    missing=[a['id'] for a in rows if not (root/'images'/(a['id']+'.png')).is_file()]
    if missing:blockers.append(f'{len(missing)} 张已选素材文件缺失')
    for check in (lambda:discoveries.validate_active(root,pages,assets),
                  lambda:narrative_layout.validate_active(pages,assets)):
        try:check()
        except (ValueError,KeyError,TypeError) as e:blockers.append(str(e))
    existing=nine.read(root/'errors.json') if (root/'errors.json').is_file() else []
    groups={a['group'] for a in rows};excluded=sum(bool(a.get('exclude')) for a in assets)
    unused_groups={a['group'] for a in assets if not a.get('exclude') and a['group'] not in groups}
    duplicates=sum(not a.get('exclude') and a['id'] not in selected and a['group'] in groups for a in assets)
    exact=sum(bool(story.valid_date(a)) for a in rows);known=sum(bool(story.valid_month(a)) for a in rows)
    notes=sum(bool(story.clean(a.get('event')) or story.clean(a.get('city')) or story.clean(a.get('caption')) or story.tags(a)) for a in rows)
    evidence=0
    if not blockers:
        try:evidence=len({c['kind'] for c in discoveries.build(root,snapshot=(assets,pages,basis))['cards']})
        except (ValueError,KeyError,TypeError) as e:blockers.append('故事依据：'+str(e))
    choices=share_export.available(root);versions=[]
    for ratio in share_export.SIZES:
        version=next((r for r in choices if r['ratio']==ratio),None)
        if version is None:
            versions.append(dict(ratio=ratio,status='missing',verified=False,path=None));continue
        path=version['path'];status=export_state(root,path,snapshot=(assets,pages,basis));verified=False;error=''
        if verify_exports:
            try:share_export.inspect(root,path);verified=True
            except (OSError,ValueError,KeyError,TypeError) as e:status='invalid';error=str(e)
        versions.append(dict(ratio=ratio,path=path,status=status,verified=verified,error=error))
    native=versions[0]
    if blockers:next_step='repair'
    elif unused_groups or existing:next_step='review'
    elif native['status']=='current' and native['verified']:next_step='share'
    elif known==0 or notes==0:next_step='notes'
    elif not any(p.get('insight') or p.get('narrative_layout') for p in pages) and evidence>1:next_step='story'
    else:next_step='export'
    if story.state(root)[2]!=basis:raise ValueError('草稿已变化，请刷新向导')
    return dict(format='ying-workbench-1',basis=basis,imported=len(assets),selected=len(rows),excluded=excluded,
        duplicate_unused=duplicates,unselected_groups=len(unused_groups),import_errors=len(existing),missing_source=missing,
        exact_date=exact,month_only=known-exact,unknown_month=len(rows)-known,with_notes=notes,
        visual_labels=sum(bool(smart.visual_labels(a)) for a in rows),supported_lenses=evidence,
        story_pages=sum(bool(p.get('insight') or p.get('narrative_layout')) for p in pages),
        styled_pages=sum(bool(p.get('style_pack')) for p in pages),pages=[dict(page=i+1,title=p['title'],photos=len(p['slots'])) for i,p in enumerate(pages)],
        versions=versions,blockers=blockers,ready_to_preview=not blockers,next_step=next_step,
        caution='日期、地点与分类均可选；没有依据就不猜测，仍可制作相册。导出前还需本人检查文案、视觉与隐私。')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project')
    p.add_argument('--quick',action='store_true',help='不读取完整导出图像进行哈希验证')
    a=p.parse_args()
    print(json.dumps(inspect(a.project,verify_exports=not a.quick),ensure_ascii=False,indent=2))
