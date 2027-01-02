// Platform-neutral Canvas 2D drawing. WX adapter supplies decoded local images.
const {cropRect,layout,THEMES,RATIOS,monthLabel,highlightLabel}=require('./planner')
const {palette,samplePhotos,contrast}=require('./palette')
const ornaments=require('./ornaments')
const FAMILIES={'serif':'"Songti SC","Noto Serif CJK SC","PingFang SC",serif','sans-serif':'"PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif'}
function font(ctx,family,size,weight='normal'){ctx.font=weight+' '+size+'px '+(FAMILIES[family]||family)}
function wrap(ctx,text,maxWidth,size,family,weight='normal'){
 font(ctx,family,size,weight)
 if(!text)return []
 if(ctx.measureText(text).width<=0)throw Error('当前画布字体无法显示文字，请换设备或检查字体')
 const lines=[];let line=''
 for(const ch of Array.from(text)){
   if(line&&ctx.measureText(line+ch).width>maxWidth){
     // Keep common Chinese closing punctuation with a preceding character
     // rather than letting a lone period occupy an entire new line.
     const chars=Array.from(line),last=chars[chars.length-1]
     if(/[，。！？；：、）】》”’]/.test(ch)&&chars.length>1&&ctx.measureText(last+ch).width<=maxWidth){
       lines.push(chars.slice(0,-1).join(''));line=last+ch
     }else{lines.push(line);line=ch}
   }else line+=ch
 }
 if(line)lines.push(line);return lines
}
function text(ctx,lines,x,y,size,family,color,weight='normal'){
 font(ctx,family,size,weight);ctx.textBaseline='top';ctx.fillStyle=color
 lines.forEach((s,i)=>ctx.fillText(s,x,y+i*(size+9)))
 return y+lines.length*(size+9)
}
// Distinct editorial title treatments. Ornament occupies only the measured
// heading band (outer 12px edges and a bottom rule), not author text or photos.
// No extra invented labels, stats, captions or tiny decorative English.
function editorialHeader(ctx,b,t,kind){
 const {x,y,w,h}=b
 const rule=(x1,y1,x2,y2,color,width=2,dash=[])=>{
  ctx.strokeStyle=color;ctx.lineWidth=width;ctx.setLineDash(dash)
  ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();ctx.setLineDash([])
 }
 const rect=(a,b,c,d,color)=>{ctx.fillStyle=color;ctx.fillRect(a,b,c,d)}
 const border=(color,width=2)=>{ctx.strokeStyle=color;ctx.lineWidth=width;ctx.strokeRect(x+1,y+1,w-2,h-2)}
 // Travel: outlined ticket, with two real perforation tracks.
 if(kind==='travel'){
   rect(x,y,w,h,t.paper);border(t.ink)
   rule(x+5,y+6,x+5,y+h-6,t.accentInk,2,[4,7])
   rule(x+w-5,y+6,x+w-5,y+h-6,t.accentInk,2,[4,7])
   rect(x+1,y+h-5,Math.min(140,w/4),4,t.accent)
   rect(x+w-Math.min(140,w/4)-1,y+1,Math.min(140,w/4),4,t.accent)
   return t.ink
 }
 // The menu has no banner; its two rules feel like a printed dining card.
 if(kind==='food'){
   rect(x,y,w,h,t.paper)
   rule(x+2,y+2,x+w-2,y+2,t.ink,2)
   rule(x+2,y+h-4,x+w-2,y+h-4,t.ink,2)
   rect(x+2,y+h-5,Math.min(100,w/6),5,t.accent)
   rect(x+w-Math.min(100,w/6)-2,y+h-5,Math.min(100,w/6),5,t.accent)
   return t.ink
 }
 // Open letter / photo-wall: offset paper edge, not a heavy colored title.
 if(kind==='memory'){
   rect(x+2,y+3,w-2,h-3,t.panel)
   rect(x,y,w-6,h-6,t.paper)
   rule(x+1,y+1,x+w-7,y+1,t.ink,1.5)
   rule(x+1,y+h-7,x+w-7,y+h-7,t.accentInk,2.5)
   return t.ink
 }
 // A color-card title stands on light paper with a continuous swatch stripe.
 if(kind==='season'){
   rect(x,y,w,h,t.paper)
   const colors=[t.panel,t.accent,t.ink,t.panel]
   colors.forEach((c,i)=>rect(x+i*w/4,y+h-6,w/4,6,c))
   rect(x,y,4,h-6,t.accent);rect(x+w-4,y,4,h-6,t.ink)
   return t.ink
 }
 // Save slot / next chapter: the only strongly inverted heading.
 if(kind==='milestone'||kind==='contrast'){
   rect(x,y,w,h,t.ink)
   rect(x,y,7,h,t.accent);rect(x+w-5,y+h-18,5,18,t.accent)
   rect(x+w-64,y+h-5,64,5,t.accent)
   return t.paper
 }
 // A month's anchor has a slim colored spine and a light editorial title.
 if(kind==='month'){
   rect(x,y,w,h,t.paper);rect(x,y,5,h,t.accent)
   rule(x+7,y+h-4,x+w-2,y+h-4,t.accentInk,2)
   return t.ink
 }
 // Scrapbook: contrasting paper tab and two corner strokes; no
 // information or photo pixels hidden under simulated tape.
 rect(x+3,y+3,w-3,h-3,t.panel)
 rect(x,y,w-5,h-5,t.paper)
 rect(x,y,Math.min(w/5,100),4,t.accent)
 rect(x+w-7,y+h-7,7,7,t.accent)
 rule(x+2,y+h-6,x+w-9,y+h-6,t.ink,1.5)
 return t.ink
}
// A small label in its own measured text band, never on top of a photo.
function drawHighlight(ctx,lines,x,y,t){
 if(!lines.length)return y
 font(ctx,'sans-serif',26,'bold')
 const w=Math.max(...lines.map(line=>ctx.measureText(line).width))+22
 ctx.fillStyle=t.panel;ctx.fillRect(x,y,w,lines.length*35+4)
 ctx.fillStyle=t.accent;ctx.fillRect(x,y,5,lines.length*35+4)
 return text(ctx,lines,x+14,y+3,26,'sans-serif',t.ink,'bold')+7
}
// Material details are drawn only outside image bounds. The source photo
// itself is never rotated, blurred, cropped or covered by stickers.
function paper(ctx,t,theme,W,H){
 ctx.fillStyle=t.paper;ctx.fillRect(0,0,W,H)
 if(theme==='milestone'){
   ctx.fillStyle=t.panel;ctx.fillRect(0,0,W,20);ctx.fillRect(0,H-20,W,20)
   ctx.strokeStyle=t.accent;ctx.lineWidth=2;ctx.strokeRect(20,20,W-40,H-40)
 }else if(theme==='travel'){
   for(let x=0;x<W;x+=72){ctx.fillStyle=x%144===0?t.accent:t.ink;ctx.fillRect(x,0,36,12);ctx.fillRect(x,H-12,36,12)}
   ctx.globalAlpha=.17;ctx.strokeStyle=t.ink;ctx.lineWidth=1.5;ctx.setLineDash([7,12])
   for(let y=150;y<H;y+=150){ctx.beginPath();ctx.moveTo(18,y);ctx.lineTo(W-18,y);ctx.stroke()}
   ctx.setLineDash([]);ctx.globalAlpha=1
 }else if(theme==='food'){
   ctx.fillStyle=t.panel;ctx.fillRect(0,0,18,H);ctx.fillRect(W-18,0,18,H)
   ctx.setLineDash([9,10]);ctx.strokeStyle=t.accent;ctx.beginPath();ctx.moveTo(26,H-28);ctx.lineTo(W-26,H-28);ctx.stroke();ctx.setLineDash([])
 }else if(theme==='season'){
   const colors=[t.panel,t.ink,t.accent,t.paper]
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
// Photo-ID-bound captions use their own measured band, never pixel overlays.
function photoWithCaption(ctx,p,images,crop){
 const photo={...p,width:images[p.id].width||p.width,height:images[p.id].height||p.height}
 if(crop){const region=cropRect(photo.width,photo.height,crop);photo.width=region.w;photo.height=region.h}
 if(!p.caption)return photo
 const cache=new Map(),size=30
 photo.captionMeasure=width=>{
   const key=Math.floor(width)
   if(cache.has(key))return cache.get(key)
   const lines=wrap(ctx,p.caption,key,size,'sans-serif')
   font(ctx,'sans-serif',size)
   const result=lines.length<=4&&lines.every(line=>ctx.measureText(line).width<=key)
     ?{lines,size,height:lines.length*(size+9)+10}:null
   cache.set(key,result);return result
 }
 return photo
}
function drawCaption(ctx,b,t){
 const c=b.caption;if(!c)return
 const p=b.photo,box=b.box,top=p.y+p.h+13,left=box.x+12,w=box.w-24
 // A paper label is placed directly beneath its source photo and wholly
 // contained within the allocated cell. No truncation / background over image.
 ctx.fillStyle=t.paper;ctx.fillRect(left,top-2,w,c.height-4)
 font(ctx,'sans-serif',c.size);ctx.textBaseline='top';ctx.fillStyle=t.ink
 c.lines.forEach((s,i)=>ctx.fillText(s,left+(w-ctx.measureText(s).width)/2,top+i*(c.size+9)))
}
function photoFrame(ctx,b,theme,t,isHero){
 const p=b.photo,edge=9
 // Offset lifted paper shadow, strictly inside each reserved 12px margin.
 ctx.globalAlpha=.18;ctx.fillStyle='#312521';ctx.fillRect(p.x-edge+3,p.y-edge+3,p.w+2*edge,p.h+2*edge);ctx.globalAlpha=1
 const dark=theme==='milestone',film=theme==='season'
 ctx.fillStyle=film?t.ink:dark?t.panel:'#fffdf6'
 ctx.fillRect(p.x-edge,p.y-edge,p.w+2*edge,p.h+2*edge)
 ctx.strokeStyle=isHero?t.accent:theme==='travel'?t.ink:t.panel;ctx.lineWidth=isHero?3:1
 ctx.strokeRect(p.x-edge,p.y-edge,p.w+2*edge,p.h+2*edge)
 if(theme==='travel'||film){
   ctx.fillStyle=t.paper
   for(let x=p.x+7;x<p.x+p.w-5;x+=22){ctx.fillRect(x,p.y-7,7,3);ctx.fillRect(x,p.y+p.h+4,7,3)}
 }else if(theme==='food'){
   ctx.strokeStyle=t.accent;ctx.lineWidth=1;ctx.setLineDash([5,6]);ctx.beginPath();ctx.moveTo(p.x,p.y-5);ctx.lineTo(p.x+p.w,p.y-5);ctx.stroke();ctx.setLineDash([])
 }else if(theme==='memory'||theme==='scrapbook'){
   const w=Math.min(94,p.w*.26)
   ctx.globalAlpha=.8;ctx.fillStyle=t.panel;ctx.fillRect(p.x+(p.w-w)/2,p.y-9,w,7);ctx.globalAlpha=1
 }
}
// Measured future postcard. Private draft answers never enter this function
// unless the author explicitly enables their inclusion in the final poster.
function futureGeometry(ctx,items,width){
 if(!items||!items.length)return {height:0,rows:[]}
 const cols=items.length===1?1:2,gap=12,cardW=(width-24-(cols-1)*gap)/cols
 const rows=[]
 for(let i=0;i<items.length;i+=cols){
  const cells=items.slice(i,i+cols).map(item=>({...item,lines:wrap(ctx,item.text,cardW-32,31,'sans-serif')}))
  rows.push({cells,height:48+Math.max(...cells.map(c=>c.lines.length))*40+14})
 }
 return {rows,cardW,gap,height:66+rows.reduce((n,r)=>n+r.height,0)+(rows.length-1)*gap+20}
}
function drawFuture(ctx,g,x,y,w,t){
 if(!g.height)return
 ctx.fillStyle=t.panel;ctx.fillRect(x,y,w,g.height)
 ctx.fillStyle=t.headingBg;ctx.fillRect(x+12,y+10,w-24,48)
 text(ctx,['NEXT · 下一章'],x+25,y+13,35,'sans-serif',t.headingInk,'bold')
 let rowY=y+66
 for(const row of g.rows){
  row.cells.forEach((c,i)=>{
   const cx=x+12+i*(g.cardW+g.gap)
   ctx.fillStyle=t.paper;ctx.fillRect(cx,rowY,g.cardW,row.height)
   ctx.fillStyle=t.accent;ctx.fillRect(cx,rowY,6,row.height)
   text(ctx,[c.label],cx+16,rowY+8,29,'sans-serif',t.ink,'bold')
   text(ctx,c.lines,cx+16,rowY+48,31,'sans-serif',t.ink)
  })
  rowY+=row.height+g.gap
 }
}
// A story spread is a magazine-like stack of sections. Text is measured
// before any image is drawn and each section owns its own safe photo area.
function compactGeometry(ctx,page,ratio,images){
 const minimum=page.photos.length>8?150:120
 const [W,H]=RATIOS[ratio],t=THEMES[page.theme],x=42,w=W-84,gap=16
 const headingSize=Array.from(page.title).length<=11?76:60
 const headings=wrap(ctx,page.title,w-24,headingSize,t.font,'bold')
 const stats=page.summary?[page.summary.photos+' 张照片',page.summary.memories+' 段回忆',page.summary.pages+' 张成品']:[]
 const statsY=36+(headings.length?headings.length*(headingSize+9)+10:0)
 const route=page.grammar==='place-route',routeY=statsY+(stats.length?62:6)
 const top=routeY+(route?47:0)
 const foot=wrap(ctx,page.refl,w-24,33,t.font)
 const future=futureGeometry(ctx,page.future,w)
 const bottom=H-36-(foot.length?foot.length*42+18:0)-future.height
 const sourceParts=page.sections.map((part,index)=>({...part,index,photos:part.photos.map(p=>photoWithCaption(ctx,p,images))}))
 function measurePart(part,width,rail=false){
   const style=page.grammar==='four-seasons'?THEMES.season:THEMES[part.theme],titleSize=rail?38:48,quoteSize=rail?30:34
   const title=wrap(ctx,route?String(part.index+1).padStart(2,'0')+' / '+part.title.replace(/^(?:地点|城市)[｜|：:]\s*/,''):part.title,width-56,titleSize,style.font,'bold')
   const quote=wrap(ctx,part.quote,width-56,quoteSize,'sans-serif')
   const highlightLines=wrap(ctx,highlightLabel(part.highlight),width-78,26,'sans-serif','bold')
   const h=16+title.length*(titleSize+9)+quote.length*(quoteSize+9)+(quote.length?8:0)+10+(highlightLines.length?highlightLines.length*35+14:0)
   return {...part,style,titleLines:title,quoteLines:quote,highlightLines,headHeight:h,titleSize,quoteSize}
 }
 const parts=sourceParts.map(p=>measurePart(p,w))
 const usable=bottom-top-(parts.length-1)*gap-parts.reduce((sum,p)=>sum+p.headHeight+14,0)
 let best=null
 function consider(result,composition){
   const smallest=Math.min(...result.map(p=>p.grid.smallest))
   const area=result.reduce((sum,p)=>sum+p.grid.boxes.reduce((a,b)=>a+b.photo.w*b.photo.h,0),0)
   const coverage=area/(w*(bottom-top))
   const panelArea=result.reduce((sum,p)=>sum+p.w*p.h,0),photoCount=result.reduce((sum,p)=>sum+p.photos.length,0)
   const imbalance=result.reduce((sum,p)=>sum+Math.abs(p.w*p.h/panelArea-p.photos.length/photoCount),0)
   const hero=result.reduce((sum,p)=>sum+p.grid.heroRelative,0)/result.length
   const score=coverage+.38*Math.min(1,smallest/220)-.12*imbalance+(page.grammar ? .22*hero : 0)
   if(!best||(smallest>=minimum&&best.smallest<minimum)||((smallest>=minimum)===(best.smallest>=minimum)&&score>best.score))best={parts:result,smallest,coverage,score,composition}
 }
 // A true story grammar: the four labeled seasons share a four-panel spread.
 // The horizontal and vertical proportions may vary, but their reading order
 // remains spring/summer on top, autumn/winter below. Text bands stay distinct.
 if(page.grammar==='four-seasons'){
   const gutter=24,cache=new Map()
   function seasonPanel(index,fraction,vertical){
     const key=[index,fraction,vertical].join(':')
     if(cache.has(key))return cache.get(key)
     const c=index%2,r=Math.floor(index/2)
     const row=[(bottom-top-gutter)*vertical,(bottom-top-gutter)*(1-vertical)]
     const col=[(w-gutter)*fraction,(w-gutter)*(1-fraction)]
     const px=x+(c?col[0]+gutter:0),py=top+(r?row[0]+gutter:0)
     const pw=col[c],ph=row[r],p=measurePart(sourceParts[index],pw)
     const photoHeight=ph-p.headHeight-14
     let value=null
     if(photoHeight>=120)try{
       const grid=layout({...p,minSide:minimum},{x:px+10,y:py+p.headHeight,w:pw-20,h:photoHeight})
       value={...p,x:px,y:py,w:pw,h:ph,grid}
     }catch(_){}
     cache.set(key,value);return value
   }
   // Portraits and landscapes need unequal panel allocations. Search the
   // familiar central splits first, then the more asymmetric alternatives;
   // cache independent panels so the additional combinations are inexpensive.
   const original=[.40,.45,.50,.55,.60]
   const extended=[.34,.37,...original,.63,.66]
   for(const vertical of [.42,.5,.58,.35,.65]){
     for(const topSplit of extended)for(const bottomSplit of extended){
       const result=[seasonPanel(0,topSplit,vertical),seasonPanel(1,topSplit,vertical),seasonPanel(2,bottomSplit,vertical),seasonPanel(3,bottomSplit,vertical)]
       if(result.every(Boolean))consider(result,'season-quadrants')
     }
   }
   if(!best||best.smallest<minimum)throw Error('四季回忆在当前比例过密，请增加成品张数或精简文字；不会丢弃照片和图注')
   return {...best,W,H,t,headings,headingSize,stats,statsY,foot,bottom,future}
 }
 // The author explicitly chose A and B, so a real side-by-side visual
 // comparison is appropriate. The central gutter belongs to the VS badge.
 if(page.grammar==='contrast-pair'){
   const gutter=58
   for(const f of [.40,.45,.50,.55,.60]){
     const widths=[(w-gutter)*f,(w-gutter)*(1-f)],result=[];let left=x,failed=false
     for(let i=0;i<2;i++){
       const pw=widths[i],p=measurePart(sourceParts[i],pw),height=bottom-top,ph=height-p.headHeight-14
       if(ph<145){failed=true;break}
       try{const grid=layout({...p,minSide:minimum},{x:left+10,y:top+p.headHeight,w:pw-20,h:ph});result.push({...p,x:left,y:top,w:pw,h:height,grid});left+=pw+gutter}catch(_){failed=true;break}
     }
     if(!failed)consider(result,'contrast-columns')
   }
   // Also compare top/bottom for short and wide photos. The selected layout
   // prioritizes photo area, readable side length, and starred main images.
   for(const f of [.42,.46,.5,.54,.58]){
     const heights=[(bottom-top-gutter)*f,(bottom-top-gutter)*(1-f)],result=[];let py=top,failed=false
     for(let i=0;i<2;i++){
       const p=measurePart(sourceParts[i],w),ph=heights[i]-p.headHeight-14
       if(ph<120){failed=true;break}
       try{const grid=layout({...p,minSide:minimum},{x:x+10,y:py+p.headHeight,w:w-20,h:ph});result.push({...p,x,y:py,w,h:heights[i],grid});py+=heights[i]+gutter}catch(_){failed=true;break}
     }
     if(!failed)consider(result,'contrast-bands')
   }
   if(!best||best.smallest<minimum)throw Error('A/B 对照在当前比例过密，请增加成品张数或缩短文字；素材不会丢失')
   return {...best,W,H,t,headings,headingSize,stats,statsY,foot,bottom,future}
 }
 // Route postcards: use a full-width first/last stop when its photos
 // need space; two stops can share a row. All connectors live in gutters.
 // This is explicitly a route diagram, not geographic coordinates.
 if(route){
   const gutter=38,n=sourceParts.length
   const patterns=n===2?[[1,1],[2]]:n===3?[[1,1,1],[2,1],[1,2]]:[[2,2],[1,2,1],[1,1,2],[2,1,1],[1,1,1,1]]
   for(const pattern of patterns)for(const bias of [.1,.6,1,1.5])for(const split of [.40,.50,.60]){
     const rows=[];let index=0
     for(const k of pattern){rows.push(sourceParts.slice(index,index+k));index+=k}
     const weights=rows.map(row=>row.reduce((a,p)=>a+p.photos.length,0)**bias)
     const total=weights.reduce((a,b)=>a+b,0),height=bottom-top-(rows.length-1)*gutter
     let py=top,result=[],failed=false
     for(let j=0;j<rows.length;j++){
       const row=rows[j],h=height*weights[j]/total,widths=row.length===1?[w]:[(w-gutter)*split,(w-gutter)*(1-split)]
       let px=x
       for(let k=0;k<row.length;k++){
         const pw=widths[k],p=measurePart(row[k],pw,true),ph=h-p.headHeight-14
         if(ph<120){failed=true;break}
         try{
           const grid=layout({...p,minSide:minimum},{x:px+10,y:py+p.headHeight,w:pw-20,h:ph})
           result.push({...p,x:px,y:py,w:pw,h,grid})
         }catch(_){failed=true;break}
         px+=pw+gutter
       }
       if(failed)break
       py+=h+gutter
     }
     if(!failed)consider(result,'place-route')
   }
   if(!best||best.smallest<minimum)throw Error('路线回忆在当前比例过密，请增加成品张数或缩短文字；会保留照片和原话')
   return {...best,W,H,t,headings,headingSize,stats,statsY,foot,bottom,future,routeY}
 }
 // Confirmed month labels form a chronological notebook rail. The date
 // markers are discrete events rather than an invented proportional scale.
 // Leave the full caption and photo bounds untouched; if the rail is too
 // expensive for dense material, the normal story spread remains available.
 if(page.grammar==='month-timeline'){
   const rail=90,tx=x+rail,tw=w-rail
   const tparts=sourceParts.map(p=>measurePart(p,tw,true))
   const tspace=bottom-top-(tparts.length-1)*gap-tparts.reduce((sum,p)=>sum+p.headHeight+14,0)
   if(tspace>=tparts.length*120)for(const power of [0,.5,1,1.5,2]){
     const weights=tparts.map(p=>p.photos.length**power),sum=weights.reduce((a,b)=>a+b,0)
     let y=top;const result=[];let failed=false
     for(let i=0;i<tparts.length;i++){
       const p=tparts[i],ph=tspace*weights[i]/sum
       if(ph<120){failed=true;break}
       try{
         const grid=layout({...p,minSide:minimum},{x:tx+10,y:y+p.headHeight,w:tw-20,h:ph})
         result.push({...p,x:tx,y,w:tw,h:p.headHeight+ph+14,grid})
         y+=p.headHeight+ph+14+gap
       }catch(_){failed=true;break}
     }
     if(!failed)consider(result,'month-rail')
   }
   // For a dense timeline, a narrow text column next to the photos uses
   // the same row height twice, rather than stacking all titles above them.
   // Compare the independently measured side-by-side arrangement as well.
   const full=bottom-top-(sourceParts.length-1)*gap
   for(const fraction of [.27,.33,.39])for(const power of [0,.5,1,1.5]){
     const textW=tw*fraction,parts=sourceParts.map(p=>measurePart(p,textW,true))
     const weights=parts.map(p=>p.photos.length**power),sum=weights.reduce((a,b)=>a+b,0)
     let y=top;const result=[];let failed=false
     for(let i=0;i<parts.length;i++){
       const p=parts[i],ph=full*weights[i]/sum
       if(ph<p.headHeight+8||ph<144){failed=true;break}
       try{
         const grid=layout({...p,minSide:minimum},{x:tx+textW+10,y:y+10,w:tw-textW-20,h:ph-20})
         result.push({...p,x:tx,y,w:tw,h:ph,grid,timelineTextW:textW})
         y+=ph+gap
       }catch(_){failed=true;break}
     }
     if(!failed)consider(result,'month-rail')
   }
   // Four short month stories can be much more readable as a connected
   // 2x2 calendar spread, especially at 3:4. This is sequence, not elapsed
   // time: a skipped month does not get an invented empty panel.
   if(sourceParts.length===4){
     const gutter=26,cache=new Map(),splits=[.35,.42,.5,.58,.65]
     function panel(i,split,v){
       const key=[i,split,v].join(':')
       if(cache.has(key))return cache.get(key)
       const c=i%2,r=Math.floor(i/2),w0=(w-gutter)*split,h0=(bottom-top-gutter)*v
       const pw=c?w-gutter-w0:w0,ph=r?bottom-top-gutter-h0:h0
       const px=x+(c?w0+gutter:0),py=top+(r?h0+gutter:0)
       const p=measurePart(sourceParts[i],pw,true),photoHeight=ph-p.headHeight-14
       let value=null
       if(photoHeight>=120)try{
         const grid=layout({...p,minSide:minimum},{x:px+10,y:py+p.headHeight,w:pw-20,h:photoHeight})
         value={...p,x:px,y:py,w:pw,h:ph,grid}
       }catch(_){}
       cache.set(key,value);return value
     }
     for(const v of [.40,.5,.60])for(const a of splits)for(const b of splits){
       const result=[panel(0,a,v),panel(1,a,v),panel(2,b,v),panel(3,b,v)]
       if(result.every(Boolean))consider(result,'month-grid')
     }
   }
   if(best&&best.smallest>=minimum)return {...best,W,H,t,headings,headingSize,stats,statsY,foot,bottom,future}
   best=null
 }
 // Compare vertical sections and two-column story spreads. Each receives its
 // own measured text and photos; not just a colored outline around a grid.
 if(usable>=parts.length*145)for(const power of [0,.25,.5,.75,1,1.25,1.4,1.65,1.9,2.25]){
   const weights=parts.map(p=>p.photos.length**power),sum=weights.reduce((a,b)=>a+b,0)
   let y=top;const result=[];let failed=false
   for(let i=0;i<parts.length;i++){
     const p=parts[i],ph=usable*weights[i]/sum
     if(ph<120){failed=true;break}
     try{
       const frame={x:x+10,y:y+p.headHeight,w:w-20,h:ph}
       const grid=layout({...p,minSide:minimum},frame)
       result.push({...p,x,y,w,h:p.headHeight+ph+14,grid})
       y+=p.headHeight+ph+14+gap
     }catch(e){failed=true;break}
   }
   if(!failed)consider(result,'story-bands')
 }
 if(sourceParts.length===2)for(const f of [.34,.40,.46,.50,.54,.60,.66]){
   const widths=[(w-gap)*f,(w-gap)*(1-f)],result=[]
   let left=x,failed=false
   for(let i=0;i<2;i++){
     const pw=widths[i],p=measurePart(sourceParts[i],pw),height=bottom-top
     const ph=height-p.headHeight-14
     if(ph<145){failed=true;break}
     try{
       const grid=layout({...p,minSide:minimum},{x:left+10,y:top+p.headHeight,w:pw-20,h:ph})
       result.push({...p,x:left,y:top,w:pw,h:height,grid});left+=pw+gap
     }catch(e){failed=true;break}
   }
   if(!failed)consider(result,'story-columns')
 }
 if(usable<parts.length*145&&!best)throw Error('回忆文字较多，这种比例无法清楚排下；请增加成品张数或使用9:16，原话不会丢失')
 if(!best||best.smallest<minimum)throw Error('这一页的照片太密或太狭长，请增加成品张数，不会裁剪或删除图片')
 return {...best,W,H,t,headings,headingSize,stats,statsY,foot,bottom,future}
}
const seasonalRoles=[
 ['#eaf4d5','#214d29','#e64f83','#cada9a'], // spring
 ['#fff0cf','#72350f','#f4aa1d','#f5ce83'], // summer
 ['#e6f2f9','#124663','#ef654a','#b7d8e9'], // autumn
 ['#fff0f3','#6d304e','#e54378','#f0c9d6']  // winter
]
function seasonStyle(i){
 const [paper,ink,accent,panel]=seasonalRoles[i]
 if(contrast(ink,paper)<4.5||contrast(ink,panel)<4.5)throw Error('四季标题对比度不足')
 return {...THEMES.season,paper,ink,accent,panel,headingBg:ink,headingInk:paper,paletteName:['春·新绿','夏·暖阳','秋·晴蓝','冬·繁花'][i]}
}
function contrastStyle(i,theme){
 const colors=i===0?['#fff0d9','#71374c','#e64c77','#f5ccd4']:['#e8f4fb','#173e61','#e6ae18','#c8e0ed']
 const [paper,ink,accent,panel]=colors
 return {...THEMES[theme],paper,ink,accent,panel,headingBg:ink,headingInk:paper,paletteName:i===0?'A面·暖色':'B面·冷色'}
}
function drawComparisonBadge(ctx,g){
 const a=g.parts[0],b=g.parts[1],vertical=g.composition==='contrast-bands'
 const cx=vertical?g.W/2:(a.x+a.w+b.x)/2,cy=vertical?(a.y+a.h+b.y)/2:(a.y+a.h/2)
 const r=23;ctx.fillStyle='#fff7e3';ctx.fillRect(cx-r,cy-r,r*2,r*2)
 ctx.strokeStyle='#3c2847';ctx.lineWidth=2;ctx.strokeRect(cx-r,cy-r,r*2,r*2)
 font(ctx,'sans-serif',27,'bold');ctx.fillStyle='#3c2847';ctx.textBaseline='top'
 ctx.fillText('VS',cx-ctx.measureText('VS').width/2,cy-17)
}
function renderCompact(ctx,page,ratio,images,scratch){
 const g=compactGeometry(ctx,page,ratio,images),{W,H}=g
 // The largest story owns the outer paper; independent section palettes
 // remain visible. Keep the measured page font so geometry never shifts.
 const lead=page.sections.reduce((a,b)=>b.photos.length>a.photos.length?b:a)
 const t=page.grammar==='place-route'?{...palette('travel',samplePhotos(scratch,page.photos,images,page.heroId)),font:THEMES.travel.font}:page.grammar==='four-seasons'?{...THEMES.season,headingBg:'#315447',headingInk:'#f5f3e3',paletteName:'四季画册'}:{...palette(lead.theme,samplePhotos(scratch,lead.photos,images,lead.heroId)),font:THEMES[page.theme].font}
 paper(ctx,t,page.grammar==='four-seasons'?'season':page.grammar==='place-route'?'travel':lead.theme,W,H)
 if(g.headings.length){
   const kind=page.grammar==='four-seasons'?'season':page.grammar==='place-route'?'travel':page.grammar==='month-timeline'?'month':page.grammar==='contrast-pair'?'contrast':lead.theme
   const ink=editorialHeader(ctx,{x:42,y:24,w:W-84,h:g.headings.length*(g.headingSize+9)+15},t,kind)
   text(ctx,g.headings,54,36,g.headingSize,t.font,ink,'bold')
 }
 if(g.stats.length){
   const cell=(W-108)/3
   g.stats.forEach((s,i)=>{ctx.fillStyle=t.panel;ctx.fillRect(54+i*cell,g.statsY,cell-9,48);text(ctx,[s],64+i*cell,g.statsY+5,32,'sans-serif',t.ink,'bold')})
 }
 if(page.grammar==='place-route'){
   text(ctx,['本页路线示意 · 按回忆顺序 · 非地理比例'],54,g.routeY+3,29,'sans-serif',t.ink,'bold')
 }
 for(const part of g.parts){
   const s=page.grammar==='four-seasons'?seasonStyle(part.index):page.grammar==='contrast-pair'?contrastStyle(part.index,part.theme):palette(part.theme,samplePhotos(scratch,part.photos,images,part.heroId))
   ctx.fillStyle=s.paper;ctx.fillRect(part.x,part.y,part.w,part.h)
   const bandH=part.titleLines.length*(part.titleSize+9)+10
   const kind=page.grammar==='four-seasons'?'season':page.grammar==='place-route'?'travel':page.grammar==='month-timeline'?'month':page.grammar==='contrast-pair'?'contrast':part.theme
   const titleInk=editorialHeader(ctx,{x:part.x+12,y:part.y+8,w:(part.timelineTextW||part.w)-24,h:bandH},s,kind)
   ctx.strokeStyle=s.panel;ctx.lineWidth=2;ctx.strokeRect(part.x+1,part.y+1,part.w-2,part.h-2)
   if(page.grammar==='place-route'){
     // Ticket perforation and corner stripes stay inside the frame margin.
     ctx.strokeStyle=s.accent;ctx.lineWidth=2;ctx.setLineDash([5,7])
     ctx.beginPath();ctx.moveTo(part.x+5,part.y+6);ctx.lineTo(part.x+5,part.y+part.h-6);ctx.stroke()
     ctx.setLineDash([])
   }
   let y=text(ctx,part.titleLines,part.x+28,part.y+16,part.titleSize,s.font,titleInk,'bold')
   if(part.highlightLines.length)y=drawHighlight(ctx,part.highlightLines,part.x+28,y+3,s)
   if(part.quoteLines.length)text(ctx,part.quoteLines,part.x+28,y+5,part.quoteSize,'sans-serif',s.ink)
   for(const b of part.grid.boxes){
      photoFrame(ctx,b,page.grammar==='four-seasons'?'season':page.grammar==='place-route'?'travel':part.theme,s,b.id===part.heroId)
      ctx.drawImage(images[b.id],b.photo.x,b.photo.y,b.photo.w,b.photo.h)
      drawCaption(ctx,b,s)
   }
 }
 if(g.composition==='place-route'){
   // Numbered cards establish reading order. Travel-line arrows only pass
   // through reserved gaps, never pretending to map physical distance.
   ctx.strokeStyle=t.ink;ctx.lineWidth=3;ctx.setLineDash([5,5])
   for(let i=1;i<g.parts.length;i++){
     const a=g.parts[i-1],b=g.parts[i]
     ctx.beginPath()
     if(Math.abs(a.y-b.y)<1){
       const y=a.y+34,start=a.x+a.w+4,end=b.x-4
       ctx.moveTo(start,y);ctx.lineTo(end,y);ctx.stroke();ctx.setLineDash([])
       ctx.beginPath();ctx.moveTo(end-8,y-6);ctx.lineTo(end,y);ctx.lineTo(end-8,y+6);ctx.stroke()
     }else{
       const y=(a.y+a.h+b.y)/2,from=a.x+a.w/2,to=b.x+b.w/2
       ctx.moveTo(from,a.y+a.h+4);ctx.lineTo(from,y);ctx.lineTo(to,y);ctx.lineTo(to,b.y-4);ctx.stroke();ctx.setLineDash([])
       ctx.beginPath();ctx.moveTo(to-6,b.y-12);ctx.lineTo(to,b.y-4);ctx.lineTo(to+6,b.y-12);ctx.stroke()
     }
     ctx.setLineDash([5,5])
   }
   ctx.setLineDash([])
 }
 if(g.composition==='month-rail'){
   // Only the reserved left rail is used for these visual anchors.
   const cx=77,ys=g.parts.map(p=>p.y+35)
   ctx.strokeStyle=t.ink;ctx.lineWidth=3;ctx.setLineDash([6,6]);ctx.beginPath();ctx.moveTo(cx,ys[0]);ctx.lineTo(cx,ys[ys.length-1]);ctx.stroke();ctx.setLineDash([])
   g.parts.forEach((part,i)=>{
     const m=monthLabel(part.title),cy=ys[i]
     ctx.fillStyle=t.headingBg;ctx.fillRect(cx-33,cy-26,66,52)
     font(ctx,'sans-serif',27,'bold');ctx.fillStyle=t.headingInk;ctx.textBaseline='top'
     ctx.fillText(m.label,cx-ctx.measureText(m.label).width/2,cy-17)
     ctx.strokeStyle=t.ink;ctx.beginPath();ctx.moveTo(cx+33,cy);ctx.lineTo(part.x-4,cy);ctx.stroke()
   })
 }
 if(g.composition==='month-grid'){
   // A left-to-right arrow in each central gutter, and a tiny next-row
   // connector in the inter-row gap. All geometry is outside photos.
   ctx.strokeStyle=t.ink;ctx.lineWidth=3
   for(const [a,b] of [[g.parts[0],g.parts[1]],[g.parts[2],g.parts[3]]]){
     const cy=a.y+34,x0=a.x+a.w+4,x1=b.x-4
     ctx.beginPath();ctx.moveTo(x0,cy);ctx.lineTo(x1,cy);ctx.lineTo(x1-6,cy-5);ctx.moveTo(x1,cy);ctx.lineTo(x1-6,cy+5);ctx.stroke()
   }
   const cy=g.parts[0].y+g.parts[0].h+13
   ctx.setLineDash([8,8]);ctx.beginPath();ctx.moveTo(g.parts[1].x+g.parts[1].w-10,cy);ctx.lineTo(g.parts[2].x+10,cy);ctx.stroke();ctx.setLineDash([])
   ctx.beginPath();ctx.moveTo(g.parts[2].x+10,cy);ctx.lineTo(g.parts[2].x+18,cy-5);ctx.moveTo(g.parts[2].x+10,cy);ctx.lineTo(g.parts[2].x+18,cy+5);ctx.stroke()
 }
 if(page.grammar==='contrast-pair')drawComparisonBadge(ctx,g)
 if(g.future.height)drawFuture(ctx,g.future,42,g.bottom+6,W-84,t)
 if(g.foot.length)text(ctx,g.foot,54,g.bottom+g.future.height+14,33,t.font,t.ink)
 return {coverage:g.coverage,minPhotoSide:g.smallest,heroRelative:Math.min(...g.parts.map(p=>p.grid.heroRelative)),composition:g.composition,sectionCount:g.parts.length,palette:t.paletteName}
}
function preflight(ctx,pages,ratio){
 // Use the real canvas font metrics without drawing to the visible preview.
 const dry={measureText(s){ctx.font=this.font;return ctx.measureText(s)}}
 for(const method of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash','fillText','drawImage'])dry[method]=()=>{}
 const results=[]
 for(let i=0;i<pages.length;i++){
  try{
   const p=pages[i],images=Object.fromEntries(p.photos.map(x=>[x.id,x]))
   if(p.sections){const g=compactGeometry(ctx,p,ratio,images);results.push({coverage:g.coverage,minPhotoSide:g.smallest,composition:g.composition})}
   else{const h=render(dry,p,ratio,images);results.push({coverage:h.coverage,minPhotoSide:h.minPhotoSide,composition:h.composition,heroRelative:h.heroRelative,alternativeAvailable:!!h.alternativeAvailable,alternativeApplied:!!h.alternativeApplied})}
  }catch(e){const failure=Error('第 '+(i+1)+' 张：'+e.message);failure.pageIndex=i;throw failure}
 }
 return results
}
function render(ctx,page,ratio,images,scratch){
 if(page.sections)return renderCompact(ctx,page,ratio,images,scratch)
 const [W,H]=RATIOS[ratio],t=palette(page.theme,page.paletteChoice?null:samplePhotos(scratch,page.photos,images,page.heroId),page.paletteChoice)
 paper(ctx,t,page.theme,W,H)
 let y=45
 const titleSize=Array.from(page.title).length<=11?84:65
 const headings=wrap(ctx,page.title,W-108,titleSize,t.font,'bold')
 const titleInk=editorialHeader(ctx,{x:42,y:y-10,w:W-84,h:headings.length*(titleSize+9)+10},t,page.theme)
 if(['season','milestone','food'].includes(page.theme)){
   font(ctx,t.font,titleSize,'bold');ctx.fillStyle=titleInk;ctx.textBaseline='top'
   headings.forEach((line,i)=>ctx.fillText(line,(W-ctx.measureText(line).width)/2,y+i*(titleSize+9)))
   y+=headings.length*(titleSize+9)+10
 }else{y=text(ctx,headings,54,y,titleSize,t.font,titleInk,'bold')+10}
 if(page.chapter&&page.chapter!=='生活碎片'){y=text(ctx,wrap(ctx,page.chapter,W-108,33,t.font),54,y,33,t.font,t.accentInk)+8}
 y=drawHighlight(ctx,wrap(ctx,highlightLabel(page.highlight),W-130,26,'sans-serif','bold'),54,y,t)
 const quote=wrap(ctx,page.quote,W-134,36,'sans-serif')
 if(quote.length){ctx.fillStyle=t.accent;ctx.fillRect(54,y+4,5,quote.length*45-8);y=text(ctx,quote,74,y,36,'sans-serif',t.ink)+25}else y+=12
 const foot=wrap(ctx,page.refl,W-108,33,t.font),footerHeight=foot.length?(foot.length*42+34):0
 const future=futureGeometry(ctx,page.future,W-84)
 const roof=H-60-footerHeight-future.height
 if(roof-y<360)throw Error('这一页文字太多，请精简标题或回忆，原话不会丢失')
 const photos=page.photos.map(p=>photoWithCaption(ctx,p,images,(page.crops||[]).find(x=>x.id===p.id)?.crop))
 const minimum=photos.length>8?150:90
 const grid=layout({...page,photos,minSide:minimum},{x:42,y,w:W-84,h:roof-y})
 if(grid.smallest<minimum)throw Error('照片太密或比例悬殊，请增加成品张数')
 for(const b of grid.boxes){
   const {photo:p}=b
   photoFrame(ctx,b,page.theme,t,b.id===page.heroId)
   const im=images[b.id],crop=(page.crops||[]).find(x=>x.id===b.id)?.crop
   if(crop){const src=page.photos.find(x=>x.id===b.id),r=cropRect(im.width||src.width,im.height||src.height,crop);ctx.drawImage(im,r.x,r.y,r.w,r.h,p.x,p.y,p.w,p.h)}
   else ctx.drawImage(im,p.x,p.y,p.w,p.h)
   drawCaption(ctx,b,t)
 }
 const decorations=ornaments.placements(grid.boxes,{x:42,y,w:W-84,h:roof-y},page.theme)
 for(const decoration of decorations)ornaments.draw(ctx,decoration,t)
 if(future.height)drawFuture(ctx,future,42,roof+10,W-84,t)
 if(foot.length)text(ctx,foot,54,roof+future.height+20,33,t.font,t.ink)
 return {coverage:grid.coverage,minPhotoSide:grid.smallest,heroRelative:grid.heroRelative,composition:grid.composition,palette:t.paletteName,decorations,alternativeAvailable:!!grid.alternativeAvailable,alternativeApplied:!!grid.alternativeApplied}
}
module.exports={render,wrap,preflight,seasonStyle,contrastStyle,editorialHeader}
