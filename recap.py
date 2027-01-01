"""User-told stories into flexible, local photo keepsakes.

This is an independent output path. Existing nine-page projects, captions,
cropping, privacy masks, originals, and old exports are never overwritten.
Dates help find candidates; only user-confirmed links or matching owner notes associate stories.
"""
import argparse
from collections import Counter
import copy
from datetime import date
from calendar import monthrange
import json
import math
from pathlib import Path
import re
import shutil
from uuid import uuid4

from PIL import Image
import album
import date_info
import editorial
import nine
import smart
import story
import visual_qa


SCOPES={'year':'年度回忆','quarter':'季度手记','month':'这个月的回忆','trip':'旅行手记','free':'这段日子'}
LOOKS={'auto':'按故事选择','playful':'活泼丰富','warm':'温暖手账','clean':'清爽画册'}
PACK_STYLE={'scrapbook':0,'cinema':2,'airmail':3,'pop':4,'minimal':1,
            'memory_wall':5,'quest_log':8,'menu':7,'season_album':4}
FALLBACK={
 'auto':['scrapbook','airmail','memory_wall','pop','cinema','menu','season_album','minimal','quest_log'],
 'playful':['pop','scrapbook','memory_wall','airmail','menu','quest_log','season_album','cinema','minimal'],
 'warm':['scrapbook','memory_wall','season_album','minimal','airmail','menu','cinema','pop','quest_log'],
 'clean':['minimal','airmail','season_album','memory_wall','scrapbook','cinema','menu','pop','quest_log'],
}
DESIGN_WORDS=[
 ('memory_wall',('朋友','家人','同学','室友','合照','合影','相聚','搭子','分别','friends','family')),
 ('airmail',('旅行','旅游','出发','城市','世界','风景','散步','走走','机场','火车','海边','山','trip','travel')),
 ('menu',('美食','吃饭','吃得','吃喝','餐厅','咖啡','火锅','觅食','小吃','food','咖啡')),
 ('quest_log',('第一次','毕业','成长','工作','学会','入学','通关','答辩','first')),
 ('season_album',('春天','夏天','秋天','冬天','四季','赏花','season')),
 ('pop',('反差','运动','耍','热烈','色彩','活力')),
]


def normalize_input(raw):
    scope=raw.get('scope','year');look=raw.get('look','auto')
    if scope not in SCOPES or look not in LOOKS:raise ValueError('请选择有效的故事范围和视觉方向')
    count=raw.get('count','auto')
    if count!='auto' and (type(count)!=int or not 1<=count<=24):raise ValueError('张数为自动或 1–24')
    out=dict(scope=scope,look=look,count=count)
    for key in ('period_start','period_end'):
        value=str(raw.get(key,'')).strip()
        if value:_bound(value,key=='period_end')
        out[key]=value
    if out['period_start'] or out['period_end']:
        lower=_bound(out['period_start'] or out['period_end'],False)
        upper=_bound(out['period_end'] or out['period_start'],True)
        if lower>upper:raise ValueError('回顾时间范围的开始晚于结束')
    include=raw.get('include_undated',True)
    if type(include)!=bool:raise ValueError('未知时间照片选项无效')
    out['include_undated']=include
    for key in ('title','timeline','highlights','reflection'):
        value=raw.get(key,'')
        if not isinstance(value,str) or len(value)>12000:raise ValueError('每个故事输入框最多12000字')
        out[key]=value
    memories=raw.get('memories',[])
    if not isinstance(memories,list) or len(memories)>24:raise ValueError('最多记录24段照片回忆')
    out['memories']=[];linked=set()
    for item in memories:
        if not isinstance(item,dict):raise ValueError('回忆记录格式无效')
        title=item.get('title','');text=item.get('text','');ids=item.get('photo_ids',[])
        if not isinstance(title,str) or len(title)>120 or not isinstance(text,str) or not text.strip() or len(text)>12000:
            raise ValueError('请填写自己的回忆文字（最多12000字）')
        if not isinstance(ids,list) or any(not isinstance(k,str) or not re.fullmatch(r'[0-9]{4,}',k) for k in ids):
            raise ValueError('回忆照片编号无效')
        if len(ids)!=len(set(ids)) or linked.intersection(ids):raise ValueError('同一张照片只能指定给一段回忆')
        linked.update(ids)
        out['memories'].append(dict(title=title,text=text,photo_ids=ids))
    return out


