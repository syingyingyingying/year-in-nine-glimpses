"""Optional photo-led questions: no guesses about identity, mood or life events."""
from collections import defaultdict
from pathlib import Path
import recap
import date_info
import smart


def prompts(project,raw):
    root=Path(project);basis,assets,board=recap.snapshot(root)
    raw=recap.normalize_input(raw);rows,_,_=recap._period_filter(recap._select(assets,board),raw)
    if not rows:raise ValueError('当前时间范围没有照片，请调整范围。')
    linked={k for m in raw['memories'] for k in m['photo_ids']}
    available=[a for a in rows if a['id'] not in linked]
    groups=defaultdict(list)
    for a in available:
        key=date_info.valid_date(a) if raw['scope']=='trip' else date_info.valid_month(a)
        if key:groups[key].append(a)
    result=[];used=set()
    def add(kind,title,question,items,max_photos=6):
        choices=sorted((a for a in items if a['id'] not in used),key=lambda a:smart.hero_rank(a),reverse=True)[:max_photos]
        ids=[a['id'] for a in choices]
        if not ids:return
        used.update(ids)
        result.append(dict(kind=kind,title=title,question=question,photo_ids=ids,group_size=len(items),
                           all_photo_ids=[a['id'] for a in items] if kind in ('time','note') else ids))
    # A chronological sample from actual EXIF/month notes, not a guessed recap.
    dates=sorted(groups)
    indices=sorted(set([0,len(dates)//2,len(dates)-1])) if dates else []
    for i in indices:
        d=dates[i];add('time',d+' · '+str(len(groups[d]))+'张有日期记录',
            '看到这些照片，你想起了什么？那时候发生了什么，你最想留下哪句话？',groups[d])
    # Explicit place/event data only. Give different memories a chance.
    for field,label,q in [('city','已填写地点','在这里，哪一刻最值得记住？'),('event','已填写事件','这段经历让你想说什么？')]:
        known=defaultdict(list)
        for a in available:
            value=str(a.get(field) or '').strip()
            if value:known[value].append(a)
        for key,items in sorted(known.items(),key=lambda x:(-len(x[1]),x[0])):
            if any(a['id'] not in used for a in items):
                add('note',label+' · '+key,q,items)
                break
    # Approved visual labels can inspire questions; they never establish
    # what happened, who the people are, or how the user felt.
    themes=[(('city','nature'),'风景和沿途','有没有一个地方让你停下脚步？为什么想记住它？'),
            (('food',),'餐桌上的片段','有没有一顿饭特别想讲？可以说味道、地方，或那天发生的小事。'),
            (('person',),'人物照片','最想留下哪次相遇或合照？你可以自己讲，不需要识别人物。'),
            (('home','object','study_work'),'日常的小事','有没有一个普通瞬间，回头看才觉得值得留下？')]
    for kinds,title,question in themes:
        if len(result)>=5:break
        candidates=[a for a in available if a['id'] not in used and any(k in smart.visual_labels(a) for k in kinds)]
        if len(candidates)>=3:add('visual',title,question,candidates,min(6,len(candidates)))
    # Unknown dates are still precious. These are invitations, not claims
    # that all suggested pictures depict a shared event.
    questions=['有没有一张照片让你特别想讲它背后的故事？可以勾一张或多张相关照片。',
               '除了大事，有没有哪件不起眼的小事，过后想想其实很开心？',
               '还有什么你不想漏掉的记忆？没有也可以跳过。']
    for question in questions:
        if len(result)>=6:break
        remainder=[a for a in available if a['id'] not in used]
        if not remainder:break
        # A smaller invitation keeps room for a second story, including
        # albums with only eight undated photos.
        count=min(8,len(remainder)) if len(remainder)<8 else min(8,(len(remainder)+1)//2)
        add('open','其他照片 · 自由回忆',question,remainder,count)
    result.append(dict(kind='reflection',title='不局限于照片',question='如果给这段日子留一句话，你会怎么说？它可以是一句玩笑，也可以是一个感慨。',photo_ids=[],all_photo_ids=[],group_size=0))
    if recap.snapshot(root)[0]!=basis:raise ValueError('素材已变化，请重新查看照片')
    return dict(basis=basis,prompts=result,available=len(available))
