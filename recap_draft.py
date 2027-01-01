"""Private, project-local working copy of the user's recap interview.

Drafts deliberately accept incomplete date input; preview validation is separate.
No originals, published book or board are changed.
"""
import copy
import json
import os
from pathlib import Path
from uuid import uuid4

NAME='.ying-recap-draft.json'

def read(project):
    path=Path(project)/NAME
    if not path.exists():return {}
    if path.is_symlink():raise ValueError('回忆草稿不能是链接')
    data=json.loads(path.read_text(encoding='utf8'))
    if not isinstance(data,dict) or data.get('format')!='ying-recap-working-1' or not isinstance(data.get('story'),dict):
        raise ValueError('回忆草稿格式无法识别；原文件已保留')
    story=data['story'];pending=data.get('pending')
    if not isinstance(story.get('memories',[]),list) or any(not isinstance(m,dict) or not isinstance(m.get('text'),str) or not isinstance(m.get('photo_ids'),list) for m in story.get('memories',[])):
        raise ValueError('回忆原话或照片列表格式无法识别；原文件已保留')
    if pending is not None and (not isinstance(pending,dict) or not isinstance(pending.get('text'),str) or not isinstance(pending.get('photo_ids'),list)):
        raise ValueError('未完成访谈格式无法识别；原文件已保留')
    return data

def write(project,story,pending=None):
    root=Path(project);path=root/NAME
    if path.is_symlink():raise ValueError('回忆草稿不能是链接')
    data=dict(format='ying-recap-working-1',story=copy.deepcopy(story),pending=copy.deepcopy(pending))
    tmp=root/(NAME+'.'+uuid4().hex+'.tmp')
    try:
        fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    return data

def change_links(memories,index,ids):
    """Replace only the selected memory's associations, never its original words."""
    if not 0<=index<len(memories):raise ValueError('回忆不存在')
    ids=list(ids)
    used={k for j,m in enumerate(memories) if j!=index for k in m['photo_ids']}
    if len(ids)!=len(set(ids)) or used.intersection(ids):
        raise ValueError('所选照片已关联另一个故事')
    result=copy.deepcopy(memories);result[index]['photo_ids']=ids
    return result

def pending_answer(kind,text,ids):
    return dict(kind=kind,text=text,photo_ids=list(ids)) if text.strip() or ids else None
