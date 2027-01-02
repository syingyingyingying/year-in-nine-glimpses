const test=require('node:test'),assert=require('node:assert/strict')
const P=require('../../miniprogram/core/planner'),R=require('../../miniprogram/core/render')
const fixture=n=>({...P.initial(),photos:Array.from({length:n},(_,i)=>({id:String(i),hash:'hash'+i,path:'/sandbox/ying-'+i+'.jpg',width:i%2?600:1200,height:i%2?1200:800,priority:false}))})
test('story controls style, unrelated photos separate, originals retained',()=>{
 let d=fixture(12);d.title='旅行手记';d.photos[2].priority=true
 d=P.upsertMemory(d,{id:'food',title:'咖啡',text:'咖啡不能耽误',photoIds:['0','1','2']})
 d=P.upsertMemory(d,{id:'coast',title:'海边',text:'看海',photoIds:['3','4','5','6']})
 const pages=P.plan(d);assert.equal(pages.length,3)
 assert.equal(pages[0].theme,'food');assert.equal(pages[0].heroId,'2');assert.equal(pages[0].title,'旅行手记')
 assert.equal(pages[1].theme,'travel');assert.equal(pages[2].quote,'')
 assert.equal(new Set(pages.flatMap(p=>p.photos.map(x=>x.id))).size,12)
 assert.equal(P.plan({...d,count:2}).length,2)
 assert.equal(P.plan({...d,count:5}).length,5)
 assert.equal(d.photos.length,12)
})
test('60 photos auto partitions without repeats; user requested count safe',()=>{
 const d=fixture(60),pages=P.plan(d);assert.equal(pages.length,8)
 assert.equal(pages.flatMap(p=>p.photos).length,60)
 assert.ok(pages.every(p=>p.photos.length<=8))
 assert.equal(P.plan({...d,count:12}).length,12)
 assert.throws(()=>P.plan({...d,count:7}))
})
test('no duplicate assignment or silent story deletion',()=>{
 let d=P.upsertMemory(fixture(4),{id:'m',title:'第一次',text:'自己的原话',photoIds:['0']})
 assert.throws(()=>P.removePhoto(d,'0'),/唯一照片/)
 assert.throws(()=>P.upsertMemory(d,{id:'new',title:'另一个',text:'原话',photoIds:['0']}),/其他回忆/)
 d=P.upsertMemory(d,{...d.memories[0],photoIds:['0','1']})
 const next=P.removePhoto(d,'0');assert.equal(next.memories[0].text,'自己的原话')
 assert.deepEqual(next.memories[0].photoIds,['1'])
 assert.equal(d.photos.length,4)
})
test('layout preserves aspect and every bounding rectangle inside canvas',()=>{
 for(let n=1;n<=8;n++){
  const p=P.plan(fixture(n))[0]
  for(const h of [1000,1400]){
   const rect={x:42,y:200,w:996,h}
   const a=P.layout(p,rect);assert.equal(a.boxes.length,n)
   for(let i=0;i<n;i++){
    const b=a.boxes[i].photo,orig=p.photos.find(x=>x.id===a.boxes[i].id)
    assert.ok(b.x>=rect.x-1e-6&&b.y>=rect.y-1e-6&&b.x+b.w<=rect.x+rect.w+1e-6&&b.y+b.h<=rect.y+h+1e-6)
    assert.ok(Math.abs(b.w/b.h-orig.width/orig.height)<1e-6)
    for(let j=0;j<i;j++){const c=a.boxes[j].photo;assert.ok(b.x>=c.x+c.w-1e-5||c.x>=b.x+b.w-1e-5||b.y>=c.y+c.h-1e-5||c.y>=b.y+b.h-1e-5)}
   }
  }
 }
})
test('render uses all decoded images once, supports both ratios, no text overflow',()=>{
 let d=fixture(5);d.title='旅行里的咖啡';d.reflection='爱你老己，明年还要去更多地方！'
 d=P.upsertMemory(d,{id:'coffee',title:'咖啡时间',text:'咖啡'+('真的好喝'.repeat(20)),photoIds:['0','1','2','3','4']})
 const p=P.plan(d)[0],images=Object.fromEntries(p.photos.map(x=>[x.id,x]))
 for(const [ratio,[w,h]] of Object.entries(P.RATIOS)){
  const calls=[],ctx={measureText(s){return {width:Array.from(s).length*parseInt(this.font.match(/(\d+)px/)[1])}},fillText(s,x,y){assert.ok(x+this.measureText(s).width<=w+1);assert.ok(y<h);calls.push(['text',s])},drawImage(im,x,y,iw,ih){assert.ok(x>=0&&y>=0&&x+iw<=w+1&&y+ih<=h+1);calls.push(['image',im.id])}}
  for(const m of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[m]=()=>{}
  R.render(ctx,p,ratio,images)
  assert.deepEqual(calls.filter(x=>x[0]==='image').map(x=>x[1]).sort(),p.photos.map(x=>x.id).sort())
 }
})

test('mixed aspect story picks independent columns with the chosen hero largest',()=>{
 const sizes=[[600,1200],[1200,800],[1200,800],[1200,800]]
 const photos=sizes.map(([width,height],i)=>({id:String(i),width,height,priority:i===0}))
 const layout=P.layout({photos,heroId:'0',theme:'travel'},{x:42,y:200,w:996,h:1000})
 assert.ok(['columns','asymmetric'].includes(layout.composition))
 assert.equal(layout.heroRelative,1)
 assert.ok(layout.coverage>.8)
 assert.deepEqual(layout.boxes.map(x=>x.id),photos.map(x=>x.id))
})
test('all six story treatments preserve pixel geometry and exact original text',()=>{
 const d=fixture(4);const base=P.plan(d)[0]
 for(const theme of Object.keys(P.THEMES)){
  const p={...base,theme,title:'自己的原话',quote:'周末照片，不编造地点。',refl:'就这样。'}
  const images=Object.fromEntries(p.photos.map(x=>[x.id,x]))
  const calls=[],ctx={measureText(s){return {width:Array.from(s).length*parseInt(this.font.match(/(\d+)px/)[1])}},fillText(s){calls.push(['text',s])},drawImage(im,x,y,w,h){assert.ok(Math.abs(w/h-im.width/im.height)<1e-6);calls.push(['image',im.id])}}
  for(const m of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[m]=()=>{}
  R.render(ctx,p,'3:4',images)
  assert.deepEqual(calls.filter(x=>x[0]==='image').map(x=>x[1]),p.photos.map(x=>x.id))
  assert.equal(calls.filter(x=>x[0]==='text').map(x=>x[1]).join(''),p.title+p.quote+p.refl)
 }
})

test('three tall photos can choose a genuinely asymmetric layout',()=>{
 const photos=Array.from({length:3},(_,i)=>({id:String(i),width:600,height:900,priority:i===0}))
 const l=P.layout({photos,heroId:'0',theme:'food'},{x:42,y:200,w:996,h:1000})
 assert.equal(l.composition,'asymmetric');assert.ok(l.smallest>=300);assert.equal(l.heroRelative,1)
})

function monthFixture(){
 let d=fixture(60)
 d.title='把这一年装进九张照片';d.reflection='原话留在这里。'
 for(let i=0;i<12;i++)d=P.upsertMemory(d,{id:'month'+i,title:(i+1)+'月',text:'这是第'+(i+1)+'个月的真实记录。',photoIds:d.photos.slice(i*5,i*5+5).map(p=>p.id)})
 return d
}
test('12 monthly stories and 60 photos fit 9 distinct spreads without duplicates or quote loss',()=>{
 const d=monthFixture(),pages=P.plan({...d,count:9})
 assert.equal(pages.length,9);assert.equal(P.plan(d).length,9)
 assert.deepEqual(pages.flatMap(p=>p.photos.map(x=>x.id)),d.photos.map(x=>x.id))
 assert.ok(pages.every(p=>p.sections.length<=3&&p.photos.length<=8))
 const sections=pages.flatMap(p=>p.sections)
 assert.deepEqual(sections.filter(s=>s.quote).map(s=>s.quote),d.memories.map(m=>m.text))
 assert.equal(pages[0].title,d.title);assert.equal(pages[8].refl,d.reflection)
 for(const s of sections)assert.ok(s.photos.every(p=>d.memories.find(m=>m.id===s.group).photoIds.includes(p.id)))
})
function recordingCtx(W,H){
 const calls=[],ctx={measureText(s){return {width:Array.from(s).length*parseInt(this.font.match(/(\d+)px/)[1])}},fillText(s,x,y){const size=parseInt(this.font.match(/(\d+)px/)[1]);assert.ok(x>=0&&x+this.measureText(s).width<=W+1);assert.ok(y>=0&&y+size<=H+1);calls.push({type:'text',s,x,y,w:this.measureText(s).width,h:size})},drawImage(im,x,y,w,h){assert.ok(x>=0&&y>=0&&x+w<=W+1&&y+h<=H+1);assert.ok(Math.abs(w/h-im.width/im.height)<1e-6);calls.push({type:'image',id:im.id,x,y,w,h})}}
 for(const m of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[m]=()=>{}
 return {ctx,calls}
}
test('full nine-page 60-photo report is preflighted and rendered at both phone ratios, no text/photo collision',()=>{
 const d=monthFixture(),pages=P.plan({...d,count:9})
 for(const [ratio,[W,H]] of Object.entries(P.RATIOS)){
  const all=[]
  const first=recordingCtx(W,H);R.preflight(first.ctx,pages,ratio)
  for(const p of pages){
    const {ctx,calls}=recordingCtx(W,H),images=Object.fromEntries(p.photos.map(x=>[x.id,x]))
    const h=R.render(ctx,p,ratio,images);assert.ok(h.minPhotoSide>=120)
    assert.deepEqual(calls.filter(x=>x.type==='image').map(x=>x.id),p.photos.map(x=>x.id))
    for(let i=0;i<calls.length;i++)for(let j=0;j<i;j++){
      const a=calls[i],b=calls[j];if(a.type===b.type&&a.type==='text')continue
      assert.ok(a.x>=b.x+b.w-1e-5||b.x>=a.x+a.w-1e-5||a.y>=b.y+b.h-1e-5||b.y>=a.y+a.h-1e-5,'overlap')
    }
    all.push(...calls)
  }
  assert.equal(all.filter(x=>x.type==='image').length,60)
  const text=all.filter(x=>x.type==='text').map(x=>x.s).join('')
  for(const m of d.memories)assert.ok(text.includes(m.text))
 }
})
test('too many distinct stories or text cannot be silently condensed',()=>{
 let d=fixture(30)
 for(let i=0;i<30;i++)d=P.upsertMemory(d,{id:'story'+i,title:'标题'+i,text:'原话'+i,photoIds:[String(i)]})
 assert.throws(()=>P.plan({...d,count:9}),/回忆较多/)
 assert.equal(P.plan(d).length,10)
 let long=fixture(4)
 for(let i=0;i<4;i++)long=P.upsertMemory(long,{id:'s'+i,title:'标题'+i,text:'过长的原话'.repeat(100),photoIds:[String(i)]})
 const pages=P.plan({...long,count:2}),{ctx}=recordingCtx(1080,1440)
 assert.throws(()=>R.preflight(ctx,pages,'3:4'),/增加成品张数/)
 assert.equal(long.memories[0].text,'过长的原话'.repeat(100))
})

test('photo captions follow stable photo IDs through draft changes and compact planning',()=>{
 let d=monthFixture()
 d=P.setCaption(d,'0','第一张的原话')
 d=P.setCaption(d,'59','最后一张的原话')
 const old=P.clone(d)
 assert.throws(()=>P.setCaption(d,'0','字'.repeat(25)),/24字/)
 assert.throws(()=>P.setCaption(d,'0','两行\n不允许'),/单行/)
 assert.throws(()=>P.setCaption(d,'not-existing','文字'),/不存在/)
 const pages=P.plan({...d,count:9}),all=pages.flatMap(p=>p.photos)
 assert.equal(all.find(p=>p.id==='0').caption,'第一张的原话')
 assert.equal(all.find(p=>p.id==='59').caption,'最后一张的原话')
 assert.deepEqual(d,old)
 assert.equal(P.setCaption(d,'0','').photos[0].caption,'')
})

test('60 optional distinct captions plus 12 story quotes survive both nine-page aspect ratios, with no overlap',()=>{
 let d=monthFixture()
 for(let i=0;i<60;i++)d=P.setCaption(d,String(i),'照片'+(i+1)+'的小故事')
 const pages=P.plan({...d,count:9})
 for(const [ratio,[W,H]] of Object.entries(P.RATIOS)){
  let allText=[]
  R.preflight(recordingCtx(W,H).ctx,pages,ratio)
  for(const p of pages){
   const {ctx,calls}=recordingCtx(W,H)
   R.render(ctx,p,ratio,Object.fromEntries(p.photos.map(x=>[x.id,x])))
   // Every rendered label is wholly in bounds and never over a photo.
   for(let i=0;i<calls.length;i++)for(let j=0;j<i;j++){
    const a=calls[i],b=calls[j]
    assert.ok(a.x>=b.x+b.w-1e-5||b.x>=a.x+a.w-1e-5||a.y>=b.y+b.h-1e-5||b.y>=a.y+a.h-1e-5,'text or photo overlap')
   }
   allText.push(...calls.filter(x=>x.type==='text').map(x=>x.s))
   // Captions are drawn immediately following their own image, before next image.
   for(const photo of p.photos){
    const at=calls.findIndex(x=>x.type==='image'&&x.id===photo.id)
    let label='';for(let j=at+1;j<calls.length&&calls[j].type==='text'&&label.length<photo.caption.length;j++)label+=calls[j].s
    assert.equal(label,photo.caption)
   }
  }
  for(const m of d.memories)assert.ok(allText.join('').includes(m.text))
 }
})

test('numbered batch caption paste only updates matching IDs; conflict and typo are atomic',()=>{
 let d=fixture(5)
 const result=P.setCaptionsFromText(d,'003. 第三张\n1：第一张')
 assert.equal(result.count,2)
 assert.equal(result.draft.photos[0].caption,'第一张')
 assert.equal(result.draft.photos[2].caption,'第三张')
 assert.equal(result.draft.photos[1].caption,undefined)
 d=result.draft
 assert.throws(()=>P.setCaptionsFromText(d,'2. 新图注\n3. 不同内容'),/已有不同图注/)
 assert.equal(d.photos[1].caption,undefined)
 assert.throws(()=>P.setCaptionsFromText(d,'2. 一条\n2. 重复'),/重复/)
 assert.throws(()=>P.setCaptionsFromText(d,'6. 越界'),/不存在/)
 assert.throws(()=>P.setCaptionsFromText(d,'没有编号'),/编号/)
})

test('aspect-derived columns reclaim empty space while keeping a middle starred photo dominant',()=>{
 const photos=[900,600,900,400,1100,750,900].map((width,i)=>({id:String(i),width,height:1000,priority:i===3}))
 const page={photos,heroId:'3',theme:'memory'},rect={x:42,y:200,w:950,h:950}
 const l=P.layout(page,rect)
 // P36 baseline on this exact fixture: 66.76% image area, shortest
 // side 177px, starred area only 58.65% of largest. P37 keeps the order.
 assert.ok(l.coverage>.79);assert.ok(l.smallest>=210);assert.equal(l.heroRelative,1)
 assert.deepEqual(l.boxes.map(b=>b.id),photos.map(p=>p.id))
 for(const b of l.boxes){
  const p=photos.find(p=>p.id===b.id);assert.ok(Math.abs(b.photo.w/b.photo.h-p.width/p.height)<1e-6)
  assert.ok(b.photo.x>=rect.x&&b.photo.y>=rect.y&&b.photo.x+b.photo.w<=rect.x+rect.w+1e-5&&b.photo.y+b.photo.h<=rect.y+rect.h+1e-5)
  for(const c of l.boxes.filter(c=>c!==b))assert.ok(b.box.x>=c.box.x+c.box.w-1e-5||c.box.x>=b.box.x+b.box.w-1e-5||b.box.y>=c.box.y+c.box.h-1e-5||c.box.y>=b.box.y+b.box.h-1e-5)
 }
})
test('adaptive column caption bands remain measured below the original image',()=>{
 const photos=[400,750,900,400,900].map((width,i)=>({id:String(i),width,height:1000,priority:i===3,captionMeasure:w=>w>=84?{height:49,lines:['图注'],size:30}:null}))
 const page={photos,heroId:'3',theme:'memory',minSide:120},rect={x:42,y:160,w:950,h:700}
 const l=P.layout(page,rect)
 assert.ok(l.safe);assert.ok(l.smallest>=120);assert.ok(l.coverage>.70)
 assert.deepEqual(l.boxes.map(b=>b.id),photos.map(p=>p.id))
 for(const b of l.boxes){
  assert.equal(b.caption.height,49)
  assert.ok(b.photo.y+b.photo.h+13+b.caption.height-2<=b.box.y+b.box.h+1e-5)
  assert.ok(b.photo.x>=b.box.x+12-1e-5&&b.photo.x+b.photo.w<=b.box.x+b.box.w-12+1e-5)
 }
})

test('120 photos can exceed nine pages without dropping photos, supports 15–24 outputs',()=>{
 let d=fixture(120)
 assert.equal(P.MAX_PHOTOS,120);assert.equal(P.MAX_PAGES,24);assert.equal(P.PER_PAGE,8)
 const all=P.plan(d);assert.equal(all.length,15);assert.deepEqual(all.flatMap(p=>p.photos.map(x=>x.id)),d.photos.map(x=>x.id))
 assert.throws(()=>P.plan({...d,count:9}),/适合 15–24 张/)
 assert.equal(P.plan({...d,count:24}).length,24)
 for(let i=0;i<12;i++)d=P.upsertMemory(d,{id:'m'+i,title:(i+1)+'月｜样例',text:'本人原话'+i,photoIds:d.photos.slice(i*10,(i+1)*10).map(p=>p.id)})
 const spreads=P.plan(d);assert.ok(spreads.length>=15&&spreads.length<=24)
 assert.deepEqual(spreads.flatMap(p=>p.photos.map(x=>x.id)),d.photos.map(x=>x.id))
 const quotes=spreads.flatMap(p=>p.sections?p.sections.map(s=>s.quote):[p.quote]).filter(Boolean)
 assert.deepEqual(quotes,d.memories.map(m=>m.text))
 assert.throws(()=>P.plan(fixture(121)),/数量超出/)
})

test('opt-in dense capacity permits 108 in nine planned pages but never changes normal 8-photo limit',()=>{
 const d=fixture(108);d.count=9
 assert.throws(()=>P.plan(d),/适合 14–24 张/)
 const dense={...d,dense:true},pages=P.plan(dense)
 assert.equal(pages.length,9);assert.ok(pages.every(p=>p.photos.length===12))
 assert.deepEqual(pages.flatMap(p=>p.photos.map(x=>x.id)),d.photos.map(x=>x.id))
 assert.throws(()=>P.plan({...dense,dense:'yes'}),/密集模式设置无效/)
})
test('dense solver keeps order, original ratios, 150px minimum and refuses unreadable panoramas',()=>{
 const photos=fixture(12).photos,rect={x:42,y:190,w:996,h:1650}
 const page={photos,heroId:photos[0].id,theme:'memory'}
 const layout=P.layout(page,rect)
 assert.match(layout.composition,/^dense-/);assert.ok(layout.smallest>=150)
 assert.deepEqual(layout.boxes.map(b=>b.id),photos.map(p=>p.id))
 for(const b of layout.boxes){const p=photos.find(p=>p.id===b.id);assert.ok(Math.abs(b.photo.w/b.photo.h-p.width/p.height)<1e-8);assert.ok(b.photo.x>=rect.x&&b.photo.y>=rect.y&&b.photo.x+b.photo.w<=rect.x+rect.w+1e-8&&b.photo.y+b.photo.h<=rect.y+rect.h+1e-8)}
 assert.throws(()=>P.layout({...page,photos:photos.map(p=>({...p,width:5000,height:50}))},rect),/150像素/)
})
test('auto dense split preserves unaffected page, every section quote, all photo IDs, summary and footer',()=>{
 let d=fixture(18);d.count=2;d.dense=true;d.title='我的报告';d.reflection='想留的话';d.futureShare=true;d.future={wish:'去看海'}
 for(let i=0;i<3;i++)d=P.upsertMemory(d,{id:'m'+i,title:(i+1)+'月｜故事',text:'独立原话'+i,photoIds:d.photos.slice(i*6,i*6+6).map(p=>p.id)})
 const pages=P.plan(d),index=pages.findIndex(p=>p.photos.length>8);assert.ok(index>=0)
 const next=P.splitProblemPage(pages,index)
 assert.equal(next.length,3);assert.deepEqual(next.flatMap(p=>p.photos.map(x=>x.id)),d.photos.map(x=>x.id))
 const quotes=next.flatMap(p=>p.sections?p.sections.map(s=>s.quote):[p.quote]).filter(Boolean)
 assert.deepEqual(quotes,d.memories.map(m=>m.text));assert.equal(next[0].summary.pages,3)
 assert.equal(next.at(-1).refl,d.reflection);assert.equal(next.at(-1).future[0].text,'去看海')
 assert.equal(next.filter(p=>p.future).length,1)
 const original=pages[1-index],rest=next[index===0?2:0]
 assert.deepEqual({...rest,summary:undefined},{...original,summary:undefined})
})
