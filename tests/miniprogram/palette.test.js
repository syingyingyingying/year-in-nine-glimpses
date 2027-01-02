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
