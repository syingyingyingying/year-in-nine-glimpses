// Local color sampling + curated role-based palettes. No face, location, or
// emotion inference; the story chooses the material, photos suggest colors.
const {THEMES}=require('./planner')
const sets={
 memory:[
  ['莓果信笺','#fff2e4','#632c48','#e83075','#f6c6d5',330,'ink'],
  ['青柠派对','#f0f9d8','#18472b','#f74880','#d5f993',110,'panel'],
  ['落日合照','#fff0d6','#66301e','#e96b45','#f9d6a5',25,'ink']],
 travel:[
  ['海岸车票','#edf6f9','#123450','#f5c735','#c5e6ef',202,'ink'],
  ['湖蓝山邮','#edf6e7','#592008','#008fe5','#d1e9bb',130,'panel'],
  ['红蓝旅程','#f3f1eb','#123450','#c40000','#dbe6e8',5,'ink']],
 food:[
  ['咖啡与玫红','#f9ebd2','#602818','#f43d68','#efd0b0',25,'ink'],
  ['青柠餐单','#f1f7cc','#003a09','#f74880','#d5f993',105,'panel'],
  ['蓝莓小票','#edf4fd','#243659','#ebbb27','#cadcf3',220,'ink']],
 milestone:[
  ['深海存档','#e8edf6','#17364b','#c40000','#cadbe6',210,'ink'],
  ['日光结算','#ffefbe','#30223d','#c80068','#f8d25a',45,'panel'],
  ['青绿新章','#edf8e1','#204e36','#ef5d47','#cbe5c6',125,'ink']],
 season:[
  ['春日花园','#f2f9e4','#204c31','#dd4b79','#cee5b7',120,'panel'],
  ['海风胶片','#e8f3fc','#17364b','#e95d48','#c2dceb',210,'ink'],
  ['秋日底片','#fff0d6','#6c301f','#e7892e','#f2d0a0',30,'ink']],
 scrapbook:[
  ['鲜活日常','#fff3d0','#54314c','#e90072','#fbe510',45,'panel'],
  ['青柠日记','#eff8dc','#183e2a','#f74880','#d5f993',110,'panel'],
  ['蓝色碎片','#edf6fb','#123450','#ee624e','#c6e4f3',205,'ink'],
  ['莓果纸片','#fff1ef','#6a2947','#eb4766','#f4c6d7',340,'ink']]
}
function rgb(s){return s.match(/[0-9a-f]{2}/ig).map(x=>parseInt(x,16))}
function luminance(c){return rgb(c).map(v=>{const s=v/255;return s<=.04045?s/12.92:((s+.055)/1.055)**2.4}).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0)}
function contrast(a,b){const x=luminance(a),y=luminance(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)}
function hue(r,g,b){const max=Math.max(r,g,b),min=Math.min(r,g,b),d=max-min;if(d<1)return 0;return ((max===r?(g-b)/d:max===g?(b-r)/d+2:(r-g)/d+4)*60+360)%360}
function wheelDistance(a,b){const d=Math.abs(a-b);return Math.min(d,360-d)}
function histogram(data){
 const bins=Array(12).fill(0)
 for(let i=0;i<data.length;i+=4){
   const [r,g,b,a]=[data[i],data[i+1],data[i+2],data[i+3]],mx=Math.max(r,g,b),mn=Math.min(r,g,b),d=mx-mn
   // Skip flat neutral, almost black/white pixels and transparent borders.
   if(a<220||mx<45||mn>235||d<35)continue
   bins[Math.floor((hue(r,g,b)+15)%360/30)]+=d/255
 }
 const total=bins.reduce((a,b)=>a+b,0)
 return total>=5?bins.map(n=>n/total):null
}
function samplePhotos(ctx,photos,images,heroId){
 if(!ctx||typeof ctx.getImageData!=='function')return null
 const bins=Array(12).fill(0);let total=0
 // Separate 24px scratch canvas; never sample the poster or original files.
 for(const p of photos){
  try{
    ctx.clearRect(0,0,24,24);ctx.drawImage(images[p.id],0,0,24,24)
    const h=histogram(ctx.getImageData(0,0,24,24).data)
    if(!h)continue
    const weight=p.id===heroId?2:1
    h.forEach((x,i)=>bins[i]+=weight*x);total+=weight
  }catch(_){/* platform fallback is deliberate */}
 }
 return total?bins.map(x=>x/total):null
}
function palette(theme,bins){
 const base=THEMES[theme]||THEMES.scrapbook,choices=sets[theme]||sets.scrapbook
 let best=choices[0]
 if(bins&&bins.length===12){
   // Match an echo color to the sampled hue distribution; retain the small
   // independent accent instead of recoloring the photos. No arbitrary hues.
   const score=c=>bins.reduce((s,w,i)=>s+w*Math.cos(wheelDistance(i*30,c[5])*Math.PI/180),0)
   best=choices.reduce((a,b)=>score(b)>score(a)+.02?b:a,choices[0])
 }
 const [paletteName,paper,ink,accent,panel,echo,headingMode]=best
 const headingBg=headingMode==='ink'?ink:panel,headingInk=headingMode==='ink'?paper:ink
 return {...base,paletteName,paper,ink,accent,panel,echo,headingBg,headingInk,accentInk:contrast(accent,paper)>=4.5?accent:ink}
}
module.exports={palette,samplePhotos,histogram,contrast,sets}
