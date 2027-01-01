"""Source-grounded memory discoveries: turn actual photos into story prompts.

All claims are based on the selected unique photos, explicit notes, validated
dates or approved visual labels. No invented feelings, places or life counts.
"""
import argparse
from collections import Counter,defaultdict
import copy
import json
from pathlib import Path
import re
import nine
import review
import story
import smart

VOICES={'playful':'轻松有梗','warm':'温柔有共鸣','plain':'清爽纪实'}
LABELS={'food':'美食','nature':'自然风景','city':'城市','person':'人物','activity':'活动',
        'study_work':'学习工作','milestone':'阶段事件','animal':'动物','home':'家居','object':'生活物件'}
SEASONS=('春','夏','秋','冬')
MONTH_SEASON={12:'冬',1:'冬',2:'冬',3:'春',4:'春',5:'春',6:'夏',7:'夏',8:'夏',9:'秋',10:'秋',11:'秋'}
OPPOSITES=[('study_work','activity'),('study_work','nature'),('study_work','food'),('home','city'),('person','nature')]
FOCUSES={'balanced':'平衡回顾','friends':'珍惜人与关系','explore':'探索世界','growth':'成长与新体验','daily':'好好过日子'}
FOCUS_ORDER={'friends':['friendship','quote','contrast'],'explore':['places','seasons','first'],'growth':['first','contrast','quote'],'daily':['reward','food','quote','color']}
ROLES={'friendship':'朋友与相聚','archive':'这一年的记录','places':'地点发现','seasons':'四季发现','month':'月份记录',
       'first':'第一次','contrast':'反差故事','quote':'照片原话','food':'好好吃饭','color':'色彩记录','reward':'奖励自己'}


def source_fingerprint(pages,assets):
    """Bind to selected evidence rather than decoration or page title."""
    byid={a['id']:a for a in assets} if isinstance(assets,list) else assets
    evidence=[]
    for i,p in enumerate(pages,1):
        for s in p['slots']:
            a=byid[s['id']]
            evidence.append(dict(page=i,id=a['id'],hash=a['hash'],group=a['group'],date=story.valid_date(a),date_month=story.valid_month(a),
                date_source=a.get('date_source'),city=a.get('city'),event=a.get('event'),tags=story.tags(a),
                caption=a.get('caption'),slot_caption=s.get('caption'),labels=smart.visual_labels(a),
                people=bool(a.get('people')),tone=(a.get('visual') or {}).get('tone'),exclude=bool(a.get('exclude'))))
    return nine.digest(json.dumps(evidence,ensure_ascii=False,sort_keys=True).encode())


def audible(text):
    s=re.sub(r'\s+',' ',story.clean(text))
    if not s or re.fullmatch(r'[\d\s年月日./:\-]+',s):return ''
    return s


def clip(s,n=36):
    return story.short(re.sub(r'\s+',' ',story.clean(s)),n)


def choose_title(voice,a,b,c):
    return {'playful':a,'warm':b,'plain':c}[voice]


