const test=require('node:test'),assert=require('node:assert/strict')
const C=require('../../miniprogram/core/palette')
const P=require('../../miniprogram/core/planner'),R=require('../../miniprogram/core/render')
test('curated color roles keep normal text readable for every candidate',()=>{
 for(const [theme,choices] of Object.entries(C.sets)){
   const seen=new Set()
   for(let i=0;i<12;i++){
     const bins=Array(12).fill(0);bins[i]=1
     const s=C.palette(theme,bins);seen.add(s.paletteName)
     for(const [fg,bg] of [[s.ink,s.paper],[s.ink,s.panel],[s.headingInk,s.headingBg],[s.accentInk,s.paper]])assert.ok(C.contrast(fg,bg)>=4.5,s.paletteName+' '+fg+' '+bg)
   }
   assert.equal(seen.size,choices.length)
 }
})
test('pixel evidence selects within the story theme, while neutral evidence falls back deterministically',()=>{
 const color=(r,g,b)=>new Uint8ClampedArray(Array.from({length:576},()=>[r,g,b,255]).flat())
 const blue=C.histogram(color(25,100,230)),green=C.histogram(color(40,220,40))
 assert.notEqual(C.palette('scrapbook',blue).paletteName,C.palette('scrapbook',green).paletteName)
 assert.equal(C.palette('travel',blue).paletteName,'海岸车票')
 assert.equal(C.histogram(color(120,120,120)),null)
 assert.equal(C.palette('food',null).paletteName,'咖啡与玫红')
})
test('scratch-only color sampling gives starred photos extra weight and never retains pixels',()=>{
 const pictures=[{id:'a'},{id:'b'}],images={a:{rgb:[255,0,0]},b:{rgb:[0,0,255]}}
 const scratch={clearRect(){},drawImage(im){this.rgb=im.rgb},getImageData(){return {data:new Uint8ClampedArray(Array.from({length:576},()=>[...this.rgb,255]).flat())}}}
 const a=C.samplePhotos(scratch,pictures,images,'a'),b=C.samplePhotos(scratch,pictures,images,'b')
 assert.ok(a[0]>b[0]);assert.ok(a[8]<b[8])
 assert.equal(C.samplePhotos(null,pictures,images,'a'),null)
 assert.equal(C.samplePhotos({...scratch,getImageData(){throw Error('not supported')}},pictures,images,'a'),null)
 assert.ok(Math.abs(a.reduce((x,y)=>x+y,0)-1)<1e-6)
})
test('color sampling cannot alter original photos, text, or image geometry',()=>{
 const d={...P.initial(),photos:[{id:'p',path:'img',hash:'test',width:1000,height:700,caption:'原始图注',priority:true}],title:'自己的故事',reflection:'值得记住'}
 const p=P.plan(d)[0]
 const render=scratch=>{
  const records=[]
  const ctx={measureText(s){return {width:Array.from(s).length*parseInt(this.font.match(/(\d+)px/)[1])}},fillText(...args){records.push(['text',...args])},drawImage(...args){records.push(['photo',...args])}}
  for(const m of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[m]=()=>{}
  const result=R.render(ctx,p,'9:16',{p:d.photos[0]},scratch)
  return {records,result}
 }
 const neutral=render(null),blue=render({clearRect(){},drawImage(){},getImageData(){return {data:new Uint8ClampedArray(Array.from({length:576},()=>[30,100,245,255]).flat())}}})
 assert.deepEqual(neutral.records,blue.records)
 assert.notEqual(neutral.result.palette,blue.result.palette)
})

test('editorial heading treatments stay legible and distinct in all six story styles',()=>{
 const signatures=new Set()
 for(const theme of Object.keys(P.THEMES)){
  const styles=C.sets[theme]
  for(const c of styles){
   const bins=Array(12).fill(0);bins[Math.round(c[5]/30)%12]=1
   const t=C.palette(theme,bins),calls=[]
   const ctx={}
   for(const m of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[m]=(...args)=>calls.push([m,...args])
   const ink=R.editorialHeader(ctx,{x:20,y:20,w:600,h:100},t,theme)
   assert.ok(C.contrast(ink,theme==='milestone'?t.ink:t.paper)>=4.5)
   signatures.add(JSON.stringify(calls))
  }
 }
 assert.ok(signatures.size>=6)
})
test('original motifs occupy only measured empty photo space and never obscure captions',()=>{
 const O=require('../../miniprogram/core/ornaments')
 const boxes=[
 {photo:{x:50,y:130,w:450,h:400},box:{x:40,y:120,w:470,h:480},caption:{height:52}},
 {photo:{x:600,y:700,w:350,h:400},box:{x:590,y:690,w:370,h:480},caption:{height:52}}]
 const rect={x:40,y:120,w:960,h:1200},occupied=O.safePhotoArea(boxes)
 for(const theme of Object.keys(P.THEMES)){
  const r=O.placements(boxes,rect,theme)
  assert.ok(r.length>0&&r.length<=2);assert.deepEqual(r,O.placements(boxes,rect,theme))
  for(const a of r){
   assert.ok(a.x>=rect.x&&a.y>=rect.y&&a.x+a.w<=rect.x+rect.w&&a.y+a.h<=rect.y+rect.h)
   assert.equal(occupied.some(b=>O.overlaps(a,b)),false)
   const ctx={};for(const m of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[m]=()=>{}
   assert.doesNotThrow(()=>O.draw(ctx,a,C.palette(theme,null)))
  }
  if(r.length===2)assert.equal(O.overlaps(r[0],r[1]),false)
 }
 assert.deepEqual(O.placements(Array(9).fill(boxes[0]),rect,'travel'),[])
 assert.deepEqual(O.placements([{photo:{x:40,y:120,w:960,h:1200},box:rect}],rect,'food'),[])
})
test('rendered decorations do not change photo coordinates or texts and are skipped on crowded pages',()=>{
 const O=require('../../miniprogram/core/ornaments')
 const photos=[{id:'a',path:'a',hash:'a',width:1000,height:700,caption:'保留原图注'},{id:'b',path:'b',hash:'b',width:800,height:1000,caption:'保留另一个图注'}]
 const p={theme:'travel',photos,title:'原故事标题',quote:'原话不变',refl:'原结尾',heroId:'a'}
 const run=()=>{const calls=[],ctx={measureText(s){return {width:Array.from(s).length*parseInt(this.font.match(/(\d+)px/)[1])}},fillText(...a){calls.push(['text',...a])},drawImage(...a){calls.push(['photo',...a])}};for(const m of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[m]=()=>{};return {result:R.render(ctx,p,'9:16',Object.fromEntries(photos.map(x=>[x.id,x]))),calls}}
 const before=run(),original=O.placements
 try{O.placements=()=>[];const after=run();assert.deepEqual(before.calls,after.calls);assert.equal(before.result.coverage,after.result.coverage);assert.equal(before.result.minPhotoSide,after.result.minPhotoSide);assert.ok(before.result.decorations.length>0)}
 finally{O.placements=original}
})

test('explicit colorway overrides sampled hue, all choices retain accessible text roles',()=>{
 for(const [theme,choices] of Object.entries(C.sets)){
  for(const c of choices){
   const s=C.palette(theme,Array(12).fill(1/12),c[0])
   assert.equal(s.paletteName,c[0])
   for(const [fg,bg] of [[s.ink,s.paper],[s.ink,s.panel],[s.headingInk,s.headingBg],[s.accentInk,s.paper]])assert.ok(C.contrast(fg,bg)>=4.5)
  }
  assert.equal(C.palette(theme,null,'invalid').paletteName,choices[0][0])
 }
})
test('manual palette leaves all measured photo geometry, original content and typography unchanged',()=>{
 const d={...P.initial(),photos:[{id:'a',path:'a',hash:'a',width:1000,height:700,caption:'原话'},{id:'b',path:'b',hash:'b',width:700,height:1000}],title:'自己的故事'}
 const p=P.plan(d)[0],names=P.pagePalettes(p).map(x=>x.name),run=page=>{
  const records=[],ctx={measureText(s){return {width:Array.from(s).length*parseInt(this.font.match(/(\d+)px/)[1])}},fillText(...a){records.push(['text',...a])},drawImage(...a){records.push(['photo',...a])}}
  for(const m of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[m]=()=>{}
  const h=R.render(ctx,page,'9:16',Object.fromEntries(p.photos.map(x=>[x.id,x])))
  return {records,geometry:[h.coverage,h.minPhotoSide,h.composition],palette:h.palette}
 }
 const base=run(p)
 for(const name of names.slice(1)){
  const n=P.setPagePalette(d,p,name),result=run(n.page)
  assert.equal(result.palette,name);assert.deepEqual(result.records,base.records);assert.deepEqual(result.geometry,base.geometry)
  assert.equal(P.plan(n.draft)[0].paletteChoice,name)
  assert.equal(P.plan({...n.draft,ratio:'3:4'})[0].paletteChoice,undefined)
  assert.equal(P.plan({...n.draft,photos:n.draft.photos.map((x,i)=>i===0?{...x,hash:'new'}:x)})[0].paletteChoice,undefined)
  assert.ok(P.splitProblemPage([n.page],0).every(x=>!x.paletteChoice))
  const reset=P.setPagePalette(n.draft,n.page,'');assert.equal(reset.draft.pagePaletteChoices.length,0);assert.deepEqual(run(reset.page),base)
 }
 assert.throws(()=>P.setPagePalette(d,p,'invalid'),/不支持/)
 assert.deepEqual(P.pagePalettes({...p,sections:[{}]}),[])
})

test('cropped photo alone uses exact nine-argument source rectangle and destination keeps cropped aspect',()=>{
 const d=P.initial();d.photos=[{id:'a',path:'a',hash:'a',width:640,height:480},{id:'b',path:'b',hash:'b',width:640,height:480}],d.title='原话不变'
 const page=P.plan(d)[0],cropped=P.setPageCrop(d,page,'a',{left:5,right:20,top:25,bottom:10}).page,calls=[]
 const ctx={measureText(s){return {width:Array.from(s).length*parseInt(this.font.match(/(\d+)px/)[1])}},fillText(){},drawImage(...args){calls.push(args)}}
 for(const m of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[m]=()=>{}
 R.render(ctx,cropped,'9:16',Object.fromEntries(d.photos.map(x=>[x.id,x])))
 const a=calls.find(x=>x[0].id==='a'),b=calls.find(x=>x[0].id==='b')
 assert.equal(a.length,9);assert.deepEqual(a.slice(1,5),[32,120,480,312]);assert.ok(Math.abs(a[7]/a[8]-480/312)<1e-5);assert.equal(b.length,5)
 assert.deepEqual(d.photos.map(p=>[p.width,p.height]),[[640,480],[640,480]])
})
