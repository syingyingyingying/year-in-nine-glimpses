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
function render(ctx,page,ratio,images){
 const [W,H]=RATIOS[ratio],t=THEMES[page.theme]
 ctx.fillStyle=t.paper;ctx.fillRect(0,0,W,H)
 ctx.fillStyle=t.panel;ctx.beginPath();ctx.moveTo(W,0);ctx.lineTo(W,H*.30);ctx.lineTo(W*.70,H*.17);ctx.closePath();ctx.fill()
 ctx.fillStyle=t.accent;ctx.fillRect(0,0,W,12)
 if(page.theme==='travel'){for(let x=0;x<W;x+=54){ctx.fillStyle=x%108===0?t.accent:'#437a82';ctx.fillRect(x,H-16,28,16)}}
 else if(page.theme==='food'){ctx.setLineDash([9,10]);ctx.strokeStyle=t.accent;ctx.beginPath();ctx.moveTo(26,H-28);ctx.lineTo(W-26,H-28);ctx.stroke();ctx.setLineDash([])}
 else {ctx.globalAlpha=.28;ctx.fillStyle=t.accent;for(let x=15;x<W;x+=45)for(let y=28;y<H;y+=48)ctx.fillRect(x,y,3,3);ctx.globalAlpha=1}
 let y=45
 const headings=wrap(ctx,page.title,W-108,65,t.font,'bold')
 y=text(ctx,headings,54,y,65,t.font,t.ink,'bold')+10
 if(page.chapter&&page.chapter!=='生活碎片'){y=text(ctx,wrap(ctx,page.chapter,W-108,33,t.font),54,y,33,t.font,t.accent)+8}
 y=text(ctx,wrap(ctx,page.quote,W-108,36,'sans-serif'),54,y,36,'sans-serif',t.ink)+25
 const foot=wrap(ctx,page.refl,W-108,33,t.font),footerHeight=foot.length?(foot.length*42+34):0
 const roof=H-60-footerHeight
 if(roof-y<360)throw Error('这一页文字太多，请精简标题或回忆，原话不会丢失')
 const photos=page.photos.map(p=>({...p,width:images[p.id].width||p.width,height:images[p.id].height||p.height}))
 const grid=layout({...page,photos},{x:42,y,w:W-84,h:roof-y})
 if(grid.smallest<90)throw Error('照片太密或比例悬殊，请增加成品张数')
 for(const b of grid.boxes){
   const {photo:p}=b
   ctx.fillStyle=page.theme==='milestone'?'#dde8e1':'#fffdf5'
   ctx.fillRect(p.x-9,p.y-9,p.w+18,p.h+18)
   ctx.drawImage(images[b.id],p.x,p.y,p.w,p.h)
   ctx.strokeStyle=t.accent;ctx.lineWidth=b.id===page.heroId?4:1.5
   ctx.strokeRect(p.x-9,p.y-9,p.w+18,p.h+18)
   if(page.theme==='scrapbook'||page.theme==='memory'){ctx.fillStyle=t.panel;ctx.fillRect(p.x+p.w*.38,p.y-13,Math.min(78,p.w*.32),13)}
 }
 if(foot.length)text(ctx,foot,54,roof+20,33,t.font,t.ink)
 return {coverage:grid.coverage,minPhotoSide:grid.smallest,heroRelative:grid.heroRelative}
}
module.exports={render,wrap}