def build(project,voice='playful',hemisphere='north',focus='balanced', *, snapshot=None):
    if voice not in VOICES:raise ValueError('未知文案风格')
    if hemisphere not in ('north','south'):raise ValueError('季节选项无效')
    if focus not in FOCUSES:raise ValueError('未知回顾角度')
    assets,pages,basis=story.state(project) if snapshot is None else snapshot
    brief=story.build_brief(project,snapshot=snapshot)
    if brief['basis']!=basis:raise ValueError('草稿已变化')
    byid={a['id']:a for a in assets}
    selected=[];loc={};captions={}
    for i,p in enumerate(pages,1):
        for s in p['slots']:
            key=s['id'];selected.append(key);loc[key]=i
            captions[key]=audible(s.get('caption')) or audible(byid[key].get('caption'))
    bound=source_fingerprint(pages,assets);cards=[]
    def add(kind,title,subtitle,ids,preferred,detail,scope='本册已选照片'):
        ids=list(dict.fromkeys(ids))
        if not ids or not title or not subtitle:return
        if len(title)>24 or len(subtitle)>65:raise ValueError('internal card text length')
        counts=Counter(loc[id] for id in ids)
        # Select the page showing most supporting pictures; global cover
        # summary always belongs to page 1. Evidence may span other pages.
        target=preferred if kind=='archive' else max(counts,key=lambda i:(counts[i],i==preferred,-i))
        card_id=kind+'-'+nine.digest(json.dumps([title,subtitle,sorted(ids)],ensure_ascii=False).encode())[:12]
        cards.append(dict(id=card_id,kind=kind,label=ROLES[kind],title=title,subtitle=subtitle,
             target_page=target,local_evidence=counts.get(target,0),evidence_ids=ids,
             scope=scope,detail=detail))
    dates=[(key,story.valid_month(byid[key])) for key in selected if story.valid_month(byid[key])]
    years=sorted({v[:4] for _,v in dates});year=years[0] if len(years)==1 else None
    title=choose_title(voice,'原来生活这么丰富','原来这些日子值得留下','相册记录')
    if year:title=choose_title(voice,'原来这一年这么丰富','这一年，值得好好记住','年度相册记录')
    add('archive',title,f'{len(selected)}张照片，九种打开方式',selected,1,
        f'本册选用{len(selected)}张不重复的照片；不是相册全部照片或人生经历数量。')
    cities=brief['cities']
    if cities:
        vals=[x['value'] for x in cities]
        listing='、'.join(vals)
        sub=f'记录了{len(vals)}个地点：'+clip(listing,40)
        add('places',choose_title(voice,'坐标持续解锁中','把走过的地方留下','地点记录'),sub,
            [id for x in cities for id in x['photo_ids']],4,
            f'{len(vals)}个不同的用户填写地点：{listing}。仅统计已填写地点，不推断完整旅行次数或里程。','明确填写地点的照片')
    # Calendar seasons use an explicit hemisphere convention. Activities
    # are from notes/events, or approved *image* categories if no notes.
    season_map={m:(SEASONS[(SEASONS.index(s)+2)%4] if hemisphere=='south' else s) for m,s in MONTH_SEASON.items()}
    season_rows={s:[] for s in SEASONS}
    for key,v in dates:season_rows[season_map[int(v[5:7])]].append(key)
    seasonal=[]
    for s,ids in season_rows.items():
        if not ids:
            seasonal.append(dict(season=s,photo_count=0,events=[],cities=[],categories=[],evidence_ids=[],text='未记录'))
            continue
        events=story.groups([byid[k] for k in ids],lambda a:[story.clean(a.get('event'))])
        places=story.groups([byid[k] for k in ids],lambda a:[story.clean(a.get('city'))])
        cats=story.groups([byid[k] for k in ids],smart.visual_labels)
        words=[x['value'] for x in events]
        if not words:words=[LABELS.get(x['value'],x['value'])+'照' for x in cats[:2]]
        text=clip(words[0],7) if words else f'{len(ids)}张照片'
        seasonal.append(dict(season=s,photo_count=len(ids),events=events,cities=places,categories=cats,
                             evidence_ids=ids,text=text))
    if dates:
        n=sum(bool(x['photo_count']) for x in seasonal)
        detail='\n'.join(f'{r["season"]}：{r["photo_count"]}张；'+('、'.join(e['value'] for e in r['events'][:4]) or '、'.join(LABELS.get(c['value'],c['value'])+'画面' for c in r['categories'][:3]) or '暂无活动说明') for r in seasonal)
        if len(years)>1:detail='相册跨年，按月份汇总而非单个自然年。\n'+detail
        sub='  '.join(f'{r["season"]}·{r["text"]}' for r in seasonal)
        add('seasons',choose_title(voice,'春夏秋冬，生活在加载',('四季，都有画面' if n==4 else '季节留下的几页'),'四季照片记录'),
            clip(sub,58),[k for k,_ in dates],5,
            ('北半球' if hemisphere=='north' else '南半球')+'气象季节（按月份），不是天气识别。未记录不等于没经历。\n'+detail,
            '有有效月份的已选照片')
        months=brief['months'];tops=brief['most_photographed_months']
        if len(tops)==1:
            top=tops[0]
            add('month',choose_title(voice,'这个月快门按得最多','这个月，镜头里有不少故事','照片最多的月份'),
                f'{top["value"]} · {top["photo_count"]}张'+('有月份记录的照片' if brief['totals'].get('month_only') else '有日期照片'),top['photo_ids'],2,
                '仅统计本册有效月份，照片最多不意味着最开心、最忙或最难忘。','有有效月份的已选照片')
        elif len(tops)<=3 and tops:
            add('month',choose_title(voice,'这几个月并列出镜王','镜头记录的几个高峰','并列照片最多月份'),
                clip('、'.join(x['value'] for x in tops)+f' · 各{tops[0]["photo_count"]}张',48),
                [k for x in tops for k in x['photo_ids']],2,'并列如实展示，不推断情绪。','有有效月份的已选照片')
        else:
            add('month',choose_title(voice,'日历上留下了好多回忆','时间总有一些留下来的瞬间','有日期的月份'),
                f'{len(months)}个有照片记录的年月 · {len(dates)}张', [k for k,_ in dates],2,
                '按已确认或元数据日期统计，不补造缺失月份。','有有效月份的已选照片')
    for first in brief['first_experience_labels'][:2]:
        add('first',choose_title(voice,'新体验，解锁成功','第一次，值得记住','首次体验记录'),
            clip(first['value'].removeprefix('first:').strip(),45),first['photo_ids'],9,
            '直接来自本人填写的首次标签或事件，不把照片数当作经历数。','明确标记首次的照片')
    # Pair actual user words, not imagined personality or feelings.
    bymonth=defaultdict(list)
    for key,v in dates:
        if captions[key]:bymonth[v[:7]].append(key)
    pairs=[]
    for month,ids in bymonth.items():
        for a,b in OPPOSITES:
            left=[k for k in ids if a in smart.visual_labels(byid[k])]
            right=[k for k in ids if b in smart.visual_labels(byid[k])]
            for k in left:
                other=next((j for j in right if j!=k and captions[j]!=captions[k]),None)
                if other:
                    pairs.append((month,k,other,a,b));break
            if pairs and pairs[-1][0]==month:break
    if pairs:
        month,k,j,a,b=pairs[0]
        add('contrast',choose_title(voice,'同一个月，两种打开方式','日子从来不只有一面','同月不同画面'),
            clip(captions[k],24)+' / '+clip(captions[j],24),[k,j],7,
            f'{month}两张不同照片，已审核类别分别为{LABELS[a]}、{LABELS[b]}。用户原话：{captions[k]}；{captions[j]}。不推断人物身份或生活状态。','同月且具有已审核类别及说明的照片')
    reward=[k for k in selected if any(x.startswith(('奖励自己','给自己','自我奖励','reward:')) for x in story.tags(byid[k])+[story.clean(byid[k].get('event'))])]
    if reward:
        k=reward[0];a=byid[k]
        sub=captions[k] or story.clean(a.get('event')) or next(x for x in story.tags(a) if x.startswith(('奖励自己','给自己','自我奖励','reward:')))
        add('reward',choose_title(voice,'爱你老己，记得多疼自己','把给自己的好也记下来','自我奖励记录'),
            clip(sub,45),reward,8,'仅使用明确的奖励自己标签或说明。不从物件照片推断购买。','明确标记奖励的照片')
    friends=[]
    for k in selected:
        a=byid[k]
        user_text=' '.join(story.tags(a)+[story.clean(a.get('event')),captions[k]])
        if any(word in user_text.casefold() for word in ('朋友','同学','室友','好友','搭子','家人','合照','合影','friends','friend','family')):
            friends.append(k)
    if friends:
        k=next((k for k in friends if captions[k]),friends[0])
        sub=captions[k] or f'{len(friends)}张带人物相聚说明的照片'
        add('friendship',choose_title(voice,'友情出演与相聚','有些相遇，值得留在相册','相聚记录'),
            clip(sub,48),friends,6,
            '来自本人填写的朋友、家人、合照等说明；不统计人数，不自动推断关系或感情。','明确的人物或相聚文字')
    foods=next((x for x in brief['approved_visual_categories'] if x['value']=='food'),None)
    if foods:
        add('food',choose_title(voice,'吃得挺好呀','餐桌上的记忆','美食画面记录'),
            f'相册里有{foods["photo_count"]}张已确认的美食照片',foods['photo_ids'],8,
            '这是图片类别的照片数，不是实际吃饭次数。','经确认的美食类别')
    colors=brief['colors']
    if len(colors)>=2:
        add('color',choose_title(voice,'这一年不止一种颜色' if year else '生活不止一种颜色','生活有许多颜色','相册色彩'),
            '照片色彩：'+' · '.join(x['value'] for x in colors[:3]),
            [k for x in colors[:3] for k in x['photo_ids']],5,
            '以已选照片的像素色彩为线索；不是用户的心情或性格。','照片主色像素统计')
    chosen=[k for k in selected if captions[k] and len(captions[k])>=4]
    chosen.sort(key=lambda k:(-int(byid[k].get('priority') or 0),not bool(byid[k].get('people')),loc[k]))
    if chosen:
        k=chosen[0]
        add('quote',choose_title(voice,'这句原话也值得留下','那句随手写下的话','照片说明摘录'),
            clip(captions[k],55),[k],loc[k],
            '来自用户自己的照片说明：'+captions[k]+'。仅提取原话，不替用户补写感受。','用户提供的原话')
    # Personal priority is a choice by the user, never an inferred value.
    priority=FOCUS_ORDER.get(focus,[])
    if priority:cards.sort(key=lambda c: (0 if c['kind']=='archive' else 1,
          priority.index(c['kind']) if c['kind'] in priority else len(priority)+1))
    return dict(format='ying-discoveries-1',basis=basis,source_basis=bound,voice=voice,hemisphere=hemisphere,focus=focus,
        counts=brief['totals'],years=years,seasons=seasonal,cards=cards,
        reminder='故事来自你的照片和文字。没有证据的经历与情绪留给你自己描述。')