def _bound(raw,end):
    try:
        if re.fullmatch(r'\d{4}-\d{2}',raw):
            y,m=map(int,raw.split('-'))
            return date(y,m,monthrange(y,m)[1] if end else 1)
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}',raw):
            return date.fromisoformat(raw)
    except ValueError:pass
    raise ValueError('回顾时间范围应为 YYYY-MM 或 YYYY-MM-DD')


def _period_filter(rows,raw):
    if not (raw['period_start'] or raw['period_end']):return rows,0,0
    lower=_bound(raw['period_start'] or raw['period_end'],False)
    upper=_bound(raw['period_end'] or raw['period_start'],True)
    kept=[];unknown=0
    for a in rows:
        exact=date_info.valid_date(a);month=date_info.valid_month(a)
        if exact:
            if lower<=date.fromisoformat(exact)<=upper:kept.append(a)
        elif month:
            # Overlapping month only: never turn it into a fabricated day.
            if _bound(month,False)<=upper and _bound(month,True)>=lower:kept.append(a)
        elif raw['include_undated']:
            kept.append(a);unknown+=1
    return kept,len(rows)-len(kept),unknown


def _clean(text):
    return re.sub(r'\s+',' ',text).strip()


def excerpt(text,limit):
    s=_clean(text)
    return s if len(s)<=limit else s[:limit-1]+'…'


