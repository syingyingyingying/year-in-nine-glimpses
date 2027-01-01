"""One actual memory, many selected photos: non-destructive batch annotation."""
import argparse
import copy
from pathlib import Path
import date_info
import layout_choices
import nine
import review


def preview(project,op):
    project=Path(project);basis,rows,pages=layout_choices.snapshot(project)
    ids=op.get('ids');changes=op.get('changes',{});replace=op.get('replace',False)
    if not isinstance(ids,list) or not ids or len(ids)!=len(set(ids)) or type(replace)!=bool:
        raise ValueError('请选择不同照片')
    if not isinstance(changes,dict) or set(changes)-{'date_month','city','event','tags'}:
        raise ValueError('只支持月份、地点、事件和标签')
    normalized={}
    if changes.get('date_month'):normalized['date_month']=date_info.normalize_month(changes['date_month'])
    for k in ('city','event'):
        if changes.get(k):normalized[k]=str(changes[k]).strip()
    if changes.get('tags'):normalized['tags']=changes['tags']
    if not normalized:raise ValueError('请至少填写一项真实备注')
    byid={a['id']:a for a in rows}
    if any(k not in byid or byid[k].get('exclude') for k in ids):raise ValueError('选区包含不存在或明确排除的照片')
    revised=copy.deepcopy(rows);new={a['id']:a for a in revised}
    updates=[];conflicts=[]
    for key in ids:
        old=byid[key];actual={}
        for field,value in normalized.items():
            if field=='date_month':
                exact=date_info.valid_date(old)
                previous=date_info.valid_month(old)
                if exact:
                    if exact[:7]!=value:conflicts.append(dict(id=key,field=field,reason='已有精确日期，不覆盖'))
                    continue
                if previous and previous!=value and not replace:
                    conflicts.append(dict(id=key,field=field,reason='已有月份，保留'));continue
                if previous!=value:actual[field]=value
            elif field=='tags':
                existing=old.get('tags') or []
                if isinstance(existing,str):existing=existing.replace('，',',').split(',')
                t=value
                if isinstance(t,str):t=t.replace('，',',').replace('；',',').replace(';',',').split(',')
                actual[field]=list(dict.fromkeys(str(x).strip() for x in [*existing,*t] if str(x).strip()))
            else:
                previous=str(old.get(field) or '').strip()
                if previous and previous!=value and not replace:
                    conflicts.append(dict(id=key,field=field,reason='已有备注，保留'));continue
                if previous!=value:actual[field]=value
        if not actual:continue
        checked=review.normalize(old,actual)
        result=copy.deepcopy(old)
        for f in actual:
            if f in checked:result[f]=checked[f]
            else:result.pop(f,None)
        if result!=old:
            revised[revised.index(new[key])]=result
            updates.append(dict(id=key,fields={f:result.get(f) for f in actual}))
    if layout_choices.snapshot(project)[0]!=basis:raise ValueError('草稿已变化，请重新预览')
    manifest=dict(format='ying-batch-notes-1',basis=basis,operation=op,updates=updates,conflicts=conflicts,
        selected=len(ids),changed=len(updates))
    return manifest,revised


def apply(project,manifest):
    root=Path(project);basis,rows,pages=layout_choices.snapshot(root)
    if manifest.get('format')!='ying-batch-notes-1' or manifest.get('basis')!=basis:
        raise ValueError('草稿已变化，请重新预览')
    expected,assets=preview(root,manifest['operation'])
    if expected!=manifest:raise ValueError('批量备注预览不一致')
    if rows==assets:return assets,pages
    if layout_choices.snapshot(root)[0]!=basis:raise ValueError('草稿已变化')
    af,pf=root/'assets.json',root/'board_plan.json'
    backup=root/('review-'+nine.digest(af.read_bytes()+pf.read_bytes())[:16]+'.json')
    if not backup.exists():review._atomic(backup,dict(assets=rows,pages=pages))
    review._atomic(af,assets)
    return assets,pages


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    c=s.add_parser('preview');c.add_argument('project');c.add_argument('operation');c.add_argument('output')
    a=s.add_parser('apply');a.add_argument('project');a.add_argument('manifest');a.add_argument('--approved',action='store_true',required=True)
    args=p.parse_args()
    if args.cmd=='preview':
        m,_=preview(args.project,nine.read(Path(args.operation)));out=Path(args.output)
        if out.exists():raise ValueError('请选择新文件')
        nine.save(out,m);print('changed',m['changed'],'conflicts',len(m['conflicts']))
    else:apply(args.project,nine.read(Path(args.manifest)));print('备注已保存，原九图分配不变')


if __name__=='__main__':main()
