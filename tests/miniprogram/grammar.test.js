const test=require('node:test'),assert=require('node:assert/strict')
const P=require('../../miniprogram/core/planner'),R=require('../../miniprogram/core/render')
function fixture(titles,n){
 let d=P.initial();d.title='自己的回忆';d.reflection='还想记住这些瞬间'
 d.photos=Array.from({length:n},(_,i)=>({path:'img'+i,id:'p'+i,hash:'hash'+i,width:i%2?760:1100,height:i%2?1000:720,caption:'照片'+(i+1),priority:i%2===0}))
 const g=n/titles.length
 titles.forEach((title,i)=>{d=P.upsertMemory(d,{id:'m'+i,title,text:'属于这一段的原话',photoIds:d.photos.slice(i*g,(i+1)*g).map(p=>p.id)})})
 return d
}
function capture(p,ratio){
 const [W,H]=P.RATIOS[ratio],calls=[]
 const ctx={measureText(s){return {width:Array.from(s).length*parseInt(this.font.match(/(\d+)px/)[1])}},fillText(s,x,y){const h=parseInt(this.font.match(/(\d+)px/)[1]),w=this.measureText(s).width;assert.ok(x>=0&&x+w<=W+1&&y>=0&&y+h<=H+1);calls.push({type:'text',s,x,y,w,h})},drawImage(im,x,y,w,h){assert.ok(Math.abs(w/h-im.width/im.height)<1e-6);calls.push({type:'photo',id:im.id,x,y,w,h})}}
 for(const m of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[m]=()=>{}
 R.preflight(ctx,[p],ratio)
 const r=R.render(ctx,p,ratio,Object.fromEntries(p.photos.map(x=>[x.id,x])))
 const photos=calls.filter(c=>c.type==='photo')
 assert.deepEqual(photos.map(x=>x.id),p.photos.map(x=>x.id))
 for(const a of photos)for(const b of calls.filter(b=>b!==a))assert.ok(a.x>=b.x+b.w-1e-5||b.x>=a.x+a.w-1e-5||a.y>=b.y+b.h-1e-5||b.y>=a.y+a.h-1e-5,'overlap')
 return {r,photos,calls}
}
test('explicit ordered seasons automatically create four independent panels in both aspect ratios',()=>{
 const d=fixture(['春｜散步','夏｜毕业','秋｜旅行','冬｜看花'],8),pages=P.plan(d)
 assert.equal(pages.length,1);const page=pages[0];assert.equal(page.grammar,'four-seasons')
 assert.equal(page.sections.length,4)
 for(const ratio of Object.keys(P.RATIOS)){
  const {r,photos,calls}=capture(page,ratio)
  assert.equal(r.composition,'season-quadrants');assert.ok(r.minPhotoSide>=120)
  const centers=page.sections.map(s=>s.photos.map(p=>photos.find(b=>b.id===p.id)).map(b=>[b.x+b.w/2,b.y+b.h/2]))
  assert.ok(Math.max(...centers[0].map(c=>c[0]))<Math.min(...centers[1].map(c=>c[0])))
  assert.ok(Math.max(...centers[0].map(c=>c[1]))<Math.min(...centers[2].map(c=>c[1])))
  assert.deepEqual(calls.filter(x=>x.type==='text'&&x.s.startsWith('属于')).length,4)
 }
 const colors=[0,1,2,3].map(i=>R.seasonStyle(i).paper);assert.equal(new Set(colors).size,4)
})
test('season names are not inferred from mentions, missing labels, unordered seasons or split stories',()=>{
 for(const titles of [['看春花','夏｜毕业','秋｜旅行','冬｜看花'],['春｜散步','秋｜旅行','夏｜毕业','冬｜看花']]){
  const d=fixture(titles,8);assert.ok(P.plan(d).every(p=>!p.grammar))
  assert.throws(()=>P.plan({...d,count:1}),/回忆较多/)
 }
 const dense=fixture(['春｜散步','夏｜毕业','秋｜旅行','冬｜看花'],12)
 assert.ok(P.plan(dense).every(p=>p.grammar!=='four-seasons'))
})
test('explicit A/B comparison keeps both groups separate, and prints VS without covering any photo',()=>{
 const d=fixture(['A面｜认真工作','B面｜出去玩'],6)
 const p=P.plan(d)[0];assert.equal(p.grammar,'contrast-pair')
 for(const ratio of Object.keys(P.RATIOS)){
  const {r,calls}=capture(p,ratio)
  assert.ok(['contrast-columns','contrast-bands'].includes(r.composition))
  assert.equal(calls.filter(x=>x.s==='VS').length,1)
 }
 assert.equal(P.plan({...d,count:2}).length,2)
 const a=R.contrastStyle(0,'travel'),b=R.contrastStyle(1,'travel'),C=require('../../miniprogram/core/palette');assert.notEqual(a.paper,b.paper);for(const t of [a,b])assert.ok(C.contrast(t.ink,t.paper)>=4.5&&C.contrast(t.ink,t.panel)>=4.5)
})
test('ordinary stories preserve existing behavior and longer season quotes do not disappear',()=>{
 const d=fixture(['春｜出门','夏｜毕业','秋｜旅行','冬｜看花'],8)
 d.memories[0].text='长的话'.repeat(200)
 const p=P.plan({...d,count:1})[0]
 assert.throws(()=>capture(p,'3:4'),/过密/)
 assert.equal(P.plan({...d,count:2}).flatMap(p=>p.photos).length,8)
 assert.equal(P.grammar([{title:'A面｜生活'},{title:'朋友'}]),'')
})

test('confirmed chronological month labels use a discrete timeline without inventing missing months',()=>{
 const d=fixture(['1月｜起点','3月｜生活','6月｜变化','12月｜回顾'],4)
 d.photos=d.photos.map(p=>({...p,width:1000,height:1000,caption:''}))
 const pages=P.plan(d)
 assert.equal(pages.length,1)
 assert.equal(pages[0].grammar,'month-timeline')
 assert.equal(pages[0].sections.length,4)
 for(const ratio of Object.keys(P.RATIOS)){
   const {r,photos,calls}=capture(pages[0],ratio)
   assert.ok(['month-rail','month-grid'].includes(r.composition))
   assert.ok(r.minPhotoSide>=120)
   if(r.composition==='month-rail'){
     assert.ok(photos.every((p,i)=>!i||p.y>=photos[i-1].y+photos[i-1].h))
     const labels=calls.filter(c=>c.type==='text'&&/^\d+月$/.test(c.s)).map(c=>c.s)
     assert.deepEqual(labels,['1月','3月','6月','12月'])
   }else {
     assert.ok(photos[0].x<photos[1].x&&photos[2].x<photos[3].x)
     assert.ok(Math.max(photos[0].y,photos[1].y)<Math.min(photos[2].y,photos[3].y))
   }
   for(const m of d.memories)assert.ok(calls.filter(c=>c.type==='text').map(c=>c.s).join('').includes(m.title))
 }
 assert.equal(P.plan({...d,count:4}).length,4)
})
test('timeline does not infer month labels or silently reorder stories',()=>{
 for(const titles of [
   ['想念1月','3月｜出门'],['4月｜出门','2月｜回来'],['2月｜出门','2月｜回来'],
   ['2026年2月｜出门','3月｜回来'],['2026年2月｜出门','2027年3月｜回来'],
   ['13月｜出门','3月｜回来'],['2月3日｜出门','3月｜回来']
 ]){
   assert.equal(P.grammar(titles.map(title=>({title}))), '')
   const d=fixture(titles,4)
   assert.ok(P.plan(d).every(p=>p.grammar!=='month-timeline'))
   assert.deepEqual(P.plan(d).flatMap(p=>p.photos.map(p=>p.id)),d.photos.map(p=>p.id))
 }
 assert.equal(P.grammar([{title:'2026年2月｜出门'},{title:'2026年9月｜回来'}]),'month-timeline')
 assert.equal(P.grammar([{title:'1月',continued:true},{title:'2月'}]),'')
})

test('explicit travel stops build numbered route postcards with ordered revisits and no fabricated geography',()=>{
 const d=fixture(['地点｜甲城','城市｜乙城｜小记','地点｜丙城','地点｜甲城'],8)
 d.photos=d.photos.map(p=>({...p,width:1000,height:850,caption:''}))
 const [page]=P.plan(d)
 assert.equal(page.grammar,'place-route');assert.equal(page.theme,'travel')
 for(const ratio of Object.keys(P.RATIOS)){
   const {r,calls}=capture(page,ratio)
   assert.equal(r.composition,'place-route');assert.ok(r.minPhotoSide>=120)
   const texts=calls.filter(c=>c.type==='text').map(c=>c.s).join('')
   assert.ok(texts.includes('本页路线示意 · 按回忆顺序 · 非地理比例'))
   for(let i=0;i<4;i++)assert.ok(texts.includes('0'+(i+1)+' / '+d.memories[i].title.replace(/^(?:地点|城市)[｜|：:]\s*/,'')))
 }
 assert.equal(P.plan({...d,count:4}).length,4)
})
test('place routes never infer locations from captions, interior prose or continued sections',()=>{
 for(const titles of [['想去城市｜甲城','地点｜乙城'],['地点｜','地点｜乙城'],['城市风景','地点｜乙城'],['地点｜甲城','乙城']]){
   assert.equal(P.grammar(titles.map(title=>({title}))), '')
   assert.deepEqual(P.plan(fixture(titles,4)).flatMap(p=>p.photos).map(p=>p.id),['p0','p1','p2','p3'])
 }
 assert.equal(P.grammar([{title:'地点｜甲城',continued:true},{title:'地点｜乙城'}]),'')
 assert.equal(P.placeLabel('地点｜甲城｜小记'),'甲城')
})

test('author-confirmed story highlights render in measured bands in single, timeline, season, route and contrast layouts',()=>{
 const cases=[
  {titles:['周末'],n:4,keys:['ordinary']},
  {titles:['1月｜出门','3月｜遇见','6月｜回顾','12月｜纪念'],n:4,keys:['first','happy','favorite','reward']},
  {titles:['春｜散步','夏｜毕业','秋｜旅行','冬｜看花'],n:4,keys:['ordinary','turn','explore','happy']},
  {titles:['地点｜甲城','地点｜乙城'],n:4,keys:['first','explore']},
  {titles:['A面｜工作','B面｜生活'],n:4,keys:['turn','reward']}
 ]
 for(const c of cases){
  const d=fixture(c.titles,c.n);d.memories.forEach((m,i)=>m.highlight=c.keys[i])
  const pages=P.plan(d)
  assert.equal(pages.length,1)
  for(const ratio of Object.keys(P.RATIOS)){
   const {calls,photos}=capture(pages[0],ratio),labels=c.keys.map(P.highlightLabel)
   assert.equal(photos.length,c.n)
   for(const label of labels){const hits=calls.filter(x=>x.s===label);assert.equal(hits.length,1);for(const badge of hits)for(const q of calls.filter(k=>k.type==='text'&&k!==badge))assert.ok(badge.x>=q.x+q.w-1e-5||q.x>=badge.x+badge.w-1e-5||badge.y>=q.y+q.h-1e-5||q.y>=badge.y+badge.h-1e-5,'badge text overlaps')}
  }
 }
})
test('optional highlights are never guessed, duplicate tag not repeated on continuations, and dense split keeps the first label',()=>{
 let d=fixture(['与朋友第一次旅游'],12)
 assert.ok(P.plan(d).every(p=>p.highlight===undefined))
 d.memories[0].highlight='first';const normal=P.plan(d)
 assert.equal(normal.filter(p=>p.highlight==='first').length,1)
 const dense=P.plan({...d,dense:true,count:1});const split=P.splitProblemPage(dense,0)
 assert.equal(split.filter(p=>p.highlight==='first').length,1);assert.deepEqual(split.flatMap(p=>p.photos),d.photos)
 const compound=fixture(['样片甲','样片乙'],12);compound.memories[0].highlight='favorite';compound.memories[1].highlight='people'
 const cp=P.plan({...compound,dense:true,count:1});const sp=P.splitProblemPage(cp,0)
 assert.deepEqual(sp.flatMap(p=>p.sections.map(s=>s.highlight)).filter(Boolean),['favorite','people'])
 assert.deepEqual(sp.flatMap(p=>p.photos),compound.photos)
 assert.throws(()=>P.plan({...d,memories:[{...d.memories[0],highlight:'invented'}]}),/关键词无效/)
})
