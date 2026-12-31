'''Metadata-assisted thematic allocation. Never invent dates, places or people.'''
import math
import re

KEYWORDS = {
 4: ('travel','trip','airport','train','flight','city','旅行','旅游','机场','车站','火车','出发','徒步','爬山','景区','海边','古城','酒店'),
 5: ('flower','sunset','sunrise','weather','season','landscape','scenery','风景','花','日出','日落','天空','雨','雪','海','春','夏','秋','冬'),
 6: ('friend','friends','group','family','team','朋友','合照','同学','室友','家人','队友','聚餐','合影'),
 7: ('contrast','before','after','vs','反差','对比','上班','健身','实验室','运动','打扮','面膜'),
 8: ('food','meal','restaurant','cafe','coffee','dessert','cooking','lunch','dinner','早餐','午餐','晚餐','美食','咖啡','蛋糕','餐厅','面馆','火锅','小吃','吃饭','蛋挞'),
 9: ('graduation','milestone','first','achievement','study','毕业','通关','第一次','新技能','成长','开学','获奖','学会','答辩')
}
def month(asset):
 value=str(asset.get('date') or '')
 m=re.match(r'^\d{4}[-:](\d{2})(?:[-:]|$)',value)
 return int(m.group(1)) if m and 1<=int(m.group(1))<=12 else None

def text_evidence(asset):
 tags=asset.get('tags') or []
 if isinstance(tags,str): tags=re.split(r'[,，;；|]',tags)
 # Filename is weak evidence, captions/tags are user-supplied.
 return ' '.join([str(asset.get('caption') or ''),*map(str,tags),
                  str(asset.get('event') or ''),str(asset.get('city') or ''),
                  str(asset.get('file') or '')]).casefold()

VISUAL_WEIGHT={
 1:{'person':2,'milestone':3,'food':2,'city':2,'nature':2},
 2:{'home':9,'study_work':9,'object':6,'animal':8,'food':4},
 3:{'activity':9,'milestone':5,'person':4,'city':2},
 4:{'city':12,'nature':3},
 5:{'nature':12,'city':2,'animal':2},
 6:{'person':12,'milestone':3,'activity':3},
 7:{'object':9,'home':7,'animal':10,'activity':4,'study_work':4},
 8:{'food':14},
 9:{'milestone':12,'study_work':10,'activity':4}}
def visual_labels(asset):
 a=asset.get('visual_annotation') or {}
 if a.get('confidence',0)<.60:return []
 return [x for x in a.get('labels',[]) if x!='unknown']
def visual_evidence(asset,page):
 return max((VISUAL_WEIGHT.get(page,{}).get(x,0) for x in visual_labels(asset)),default=0)
def theme_match(asset,page):
 return visual_evidence(asset,page)>0

def score(asset,page):
 text=text_evidence(asset)
 m=month(asset)
 known=bool(str(asset.get('caption') or '').strip() or asset.get('tags') or asset.get('event') or asset.get('city'))
 result=float(visual_evidence(asset,page))
 if page==1:
  result += min(3,max(0,asset.get('priority',0)/20))+(2 if asset.get('people') else 0)
 if page==2 and m is not None: result+=4 if m<=6 else -3
 if page==3 and m is not None: result+=4 if m>6 else -3
 if page in KEYWORDS:
  hits=sum(1 for word in KEYWORDS[page] if word in text)
  result+=min(9.,hits*(3.5 if known else 1.8))
 if page==4 and asset.get('city'): result+=5
 if page==6 and asset.get('people'): result+=7
 return result

def hero_rank(a):
 ratio=max(.001,int(a['width'])/max(1,int(a['height'])))
 quality=min(3.,math.log2(max(1,min(a['width'],a['height']))/180+1))
 # Explicit priority and people trump aesthetic heuristics.
 signal=float((a.get('visual') or {}).get('quality_hint',.5))
 return (int(a.get('priority') or 0),(2 if a.get('people') else 1 if 'person' in visual_labels(a) else 0),quality+.35*signal,-abs(math.log(ratio/1.45)),a['id'])

def allocate(assets):
 used=set(); buckets=[[] for _ in range(9)]
 eligible=[]
 # Keep best version of a near duplicate, respecting explicit locks/exclusions.
 for a in sorted(assets,key=lambda a:(not bool(a.get('page')),-int(a.get('priority') or 0),not bool(a.get('people')),a['id'])):
  if a.get('exclude') or a['group'] in used: continue
  lock=int(a.get('page') or 0)
  if not 0<=lock<=9: raise ValueError('invalid page lock '+a['id'])
  used.add(a['group']); eligible.append(a)
  if lock: buckets[lock-1].append(a)
 free=[a for a in eligible if not a.get('page')]
 # With enough material, reserve a representative cover portrait plus
 # one image each of other available visual themes. Explicit locks win.
 if len(eligible)>=27:
  def cover_match(a,kind):
   return (kind=='person' and a.get('people')) or kind in visual_labels(a)
  for kind in ('person','milestone','city','activity'):
   if any(cover_match(a,kind) for a in buckets[0]):continue
   candidates=[a for a in free if cover_match(a,kind)]
   if candidates and len(free)>sum(not b for b in buckets):
    best=max(candidates,key=hero_rank);buckets[0].append(best);free.remove(best)
 # Assign strongest thematic signals first, leaving at least one asset per page
 # if possible. Soft load balancing prevents a single theme swallowing everything.
 mean=len(eligible)/9
 capacity=max(2,math.ceil(mean*1.24))
 ranked={}
 for a in free:
  scores=[score(a,p) for p in range(1,10)]
  ranked[a['id']]=scores
 free.sort(key=lambda a:(-(max(ranked[a['id']])-sorted(ranked[a['id']])[-2]),
                         -max(ranked[a['id']]),a['id']))
 for i,a in enumerate(free):
  empty=[p for p in range(9) if not buckets[p]]
  candidates=[p for p in range(9) if len(buckets[p])<capacity] or list(range(9))
  if len(free)-i<=len(empty) and empty: candidates=empty
  v=ranked[a['id']]
  p=max(candidates,key=lambda p:(v[p]-3.2*len(buckets[p])/max(1,mean),-len(buckets[p]),-p))
  buckets[p].append(a)
 # Choose one lead of each page independently, even if chronology moves it.
 for index,b in enumerate(buckets):
  b.sort(key=hero_rank,reverse=True)
 return buckets