def preview(project,card_id,voice='playful',hemisphere='north',focus='balanced'):
    report=build(project,voice,hemisphere,focus)
    card=next((c for c in report['cards'] if c['id']==card_id),None)
    if card is None:raise ValueError('发现已变化，请刷新')
    assets,pages,basis=story.state(project)
    if basis!=report['basis']:raise ValueError('草稿已变化，请刷新')
    n=card['target_page'];p=copy.deepcopy(pages[n-1]);p.update(title=card['title'],subtitle=card['subtitle'])
    p['insight']=dict(id=card_id,source_basis=report['source_basis'],title=card['title'],subtitle=card['subtitle'],
                      evidence_ids=card['evidence_ids'],voice=voice,hemisphere=hemisphere,focus=focus)
    im,q=nine.poster(Path(project),p,n,{a['id']:a for a in assets})
    if story.state(project)[2]!=basis:raise ValueError('草稿已变化')
    return dict(format='ying-discovery-apply-1',basis=basis,card=card,voice=voice,hemisphere=hemisphere,focus=focus,
                image_sha=nine.digest(im.tobytes())),im,p


def apply(project,manifest):
    root=Path(project);assets,pages,basis=story.state(root)
    if manifest.get('format')!='ying-discovery-apply-1' or manifest.get('basis')!=basis:
        raise ValueError('草稿已变化，请重新查看年度发现')
    expected,_,p=preview(root,manifest['card']['id'],manifest['voice'],manifest['hemisphere'],manifest.get('focus','balanced'))
    if expected!=manifest:raise ValueError('预览与证据不一致')
    n=manifest['card']['target_page']-1
    if story.state(root)[2]!=basis:raise ValueError('草稿已变化')
    target=root/'board_plan.json';raw=target.read_bytes()
    saved=root/('draft-'+nine.digest(raw)[:16]+'.json')
    if not saved.exists():saved.write_bytes(raw)
    pages[n]=p;review._atomic(target,pages)
    return pages,n


