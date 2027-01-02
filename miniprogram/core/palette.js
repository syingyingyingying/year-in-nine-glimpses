// Local color sampling + curated role-based palettes. No face, location, or
// emotion inference; the story chooses the material, photos suggest colors.
const {THEMES}=require('./planner')
const sets=require('./colorways')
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
function palette(theme,bins,choice){
 const base=THEMES[theme]||THEMES.scrapbook,choices=sets[theme]||sets.scrapbook
 let best=choices[0]
 if(bins&&bins.length===12){
   // Match an echo color to the sampled hue distribution; retain the small
   // independent accent instead of recoloring the photos. No arbitrary hues.
   const score=c=>bins.reduce((s,w,i)=>s+w*Math.cos(wheelDistance(i*30,c[5])*Math.PI/180),0)
   best=choices.reduce((a,b)=>score(b)>score(a)+.02?b:a,choices[0])
 }
 best=choices.find(c=>c[0]===choice)||best
 const [paletteName,paper,ink,accent,panel,echo,headingMode]=best
 const headingBg=headingMode==='ink'?ink:panel,headingInk=headingMode==='ink'?paper:ink
 return {...base,paletteName,paper,ink,accent,panel,echo,headingBg,headingInk,accentInk:contrast(accent,paper)>=4.5?accent:ink}
}
module.exports={palette,samplePhotos,histogram,contrast,sets}
