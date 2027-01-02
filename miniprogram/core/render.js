// Platform-neutral Canvas 2D drawing. WX adapter supplies decoded local images.
const {layout,THEMES,RATIOS}=require('./planner')
const FAMILIES={'serif':'"Songti SC","Noto Serif CJK SC","PingFang SC",serif','sans-serif':'"PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif'}
function font(ctx,family,size,weight='normal'){ctx.font=weight+' '+size+'px '+(FAMILIES[family]||family)}
function wrap(ctx,text,maxWidth,size,family,weight='normal'){
 font(ctx,family,size,weight)
 if(!text)return []
 if(ctx.measureText(text).width<=0)throw Error('当前画布字体无法显示文字，请换设备或检查字体')
 const lines=[];let line=''
 for(const ch of Array.from(text)){
   if(line&&ctx.measureText(line+ch).width>maxWidth){lines.push(line);line=ch}else line+=ch
 }
 if(line)lines.push(line);return lines
}
function text(ctx,lines,x,y,size,family,color,weight='normal'){
 font(ctx,family,size,weight);ctx.textBaseline='top';ctx.fillStyle=color
 lines.forEach((s,i)=>ctx.fillText(s,x,y+i*(size+9)))
 return y+lines.length*(size+9)
}
// Material details are drawn only outside image bounds. The source photo
// itself is never rotated, blurred, cropped or covered by stickers.
function paper(ctx,t,theme,W,H){
 ctx.fillStyle=t.paper;ctx.fillRect(0,0,W,H)
 if(theme==='milestone'){
   ctx.fillStyle=t.panel;ctx.fillRect(0,0,W,20);ctx.fillRect(0,H-20,W,20)
   ctx.strokeStyle=t.accent;ctx.lineWidth=2;ctx.strokeRect(20,20,W-40,H-40)
 }else if(theme==='travel'){
   for(let x=0;x<W;x+=72){ctx.fillStyle=x%144===0?t.accent:'#437a82';ctx.fillRect(x,0,36,12);ctx.fillRect(x,H-12,36,12)}
   ctx.globalAlpha=.17;ctx.strokeStyle=t.ink;ctx.lineWidth=1.5;ctx.setLineDash([7,12])
   for(let y=150;y<H;y+=150){ctx.beginPath();ctx.moveTo(18,y);ctx.lineTo(W-18,y);ctx.stroke()}
   ctx.setLineDash([]);ctx.globalAlpha=1
 }else if(theme==='food'){
   ctx.fillStyle=t.panel;ctx.fillRect(0,0,18,H);ctx.fillRect(W-18,0,18,H)
   ctx.setLineDash([9,10]);ctx.strokeStyle=t.accent;ctx.beginPath();ctx.moveTo(26,H-28);ctx.lineTo(W-26,H-28);ctx.stroke();ctx.setLineDash([])
 }else if(theme==='season'){
   const colors=['#9fbf87','#edb979','#e6a69b','#9bbdc8']
   colors.forEach((c,i)=>{ctx.fillStyle=c;ctx.fillRect(i*W/4,0,W/4,14)})
   ctx.globalAlpha=.18;ctx.fillStyle=t.accent
   for(let x=15;x<W;x+=52)for(let y=34;y<H;y+=56)ctx.fillRect(x,y,3,3)
   ctx.globalAlpha=1
 }else{
   ctx.globalAlpha=.23;ctx.fillStyle=t.accent
   for(let x=15;x<W;x+=45)for(let y=28;y<H;y+=48)ctx.fillRect(x,y,3,3)
   ctx.globalAlpha=1
   ctx.fillStyle=t.accent;ctx.fillRect(0,0,W,12)
 }
}
function photoFrame(ctx,b,theme,t,isHero){
 const p=b.photo,edge=9
 // Offset lifted paper shadow, strictly inside each reserved 12px margin.
 ctx.globalAlpha=.18;ctx.fillStyle='#312521';ctx.fillRect(p.x-edge+3,p.y-edge+3,p.w+2*edge,p.h+2*edge);ctx.globalAlpha=1
 const dark=theme==='milestone',film=theme==='season'
 ctx.fillStyle=film?'#38483f':dark?'#dce8db':'#fffdf6'
 ctx.fillRect(p.x-edge,p.y-edge,p.w+2*edge,p.h+2*edge)
 ctx.strokeStyle=isHero?t.accent:theme==='travel'?'#91a798':t.panel;ctx.lineWidth=isHero?3:1
 ctx.strokeRect(p.x-edge,p.y-edge,p.w+2*edge,p.h+2*edge)
 if(theme==='travel'||film){
   ctx.fillStyle=theme==='travel'?t.paper:'#f5f3e3'
   for(let x=p.x+7;x<p.x+p.w-5;x+=22){ctx.fillRect(x,p.y-7,7,3);ctx.fillRect(x,p.y+p.h+4,7,3)}
 }else if(theme==='food'){
   ctx.strokeStyle=t.accent;ctx.lineWidth=1;ctx.setLineDash([5,6]);ctx.beginPath();ctx.moveTo(p.x,p.y-5);ctx.lineTo(p.x+p.w,p.y-5);ctx.stroke();ctx.setLineDash([])
 }else if(theme==='memory'||theme==='scrapbook'){
   const w=Math.min(94,p.w*.26)
   ctx.globalAlpha=.8;ctx.fillStyle=t.panel;ctx.fillRect(p.x+(p.w-w)/2,p.y-9,w,7);ctx.globalAlpha=1
 }
}
function render(ctx,page,ratio,images){
 const [W,H]=RATIOS[ratio],t=THEMES[page.theme]
 paper(ctx,t,page.theme,W,H)
 let y=45
 const titleSize=Array.from(page.title).length<=11?84:65
 const headings=wrap(ctx,page.title,W-108,titleSize,t.font,'bold')
 if(['season','milestone'].includes(page.theme)){
   font(ctx,t.font,titleSize,'bold');ctx.fillStyle=t.ink;ctx.textBaseline='top'
   headings.forEach((line,i)=>ctx.fillText(line,(W-ctx.measureText(line).width)/2,y+i*(titleSize+9)))
   y+=headings.length*(titleSize+9)+10
 }else{y=text(ctx,headings,54,y,titleSize,t.font,t.ink,'bold')+10}
 if(page.chapter&&page.chapter!=='生活碎片'){y=text(ctx,wrap(ctx,page.chapter,W-108,33,t.font),54,y,33,t.font,t.accent)+8}
 const quote=wrap(ctx,page.quote,W-134,36,'sans-serif')
 if(quote.length){ctx.fillStyle=t.accent;ctx.fillRect(54,y+4,5,quote.length*45-8);y=text(ctx,quote,74,y,36,'sans-serif',t.ink)+25}else y+=12
 const foot=wrap(ctx,page.refl,W-108,33,t.font),footerHeight=foot.length?(foot.length*42+34):0
 const roof=H-60-footerHeight
 if(roof-y<360)throw Error('这一页文字太多，请精简标题或回忆，原话不会丢失')
 const photos=page.photos.map(p=>({...p,width:images[p.id].width||p.width,height:images[p.id].height||p.height}))
 const grid=layout({...page,photos},{x:42,y,w:W-84,h:roof-y})
 if(grid.smallest<90)throw Error('照片太密或比例悬殊，请增加成品张数')
 for(const b of grid.boxes){
   const {photo:p}=b
   photoFrame(ctx,b,page.theme,t,b.id===page.heroId)
   ctx.drawImage(images[b.id],p.x,p.y,p.w,p.h)
 }
 if(foot.length)text(ctx,foot,54,roof+20,33,t.font,t.ink)
 return {coverage:grid.coverage,minPhotoSide:grid.smallest,heroRelative:grid.heroRelative,composition:grid.composition}
}
module.exports={render,wrap}
