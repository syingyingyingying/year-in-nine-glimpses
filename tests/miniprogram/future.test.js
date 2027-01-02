const test=require('node:test'),assert=require('node:assert/strict')
const P=require('../../miniprogram/core/planner'),R=require('../../miniprogram/core/render')
const fixture=n=>({...P.initial(),photos:Array.from({length:n},(_,i)=>({id:'p'+i,hash:'h'+i,path:'f'+i,width:i%2?600:900,height:i%2?1000:640,caption:'照片'+i}))})
const filled=d=>P.FUTURE_FIELDS.reduce((n,f,i)=>P.setFuture(n,f.key,['多去看海','去3–5个新地方','不勉强自己打卡','周末去公园'][i]),d)
const render=(p,ratio)=>{
 const [W,H]=P.RATIOS[ratio],calls=[]
 const ctx={measureText(s){return {width:Array.from(s).length*parseInt(this.font.match(/(\d+)px/)[1])}},fillText(s,x,y){const h=parseInt(this.font.match(/(\d+)px/)[1]),w=this.measureText(s).width;assert.ok(x>=0&&y>=0&&x+w<=W+1&&y+h<=H+1,s);calls.push({s,x,y,w,h})},drawImage(im,x,y,w,h){calls.push({id:im.id,x,y,w,h})}}
 for(const m of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[m]=()=>{}
 R.preflight(ctx,[p],ratio)
 R.render(ctx,p,ratio,Object.fromEntries(p.photos.map(x=>[x.id,x])))
 return calls
}
test('all future answers are private by default and old drafts are still valid',()=>{
 let old=fixture(4);delete old.future;delete old.futureShare
 assert.ok(P.validate(old))
 let d=filled(old);assert.notDeepEqual(old,d);assert.equal(d.future.wish,'去3–5个新地方')
 assert.deepEqual(P.plan(old),P.plan(d))
 assert.throws(()=>P.setFuture(d,'bad','secret'),/字段/)
 assert.throws(()=>P.setFuture(d,'wish','长'.repeat(33)),/32字/)
 assert.throws(()=>P.setFuture(d,'wish','a\nb'),/单行/)
 assert.equal(d.future.wish,'去3–5个新地方')
 const yes=P.setFutureShare(d,true);assert.equal(P.plan(yes).at(-1).future.length,4)
 assert.deepEqual(P.plan(P.setFutureShare(yes,false)),P.plan(d))
 assert.equal(P.plan(P.setFutureShare(fixture(2),true))[0].future,undefined)
})
test('only explicitly enabled and non-empty future fields appear once, on last page only',()=>{
 let d=fixture(6);d.count=2;d.title='生活记录';d.reflection='旧的回忆仍在'
 d=P.setFuture(d,'wish','旅行3–5次');d=P.setFuture(d,'first','周末去公园');d=P.setFutureShare(d,true)
 const pages=P.plan(d)
 assert.equal(pages[0].future,undefined);assert.equal(pages[1].future.length,2)
 assert.equal(pages[1].refl,d.reflection)
 assert.deepEqual(pages.flatMap(p=>p.photos.map(x=>x.id)),d.photos.map(p=>p.id))
 for(const ratio of Object.keys(P.RATIOS)){
  const calls=render(pages[1],ratio)
  const all=calls.map(x=>x.s||'').join('')
  assert.ok(all.includes('旅行3–5次')&&all.includes('周末去公园')&&all.includes(d.reflection))
  assert.ok(!all.includes('允许放下'))
  assert.ok(calls.every((a,i)=>calls.slice(i+1).every(b=>a.x>=b.x+b.w-1e-6||b.x>=a.x+a.w-1e-6||a.y>=b.y+b.h-1e-6||b.y>=a.y+a.h-1e-6)))
 }
})
test('four future notes in a compact two-story page keep photos, captions and previous reflection readable',()=>{
 let d=filled(fixture(4));d.reflection='还会继续记录生活'
 d=P.upsertMemory(d,{id:'a',title:'生活',text:'街头',photoIds:['p0','p1']})
 d=P.upsertMemory(d,{id:'b',title:'旅行',text:'看海',photoIds:['p2','p3']})
 d=P.setFutureShare({...d,count:1},true);const p=P.plan(d)[0]
 for(const ratio of Object.keys(P.RATIOS)){
  const calls=render(p,ratio)
  const all=calls.map(x=>x.s||'').join('')
  for(const v of Object.values(d.future))assert.ok(all.includes(v))
  assert.ok(all.includes(d.reflection))
  assert.equal(calls.filter(c=>c.id).length,4)
  assert.ok(calls.every((a,i)=>calls.slice(i+1).every(b=>a.x>=b.x+b.w-1e-6||b.x>=a.x+a.w-1e-6||a.y>=b.y+b.h-1e-6||b.y>=a.y+a.h-1e-6)))
 }
})

test('Chinese wrapping retains punctuation with preceding text when width allows',()=>{
 const ctx={measureText:s=>({width:Array.from(s).length*30})};const lines=R.wrap(ctx,'一二三四。',120,30,'sans-serif');assert.deepEqual(lines,['一二三','四。']);assert.equal(lines.join(''),'一二三四。')
})