def validate_active(project,pages,assets):
    active=[(i+1,p,p['insight']) for i,p in enumerate(pages) if p.get('insight')]
    if not active:return
    basis=source_fingerprint(pages,assets);cache={}
    for i,p,claim in active:
        if (p.get('title'),p.get('subtitle'))!=(claim.get('title'),claim.get('subtitle')):
            raise ValueError(f'第{i}页已手动修改发现文案，请重新确认或解除绑定。')
        if claim.get('source_basis')==basis:continue
        settings=(claim.get('voice','playful'),claim.get('hemisphere','north'),claim.get('focus','balanced'))
        if settings not in cache:
            rows=list(assets.values()) if isinstance(assets,dict) else assets
            cache[settings]=build(project,*settings,snapshot=(rows,pages,basis))['cards']
        # Unrelated edits do not force re-approval if the exact claim and
        # evidence set still exist. This is especially useful for counts.
        found=next((c for c in cache[settings] if c['id']==claim.get('id')
            and c['title']==claim['title'] and c['subtitle']==claim['subtitle']),None)
        if found and any(s['id'] in found['evidence_ids'] for s in p['slots']):continue
        raise ValueError(f'第{i}页的年度发现证据已变化；请重新应用发现或手动编辑文案后解除绑定。')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    for cmd in ('report','preview'):
        a=sub.add_parser(cmd);a.add_argument('project')
        if cmd=='preview':a.add_argument('card')
        a.add_argument('output');a.add_argument('--voice',choices=VOICES,default='playful')
        a.add_argument('--hemisphere',choices=['north','south'],default='north')
        a.add_argument('--focus',choices=FOCUSES,default='balanced')
    a=sub.add_parser('apply');a.add_argument('project');a.add_argument('manifest');a.add_argument('--approved',action='store_true',required=True)
    args=parser.parse_args()
    if args.cmd=='report':
        path=Path(args.output)
        with path.open('x',encoding='utf8') as f:json.dump(build(args.project,args.voice,args.hemisphere,args.focus),f,ensure_ascii=False,indent=2)
    elif args.cmd=='preview':
        m,im,_=preview(args.project,args.card,args.voice,args.hemisphere,args.focus);out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
        im.save(out/'preview.png');nine.save(out/'discovery.json',m)
    else:pages,i=apply(args.project,nine.read(Path(args.manifest)));print('已应用到第',i+1,'页')


if __name__=='__main__':main()
