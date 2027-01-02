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
 assert.throws(()=>P.plan({...d,count:2}),/不能/)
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