def _range(label):
    """Parse only explicit Chinese/ISO period headers. No inferred dates."""
    s=label.strip().replace('—','-').replace('–','-').replace('至','-').replace('到','-')
    s=re.sub(r'月[初中末]$', '月',s)
    chinese={'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,'十一':11,'十二':12}
    s=re.sub(r'(十[一二]?|[一二三四五六七八九])月',lambda m:str(chinese[m[1]])+'月',s)
    if s in ('上半年','下半年'):
        return dict(year=None,start=1 if s=='上半年' else 7,end=6 if s=='上半年' else 12,day=None)
    match=re.fullmatch(r'(?:(\d{4})年)?(\d{1,2})月?(?:\s*-\s*(\d{1,2})月)?(?:\s*(\d{1,2})日)?',s)
    if not match:
        m=re.fullmatch(r'(\d{4})-(\d{2})(?:-(\d{2}))?',s)
        if not m:return None
        y,mn,d=map(lambda v:int(v) if v else None,m.groups());end=mn
    else:
        y,mn,end,d=map(lambda v:int(v) if v else None,match.groups());end=end or mn
        # A bare digit without 月 is not a date.
        if '月' not in s:return None
    if not 1<=mn<=end<=12 or (d and mn!=end):return None
    if d:
        try:date(y or 2000,mn,d)
        except ValueError:return None
    return dict(year=y,start=mn,end=end,day=d)


def timeline_entries(text):
    entries=[]
    # Free narration is accepted, not only a form. Explicit month phrases
    # following a sentence boundary or "then" may be extracted conservatively.
    month=r'(?:\d{4}年)?(?:1[0-2]|[1-9]|十[一二]?|[一二三四五六七八九])月(?:\d{1,2}日|[初中末])?'
    pattern=re.compile(r'(^|[，。；;、]|然后(?:就是)?|接着|后来|到了)\s*('+month+r')')
    def add(raw,label='',period=None,value=None):
        if raw.strip():entries.append(dict(label=label,text=raw.strip() if value is None else value.strip(),raw=raw.strip(),period=period))
    for line in text.splitlines():
        raw=line.strip()
        if not raw:continue
        parts=re.split(r'[：:｜|]',raw,maxsplit=1)
        label=parts[0].strip() if len(parts)==2 else ''
        period=_range(label) if label else None
        if period:
            add(raw,label,period,parts[1]);continue
        markers=list(pattern.finditer(raw))
        if not markers:
            add(raw);continue
        if markers[0].start():add(raw[:markers[0].start()])
        for i,m in enumerate(markers):
            stop=markers[i+1].start() if i+1<len(markers) else len(raw)
            label=m[2];body=raw[m.end():stop].strip(' ，。；;：:｜')
            add(raw[m.start():stop],label,_range(label),body)
    return entries


def _matches(a,period,year):
    m=date_info.valid_month(a)
    expected=period.get('year') or year
    if not expected or not m or int(m[:4])!=expected:return False
    if not period['start']<=int(m[5:7])<=period['end']:return False
    return not period.get('day') or bool(date_info.valid_date(a) and int(date_info.valid_date(a)[8:])==period['day'])


def _note_match(a,entry):
    """Conservative exact matching against user-supplied event/place/tag words.

    Filename, pixels and guessed emotions are never narrative evidence.
    """
    terms=[_clean(str(a.get(k) or '')) for k in ('city','event')]
    tags=a.get('tags') or []
    if isinstance(tags,str):tags=re.split(r'[,，;；|]',tags)
    terms.extend(_clean(str(k)) for k in tags)
    # A whole handwritten caption can be meaningful; avoid matching tiny words.
    cap=_clean(str(a.get('caption') or ''))
    if 4<=len(cap)<=24:terms.append(cap)
    text=entry['text'].casefold()
    good=[t for t in terms if len(t)>=2 and t not in ('日常','照片','活动','记录','旅行','朋友','美食','自己','出去') and t.casefold() in text]
    return max(map(len,good),default=0)


def snapshot(project):
    root=Path(project);a=(root/'assets.json').read_bytes()
    board=root/'board_plan.json';p=board.read_bytes() if board.is_file() else b''
    return nine.digest(a+b'\0'+p),json.loads(a),json.loads(p) if p else None


def _select(assets,board):
    byid={a['id']:a for a in assets};slots={};order=[]
    if board:
        for p in board:
            for slot in p['slots']:
                k=slot['id']
                if k in slots:raise ValueError('原草稿照片重复，请先核对素材')
                slots[k]=slot;order.append(k)
    else:
        order=[a['id'] for a in sorted(assets,key=smart.hero_rank,reverse=True)]
    used=set();hashes=set();selected=[]
    for k in order:
        a=byid[k]
        if a.get('exclude') or a['group'] in used or a['hash'] in hashes:
            if board:raise ValueError('原草稿包含排除或重复照片，请先核对')
            continue
        used.add(a['group']);hashes.add(a['hash']);x=copy.deepcopy(a)
        # Original manual per-photo choices stay attached to the image.
        if k in slots:
            x['caption']=slots[k].get('caption',a.get('caption',''))
            if slots[k].get('frame_style'):x['_recap_frame']=slots[k]['frame_style']
            x['_recap_lead']=bool(slots[k].get('lead'))
        selected.append(x)
    if not selected:raise ValueError('没有可用的独立照片')
    return selected


def _partition(rows,count,assignment,*,story_order=False):
    # Chronological sorting only from actual metadata. File IDs stabilize
    # undated records, which are never assigned invented dates.
    rows=sorted(rows,key=lambda a:(assignment.get(a['id'],10**6) if story_order else 0,date_info.sort_key(a),a['id']))
    n=len(rows);avg=n/count;cap=max(math.ceil(avg),math.ceil(avg*1.5)+1)
    # Dynamic programming: keep related temporal records together if possible,
    # but avoid one overcrowded panel merely to satisfy a narrative boundary.
    dp={(0,0):(0,[])}
    for k in range(1,count+1):
        for end in range(k,min(n,k*cap)+1):
            best=None
            for length in range(1,min(cap,end)+1):
                start=end-length
                prev=dp.get((k-1,start))
                if prev is None:continue
                cost=prev[0]+(length-avg)**2
                if start:
                    a,b=rows[start-1],rows[start]
                    ai,bi=assignment.get(a['id']),assignment.get(b['id'])
                    if ai is not None and ai==bi:cost+=8
                    elif date_info.valid_month(a) and date_info.valid_month(a)==date_info.valid_month(b):cost+=2
                if best is None or cost<best[0]:best=(cost,prev[1]+[(start,end)])
            if best is not None:dp[k,end]=best
    if (count,n) not in dp:raise ValueError('不能形成所选张数的回忆册')
    return [rows[a:b] for a,b in dp[count,n][1]]


def _word_design(text):
    # The owner's heading is usually the chosen topic; incidental prose is weaker.
    t=text.casefold()
    matches=[]
    for pack,words in DESIGN_WORDS:
        for word in words:
            found=re.search(r'(?<![a-z])'+re.escape(word)+r'(?![a-z])',t) if word.isascii() else re.search(re.escape(word),t)
            if found:matches.append((found.start(),-len(word),pack))
    return min(matches)[2] if matches else None


def _design_choice(text,rows,look,used):
    """Select appearance, not facts. Confirmed wording beats a generic album title."""
    pack=_word_design(text)
    if pack:return pack,'story'
    # An owner caption/tag is stronger than an image classifier. Count each
    # photo only once, so one very long caption cannot dominate a whole page.
    votes=Counter()
    for a in rows:
        tags=a.get('tags') or []
        if isinstance(tags,str):tags=[tags]
        description=' '.join(str(x or '') for x in [a.get('event'),a.get('caption'),*tags])
        candidate=_word_design(description)
        if not candidate and a.get('people'):candidate='memory_wall'
        if candidate:votes[candidate]+=1
    if votes:
        pack,n=votes.most_common(1)[0]
        if n*2>=len(rows) and list(votes.values()).count(n)==1:return pack,'photo_notes'
    visual_packs={'food':'menu','person':'memory_wall','city':'airmail','nature':'season_album',
                  'milestone':'quest_log','activity':'cinema'}
    labels=Counter(k for a in rows for k in sorted(set(smart.visual_labels(a))) if k in visual_packs)
    if labels:
        key,n=labels.most_common(1)[0]
        if n>=max(1,(len(rows)+1)//2) and list(labels.values()).count(n)==1:
            return visual_packs[key],'visual'
    return next((k for k in FALLBACK[look] if k not in used),FALLBACK[look][len(used)%9]),'fallback'


def _design(text,rows,look,used):
    return _design_choice(text,rows,look,used)[0]


def _count(n,requested,scope,entries):
    if requested!='auto':
        if requested>n:raise ValueError(f'只有{n}张独立照片，最多可生成{n}张成品')
        return requested
    target=max(1,math.ceil(n/10),min(len(entries),9))
    if scope=='year' and n>=60:target=max(9,target)
    return min(n,24,target)


def _build(project,raw):
    root=Path(project);basis,assets,board=snapshot(root);raw=normalize_input(raw)
    chosen=_select(assets,board);rows,range_excluded,undated_kept=_period_filter(chosen,raw)
    if not rows:raise ValueError('这个时间范围没有可选照片；可更改范围或保留未知时间照片')
    n=len(rows);entries=timeline_entries(raw['timeline']);memory_start=len(entries)
    entries.extend(dict(label=m['title'],text=m['text'],raw=m['text'],period=None,explicit_photo_ids=m['photo_ids']) for m in raw['memories'])
    year_set={int(m[:4]) for a in rows if (m:=date_info.valid_month(a))}
    year=next(iter(year_set)) if len(year_set)==1 else None
    assignment={};match_basis={};date_candidates={}
    eligible_ids={a['id'] for a in rows}
    explicit={key:memory_start+j for j,m in enumerate(raw['memories']) for key in m['photo_ids']}
    missing_memory_ids=sorted(set(explicit)-eligible_ids)
    for a in rows:
        if a['id'] in explicit:
            assignment[a['id']]=explicit[a['id']];match_basis[a['id']]='owner_link';continue
        candidates=[i for i,e in enumerate(entries) if e['period'] and _matches(a,e['period'],year)]
        if candidates:date_candidates[a['id']]=candidates
        notes=[]
        for i,e in enumerate(entries):
            if 'explicit_photo_ids' in e:continue
            # Matching time is useful for narrowing photos, never proof of
            # an event. A known conflicting date also prevents a note match.
            if e['period'] and date_info.valid_month(a) and i not in candidates:continue
            strength=_note_match(a,e)
            if strength:notes.append((strength,-i,i))
        if notes:
            i=max(notes)[2];assignment[a['id']]=i;match_basis[a['id']]='note'
    count=_count(n,raw['count'],raw['scope'],entries)
    matched=[a for a in rows if a['id'] in assignment];others=[a for a in rows if a['id'] not in assignment]
    story_groups=len(set(assignment.values()))
    # Prioritize one recognizable story group per page where capacity allows.
    # Undated/unmatched pictures stay separate rather than silently illustrating
    # a claimed event. When a user explicitly wants fewer pages, merge chapters.
    if raw['count']=='auto' and matched:
        count=min(n,24,max(count,sum(math.ceil(v/10) for v in Counter(assignment.values()).values())+math.ceil(len(others)/10)))
    if matched and others and count>=2:
        cap=max(12,math.ceil(n/count*1.5)+1)
        other_min=min(len(others),max(1,math.ceil(len(others)/cap)))
        matched_pages=max(1,math.ceil(len(matched)/cap),min(story_groups,count-other_min))
        matched_pages=max(1,count-len(others),min(matched_pages,count-1,len(matched)))
        other_pages=count-matched_pages
        if other_pages<1 or other_pages>len(others):raise ValueError('无法安排当前张数，请调整张数')
        buckets=_partition(matched,matched_pages,assignment,story_order=True)+_partition(others,other_pages,assignment)
    else:
        buckets=_partition(rows,count,assignment,story_order=bool(assignment))
    pages=[];details=[];used_packs=[];shown=set()
    # High-level user words are quotes, not descriptions inferred from a photograph.
    highlights=[s.strip() for s in raw['highlights'].splitlines() if s.strip()]
    hi_used=set()
    unlinked=[(i,e) for i,e in enumerate(entries) if not any(v==i for v in assignment.values())]
    for p,bucket in enumerate(buckets,1):
        matches=Counter(assignment[a['id']] for a in bucket if a['id'] in assignment)
        fresh=[k for k,_ in matches.most_common() if k not in shown]
        i=fresh[0] if fresh else next(iter(matches),None)
        linked=[];quote_source='';title='';subtitle='';design_text=''
        if i is not None:
            chosen=[i]+[k for k,_ in matches.most_common() if k!=i and k not in shown][:1]
            selected_entries=[entries[k] for k in chosen]
            design_text=' '.join([selected_entries[0]['label'],selected_entries[0]['text']])
            if len(chosen)==1:
                e=selected_entries[0];label=e['label'] or '记忆'
                title=e['label'] or excerpt(e['text'],18) or label
                subtitle=excerpt(e['text'],54) if p==1 or e['label'] or len(_clean(e['text']))>18 else ''
            else:
                title=' / '.join(e['label'] or '记忆' for e in selected_entries)
                subtitle=' / '.join(excerpt(e['text'],25) for e in selected_entries)
            shown.update(chosen);linked=[a['id'] for a in bucket if assignment.get(a['id']) in chosen]
            if len(chosen)==1 and len(linked)<len(bucket):
                subtitle='主图回忆｜'+excerpt(selected_entries[0]['text'],48)
            quote_source=('本人指定回忆照片与原话' if linked and all(match_basis[k]=='owner_link' for k in linked) else '本人叙述与已有文字说明对应；日期只筛选，不证明照片中的经历')
        elif next(((j,e) for j,e in unlinked if j not in shown),None):
            j,e=next((j,e) for j,e in unlinked if j not in shown);shown.add(j)
            title='相册片段 '+str(p);subtitle='原话（未关联照片）｜'+excerpt(e['raw'],45);quote_source='本人原话单独展示；未确认照片与这个事件有关'
        elif next((j for j in range(len(highlights)) if j not in hi_used),None) is not None:
            j=next(j for j in range(len(highlights)) if j not in hi_used);hi_used.add(j)
            title='相册片段 '+str(p);subtitle='原话（未关联照片）｜'+excerpt(highlights[j],45);quote_source='本人原话单独展示；未自动关联特定照片'
        else:
            # Keep a neutral caption when the user hasn't supplied one.
            months=sorted({m for a in bucket if (m:=date_info.valid_month(a))})
            title='相册片段 '+str(p)
            subtitle=('记录月份：'+'、'.join(months[:4])) if months else f'这一页留下了{len(bucket)}张照片'
        if p==1:
            title=excerpt(raw['title'],32) or (entries[i]['label'] if i is not None else '') or SCOPES[raw['scope']]
            if not quote_source:subtitle=f'{n}张照片 · {count}页回忆'
        footer='「'+excerpt(raw['reflection'],44)+'」' if p==count and raw['reflection'].strip() else ''
        # The user's words guide visual choices; actual captions remain facts.
        # A generic album title / unlinked quote must not disguise the photographed subject.
        # Where several stories share a page, the lead story supplies the design
        # and the actual linked photo supplies the hero, not an unrelated favorite.
        primary=[a for a in bucket if i is not None and assignment.get(a['id'])==i]
        pack,design_basis=_design_choice(design_text,primary or bucket,raw['look'],used_packs)
        used_packs.append(pack)
        st=PACK_STYLE[pack];_,_,bg,ink,accent,label=nine.styles[st]
        lead=max(primary or bucket,key=lambda a:(a.get('priority',0),bool(a.get('_recap_lead')),smart.hero_rank(a)))
        slots=[]
        for a in bucket:
            slot=dict(id=a['id'],caption=_clean(a.get('caption','')),lead=a['id']==lead['id'],swatch=a.get('swatch','#abadad'))
            if a.get('_recap_frame'):slot['frame_style']=a['_recap_frame']
            slots.append(slot)
        page=dict(style=st,title=excerpt(title,35),subtitle=excerpt(subtitle,65),bg='#'+bg,ink='#'+ink,accent='#'+accent,label=label,
                  slots=slots,style_pack=pack)
        if primary:page['story_hero']=lead['id']
        if p==1 and raw['scope']=='year' and year:page['year']=str(year)
        album.configure(page,{a['id']:a for a in bucket})
        if footer:page['footer']=footer
        pages.append(page)
        details.append(dict(page=p,theme=pack,design_basis=design_basis,story_hero=page.get('story_hero'),source=quote_source,matched_photo_ids=linked,
                 matched_timeline_index=i,title=page['title'],subtitle=page['subtitle'],reflection_excerpt=footer,
                 all_matches=sorted(matches),photo_count=len(bucket)))
    return dict(format='ying-recap-draft-1',basis=basis,story=raw,selected=n,range_excluded=range_excluded,undated_kept=undated_kept,source_selected=len(chosen),page_count=count,
        timeline=entries,matched_photo_count=len(assignment),owner_link_count=sum(v=='owner_link' for v in match_basis.values()),missing_memory_ids=missing_memory_ids,match_basis=match_basis,date_candidates=date_candidates,displayed_timeline=sorted(shown),
        unplaced_timeline=[i for i in range(len(entries)) if i not in shown],
        unused_highlights=[i for i in range(len(highlights)) if i not in hi_used],
        details=details),pages,{a['id']:a for a in rows}


def _render_one(root,page,n,assets):
    p=copy.deepcopy(page);shortened=[]
    # Full raw captions and story remain in the project/local manifest. Only
    # display excerpts are shortened when the renderer confirms overflow.
    for attempt in range(30):
        try:
            image,q=nine.poster(root,p,n,assets)
            return image,q,p,shortened
        except ValueError as e:
            msg=str(e)
            if msg.startswith('shorten: '):
                value=msg[len('shorten: '):]
                candidates=[(p,key) for key in ('title','subtitle','footer') if p.get(key)==value]
                candidates.extend((s,'caption') for s in p['slots'] if s['caption']==value)
                if not candidates or len(value)<3:raise
                obj,key=candidates[0];new=excerpt(value,max(2,len(value)*2//3))
                if new==value:raise
                reason='文字过长'
            elif msg.startswith('missing glyph '):
                glyph=msg[len('missing glyph '):]
                if not glyph:raise
                candidates=[(p,key) for key in ('title','subtitle','footer') if glyph in p.get(key,'')]
                candidates.extend((s,'caption') for s in p['slots'] if glyph in s['caption'])
                if not candidates:raise
                obj,key=candidates[0];value=obj[key];new=value.replace(glyph,'')
                if not new.strip() and key=='title':new='回忆手记'
                reason='本机字体缺字'
            else:raise
            obj[key]=new;shortened.append(dict(role=key,original=value,display=new,id=obj.get('id'),reason=reason))
            footer=p.get('footer','');album.configure(p,assets);p['footer']=footer
    raise ValueError('文案过长，无法安全排版；请缩短描述或增加张数。')


def _best_render(root,page,n,assets):
    im,q,p,shortened=_render_one(root,page,n,assets)
    m=visual_qa.metrics(q)
    # When users mark a favorite/person, preserve the deliberate hero. Otherwise
    # prefer an elegant balance of actual photo area and readability.
    important=bool(page.get('story_hero')) or any(assets[s['id']].get('priority') or assets[s['id']].get('people')
                  or assets[s['id']].get('_recap_lead') for s in page['slots'] if s['lead'])
    def rank(metric):
        return (bool(metric['hero_is_largest']) if important else True,
                metric['coverage']+.00025*metric['min_photo_side']+.02*metric['hero_relative'])
    best=rank(m)
    if len(page['slots'])<=7 and (m['coverage']<.62 or not m['hero_is_largest']):
        for mode in ('gallery','hero','mosaic','editorial'):
            if mode=='editorial' and page.get('footer'):continue
            try:
                candidate=copy.deepcopy(page);footer=candidate.get('footer','')
                if mode=='editorial':editorial.compose(candidate,assets)
                elif mode=='mosaic':
                    candidate['sections']=[dict(box=[32,album.TOP,1016,album.END-album.TOP],
                        start=0,count=len(candidate['slots']),title='',note='',paper=album.PAPERS[candidate['style']%6])]
                    candidate['auto_sections']=True;candidate['layout_revision']=2
                    candidate['layout_preference']='auto';album.rebalance(candidate,assets)
                    if footer:candidate['footer']=footer
                else:
                    candidate['layout_preference']=mode
                    album.configure(candidate,assets)
                    if footer:candidate['footer']=footer
                other,r,plan,changed=_render_one(root,candidate,n,assets)
                metric=visual_qa.metrics(r);score=rank(metric)
                # No extra shortening of the user's own words; don't trade a
                # readable image down into a tiny print.
                if len(changed)>len(shortened):continue
                if metric['min_photo_side']<min(120,m['min_photo_side']):continue
                if score>best:
                    best=score;im,q,p,shortened=other,r,plan,changed
            except (ValueError,KeyError,TypeError):continue
    return im,q,p,shortened


def preview(project,raw):
    root=Path(project);draft,pages,assets=_build(root,raw)
    images={};rendered=[];details=[]
    for n,page in enumerate(pages,1):
        try:image,q,p,shortened=_best_render(root,page,n,assets)
        except ValueError as e:raise ValueError(f'第{n}页无法安全排版：{e}；可增加张数或缩短文案。') from e
        images[n]=image;rendered.append(p)
        detail=copy.deepcopy(draft['details'][n-1]);detail.update(title=p['title'],subtitle=p['subtitle'],reflection_excerpt=p.get('footer',''),
            image_sha=nine.digest(image.tobytes()),metrics=visual_qa.metrics(q),display_excerpts=shortened)
        details.append(detail)
    if snapshot(root)[0]!=draft['basis']:raise ValueError('素材已变化，请重新预览')
    draft['details']=details
    draft['small_photo_warning_pages']=[r['page'] for r in details if r['metrics']['min_photo_side']<120]
    selected=[s['id'] for p in rendered for s in p['slots']]
    if len(selected)!=len(set(selected)) or set(selected)!=set(assets):raise ValueError('照片覆盖核验失败')
    draft['pages']=rendered
    return draft,images


def save(project,manifest):
    root=Path(project)
    if snapshot(root)[0]!=manifest['basis']:raise ValueError('素材已变化，请重新预览')
    expected,images=preview(root,manifest['story'])
    if expected!=manifest:raise ValueError('预览与当前结果不一致')
    parent=root/'recaps';parent.mkdir(exist_ok=True)
    if not parent.resolve().is_relative_to(root.resolve()) or parent.is_symlink():raise ValueError('非法回忆册目录')
    existing=sorted(parent.glob('v[0-9][0-9][0-9][0-9]'))
    index=int(existing[-1].name[1:])+1 if existing else 1
    dest=parent/f'v{index:04}';tmp=parent/('.pending-'+uuid4().hex);tmp.mkdir()
    try:
        (tmp/'png').mkdir();records=[]
        for i,im in images.items():
            name=f'{i:02}.png';path=tmp/'png'/name;im.save(path)
            with Image.open(path) as verify:
                verify.load()
                if verify.size!=(1080,1920) or verify.info or nine.digest(verify.tobytes())!=manifest['details'][i-1]['image_sha']:
                    raise ValueError('回忆册成品核验失败')
            records.append(dict(file=name,sha256=nine.digest(path.read_bytes())))
        nine.save(tmp/'private_story.json',manifest)
        nine.save(tmp/'qa.json',dict(page_count=len(records),photo_count=manifest['selected'],size=[1080,1920],files=records))
        if snapshot(root)[0]!=manifest['basis']:raise ValueError('素材已变化')
        tmp.rename(dest)
    except BaseException:
        shutil.rmtree(tmp,ignore_errors=True);raise
    return dest


def prepare(project,source,notes=None):
    root=Path(project);src=Path(source)
    if root.exists():raise ValueError('项目目录必须尚不存在')
    if not src.exists():raise ValueError('照片来源不存在')
    nine.ingest(root,src,Path(notes) if notes else None)
    return root


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project');parser.add_argument('story_json');parser.add_argument('--approved',action='store_true')
    args=parser.parse_args();m,_=preview(args.project,nine.read(Path(args.story_json)))
    if args.approved:print(save(args.project,m))
    else:print(json.dumps(m,ensure_ascii=False,indent=2))
