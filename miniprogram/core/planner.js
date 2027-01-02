/* Portable local planner, adapted from recap.py's explicit story associations.
   No network, invented dates, relationships, scores, or captions. */
const colorways=require('./colorways')
const CROP_SIDES=['left','right','top','bottom']
const validCrop=c=>!!c&&CROP_SIDES.every(k=>Number.isInteger(c[k])&&c[k]>=0&&c[k]<=25)&&Object.keys(c).length===4
const MAX_PHOTOS=120, PER_PAGE=8, DENSE_PER_PAGE=12, MAX_PAGES=24
const SCOPES=['年度','季度','月度','旅行','任意阶段']
const RATIOS={'9:16':[1080,1920],'3:4':[1080,1440]}
const THEMES={
  memory:{label:'友情相片墙',paper:'#fcf1df',ink:'#53362c',accent:'#bb6350',panel:'#eacdb3',font:'serif',words:['朋友','家人','同学','室友','合照','合影','相聚','搭子','分别']},
  travel:{label:'旅行明信片',paper:'#edf4ea',ink:'#244e4b',accent:'#b94b3e',panel:'#cfe4dd',font:'serif',words:['旅行','出发','城市','机场','火车','海边','看海','徒步','风景']},
  food:{label:'觅食小票',paper:'#fff1d7',ink:'#54382b',accent:'#ba492b',panel:'#efc38d',font:'sans-serif',words:['美食','吃饭','咖啡','奶茶','甜点','火锅','餐厅','觅食','小吃','喝茶']},
  milestone:{label:'成长存档',paper:'#173b48',ink:'#fff6d8',accent:'#dce890',panel:'#31556a',font:'sans-serif',words:['第一次','毕业','成长','工作','学会','入学','通关','答辩']},
  season:{label:'四季色卡',paper:'#f5f3e3',ink:'#315447',accent:'#be7759',panel:'#d7e4bd',font:'serif',words:['春天','夏天','秋天','冬天','四季','赏花','花开','日出','落日']},
  scrapbook:{label:'生活手账',paper:'#fff6df',ink:'#473a32',accent:'#ac4a55',panel:'#e8d7f0',font:'sans-serif',words:[]}
}
// These are author-selected prompts, never inferred achievements, mood or rankings.
const HIGHLIGHTS=[
 {key:'',label:'不加关键词',prompt:'这段回忆为什么值得留住？按自己的方式写。'},
 {key:'first',label:'第一次体验',prompt:'第一次做了什么？当时的感受和后来有什么不同？'},
 {key:'favorite',label:'最难忘的事',prompt:'如果只留住一个瞬间，会是哪一个？为什么？'},
 {key:'happy',label:'快乐高光',prompt:'那天是什么让你忍不住笑？'},
 {key:'reward',label:'奖励自己',prompt:'给自己买了什么、去了哪儿、吃了什么？为什么值得？'},
 {key:'turn',label:'转折与反差',prompt:'前后的生活有什么不同？哪一点最出乎意料？'},
 {key:'people',label:'谢谢你们',prompt:'想记住谁的陪伴？一起做过什么具体的小事？'},
 {key:'ordinary',label:'普通日子',prompt:'有什么平凡小事让生活有了滋味？'},
 {key:'explore',label:'探索新地图',prompt:'在哪儿发现了新世界？说一个亲历的画面。'}
]
function highlightLabel(key){return key?(HIGHLIGHTS.find(x=>x.key===key)?.label||''):''}
const validHighlight=key=>HIGHLIGHTS.some(x=>x.key===key)
function highlightSummary(d){
 return HIGHLIGHTS.filter(h=>h.key).map(h=>({key:h.key,label:h.label,count:d.memories.filter(m=>m.highlight===h.key).length})).filter(h=>h.count)
}
const FUTURE_FIELDS=[
 {key:'keep',label:'还想继续',prompt:'什么经历让你觉得值得再来一次？'},
 {key:'wish',label:'想去尝试',prompt:'下一阶段想体验什么？可以是弹性的范围。'},
 {key:'release',label:'允许放下',prompt:'哪些期待可以不再勉强自己？'},
 {key:'first',label:'第一小步',prompt:'下一个具体的小行动是什么？中断也能重新来。'}
]
function initial(){return {v:1,scope:0,ratio:'9:16',count:0,title:'',reflection:'',future:{},futureShare:false,photos:[],memories:[],pending:null}}
function theme(text){
  const hits=[]
  for(const [key,t] of Object.entries(THEMES)) for(const w of t.words){const at=text.indexOf(w);if(at>=0)hits.push({key,at,len:w.length})}
  hits.sort((a,b)=>a.at-b.at||b.len-a.len||a.key.localeCompare(b.key))
  return hits.length?hits[0].key:'scrapbook'
}
// The author can override a text-derived style without changing their story.
const STORY_STYLES=[{key:'auto',label:'自动推荐'},...Object.entries(THEMES).map(([key,t])=>({key,label:t.label}))]
function storyTheme(m){return m.style&&m.style!=='auto'?m.style:theme(clean(m.title)+' '+clean(m.text))}
function setStoryStyle(d,id,style){
 if(!STORY_STYLES.some(x=>x.key===style))throw Error('所选风格不存在')
 const n=clone(d),m=n.memories.find(x=>x.id===id)
 if(!m)throw Error('回忆已不存在')
 if(style==='auto')delete m.style;else m.style=style
 return validate(n)
}
function clean(s){return String(s||'').trim().replace(/\s+/g,' ')}
function pageCapacity(d){return d.dense===true?DENSE_PER_PAGE:PER_PAGE}
function validate(d){
 if(!d||d.v!==1||!SCOPES[d.scope]||!RATIOS[d.ratio]||!Number.isInteger(d.count)||d.count<0||d.count>MAX_PAGES)throw Error('草稿格式不受支持')
 if(d.batchStory!==undefined&&(!d.batchStory||typeof d.batchStory.input!=='string'||!d.batchStory.input.trim()||Array.from(d.batchStory.input).length>8000||typeof d.batchStory.basis!=='string'||d.batchStory.basis.length>50000))throw Error('批量故事草稿无效')
 if(d.demo!==undefined&&typeof d.demo!=='boolean')throw Error('示例草稿标记无效')
 if(d.pageCopyChoices!==undefined&&(!Array.isArray(d.pageCopyChoices)||d.pageCopyChoices.length>48||new Set(d.pageCopyChoices.map(v=>v?.key)).size!==d.pageCopyChoices.length||d.pageCopyChoices.some(v=>!v||typeof v.key!=='string'||v.key.length>3000||typeof v.basis!=='string'||v.basis.length>12000||!v.edits||typeof v.edits!=='object'||Array.isArray(v.edits)||Object.keys(v.edits).length>7||Object.entries(v.edits).some(([k,x])=>!/^title$|^chapter$|^quote$|^refl$|^section:[0-3]$/.test(k)||typeof x!=='string'||Array.from(x).length>120||/[\r\n]/.test(x)))))throw Error('成品文案偏好无效')
 if(d.pageCropChoices!==undefined&&(!Array.isArray(d.pageCropChoices)||d.pageCropChoices.length>120||new Set(d.pageCropChoices.map(v=>JSON.stringify([v?.key,v?.id]))).size!==d.pageCropChoices.length||d.pageCropChoices.some(v=>!v||typeof v.key!=='string'||v.key.length>3000||typeof v.id!=='string'||!v.id||v.id.length>128||!validCrop(v.crop))))throw Error('本页裁剪偏好无效')
 if(d.pageHeroChoices!==undefined&&(!Array.isArray(d.pageHeroChoices)||d.pageHeroChoices.length>48||new Set(d.pageHeroChoices.map(v=>v?.key)).size!==d.pageHeroChoices.length||d.pageHeroChoices.some(v=>!v||typeof v.key!=='string'||v.key.length>3000||typeof v.id!=='string'||!v.id||v.id.length>128)))throw Error('本页主图偏好无效')
 if(d.pagePaletteChoices!==undefined&&(!Array.isArray(d.pagePaletteChoices)||d.pagePaletteChoices.length>48||new Set(d.pagePaletteChoices.map(v=>v?.key)).size!==d.pagePaletteChoices.length||d.pagePaletteChoices.some(v=>!v||typeof v.key!=='string'||v.key.length>3000||!Object.values(colorways).some(cs=>cs.some(c=>c[0]===v.name)))))throw Error('本页配色偏好无效')
 if(d.layoutChoices!==undefined&&(!Array.isArray(d.layoutChoices)||d.layoutChoices.length>48||new Set(d.layoutChoices).size!==d.layoutChoices.length||d.layoutChoices.some(k=>typeof k!=='string'||k.length>3000)))throw Error('构图偏好无效')
 if(d.dense!==undefined&&typeof d.dense!=='boolean')throw Error('密集模式设置无效')
 if(!Array.isArray(d.photos)||!Array.isArray(d.memories)||d.photos.length>MAX_PHOTOS)throw Error('照片数量超出本版范围')
 const ids=new Set(),digest=new Set(),assigned=new Set(),memIds=new Set()
 for(const p of d.photos){if(!p.id||ids.has(p.id)||!p.path||!Number.isFinite(p.width)||!Number.isFinite(p.height)||!(p.width>0&&p.height>0)||!p.hash||digest.has(p.hash))throw Error('照片信息或重复素材异常');if(p.caption!==undefined&&(typeof p.caption!=='string'||Array.from(p.caption).length>24||/[\r\n]/.test(p.caption)))throw Error('图注需为24字以内的单行文字');if(p.groupFocus!==undefined&&typeof p.groupFocus!=='boolean')throw Error('重点图标记无效');ids.add(p.id);digest.add(p.hash)}
 for(const m of d.memories){if(!m.id||memIds.has(m.id)||!clean(m.text)||!Array.isArray(m.photoIds)||!m.photoIds.length)throw Error('请为每段回忆选择照片并填写原话');memIds.add(m.id)
   if(m.highlight!==undefined&&!validHighlight(m.highlight))throw Error('回忆关键词无效')
   if(m.style!==undefined&&!STORY_STYLES.some(x=>x.key===m.style))throw Error('回忆风格无效')
   for(const id of m.photoIds){if(!ids.has(id)||assigned.has(id))throw Error('同一照片只能关联一段回忆');assigned.add(id)}
 }
 if(d.future!==undefined){
  if(!d.future||typeof d.future!=='object'||Array.isArray(d.future)||Object.keys(d.future).some(k=>!FUTURE_FIELDS.some(f=>f.key===k))||Object.values(d.future).some(v=>typeof v!=='string'||Array.from(v).length>32||/[\r\n]/.test(v)))throw Error('下一章每项须为32字以内的单行原话')
 }
 if(d.futureShare!==undefined&&typeof d.futureShare!=='boolean')throw Error('下一章分享选择无效')
 if(d.replaceUndo!==undefined&&d.replaceUndo!==null){
  const u=d.replaceUndo,p=u&&u.previous,current=p&&d.photos.find(x=>x.id===p.id)
  if(!p||!current||current.hash!==u.currentHash||d.photos.some(x=>x.path===p.path)||typeof p.path!=='string'||!p.hash||!Number.isFinite(p.width)||!Number.isFinite(p.height)||p.width<=0||p.height<=0||(p.bytes!==undefined&&(!Number.isFinite(p.bytes)||p.bytes<=0))||(p.caption!==undefined&&(typeof p.caption!=='string'||Array.from(p.caption).length>24||/[\r\n]/.test(p.caption))))throw Error('换图撤销记录无效')
 }
 if(d.pending?.highlight!==undefined&&!validHighlight(d.pending.highlight))throw Error('待编辑关键词无效')
 if(d.pending&&(!Array.isArray(d.pending.selected)||d.pending.selected.some(id=>!ids.has(id))||typeof d.pending.title!=='string'||typeof d.pending.text!=='string'))throw Error('未保存的回忆格式不正确')
 return d
}
function clone(d){return JSON.parse(JSON.stringify(d))}
function setFuture(d,key,value){
 if(!FUTURE_FIELDS.some(f=>f.key===key)||typeof value!=='string')throw Error('下一章字段不正确')
 const n=clone(d);n.future={...(n.future||{}),[key]:value};return validate(n)
}
function setFutureShare(d,enabled){
 if(typeof enabled!=='boolean')throw Error('请选择是否加入海报')
 const n=clone(d);n.futureShare=enabled;return validate(n)
}
function setCaption(d,id,caption){
 const n=clone(d),p=n.photos.find(x=>x.id===id);if(!p)throw Error('照片已不存在')
 if(typeof caption!=='string')throw Error('图注格式错误')
 p.caption=caption.trim();return validate(n)
}
// A reversible, author-controlled group emphasis. No identity inference.
function setGroupFocus(d,ids,enabled){
 if(!Array.isArray(ids)||!ids.length||new Set(ids).size!==ids.length||typeof enabled!=='boolean'||ids.some(id=>!d.photos.some(p=>p.id===id)))throw Error('请重新选择有效照片')
 const n=clone(d),selected=new Set(ids)
 for(const p of n.photos)if(selected.has(p.id)){if(enabled)p.groupFocus=true;else delete p.groupFocus}
 return validate(n)
}
// Explicit numbered batch input is safer than silently matching line positions.
function setCaptionsFromText(d,input){
 const n=clone(d),seen=new Set()
 const lines=String(input||'').split(/\r?\n/).map(s=>s.trim()).filter(Boolean)
 if(!lines.length)throw Error('请先粘贴编号与图注')
 for(const line of lines){
   const m=line.match(/^(\d{1,3})[.、:：\s]+(.+)$/)
   if(!m)throw Error('每行须以当前照片编号开头，例如 1. 海边')
   const index=Number(m[1])-1,c=m[2].trim()
   if(!n.photos[index]||seen.has(index))throw Error('编号不存在或重复：'+m[1])
   if(Array.from(c).length>24)throw Error('第 '+m[1]+' 张图注超过24字')
   const photo=n.photos[index]
   if(photo.caption&&photo.caption!==c)throw Error('第 '+m[1]+' 张已有不同图注，请单张修改；本次未写入')
   seen.add(index);photo.caption=c
 }
 return {draft:validate(n),count:seen.size}
}
// A reorder changes only sequence; it never reassigns captions, originals
// or story associations. Verify an exact permutation before committing.
function moveId(ids,id,to){
 const from=ids.indexOf(id)
 if(from<0||!Number.isInteger(to)||to<0||to>=ids.length)throw Error('所选顺序已失效，请重新选择')
 const next=ids.slice();next.splice(from,1);next.splice(to,0,id);return next
}
function setMemoryOrder(d,ids){
 const n=clone(d),by=new Map(n.memories.map(m=>[m.id,m]))
 if(!Array.isArray(ids)||ids.length!==by.size||new Set(ids).size!==by.size||ids.some(id=>!by.has(id)))throw Error('回忆列表已变动，无法应用旧顺序')
 n.memories=ids.map(id=>by.get(id));return validate(n)
}
function moveMemory(d,id,to){
 return setMemoryOrder(d,moveId(d.memories.map(m=>m.id),id,to))
}
function removePhoto(d,id){
 const n=clone(d);if(n.replaceUndo?.previous.id===id)delete n.replaceUndo;if(n.memories.some(m=>m.photoIds.length===1&&m.photoIds[0]===id))throw Error('这张是某段回忆的唯一照片。请先修改该回忆的关联，避免丢失原话。');n.photos=n.photos.filter(p=>p.id!==id)
 if(n.pending)n.pending.selected=n.pending.selected.filter(k=>k!==id)
 n.memories=n.memories.map(m=>({...m,photoIds:m.photoIds.filter(k=>k!==id)})).filter(m=>m.photoIds.length)
 return validate(n)
}
function upsertMemory(d,m){
 const n=clone(d); const chosen=new Set(m.photoIds)
 if(chosen.size!==m.photoIds.length)throw Error('选图重复')
 // Require explicit removal from old memory instead of silently moving; retain all old wording.
 for(const old of n.memories)if(old.id!==m.id&&old.photoIds.some(x=>chosen.has(x)))throw Error('有照片已关联其他回忆，请先在原回忆中取消')
 const at=n.memories.findIndex(x=>x.id===m.id)
 if(at<0)n.memories.push(clone(m));else{const {style,highlight}=n.memories[at];n.memories[at]=clone(m);if(style!==undefined&&m.style===undefined)n.memories[at].style=style;if(highlight!==undefined&&m.highlight===undefined)n.memories[at].highlight=highlight}
 if(m.highlight==='')delete n.memories[at<0?n.memories.length-1:at].highlight
 return validate(n)
}
// Move only associations, not photo files or the author's text. A story
// must retain at least one photo; never silently discard its last evidence.
function transferPhotos(d,ids,destination){
 const n=clone(d),chosen=new Set(ids),available=new Set(n.photos.map(p=>p.id))
 if(!Array.isArray(ids)||!ids.length||chosen.size!==ids.length||ids.some(id=>!available.has(id)))throw Error('请选择有效且不重复的照片')
 const dest=destination===null?null:n.memories.find(m=>m.id===destination)
 if(destination!==null&&!dest)throw Error('目标回忆已不存在')
 const before=associationSnapshot(n),origin=new Map()
 for(const m of n.memories)for(const id of m.photoIds)origin.set(id,m.id)
 const moved=ids.filter(id=>(origin.get(id)||null)!==destination),moving=new Set(moved)
 if(!moved.length)return {draft:n,moved:0,sources:[]}
 const affected=[]
 for(const m of n.memories){
  if(m.id===destination)continue
  const removed=m.photoIds.filter(id=>moving.has(id)).length
  if(removed===m.photoIds.length)throw Error('「'+(m.title||'一段回忆')+'」至少保留一张照片，不能清空原回忆')
  if(removed){affected.push({name:m.title||'一段回忆',count:removed});m.photoIds=m.photoIds.filter(id=>!moving.has(id))}
 }
 const unlinked=moved.filter(id=>!origin.has(id)).length
 if(unlinked)affected.push({name:'生活碎片',count:unlinked})
 if(dest)dest.photoIds.push(...moved)
 return {draft:validate(n),moved:moved.length,sources:affected,before,after:associationSnapshot(n)}
}
function associationSnapshot(d){return d.memories.map(m=>({id:m.id,photoIds:m.photoIds.slice()}))}
function undoTransfer(d,before,after){
 if(JSON.stringify(associationSnapshot(d))!==JSON.stringify(after))throw Error('回忆关联已变动，不能恢复旧归类')
 const n=clone(d),by=new Map(before.map(m=>[m.id,m.photoIds]))
 if(by.size!==n.memories.length||n.memories.some(m=>!by.has(m.id)))throw Error('回忆已变动，不能恢复旧归类')
 for(const m of n.memories)m.photoIds=by.get(m.id).slice()
 return validate(n)
}
function splitGroups(d){
 const by=new Map(d.photos.map(p=>[p.id,p])); const linked=new Set()
 const groups=d.memories.map(m=>{m.photoIds.forEach(id=>linked.add(id));return {key:m.id,title:clean(m.title)||'值得记住的事',quote:clean(m.text),theme:storyTheme(m),...(m.highlight?{highlight:m.highlight}:{}),photos:m.photoIds.map(id=>by.get(id))}})
 const others=d.photos.filter(p=>!linked.has(p.id))
 if(others.length)groups.push({key:'unlinked',title:'生活碎片',quote:'',theme:'scrapbook',photos:others})
 return groups
}
// Explicit author-provided section labels, not inferred seasons, dates, or feelings.
// A month label is author-supplied. Do not infer timestamps from a caption,
// file metadata, photo colors, or mentions of a month within prose.
function monthLabel(title){
 const m=String(title||'').trim().match(/^(?:(\d{4})年)?(0?[1-9]|1[0-2])月(?=[｜|：:·\s]|$)/)
 return m?{year:m[1]||'',month:Number(m[2]),label:Number(m[2])+'月'}:null
}
// A place must be explicitly named by the author. A route is the order
// of saved memories, not GPS or a claim about distance or flight path.
function placeLabel(title){
 const m=String(title||'').trim().match(/^(?:地点|城市)[｜|：:]\s*([^｜|：:]+?)(?=[｜|：:]|$)/)
 return m&&m[1].trim()?m[1].trim():null
}
function grammar(parts){
 if(parts.some(p=>p.continued))return ''
 const seasons=['春','夏','秋','冬']
 const prefix=(title)=>String(title).match(/^([春夏秋冬])(?:天|季)?(?=[｜|：:·\s]|$)/)?.[1]
 if(parts.length===4&&parts.every((p,i)=>prefix(p.title)===seasons[i]))return 'four-seasons'
 const months=parts.map(p=>monthLabel(p.title))
 if(parts.length>=2&&parts.length<=4&&months.every(Boolean)&&months.every((v,i)=>!i||(v.year===months[0].year&&v.month>months[i-1].month)))return 'month-timeline'
 if(parts.length>=2&&parts.length<=4&&parts.every(p=>placeLabel(p.title)))return 'place-route'
 if(parts.length===2&&/^A面(?=[｜|：:·\s]|$)/i.test(parts[0].title)&&/^B面(?=[｜|：:·\s]|$)/i.test(parts[1].title))return 'contrast-pair'
 return ''
}
function semanticSavings(groups,capacity){
 let saving=0
 for(let i=0;i<groups.length;){
  const four=groups.slice(i,i+4),two=groups.slice(i,i+2)
  if(grammar(four)==='four-seasons'&&four.reduce((n,g)=>n+g.photos.length,0)<=capacity){saving+=3;i+=4}
  else if(grammar(two)==='contrast-pair'&&two.reduce((n,g)=>n+g.photos.length,0)<=capacity){saving++;i+=2}
  else{
   let count=0
   for(let k=Math.min(4,groups.length-i);k>=2;k--){
    const run=groups.slice(i,i+k)
    if(['month-timeline','place-route'].includes(grammar(run))&&run.reduce((n,g)=>n+g.photos.length,0)<=capacity){count=k;break}
   }
   if(count){saving+=count-1;i+=count}else i++
  }
 }
 return saving
}
// Pack adjacent memories into a finite number of pages, with explicit section
// boundaries. No merging of quotes, no inferred dates, no repeated photos.
function compactPlan(groups,count,scope,title,reflection,capacity){
 const flat=groups.flatMap(g=>g.photos.map((p,i)=>({g,p,first:i===0}))),n=flat.length
 const limit=3
 const dp=Array.from({length:count+1},()=>Array(n+1).fill(null))
 dp[0][0]={cost:0,prev:-1}
 function sections(start,end){
   const result=[]
   for(const {g,p,first} of flat.slice(start,end)){
     let last=result[result.length-1]
     if(!last||last.group!==g.key){last={group:g.key,title:g.title+(first?'':' · 续'),quote:first?g.quote:'',...(first&&g.highlight?{highlight:g.highlight}:{}),theme:g.theme,photos:[],continued:!first};result.push(last)}
     last.photos.push(p)
   }
   for(const part of result)part.heroId=(part.photos.find(p=>p.priority)||part.photos[0]).id
   return result
 }
 for(let k=1;k<=count;k++)for(let end=k;end<=Math.min(k*capacity,n);end++){
   for(let start=Math.max(k-1,end-capacity);start<end;start++){
     const prior=dp[k-1][start];if(!prior)continue
     const parts=sections(start,end)
     const split=end<n&&flat[end-1].g.key===flat[end].g.key
     const special=!split?grammar(parts):''
     if(parts.length>limit&&!['four-seasons','month-timeline','place-route'].includes(special))continue
     // Splitting a story is a last resort. Balance use of each page while
     // preferring compact, readable groups and avoiding gratuitous continuations.
     const letters=parts.reduce((sum,p)=>sum+Array.from(p.title+p.quote).length,0)
     const cost=prior.cost+(split?12:0)+.65*(end-start-n/count)**2+3*Math.max(0,parts.length-2)+Math.max(0,letters-140)*.05-(special==='four-seasons'?16:special==='contrast-pair'?6:['month-timeline','place-route'].includes(special)?3*(parts.length-1):0)
     if(!dp[k][end]||cost<dp[k][end].cost)dp[k][end]={cost,prev:start}
   }
 }
 if(!dp[count][n])return null
 const pages=[];let end=n
 for(let k=count;k>0;k--){
   const start=dp[k][end].prev,parts=sections(start,end),photos=parts.flatMap(p=>p.photos)
   const complete=end===n||flat[end-1].g.key!==flat[end].g.key
   const semantic=complete?grammar(parts):''
   pages.unshift({grammar:semantic,theme:semantic==='four-seasons'?'season':semantic==='place-route'?'travel':parts.length===1?parts[0].theme:'scrapbook',group:'compact',title:'',quote:'',photos,heroId:(photos.find(p=>p.priority)||photos[0]).id,sections:parts,refl:''})
   end=start
 }
 pages[0].title=clean(title)||SCOPES[scope]+'回忆'
 pages[0].summary={photos:n,memories:groups.filter(g=>g.key!=='unlinked').length,pages:count}
 pages[pages.length-1].refl=clean(reflection)
 return pages
}
// Stable per-page preference: exact ordered photo identities, story and ratio.
function layoutKey(page,ratio){return JSON.stringify([ratio,page.group,page.theme,page.photos.map(p=>[p.id,p.hash])])}
function setPageLayout(d,page,alternate){
 const key=layoutKey(page,d.ratio),choices=(d.layoutChoices||[]).filter(k=>k!==key)
 const next={...d,layoutChoices:(alternate?choices.concat(key):choices).slice(-48)}
 return validate(next)
}
// The original image is never changed. All edge trims are explicit,
 // integer percentages and bound to the exact page/ratio/source digest.
