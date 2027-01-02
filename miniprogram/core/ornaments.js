// Theme-specific original vector details, only in measured empty space.
// No personal inference, extra words, external icon assets or image overlays.
function overlaps(a,b){return a.x<b.x+b.w&&b.x<a.x+a.w&&a.y<b.y+b.h&&b.y<a.y+a.h}
function safePhotoArea(boxes){
 return boxes.flatMap(b=>{
  const p=b.photo,area=[{x:p.x-17,y:p.y-17,w:p.w+34,h:p.h+34}]
  if(b.caption)area.push({x:b.box.x+3,y:p.y+p.h+5,w:b.box.w-6,h:b.caption.height+21})
  return area
 })
}
function distance(a,b){
 const dx=Math.max(0,a.x-(b.x+b.w),b.x-(a.x+a.w))
 const dy=Math.max(0,a.y-(b.y+b.h),b.y-(a.y+a.h))
 return Math.hypot(dx,dy)
}
function placements(boxes,rect,theme){
 if(boxes.length>8||!boxes.length)return []
 const occupied=safePhotoArea(boxes),out=[],max=boxes.length<=5?2:1
 // Pick from a small deterministic set of positions. Favor negative space
 // adjacent to photos, not arbitrary floating decor at the center of a page.
 for(let i=0;i<max;i++){
   let best=null
   for(const [w,h] of [[154,112],[126,96],[100,80]]){
     if(w>rect.w||h>rect.h)continue
     const xs=[0,Math.max(0,rect.w-w)]
     const ys=[0,Math.max(0,rect.h-h)]
     for(let x=24;x<rect.w-w;x+=24)xs.push(x)
     for(let y=24;y<rect.h-h;y+=24)ys.push(y)
     for(const x of xs)for(const y of ys){
       const r={x:rect.x+x,y:rect.y+y,w,h}
       if(occupied.some(b=>overlaps(r,b))||out.some(b=>distance(r,b)<120))continue
       const near=Math.min(...occupied.map(b=>distance(r,b)))
       if(near>180)continue
       const edge=Math.min(x,rect.w-x-w)
       const score=w*.32-near*.4-edge*.13
       if(!best||score>best.score)best={...r,score,kind:theme+'-'+i}
     }
     if(best)break
   }
   if(!best)break
   out.push(best)
 }
 return out.map(({score,...r})=>r)
}
function draw(ctx,r,t){
 const {x,y,w,h,kind}=r
 const X=a=>x+a*w/100,Y=b=>y+b*h/100
 const line=(p,color=t.ink,width=2,closed=false,fill=null)=>{
  ctx.beginPath();p.forEach(([a,b],i)=>i?ctx.lineTo(X(a),Y(b)):ctx.moveTo(X(a),Y(b)))
  if(closed)ctx.closePath()
  if(fill){ctx.fillStyle=fill;ctx.fill()}
  if(color){ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke()}
 }
 const box=(a,b,c,d,color)=>{ctx.fillStyle=color;ctx.fillRect(X(a),Y(b),c*w/100,d*h/100)}
 const polygon=(p,fill=t.panel,stroke=t.ink,width=2)=>line(p,stroke,width,true,fill)
 const star=(cx,cy,rx,ry,color)=>polygon([[cx,cy-ry],[cx+rx*.30,cy-ry*.28],[cx+rx,cy],[cx+rx*.30,cy+ry*.28],[cx,cy+ry],[cx-rx*.30,cy+ry*.28],[cx-rx,cy],[cx-rx*.30,cy-ry*.28]],color,null)
 const accent=t.accent,ink=t.ink,paper=t.paper,panel=t.panel
 switch(kind){
 case 'travel-0': // original compass-rose stamp
  box(8,10,86,82,panel);box(3,5,86,82,paper)
  ctx.strokeStyle=ink;ctx.lineWidth=2;ctx.strokeRect(X(3),Y(5),w*.86,h*.82)
  for(let a=11;a<86;a+=11){box(a,5,3,5,accent);box(a,82,3,5,accent)}
  polygon([[46,14],[54,38],[76,47],[54,54],[46,76],[38,54],[16,47],[38,38]],panel,ink,2)
  polygon([[46,14],[54,38],[46,47],[38,38]],accent,ink,1.5);break
 case 'travel-1': // boarding-pass / paper airplane
  ctx.setLineDash([5,5]);line([[6,77],[28,59],[50,73],[65,52]],ink,2);ctx.setLineDash([])
  polygon([[30,17],[93,7],[69,64],[59,39]],panel,ink,2)
  line([[30,17],[59,39],[93,7]],ink,2);star(17,45,9,13,accent);break
 case 'memory-0': // envelope and little heart
  polygon([[9,30],[85,19],[93,73],[17,85]],panel,ink,2)
  line([[9,30],[51,56],[85,19]],ink,2)
  polygon([[51,53],[40,37],[29,35],[24,44],[27,53],[51,72],[74,47],[70,35],[61,34]],accent,ink,1);break
 case 'memory-1': // overlapping paper conversation bubbles, no invented speech
  polygon([[10,10],[73,10],[73,53],[47,53],[35,75],[35,53],[10,53]],panel,ink,2)
  polygon([[44,34],[92,34],[92,78],[78,78],[78,90],[64,78],[44,78]],paper,ink,2)
  box(55,50,5,5,accent);box(65,50,5,5,accent);box(75,50,5,5,accent);break
 case 'food-0': // hand-drawn menu receipt
  polygon([[18,7],[82,7],[82,87],[74,79],[66,87],[58,79],[50,87],[42,79],[34,87],[26,79],[18,87]],paper,ink,2)
  box(25,15,50,8,panel);line([[29,37],[69,37]],ink,2)
  line([[29,50],[61,50]],ink,2);line([[29,63],[74,63]],accent,3);break
 case 'food-1': // little fork and plate symbol
  polygon([[33,22],[62,12],[84,31],[91,55],[75,79],[44,87],[20,70],[13,45]],panel,ink,2)
  polygon([[38,32],[62,25],[78,42],[78,62],[61,74],[39,68],[28,51]],paper,ink,2)
  line([[8,9],[8,31],[8,85]],ink,3);line([[1,9],[1,29],[8,32],[15,29],[15,9]],ink,2);star(59,49,13,17,accent);break
 case 'milestone-0': // achievement star, not a claim of a real award
  polygon([[48,8],[60,26],[86,26],[78,53],[90,76],[61,77],[48,92],[35,77],[8,76],[20,53],[12,26],[36,26]],panel,ink,2)
  star(48,50,23,30,accent);break
 case 'milestone-1': // open notebook / next chapter
  polygon([[8,19],[46,26],[50,37],[54,26],[92,19],[92,76],[54,83],[50,90],[46,83],[8,76]],panel,ink,2)
  line([[50,37],[50,89]],ink,2);line([[19,36],[39,40]],ink,2);line([[61,41],[81,35]],ink,2);star(78,13,9,13,accent);break
 case 'season-0': // botanical pressed leaf
  polygon([[17,78],[25,42],[48,19],[87,8],[80,41],[60,66],[17,78]],panel,ink,2)
  line([[12,86],[70,26]],ink,2.5);line([[36,63],[32,41],[48,48],[47,28],[60,35]],ink,1.5);star(89,70,7,10,accent);break
 case 'season-1': // sun + small flower like printed ephemera
  star(55,47,30,40,accent);polygon([[55,26],[73,39],[71,61],[55,72],[39,61],[37,39]],panel,ink,2)
  star(15,16,10,13,ink);star(87,80,8,11,ink);break
 case 'scrapbook-0':
 default:
  if(kind==='scrapbook-1'){polygon([[12,14],[84,27],[90,60],[17,49]],panel,ink,2);line([[23,25],[76,36]],accent,3);star(68,76,15,18,accent)}
  else{star(47,50,34,40,accent);star(82,21,11,14,ink);star(16,80,9,12,ink)}
 }
}
module.exports={placements,safePhotoArea,overlaps,draw}
