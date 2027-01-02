const test=require('node:test'),assert=require('node:assert/strict'),P=require('../../miniprogram/core/planner')
const rect={x:40,y:200,w:1000,h:1130}
const sizes=[[1200,800],[1200,800],[800,1200],[1200,800],[800,1200],[1200,800]]
function draft(){const d=P.initial();d.photos=sizes.map(([width,height],i)=>({id:'p'+i,path:'/local/'+i,hash:'h'+i,width,height,caption:'原图注'+i,priority:i===0}));return P.upsertMemory(d,{id:'m',title:'朋友合照',text:'作者原话',photoIds:d.photos.map(p=>p.id)})}
test('group emphasis is atomic, optional and reversible; stable IDs, original paths, captions and stories unchanged',()=>{
 const d=draft(),n=P.setGroupFocus(d,['p1','p3'],true)
 assert.deepEqual(n.photos.filter(p=>p.groupFocus).map(p=>p.id),['p1','p3'])
 assert.deepEqual(n.memories,d.memories);assert.deepEqual(P.setGroupFocus(n,['p1','p3'],false),d)
 assert.throws(()=>P.setGroupFocus(d,['p1','missing'],true),/重新选择/)
 assert.throws(()=>P.setGroupFocus(d,['p1','p1'],true),/重新选择/)
 assert.throws(()=>P.validate({...d,photos:[{...d.photos[0],groupFocus:1},...d.photos.slice(1)]}),/标记无效/)
 assert.ok(d.photos.every(p=>!p.groupFocus))
})
test('group emphasis searches a safe larger layout for multiple selected images, preserving chronology, aspect ratio and all photos',()=>{
 const d=draft();d.photos.forEach(p=>delete p.priority)
 const b=P.layout(P.plan(d)[0],rect)
 const n=P.setGroupFocus(d,['p1','p3'],true),a=P.layout(P.plan(n)[0],rect)
 assert.ok(a.focusGain>=.075);assert.equal(a.composition,'focus-wall')
 assert.deepEqual(a.boxes.map(b=>b.id),d.photos.map(p=>p.id))
 const lookup=new Map(d.photos.map(p=>[p.id,p]))
 const old=new Map(b.boxes.map(b=>[b.id,b.photo]))
 for(const box of a.boxes){const p=lookup.get(box.id),f=box.photo;assert.ok(Math.abs(f.w/f.h-p.width/p.height)<1e-9);assert.ok(f.x>=rect.x-1e-7&&f.y>=rect.y-1e-7&&f.x+f.w<=rect.x+rect.w+1e-7&&f.y+f.h<=rect.y+rect.h+1e-7)
  if(['p1','p3'].includes(p.id))assert.ok(f.w*f.h>=old.get(p.id).w*old.get(p.id).h*.97)
 }
 for(let i=0;i<a.boxes.length;i++)for(let j=i+1;j<a.boxes.length;j++){
  const f=a.boxes[i].box,g=a.boxes[j].box
  assert.ok(f.x+f.w<=g.x+1e-6||g.x+g.w<=f.x+1e-6||f.y+f.h<=g.y+1e-6||g.y+g.h<=f.y+1e-6,'photo/caption frames must not overlap')
 }
 assert.ok(a.smallest>=Math.max(90,Math.min(150,b.smallest),b.smallest*.9));assert.ok(a.coverage>=b.coverage-.05);if(a.coverage<b.coverage-.025)assert.ok(a.focusGain>=.50)
 assert.deepEqual(P.layout(P.plan(P.setGroupFocus(n,['p1','p3'],false))[0],rect),b)
})
test('all marked is an exact normal layout; starred hero and minimum image readability remain protected',()=>{
 const d=draft(),b=P.layout(P.plan(d)[0],rect)
 const all=P.setGroupFocus(d,d.photos.map(p=>p.id),true)
 assert.deepEqual(P.layout(P.plan(all)[0],rect),b)
 for(const ids of [['p0'],['p1','p3'],['p2','p4']]){const g=P.layout(P.plan(P.setGroupFocus(d,ids,true))[0],rect);assert.ok(g.heroRelative>=b.heroRelative-.015);assert.ok(g.smallest>=Math.max(90,Math.min(150,b.smallest),b.smallest*.9))}
})