function cropDefault(){return {left:0,right:0,top:0,bottom:0}}
function pageCropPhotos(page){return !page||page.sections?[]:page.photos.map((p,i)=>({id:p.id,path:p.path,width:p.width,height:p.height,caption:p.caption||'',number:i+1,crop:(page.crops||[]).find(x=>x.id===p.id)?.crop||cropDefault()}))}
function cropRect(width,height,c){
 if(!validCrop(c)||!Number.isFinite(width)||!Number.isFinite(height)||width<=0||height<=0)throw Error('裁剪参数无效')
 const x=width*c.left/100,y=height*c.top/100
 return {x,y,w:width*(100-c.left-c.right)/100,h:height*(100-c.top-c.bottom)/100}
}
function setPageCrop(d,page,id,crop){
 if(!pageCropPhotos(page).some(x=>x.id===id)||!validCrop(crop))throw Error('本页照片或裁剪参数无效')
 const key=layoutKey(page,d.ratio),choices=(d.pageCropChoices||[]).filter(v=>!(v.key===key&&v.id===id))
 const crops=(page.crops||[]).filter(v=>v.id!==id)
 if(CROP_SIDES.some(k=>crop[k])){choices.push({key,id,crop:{...crop}});crops.push({id,crop:{...crop}})}
 const next={...page};delete next.crops;if(crops.length)next.crops=crops
 return {draft:validate({...d,pageCropChoices:choices.slice(-120)}),page:next}
}
// Selecting a hero from the poster never rewrites source stars or reorders photos.
function pageHeroes(page){
 if(!page||page.sections||page.photos.length<2||page.photos.length>8||(page.photos.some(p=>p.groupFocus)&&page.photos.some(p=>!p.groupFocus)))return []
 return page.photos.map((p,i)=>({id:p.id,path:p.path,caption:p.caption||'',number:i+1}))
}
function setPageHero(d,page,id){
 if(!pageHeroes(page).length||(id&&!pageHeroes(page).some(p=>p.id===id)))throw Error('本页不支持该主图')
 const key=layoutKey(page,d.ratio),choices=(d.pageHeroChoices||[]).filter(v=>v.key!==key)
 const next={...page,heroId:page.heroBase||page.heroId}
 delete next.heroChoice;delete next.heroBase
 if(id){choices.push({key,id});next.heroBase=next.heroId;next.heroId=id;next.heroChoice=id}
 return {draft:validate({...d,pageHeroChoices:choices.slice(-48)}),page:next}
}
// Color preferences are deliberately scoped to one ordinary poster.
function pagePalettes(page){
 if(!page||page.sections)return []
 return [{name:'',label:'自动推荐',colors:[]} ,...(colorways[page.theme]||colorways.scrapbook).map(c=>({name:c[0],label:c[0],colors:c.slice(1,5)}))]
}
function setPagePalette(d,page,name){
 if(!pagePalettes(page).some(c=>c.name===name))throw Error('本页不支持该配色')
 const key=layoutKey(page,d.ratio),choices=(d.pagePaletteChoices||[]).filter(v=>v.key!==key)
 const next={...page};delete next.paletteChoice
 if(name){choices.push({key,name});next.paletteChoice=name}
 return {draft:validate({...d,pagePaletteChoices:choices.slice(-48)}),page:next}
}
// Author-approved page copy is an independent, non-destructive edition.
// The original story remains in memories. Bind to exact page membership,
// ratio, grammar and the unedited display source so later story edits cannot
// inherit obsolete overrides. A semantic section's title is structural.
function rawCopyFields(page){
 const fields=[{key:'title',label:'本页主标题',max:36,value:page.title||''}]
 if(!page.sections){
   if(page.chapter)fields.push({key:'chapter',label:'本页小标题',max:36,value:page.chapter})
   fields.push({key:'quote',label:'本页故事文字',max:120,value:page.quote||''})
 }else page.sections.forEach((part,i)=>{
   if(!part.continued)fields.push({key:'section:'+i,label:'「'+part.title+'」的故事文字',max:120,value:part.quote||''})
 })
 fields.push({key:'refl',label:'本页收尾文字（可选）',max:90,value:page.refl||''})
 return fields
}
function rawCopyBasis(page){return JSON.stringify([page.grammar||'',page.sections?.map(s=>[s.group,s.title,!!s.continued])||[],rawCopyFields(page).map(f=>[f.key,f.value])])}
function copyFields(page){
 const baseline=page.copyBase||rawCopyFields(page)
 return baseline.map(f=>({...f,original:f.value,value:f.key.startsWith('section:')?page.sections[Number(f.key.slice(8))].quote||'':page[f.key]||''}))
}
function assignCopy(page,edits){
 const n={...page,...(page.sections?{sections:page.sections.map(s=>({...s}))}:{})}
 for(const [key,value] of Object.entries(edits)){
   if(key.startsWith('section:'))n.sections[Number(key.slice(8))].quote=value
   else n[key]=value
 }
 return n
}
function sourcePage(page){
 if(!page.copyBase)return page
 const n=assignCopy(page,Object.fromEntries(page.copyBase.map(f=>[f.key,f.value])))
 delete n.copyBase;delete n.copyBasis;return n
}
function applyCopyChoice(page,d){
 const entry=(d.pageCopyChoices||[]).find(v=>v.key===layoutKey(page,d.ratio)&&v.basis===rawCopyBasis(page))
 if(!entry)return page
 const base=rawCopyFields(page),by=new Map(base.map(f=>[f.key,f]))
 if(Object.entries(entry.edits).some(([k,v])=>!by.has(k)||Array.from(v).length>by.get(k).max))return page
 return {...assignCopy(page,entry.edits),copyBase:base,copyBasis:entry.basis}
}
function editPageCopy(d,page,fields){
 const old=sourcePage(page),base=rawCopyFields(old),key=layoutKey(old,d.ratio),basis=rawCopyBasis(old)
 if(!Array.isArray(fields)||JSON.stringify(fields.map(f=>f.key))!==JSON.stringify(base.map(f=>f.key)))throw Error('本页文案字段已变化，请重新打开编辑')
 const edits={}
 fields.forEach((f,i)=>{
   if(typeof f.value!=='string')throw Error('文案格式无效')
   const value=f.value.trim(),original=base[i].value
   if(value===original)return
   if(Array.from(value).length>base[i].max||/[\r\n]/.test(value))throw Error(base[i].label+'最多'+base[i].max+'字，且不得换行')
   edits[f.key]=value
 })
 const choices=(d.pageCopyChoices||[]).filter(x=>x.key!==key)
 if(Object.keys(edits).length)choices.push({key,basis,edits})
 const next={...d,pageCopyChoices:choices.slice(-48)}
 return {draft:validate(next),page:applyCopyChoice(old,next)}
}
function verifyPages(pages,d){
 for(const p of pages)if((d.layoutChoices||[]).includes(layoutKey(p,d.ratio))&&!p.sections)p.layoutChoice='alternate'
 for(const p of pages){
   const cropChoices=(d.pageCropChoices||[]).filter(x=>x.key===layoutKey(p,d.ratio)&&pageCropPhotos(p).some(photo=>photo.id===x.id))
   if(cropChoices.length)p.crops=cropChoices.map(({id,crop})=>({id,crop}))
   const hero=(d.pageHeroChoices||[]).find(x=>x.key===layoutKey(p,d.ratio))
   if(hero&&pageHeroes(p).some(x=>x.id===hero.id)){p.heroBase=p.heroId;p.heroId=hero.id;p.heroChoice=hero.id}
   const v=(d.pagePaletteChoices||[]).find(x=>x.key===layoutKey(p,d.ratio))
   if(v&&pagePalettes(p).some(c=>c.name===v.name))p.paletteChoice=v.name
 }
 pages=pages.map(p=>applyCopyChoice(p,d))

 const ids=pages.flatMap(p=>p.photos.map(x=>x.id))
 if(ids.length!==d.photos.length||new Set(ids).size!==ids.length||d.photos.some(p=>!ids.includes(p.id)))throw Error('素材覆盖核验失败')
 if(d.futureShare===true){const items=FUTURE_FIELDS.filter(f=>clean((d.future||{})[f.key])).map(f=>({label:f.label,text:d.future[f.key].trim()}));if(items.length)pages[pages.length-1].future=items}
 return pages
}
function plan(d){
 validate(d);if(!d.photos.length)throw Error('先选择照片')
 const capacity=pageCapacity(d),groups=splitGroups(d), min=groups.reduce((s,g)=>s+Math.ceil(g.photos.length/capacity),0)
 const lower=Math.ceil(d.photos.length/capacity)
 // Nine remains the flagship, not a hard limit that silently drops photos.
 const count=d.count||Math.max(lower,Math.min(min-semanticSavings(groups,capacity),9))
 if(count<lower||count>d.photos.length)throw Error('这批照片适合 '+lower+'–'+Math.min(MAX_PAGES,d.photos.length)+' 张；每张最多 '+capacity+' 张照片，不会删掉素材')
 if(count<min){
   const upper=d.count?count:Math.min(MAX_PAGES,d.photos.length)
   for(let pages=count;pages<=upper;pages++){
     const result=compactPlan(groups,pages,d.scope,d.title,d.reflection,capacity)
     if(result)return verifyPages(result,d)
   }
   throw Error('回忆较多，当前张数无法保留独立的故事区块。请增加成品张数或减少故事分段，不会丢弃原话。')
 }
 const counts=groups.map(g=>Math.ceil(g.photos.length/capacity))
 for(let i=min;i<count;i++){
  const options=groups.map((g,j)=>({j,load:g.photos.length/counts[j]})).filter(x=>groups[x.j].photos.length>counts[x.j]).sort((a,b)=>b.load-a.load||a.j-b.j)
  counts[options[0].j]++
 }
 const pages=[]
 groups.forEach((g,j)=>{
   for(let i=0;i<counts[j];i++){
    const start=Math.round(i*g.photos.length/counts[j]),end=Math.round((i+1)*g.photos.length/counts[j])
    const photos=g.photos.slice(start,end),hero=photos.find(x=>x.priority)||photos[0]
    pages.push({theme:g.theme,group:g.key,title:g.title+(counts[j]>1?' '+(i+1)+'/'+counts[j]:''),quote:g.quote,...(i===0&&g.highlight?{highlight:g.highlight}:{}),photos,heroId:hero.id,refl:''})
   }
 })
 if(clean(d.title)){const first=pages[0];first.chapter=first.title;first.title=clean(d.title)}
 else if(pages[0].group==='unlinked')pages[0].title=SCOPES[d.scope]+'回忆'
 pages[pages.length-1].refl=clean(d.reflection)
 return verifyPages(pages,d)
}
// In automatic dense mode only split the actual failed page. Preserve
// all other planned pages, the sequence, each original quote, and footer.
function splitProblemPage(pages,index){
 const prior=pages[index],old=prior?sourcePage(prior):prior
 if(!old||old.photos.length<2||pages.length>=MAX_PAGES)throw Error('当前页面已无法继续拆分')
 const cut=Math.ceil(old.photos.length/2)
 const leftPhotos=old.photos.slice(0,cut),rightPhotos=old.photos.slice(cut)
 const hero=photos=>(photos.find(p=>p.priority)||photos[0]).id
 let left={...old,photos:leftPhotos,heroId:hero(leftPhotos),refl:''}
 let right={...old,photos:rightPhotos,heroId:hero(rightPhotos),quote:'',title:(old.chapter||old.title||'回忆')+' · 续'}
 delete left.crops;delete right.crops;delete left.heroChoice;delete right.heroChoice;delete left.heroBase;delete right.heroBase;delete left.paletteChoice;delete right.paletteChoice;delete left.layoutChoice;delete right.layoutChoice;delete left.future;delete right.summary;delete right.chapter;delete right.highlight
 if(old.sections){
   const a=[],b=[];let at=0,boundary=true
   for(const part of old.sections){
     const n=part.photos.length,front=Math.max(0,Math.min(n,cut-at))
     if(front){const photos=part.photos.slice(0,front);a.push({...part,photos,heroId:hero(photos)})}
     if(front<n){const photos=part.photos.slice(front);b.push({...part,photos,heroId:hero(photos),...(front?{title:part.continued?part.title:part.title+' · 续',quote:'',highlight:undefined,continued:true}:{})})}
     if(front>0&&front<n)boundary=false
     at+=n
   }
   const reshape=(page,sections)=>{
     const g=boundary?grammar(sections):'',theme=g==='four-seasons'?'season':g==='place-route'?'travel':sections.length===1?sections[0].theme:'scrapbook'
     return {...page,sections,grammar:g,theme,group:'compact',quote:''}
   }
   left=reshape(left,a);right=reshape({...right,title:''},b)
 }
 const next=pages.slice();next.splice(index,1,left,right)
 return next.map(p=>p.summary?{...p,summary:{...p.summary,pages:next.length}}:p)
}
function fit(p,b){const f=Math.min(b.w/p.width,b.h/p.height);const w=p.width*f,h=p.height*f;return {x:b.x+(b.w-w)/2,y:b.y+(b.h-h)/2,w,h}}
function rowPatterns(n){if(!n)return [[]];const out=[];for(let k=1;k<=Math.min(3,n);k++)for(const rest of rowPatterns(n-k))out.push([k,...rest]);return out}
// The row solver is retained as a safe baseline. Asymmetric column candidates
// preserve the supplied narrative order (left column, then right column).
function densePatterns(n){
 // Bounded 1–4 images per row, at most six rows. A lone wide hero is
 // allowed; never explore arbitrary reordering or millions of permutations.
 const patterns=[]
 function visit(left,rows){if(!left){patterns.push(rows);return}if(rows.length===6||left>(6-rows.length)*4)return
  for(let k=1;k<=Math.min(left,4);k++)visit(left-k,rows.concat(k))
 }
 visit(n,[]);return patterns
}
function rowLayouts(photos,rect,heroId,boost=1,dense=false){
 const gap=dense?14:22,frame=12,out=[]
 for(const pattern of (dense?densePatterns(photos.length):rowPatterns(photos.length))){
   let start=0;const rows=pattern.map(n=>{const list=photos.slice(start,start+n);start+=n;const ratio=list.reduce((s,p)=>s+Math.max(.18,Math.min(5,p.width/p.height)),0);return {list,height:((rect.w-(n-1)*gap-n*frame*2)/ratio+frame*2+(list.some(p=>p.captionMeasure)?52:0))*(1+(boost-1)*list.filter(p=>p.groupFocus).length/n)}})
   const available=rect.h-(rows.length-1)*gap,total=rows.reduce((s,r)=>s+r.height,0)
   if(available<=0||total<=0)continue
   let y=rect.y;const boxes=[]
   for(const row of rows){
     const rh=row.height*available/total
     const weights=row.list.map(p=>Math.max(.18,Math.min(5,p.width/p.height))*(p.id===heroId?1.22:1)*(p.groupFocus?boost:1)),sum=weights.reduce((a,b)=>a+b,0)
     let x=rect.x
     for(let i=0;i<row.list.length;i++){
       const p=row.list[i],w=(rect.w-(row.list.length-1)*gap)*weights[i]/sum
       if(w<=frame*2||rh<=frame*2)break
       const caption=p.captionMeasure?p.captionMeasure(w-2*frame):null
       if(p.captionMeasure&&!caption)break
       const band=caption?caption.height:0
       if(rh<=frame*2+band)break
       const photo=fit(p,{x:x+frame,y:y+frame,w:w-2*frame,h:rh-2*frame-band})
       boxes.push({id:p.id,box:{x,y,w,h:rh},photo,caption});x+=w+gap
     }
     y+=rh+gap
   }
   if(boxes.length===photos.length)out.push(boxes)
 }
 return out
}
// Adaptive, contiguous columns: their widths are computed from the actual
// aspect ratios and caption budgets, not a fixed 50/50 split. We keep an
// order-preserving row baseline and compare both. Photos are fitted, never
// cropped. Unlike transposing rows, captions always stay BELOW their photo.
function adaptiveColumns(photos,rect,heroId,explicit,dense=false){
 const out=[],gap=dense?14:22,frame=12,n=photos.length
 if(n<2)return out
 const patterns=[]
 if(dense){
  function visit(left,cols){if(!left){if(cols.length>=2)patterns.push(cols);return}if(cols.length===4)return
   for(let k=1;k<=Math.min(6,left);k++)visit(left-k,cols.concat(k))
  }visit(n,[])
 }else patterns.push(...rowPatterns(n).filter(p=>p.length>=2&&p.length<=3))
 for(const pattern of patterns){
   let start=0
   const cols=pattern.map(k=>{const list=photos.slice(start,start+k);start+=k;return list})
   const available=rect.w-(cols.length-1)*gap
   if(available<=cols.length*frame*2)continue
   // Equal-height columns: ideal widths follow the total inverse aspect
   // ratios. Measure captions at the estimated actual cell width, then refine.
   const ideal=cols.map(list=>{
     const inv=list.reduce((sum,p)=>sum+p.height/p.width,0)
     let width=(rect.h-(list.length-1)*gap-list.length*2*frame)/inv+2*frame
     for(let t=0;t<3;t++){
       const inner=Math.max(32,Math.min(available-24,width-2*frame))
       const bands=list.map(p=>p.captionMeasure?p.captionMeasure(inner):null)
       const text=bands.reduce((sum,c,i)=>sum+(c?c.height:list[i].captionMeasure?166:0),0)
       width=Math.max(2*frame+32,(rect.h-(list.length-1)*gap-list.length*2*frame-text)/inv+2*frame)
     }
     return width
   })
   for(const boost of explicit?[1,1.18,1.36]:[1]){
     const weights=ideal.map((w,i)=>w*(cols[i].some(p=>p.id===heroId)?boost:1))
     const sum=weights.reduce((a,b)=>a+b,0),boxes=[];let x=rect.x,failed=false
     for(let i=0;i<cols.length;i++){
       const list=cols[i],w=available*weights[i]/sum,inner=w-2*frame
       if(inner<=0){failed=true;break}
       const bands=list.map(p=>p.captionMeasure?p.captionMeasure(inner):null)
       if(list.some((p,j)=>p.captionMeasure&&!bands[j])){failed=true;break}
       const fixed=(list.length-1)*gap+list.length*2*frame+bands.reduce((s,c)=>s+(c?c.height:0),0)
       const capacity=rect.h-fixed
       if(capacity<=0){failed=true;break}
       const heights=list.map(p=>inner*p.height/p.width),natural=heights.reduce((a,b)=>a+b,0)
       // A narrow column's natural image heights can be smaller than the
       // allocated height. Center that stack, instead of making every cell
       // unnecessarily tall and burying its caption in blank space.
       const scale=Math.min(1,capacity/natural),used=fixed+natural*scale
       let y=rect.y+(rect.h-used)/2
       for(let j=0;j<list.length;j++){
         const p=list[j],caption=bands[j],ph=heights[j]*scale,h=ph+2*frame+(caption?caption.height:0)
         const photo=fit(p,{x:x+frame,y:y+frame,w:inner,h:ph})
         boxes.push({id:p.id,box:{x,y,w,h},photo,caption});y+=h+gap
       }
       x+=w+gap
     }
     if(!failed&&boxes.length===n)out.push({boxes,adaptive:true,composition:Math.max(...weights)/Math.min(...weights)>1.10?'asymmetric':'columns'})
   }
 }
 return out
}
function metrics(boxes,heroId,rect){
 const areas=boxes.map(b=>b.photo.w*b.photo.h)
 const heroArea=areas[boxes.findIndex(b=>b.id===heroId)]||0
 return {coverage:areas.reduce((a,b)=>a+b,0)/(rect.w*rect.h),smallest:Math.min(...boxes.map(b=>Math.min(b.photo.w,b.photo.h))),heroRelative:heroArea/Math.max(...areas)}
}
function shortlist(photos,rect,heroId){
 return rowLayouts(photos,rect,heroId).map(boxes=>({boxes,...metrics(boxes,heroId,rect)}))
 .sort((a,b)=>(b.coverage+.20*Math.min(1,b.smallest/150)+.12*b.heroRelative)-(a.coverage+.20*Math.min(1,a.smallest/150)+.12*a.heroRelative)).slice(0,3)
}
function focusShortlist(photos,rect,heroId){
 if(!photos.some(p=>p.groupFocus))return shortlist(photos,rect,heroId).slice(0,2)
 const ids=new Set(photos.filter(p=>p.groupFocus).map(p=>p.id))
 const candidates=[1,1.45,1.8].flatMap(boost=>rowLayouts(photos,rect,heroId,boost).map(boxes=>{
   const m=metrics(boxes,heroId,rect),focused=boxes.filter(b=>ids.has(b.id))
   const area=focused.reduce((sum,b)=>sum+b.photo.w*b.photo.h,0)/(rect.w*rect.h)
   return {boxes,...m,score:m.coverage+.50*area+.2*Math.min(1,m.smallest/150)+.08*m.heroRelative}
 }))
 return candidates.sort((a,b)=>b.score-a.score).slice(0,2)
}
function denseLayout(page,rect){
 const photos=page.photos,heroId=page.heroId,explicit=photos.some(p=>p.id===heroId&&p.priority)
 const marked=new Set(photos.filter(p=>p.groupFocus).map(p=>p.id)),minSide=Math.max(150,page.minSide||0)
 let best=null
 function consider(boxes,composition){
   const m=metrics(boxes,heroId,rect)
   if(m.smallest<minSide)return
   const focusArea=boxes.filter(b=>marked.has(b.id)).reduce((sum,b)=>sum+b.photo.w*b.photo.h,0)/(rect.w*rect.h)
   const score=m.coverage+.36*Math.min(1,m.smallest/260)+(explicit?.25:.08)*m.heroRelative+.13*focusArea
   if(!best||score>best.score)best={boxes,...m,score,safe:true,composition}
 }
 for(const boost of marked.size&&marked.size<photos.length?[1,1.25,1.55]:[1]){
  for(const boxes of rowLayouts(photos,rect,heroId,boost,true))consider(boxes,'dense-album')
 }
 for(const candidate of adaptiveColumns(photos,rect,heroId,explicit,true))consider(candidate.boxes,'dense-columns')
 if(!best)throw Error('密集画册无法保持150像素最短边，请增加成品张数，不会删图或裁人物')
 return best
}
function layout(page,rect){
 if(page.photos.length>PER_PAGE)return denseLayout(page,rect)
 const photos=page.photos,heroId=page.heroId,explicit=!!page.heroChoice||photos.some(p=>p.id===heroId&&p.priority)
 const candidates=rowLayouts(photos,rect,heroId).map(boxes=>({boxes,composition:'rows'}))
 // Compare independently fitted left/right blocks. No crop, no reordering or
 // rotation of faces, and no forced style when material proportions disagree.
 if(photos.length>1){
   for(let cut=1;cut<photos.length;cut++){
     for(const fraction of [.32,.42,.54,.66,.76]){
       const gap=22,h=(rect.h-gap)*fraction
       const top={x:rect.x,y:rect.y,w:rect.w,h},bottom={x:rect.x,y:rect.y+h+gap,w:rect.w,h:rect.h-h-gap}
       for(const a of shortlist(photos.slice(0,cut),top,heroId))for(const b of shortlist(photos.slice(cut),bottom,heroId)){
         candidates.push({boxes:a.boxes.concat(b.boxes),composition:'feature-band'})
       }
     }
     for(const fraction of [.36,.44,.50,.56,.64]){
       const gap=22,w=(rect.w-gap)*fraction
       const left={x:rect.x,y:rect.y,w,h:rect.h},right={x:rect.x+w+gap,y:rect.y,w:rect.w-w-gap,h:rect.h}
       for(const a of shortlist(photos.slice(0,cut),left,heroId))for(const b of shortlist(photos.slice(cut),right,heroId)){
         candidates.push({boxes:a.boxes.concat(b.boxes),composition:Math.abs(fraction-.5)<.01?'columns':'asymmetric'})
       }
     }
   }
 }
 // A manually selected photo can occupy its own band, even in the middle.
 // Split only at its original sequence boundaries, so the story stays ordered.
 if(page.heroChoice&&photos.length>1){
   const k=photos.findIndex(p=>p.id===heroId),before=photos.slice(0,k),after=photos.slice(k+1),gap=22
   for(const axis of ['horizontal','vertical'])for(const fraction of [.34,.42,.50,.58,.66,.74])for(const split of before.length&&after.length?[.30,.40,.50,.60,.70]:[before.length?1:0]){
     const size=axis==='horizontal'?rect.h:rect.w
     const blocks=1+Number(!!before.length)+Number(!!after.length),available=size-(blocks-1)*gap,heroSize=available*fraction
     const side=available-heroSize,a=before.length?side*split:0,b=after.length?side*(1-split):0
     let offset=0
     const block=s=>{const r=axis==='horizontal'?{...rect,y:rect.y+offset,h:s}:{...rect,x:rect.x+offset,w:s};offset+=s+gap;return r}
     const fronts=before.length?shortlist(before,block(a),heroId):[{boxes:[]}]
     const middle=shortlist([photos[k]],block(heroSize),heroId)
     const backs=after.length?shortlist(after,block(b),heroId):[{boxes:[]}]
     for(const f of fronts)for(const m of middle)for(const e of backs)candidates.push({boxes:f.boxes.concat(m.boxes,e.boxes),composition:'hero-band'})
   }
 }
 let baseline=null,best=null,heroBest=null
 const evaluated=[]
 for(const candidate of candidates.concat(adaptiveColumns(photos,rect,heroId,explicit))){
   const m=metrics(candidate.boxes,heroId,rect)
   const preference=candidate.composition==='asymmetric'&&['memory','travel','scrapbook','milestone'].includes(page.theme)?.026:0
   const score=m.coverage+.25*Math.min(1,m.smallest/300)+(explicit?.36:.12)*m.heroRelative+preference
   // Never choose a decorative alternative at the expense of readable photos.
   const safe=m.smallest>=(page.minSide||90)
   const value={...candidate,...m,score,safe}
   evaluated.push(value)
   if(!candidate.adaptive&&(!baseline||(safe&&!baseline.safe)||(safe===baseline.safe&&score>baseline.score)))baseline=value
 }
 if(page.heroChoice){
   // Keep a real principal image where possible, not merely a special frame.
   const reference=layout({...page,heroChoice:undefined,heroId:page.heroBase||heroId},rect)
   const qualifying=evaluated.filter(v=>v.safe&&v.heroRelative>=.985&&v.coverage>=reference.coverage*.82&&v.smallest>=Math.max(page.minSide||90,Math.min(150,reference.smallest),reference.smallest*.75))
   if(qualifying.length){
     const bestReadable=qualifying.sort((a,b)=>b.score-a.score)[0]
     return {...bestReadable,alternativeAvailable:false,alternativeApplied:false}
   }
 }
 if(!baseline)throw Error('这页无法安全排版，请增加张数')
 best=baseline
 for(const v of evaluated){
   // Adopt improved columns only if the baseline's photo readability is
   // kept: no crossing the 300px design target, no more than 5% loss on
   // the shortest side, no material loss of total area or starred prominence.
   const noRegression=v.safe&&v.smallest>=Math.max(baseline.smallest*.95,Math.min(300,baseline.smallest))&&v.coverage>=baseline.coverage-.01&&(!explicit||v.heroRelative>=baseline.heroRelative-.01)
   if(v.adaptive&&v.safe&&(!best.safe||!baseline.safe&&v.score>best.score||noRegression&&v.score>best.score))best=v
   if(explicit&&v.safe&&v.heroRelative>=.985&&v.coverage>=baseline.coverage-.02&&v.smallest>=Math.max(baseline.smallest*.95,Math.min(300,baseline.smallest))&&(!heroBest||v.score>heroBest.score))heroBest=v
 }
 // Prefer the author's actual star to a larger incidental photo when
 // a comparable, readable arrangement exists. Never force it on dense pages.
 if(best.heroRelative<.985&&heroBest&&heroBest.coverage>=best.coverage-.02&&heroBest.smallest>=best.smallest*.95)best=heroBest
 // Multiple highlighted photos should gain space together, not compete
 // for a single hero slot. Keep the ordinary layout as an exact fallback.
 const focus=photos.filter(p=>p.groupFocus).map(p=>p.id)
 // Offer a genuinely different composition, not a tiny coordinate shuffle.
 // Protect readability/hero, preserve author order and exclude focus walls,
 // dense or semantic sections until equivalent guarantees can be measured.
 if((!focus.length||focus.length===photos.length)&&best.safe&&photos.length>=2&&photos.length<=8){
   const original=best,positions=new Map(original.boxes.map(b=>[b.id,b.photo]))
   const distinct=v=>v.boxes.reduce((sum,b)=>{
     const p=positions.get(b.id),q=b.photo
     return sum+Math.hypot((p.x+p.w/2-q.x-q.w/2)/rect.w,(p.y+p.h/2-q.y-q.h/2)/rect.h)
   },0)/photos.length
   const family=v=>['columns','asymmetric'].includes(v.composition)?'columns':'rows'
   const choices=evaluated.filter(v=>v.safe&&
     v.smallest>=Math.max(page.minSide||90,Math.min(150,original.smallest),original.smallest*.85)&&
     v.coverage>=original.coverage*.90&&(!explicit||v.heroRelative>=original.heroRelative-.015)&&distinct(v)>=(family(v)===family(original)?.13:.09))
   choices.sort((a,b)=>b.score-a.score)
   if(choices.length)return {...(page.layoutChoice==='alternate'?choices[0]:original),alternativeAvailable:true,alternativeApplied:page.layoutChoice==='alternate'}
 }
 if(!focus.length||focus.length===photos.length||!best.safe)return best
 const base=best,area=b=>b.photo.w*b.photo.h,short=b=>Math.min(b.photo.w,b.photo.h)
 const old=new Map(base.boxes.map(b=>[b.id,b]))
 const oldTotal=focus.reduce((sum,id)=>sum+area(old.get(id)),0)
 let gain=0
 const extra=[1.25,1.5,1.8].flatMap(boost=>rowLayouts(photos,rect,heroId,boost).map(boxes=>({boxes,composition:'focus-wall',...metrics(boxes,heroId,rect),safe:true})))
 // Search contiguous split blocks with group-aware shortlist. The ordinary
 // search favours a large hero and can discard layouts that help later groups.
 for(let cut=1;cut<photos.length;cut++)for(const fraction of [.30,.40,.50,.60,.70]){
   const gap=22,w=(rect.w-gap)*fraction,h=(rect.h-gap)*fraction
   for(const [left,right] of [
     [{...rect,w},{x:rect.x+w+gap,y:rect.y,w:rect.w-w-gap,h:rect.h}],
     [{...rect,h},{x:rect.x,y:rect.y+h+gap,w:rect.w,h:rect.h-h-gap}]
   ]){
     for(const a of focusShortlist(photos.slice(0,cut),left,heroId))for(const b of focusShortlist(photos.slice(cut),right,heroId)){
       const boxes=a.boxes.concat(b.boxes);extra.push({boxes,composition:'focus-wall',...metrics(boxes,heroId,rect),safe:true})
     }
   }
 }
 for(const v of evaluated.concat(extra)){
   if(v.smallest<Math.max(page.minSide||90,Math.min(150,base.smallest),base.smallest*.90)||v.coverage<base.coverage-.05||(explicit&&v.heroRelative<base.heroRelative-.015))continue
   const by=new Map(v.boxes.map(b=>[b.id,b]))
   // Every selected photo must retain almost its original dimensions;
   // no sacrificing a group photo to enlarge another.
   if(focus.some(id=>area(by.get(id))<area(old.get(id))*.97||short(by.get(id))<short(old.get(id))*.97))continue
   const total=focus.reduce((sum,id)=>sum+area(by.get(id)),0),change=total/oldTotal-1
   if(change<.075||(v.coverage<base.coverage-.025&&change<.50))continue
   const score=change+.3*(v.coverage-base.coverage)+.1*(v.smallest/base.smallest-1)
   if(score>gain){gain=score;best={...v,safe:true,composition:'focus-wall',focusGain:change}}
 }
 return best
}
module.exports={CROP_SIDES,cropRect,cropDefault,pageCropPhotos,setPageCrop,pageHeroes,setPageHero,pagePalettes,setPagePalette,copyFields,editPageCopy,setPageLayout,layoutKey,HIGHLIGHTS,highlightLabel,highlightSummary,STORY_STYLES,storyTheme,setStoryStyle,transferPhotos,associationSnapshot,undoTransfer,setGroupFocus,monthLabel,placeLabel,moveId,moveMemory,setMemoryOrder,initial,validate,clone,upsertMemory,setFuture,setFutureShare,FUTURE_FIELDS,setCaption,setCaptionsFromText,removePhoto,theme,grammar,plan,layout,fit,SCOPES,RATIOS,THEMES,MAX_PHOTOS,MAX_PAGES,PER_PAGE,DENSE_PER_PAGE,pageCapacity,splitProblemPage}
