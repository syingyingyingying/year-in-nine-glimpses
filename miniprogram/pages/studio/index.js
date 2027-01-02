const P=require('../../core/planner'), L=require('../../core/local'), R=require('../../core/render')
const Sample=require('../../core/sample'), Batch=require('../../core/batch_story')
const PHOTO_FILTERS=[
 {key:'all',label:'全部',match:()=>true},
 {key:'unlinked',label:'未关联',match:p=>!p.assigned},
 {key:'linked',label:'已关联',match:p=>!!p.assigned},
 {key:'selected',label:'已选',match:p=>p.selected},
 {key:'uncaptioned',label:'缺图注',match:p=>!p.caption},
 {key:'focus',label:'重点/星标',match:p=>p.groupFocus||p.priority},
 {key:'missing',label:'缺图',match:p=>p.missing}
]
const message=e=>e&&(e.message||e.errMsg)||'操作未完成'
function modal(content){return L.wxCall(wx.showModal.bind(wx),{title:'YING',content,confirmText:'确定'})}
function fail(e){wx.showModal({title:'暂未完成',content:message(e),showCancel:false})}
function downloadImage(canvas,path){return new Promise((resolve,reject)=>{const im=canvas.createImage();im.onload=()=>resolve(im);im.onerror=()=>reject(Error('有照片无法解码，请返回检查素材'));im.src=path})}
async function privacy(){if(typeof wx.requirePrivacyAuthorize==='function')await L.wxCall(wx.requirePrivacyAuthorize.bind(wx))}
Page({
 data:{pageCropOpen:false,pageCropPhotos:[],cropPhoto:null,cropValues:null,cropPreviewWidth:0,cropPreviewHeight:0,cropSides:[{key:"left",label:"左"},{key:"right",label:"右"},{key:"top",label:"上"},{key:"bottom",label:"下"}],cropCount:0,pageHeroes:[],heroChoice:'',heroId:'',heroWarning:false,pagePalettes:[],pagePaletteChoice:'',copyCustomized:false,batchStoryOpen:false,batchStoryInput:'',batchStoryStale:false,batchStoryPreview:[],batchStoryCount:0,batchStoryPhotos:0,alternateAvailable:false,alternateApplied:false,alternateChosen:false,highlightSummary:[],highlightChoices:P.HIGHLIGHTS.map(h=>h.label),highlightIndex:0,highlightPrompt:P.HIGHLIGHTS[0].prompt,memoryHighlight:'',autoDensityNote:'',maxPhotos:P.MAX_PHOTOS,maxPages:P.MAX_PAGES,perPage:P.PER_PAGE,minPages:0,invalidCount:false,storageMiB:0,styleLabels:P.STORY_STYLES.map(s=>s.label),storyViews:[],exporting:false,exportSaved:0,exportFailed:0,exportMessage:'',exportCurrentSaved:false,overviewOpen:false,proofing:false,proofMessage:'',proofCount:0,pageCaptionsOpen:false,pageCaptionEdits:[],pageCopyOpen:false,pageCopyFields:[],reviewPages:[],reviewCount:0,reviewWarnings:0,reviewPhotos:0,reviewUnlinked:0,transferMode:false,transferIds:[],transferOptions:[],transferLabels:[],undoTransferAvailable:false,activeSelected:0,memoryPositions:[],selectedPositions:[],orderedSelected:[],undoOrder:false,futureOpen:false,futureFields:P.FUTURE_FIELDS,captionMode:false,batchCaptionText:'',batchPhotoIds:[],draft:P.initial(),scopes:P.SCOPES,ratios:Object.keys(P.RATIOS),selected:[],tiles:[],photoFilter:'all',photoFilters:[],visibleTiles:[],hiddenSelected:0,visibleSelected:0,selectableCount:0,editing:'',memoryTitle:'',memoryText:'',busy:false,step:'edit',pageIndex:0,pageCount:0,canvasHeight:604,status:'',missing:[]},
 onLoad(){
  try{const d=L.read(wx),pending=d.pending||{};this.setData({batchStoryOpen:!!d.batchStory,editing:pending.editing||'',memoryTitle:pending.title||'',memoryText:pending.text||'',...this.highlightView(pending.highlight||'')});this.refresh(d,(pending.selected||[]).filter(id=>d.photos.some(p=>p.id===id)))}catch(e){fail(e);this.setData({status:'旧草稿无法读取；未覆盖原草稿，请先检查。',blocked:true})}
 },
 refresh(d,selected=this.data.selected){
   const assigned=new Map();d.memories.forEach(m=>m.photoIds.forEach(id=>assigned.set(id,m)))
   const moving=this.data.transferMode,active=moving?this.data.transferIds:selected,set=new Set(active),missing=L.missing(wx,d),missingSet=new Set(missing),editing=this.data.editing
   const memoryIds=d.memories.map(m=>m.id),by=new Map(d.photos.map(p=>[p.id,p]))
   const previous=this.lastMemoryMove
   const undoOrder=!!previous&&JSON.stringify(memoryIds)===JSON.stringify(previous.after)
   const tiles=d.photos.map((p,i)=>{const m=assigned.get(p.id),unavailable=missingSet.has(p.id);return {...p,number:i+1,selected:set.has(p.id),assigned:m?.id||'',storyName:m?(m.title||'一段回忆'):'',missing:unavailable,selectable:!unavailable&&(moving||!m||m.id===editing)}})
   const options=[{label:'请选择目标回忆'},{id:null,label:'移回生活碎片（未关联）'},...d.memories.map((m,i)=>({id:m.id,label:(i+1)+'. '+(m.title||'一段回忆')}))]
   const undoTransferAvailable=!!this.lastTransfer&&JSON.stringify(P.associationSnapshot(d))===JSON.stringify(this.lastTransfer.after)
   const perPage=P.pageCapacity(d),minPages=Math.ceil(d.photos.length/perPage)
   const stale=!!d.batchStory&&d.batchStory.basis!==Batch.basis(d)
   if(stale)this.resetBatchPreview()
   this.setData({batchStoryInput:d.batchStory?.input||'',batchStoryStale:stale,sampleAvailable:Sample.canStart(d),highlightSummary:P.highlightSummary(d),perPage,minPages,invalidCount:!!d.count&&(d.count<minPages||d.count>d.photos.length&&d.photos.length>0),storageMiB:Math.round(L.totalBytes(d)/1024/1024*10)/10,storyViews:d.memories.map(m=>({...m,highlightLabel:P.highlightLabel(m.highlight),styleIndex:Math.max(0,P.STORY_STYLES.findIndex(s=>s.key===(m.style||'auto'))),styleLabel:(m.style&&m.style!=='auto'?'自选：':'推荐：')+P.THEMES[P.storyTheme(m)].label})),transferOptions:options,transferLabels:options.map(o=>o.label),undoTransferAvailable,activeSelected:active.length,memoryPositions:memoryIds.map((_,i)=>'第 '+(i+1)+' 段'),selectedPositions:selected.map((_,i)=>'第 '+(i+1)+' 张'),
   orderedSelected:selected.map(id=>by.get(id)).filter(Boolean),undoOrder,draft:d,futureFields:P.FUTURE_FIELDS.map(f=>({...f,value:(d.future||{})[f.key]||''})),selected,tiles,missing,...this.photoView(tiles,this.data.photoFilter)})
 },
 // Filtering is a view, never a change to photo numbering or pending selection.
 photoView(tiles,key){
   const filter=PHOTO_FILTERS.find(f=>f.key===key)||PHOTO_FILTERS[0],visibleTiles=tiles.filter(filter.match)
   const visibleSelected=visibleTiles.filter(p=>p.selected).length
   return {photoFilter:filter.key,photoFilters:PHOTO_FILTERS.map(f=>({key:f.key,label:f.label,count:tiles.filter(f.match).length})),
    visibleTiles,visibleSelected,hiddenSelected:tiles.filter(p=>p.selected).length-visibleSelected,selectableCount:visibleTiles.filter(p=>p.selectable&&!p.selected).length}
 },
 filterPhotos(e){
   if(this.data.busy||this.data.blocked)return
   const key=e.currentTarget.dataset.key
   if(PHOTO_FILTERS.some(f=>f.key===key))this.setData(this.photoView(this.data.tiles,key))
 },
 selectVisible(){
   if(this.data.busy||this.data.blocked||!this.data.selectableCount)return
   try{const selected=new Set(this.data.transferMode?this.data.transferIds:this.data.selected);for(const p of this.data.visibleTiles)if(p.selectable)selected.add(p.id)
    this.applyPhotoSelection([...selected])
   }catch(e){fail(e)}
 },
 deselectVisible(){
   if(this.data.busy||this.data.blocked||!this.data.visibleSelected)return
   try{const visible=new Set(this.data.visibleTiles.map(p=>p.id));this.applyPhotoSelection((this.data.transferMode?this.data.transferIds:this.data.selected).filter(id=>!visible.has(id)))}
   catch(e){fail(e)}
 },
 applyPhotoSelection(ids){
   if(this.data.transferMode){this.setData({transferIds:ids});this.refresh(this.data.draft)}
   else this.keepPending(this.working({selected:ids}))
 },
 enterTransfer(){
   if(this.data.busy||this.data.blocked||this.data.transferMode)return
   if(this.data.batchStoryOpen||this.data.draft.batchStory||this.data.editing||this.data.memoryTitle||this.data.memoryText||this.data.memoryHighlight||this.data.selected.length||this.data.batchCaptionText){fail(Error('请先保存或取消未完成的回忆、选图及批量图注'));return}
   if(!this.data.draft.memories.length){fail(Error('请先保存至少一段回忆'));return}
   this.setData({transferMode:true,transferIds:[],photoFilter:'all',status:''});this.refresh(this.data.draft)
 },
 exitTransfer(){
   if(this.data.busy||!this.data.transferMode)return
   this.setData({transferMode:false,transferIds:[],photoFilter:'all'});this.refresh(this.data.draft)
 },
 async transferTo(e){
   if(this.data.busy||this.data.blocked||!this.data.transferMode||!this.data.transferIds.length)return
   const dest=this.data.transferOptions[Number(e.detail.value)]
   if(!dest||dest.id===undefined)return
   this.setData({busy:true})
   try{
    const result=P.transferPhotos(this.data.draft,this.data.transferIds,dest.id)
    if(!result.moved){this.setData({status:'所选照片已经全部在目标位置，无需移动'});return}
    const detail=result.sources.slice(0,3).map(s=>s.name+'：'+s.count+' 张').join('；')+(result.sources.length>3?' 等 '+result.sources.length+' 类来源':'')
    const confirmed=await modal('从 '+detail+' 移动 '+result.moved+' 张到「'+dest.label+'」？原照片、原话和图注不变，照片追加到目标回忆末尾。')
    if(!confirmed.confirm)return
    L.write(wx,result.draft)
    this.lastTransfer={before:result.before,after:result.after}
    this.setData({transferMode:false,transferIds:[],photoFilter:'all',status:'已移动 '+result.moved+' 张，可撤销最近一次归类'})
    this.refresh(result.draft)
   }catch(e){fail(e)}finally{this.setData({busy:false})}
 },
 undoPhotoTransfer(){
   if(this.data.busy||this.data.blocked||this.data.transferMode||!this.data.undoTransferAvailable||this.data.editing||this.data.selected.length||this.data.memoryText||this.data.memoryTitle||this.data.memoryHighlight)return
   const previous=this.lastTransfer
   try{const d=P.undoTransfer(this.data.draft,previous.before,previous.after);L.write(wx,d);this.lastTransfer=null;this.refresh(d);this.setData({status:'已恢复照片原归类及位置；文字、图注和星标保持'})}
   catch(e){fail(e)}
 },
 commit(d){L.write(wx,d);this.refresh(d)},
 keepPending(pending){if(this.data.batchStoryOpen||this.data.draft.batchStory)throw Error('请先完成或退出批量故事编辑');const d=P.clone(this.data.draft);d.pending=pending;L.write(wx,d);this.setData({editing:pending?pending.editing:'',memoryTitle:pending?pending.title:'',memoryText:pending?pending.text:'',...this.highlightView(pending?.highlight||'')});this.refresh(d,pending?pending.selected:[])},
 highlightView(key){const index=Math.max(0,P.HIGHLIGHTS.findIndex(h=>h.key===key));return {memoryHighlight:P.HIGHLIGHTS[index].key,highlightIndex:index,highlightPrompt:P.HIGHLIGHTS[index].prompt}},
 working(overrides={}){return {editing:this.data.editing,title:this.data.memoryTitle,text:this.data.memoryText,selected:this.data.selected,...(this.data.memoryHighlight||this.data.draft.pending?.highlight!==undefined?{highlight:this.data.memoryHighlight}:{}),...overrides}},
 chooseHighlight(e){if(this.data.busy||this.data.blocked||this.data.transferMode)return;const choice=P.HIGHLIGHTS[Number(e.detail.value)];if(!choice)return;try{this.keepPending(this.working({highlight:choice.key}))}catch(e){fail(e);this.setData(this.highlightView(this.data.memoryHighlight))}},
 toggleFuture(){if(!this.data.busy&&!this.data.blocked)this.setData({futureOpen:!this.data.futureOpen})},
 changeFuture(e){if(this.data.busy||this.data.blocked)return;try{this.commit(P.setFuture(this.data.draft,e.currentTarget.dataset.key,e.detail.value))}catch(e){fail(e);this.refresh(this.data.draft)}},
 toggleFutureShare(e){if(this.data.busy||this.data.blocked)return;try{this.commit(P.setFutureShare(this.data.draft,!!e.detail.value))}catch(e){fail(e)}},
 selectScope(e){if(this.data.busy||this.data.blocked)return;const d=P.clone(this.data.draft);d.scope=Number(e.detail.value);try{this.commit(d)}catch(e){fail(e)}},
 selectRatio(e){if(this.data.busy||this.data.blocked)return;const d=P.clone(this.data.draft);d.ratio=this.data.ratios[Number(e.detail.value)];try{this.commit(d)}catch(e){fail(e)}},
 ninePages(){if(this.data.busy||this.data.blocked)return;if(this.data.minPages>9){fail(Error('当前照片至少需要 '+this.data.minPages+' 张成品；请使用自动张数，不会丢弃照片'));return}try{const d=P.clone(this.data.draft);d.count=9;this.commit(d)}catch(e){fail(e)}},
 toggleDense(e){if(this.data.busy||this.data.blocked)return;try{const d=P.clone(this.data.draft);d.dense=!!e.detail.value;this.commit(d)}catch(e){fail(e)}},
 autoPages(){if(this.data.busy||this.data.blocked)return;try{const d=P.clone(this.data.draft);d.count=0;this.commit(d)}catch(e){fail(e)}},
 changeCount(e){if(this.data.busy||this.data.blocked)return;const value=e.detail.value.trim();const d=P.clone(this.data.draft);d.count=value?Number(value):0;try{this.commit(d)}catch(e){fail(e);this.setData({draft:this.data.draft})}},
 changeText(e){if(this.data.busy||this.data.blocked)return;const d=P.clone(this.data.draft);d[e.currentTarget.dataset.key]=e.detail.value;try{this.commit(d)}catch(e){fail(e)}},
 resetBatchPreview(){this.batchProof=null;this.setData({batchStoryPreview:[],batchStoryCount:0,batchStoryPhotos:0})},
 startBatchStory(){
  if(this.data.busy||this.data.blocked||this.data.transferMode||!this.data.draft.photos.length)return
  if(Batch.pendingSingle(this.data.draft)||this.data.batchCaptionText){fail(Error('请先保存或取消当前选图、回忆或批量图注'));return}
  this.resetBatchPreview();this.setData({batchStoryOpen:true})
 },
 inputBatchStory(e){
  if(this.data.busy||this.data.blocked||!this.data.batchStoryOpen)return
  try{this.commit(Batch.setInput(this.data.draft,e.detail.value));this.resetBatchPreview()}
  catch(e){fail(e);this.refresh(this.data.draft)}
 },
 previewBatchStory(){
  if(this.data.busy||this.data.blocked||!this.data.batchStoryOpen)return
  try{const proof=Batch.preview(this.data.draft,L.missing(wx,this.data.draft));this.batchProof=proof;this.setData({batchStoryPreview:proof.records,batchStoryCount:proof.count,batchStoryPhotos:proof.photoCount})}
  catch(e){this.resetBatchPreview();fail(e)}
 },
 async rebindBatchStory(){
  if(this.data.busy||this.data.blocked||!this.data.batchStoryStale)return
  this.setData({busy:true})
  try{const r=await modal('照片编号或归属已改变。保留你写的文字，使用现在的编号重新核对？必须再看一次图文预览，尚不保存回忆。');if(!r.confirm)return
   this.commit(Batch.setInput(this.data.draft,this.data.batchStoryInput,true));this.resetBatchPreview()
  }catch(e){fail(e)}finally{this.setData({busy:false})}
 },
 async commitBatchStory(){
  if(this.data.busy||this.data.blocked||!this.batchProof||!this.data.batchStoryOpen)return
  this.setData({busy:true})
  try{
   const r=await modal('确认新增 '+this.batchProof.count+' 段回忆，关联 '+this.batchProof.photoCount+' 张已核对照片？现有回忆、图注和其他素材不变。');if(!r.confirm)return
   const current=L.read(wx)
   if(JSON.stringify(current)!==JSON.stringify(this.data.draft))throw Error('草稿已在别处更新，请重新打开后核对')
   const n=Batch.commit(current,this.batchProof,L.uid,L.missing(wx,current))
   L.write(wx,n);this.resetBatchPreview();this.setData({batchStoryOpen:false,status:'已一次保存 '+(n.memories.length-current.memories.length)+' 段回忆，其他照片与原话不变'});this.refresh(n)
  }catch(e){fail(e)}finally{this.setData({busy:false})}
 },
 async cancelBatchStory(){
  if(this.data.busy||this.data.blocked)return
  try{if(this.data.draft.batchStory){const r=await modal('放弃尚未保存的批量故事文字？现有回忆不会改变。');if(!r.confirm)return;this.commit(Batch.setInput(this.data.draft,''))}
   this.resetBatchPreview();this.setData({batchStoryOpen:false})
  }catch(e){fail(e)}
 },
 async startSample(){
  if(this.data.busy||this.data.blocked||this.data.transferMode||!Sample.canStart(this.data.draft)||this.data.batchCaptionText)return
  this.setData({busy:true,status:"正在准备公开素材体验"})
  try{const next=await Sample.start(wx,this.data.draft);this.refresh(next,[]);this.setData({status:"示例已准备，可修改图注或构图；不需要相册权限",busy:false});await this.begin()}
  catch(e){fail(e);this.setData({status:"示例未载入；原草稿未改变"})}finally{this.setData({busy:false})}
 },
 async addPhotos(){
  if(this.data.busy||this.data.blocked)return
  if(this.data.draft.demo){fail(Error('请先结束公开素材体验，再加入自己的照片'));return}
  if(this.data.draft.photos.length>=P.MAX_PHOTOS){fail(Error('本版最多'+P.MAX_PHOTOS+'张'));return}
  this.setData({busy:true,status:''})
  try{
   await privacy()
   const result=await L.wxCall(wx.chooseMedia.bind(wx),{count:Math.min(9,P.MAX_PHOTOS-this.data.draft.photos.length),mediaType:['image'],sourceType:['album'],sizeType:['compressed']})
   const added=await L.add(wx,this.data.draft,result.tempFiles)
   this.refresh(added.draft)
   this.setData({status:'新增 '+added.added+' 张 · 重复跳过 '+added.duplicateCount+' 张'+(added.errors.length?' · 未导入 '+added.errors.length+' 张：'+added.errors[0]:'')})
  }catch(e){if(!/cancel/i.test(message(e)))fail(e)}finally{this.setData({busy:false})}
 },
 toggleCaptions(){if(!this.data.busy&&!this.data.blocked)this.setData({captionMode:!this.data.captionMode})},
 inputCaptionBatch(e){const value=e.detail.value;this.setData({batchCaptionText:value,batchPhotoIds:!value?[]:this.data.batchCaptionText?this.data.batchPhotoIds:this.data.draft.photos.map(p=>p.id+':'+p.hash)})},
 applyCaptionBatch(){if(this.data.busy||this.data.blocked)return;try{if(JSON.stringify(this.data.batchPhotoIds)!==JSON.stringify(this.data.draft.photos.map(p=>p.id+':'+p.hash)))throw Error('照片列表已变动，请清空并重新按当前编号粘贴，避免错配');const r=P.setCaptionsFromText(this.data.draft,this.data.batchCaptionText);this.commit(r.draft);this.setData({batchCaptionText:'',batchPhotoIds:[],status:'已填写 '+r.count+' 张图注'})}catch(e){fail(e)}},
 changeCaption(e){if(this.data.busy||this.data.blocked)return;try{this.commit(P.setCaption(this.data.draft,e.currentTarget.dataset.id,e.detail.value))}catch(e){fail(e);this.refresh(this.data.draft)}},
 setGroupFocus(e){
  if(this.data.busy||this.data.blocked)return
  try{
   const {id,enabled}=e.currentTarget.dataset,ids=id?[id]:this.data.selected
   const next=typeof enabled==='boolean'?enabled:!this.data.draft.photos.find(p=>p.id===id)?.groupFocus
   this.commit(P.setGroupFocus(this.data.draft,ids,next))
   this.setData({status:next?'已标记 '+ids.length+' 张重点图；排版时一起争取更大面积':'已取消 '+ids.length+' 张重点图标记'})
  }catch(e){fail(e)}
 },
 togglePhoto(e){if(this.data.busy||this.data.blocked)return;
  const id=e.currentTarget.dataset.id,selected=new Set(this.data.transferMode?this.data.transferIds:this.data.selected)
  const tile=this.data.tiles.find(p=>p.id===id)
  if(!tile)return
  if(selected.has(id))selected.delete(id)
  else if(!tile.selectable){fail(Error(tile.missing?'请先换图修复缺失照片':'这张已关联「'+tile.storyName+'」。请先保存当前回忆，再修改原回忆关联。'));return}
  else selected.add(id)
  try{this.applyPhotoSelection([...selected])}catch(e){fail(e)}
 },
 moveSelected(e){
  if(this.data.busy||this.data.blocked)return
  try{const ids=P.moveId(this.data.selected,e.currentTarget.dataset.id,Number(e.detail.value));this.keepPending(this.working({selected:ids}))}catch(e){fail(e)}
 },
 changeStoryStyle(e){
  if(this.data.busy||this.data.blocked||this.data.transferMode)return
  const style=P.STORY_STYLES[Number(e.detail.value)]
  if(!style)return
  try{this.commit(P.setStoryStyle(this.data.draft,e.currentTarget.dataset.id,style.key));this.setData({status:'回忆风格已更新；原话、图注和照片关联不变'})}
  catch(e){fail(e);this.refresh(this.data.draft)}
 },
 moveMemory(e){
  if(this.data.busy||this.data.blocked)return
  const old=this.lastMemoryMove
  try{
   const before=this.data.draft.memories.map(m=>m.id),d=P.moveMemory(this.data.draft,e.currentTarget.dataset.id,Number(e.detail.value)),after=d.memories.map(m=>m.id)
   if(JSON.stringify(before)===JSON.stringify(after))return
   this.lastMemoryMove={before,after};this.commit(d);this.setData({status:'故事顺序已调整；所有照片及原话保持不变'})
  }catch(e){this.lastMemoryMove=old;fail(e)}
 },
 undoMemoryOrder(){
  if(this.data.busy||this.data.blocked||!this.data.undoOrder)return
  const move=this.lastMemoryMove
  try{
   const ids=this.data.draft.memories.map(m=>m.id)
   if(JSON.stringify(ids)!==JSON.stringify(move.after))throw Error('回忆已变动，不能恢复旧顺序')
   const d=P.setMemoryOrder(this.data.draft,move.before);this.lastMemoryMove=null;this.commit(d);this.setData({status:'已恢复上一次故事顺序'})
  }catch(e){this.lastMemoryMove=move;fail(e)}
 },
 setHero(e){if(this.data.busy||this.data.blocked)return;const id=e.currentTarget.dataset.id,d=P.clone(this.data.draft),p=d.photos.find(x=>x.id===id);if(!p)return
  p.priority=!p.priority;try{this.commit(d)}catch(e){fail(e)}},
 async replacePhoto(e){
  if(this.data.busy||this.data.blocked)return
  if(this.data.draft.demo){fail(Error("示例不能混入私人照片；请先结束体验"));return}
  const id=e.currentTarget.dataset.id,old=this.data.draft.photos.find(p=>p.id===id)
  if(!old)return
  this.setData({busy:true})
  try{
   await privacy()
   const selected=await L.wxCall(wx.chooseMedia.bind(wx),{count:1,mediaType:['image'],sourceType:['album'],sizeType:['compressed']})
   if(selected.tempFiles?.length!==1)throw Error('请选择一张替换照片')
   let keep=true
   if(old.caption){
    const choice=await L.wxCall(wx.showActionSheet.bind(wx),{itemList:['保留原图注','清空后重写']})
    if(![0,1].includes(choice.tapIndex))return
    keep=choice.tapIndex===0
   }
   const next=await L.replacePhoto(wx,this.data.draft,id,selected.tempFiles[0],keep)
   this.refresh(next);this.setData({status:next.replaceUndo?'换图成功 · 原故事、顺序、星标和重点标记保持，可撤销本次换图':'缺失图片已修复 · 原故事和顺序保持'})
  }catch(e){if(!/cancel/i.test(message(e)))fail(e)}finally{this.setData({busy:false})}
 },
 async undoReplace(){
  if(this.data.busy||this.data.blocked||!this.data.draft.replaceUndo)return
  this.setData({busy:true})
  try{
   const r=await modal('恢复上一张照片及当时的图注？当前原话、故事关联、顺序和星标不变。')
   if(!r.confirm)return
   this.refresh(await L.undoReplace(wx,this.data.draft));this.setData({status:'已恢复上一张照片和图注'})
  }catch(e){fail(e)}finally{this.setData({busy:false})}
 },
 async remove(e){if(this.data.busy||this.data.blocked)return;
  const id=e.currentTarget.dataset.id
  try{const r=await modal('从当前草稿移除这张照片？手机相册原图不会删除。');if(!r.confirm)return
   const d=L.deletePhoto(wx,this.data.draft,id);this.refresh(d,this.data.selected.filter(x=>x!==id))
  }catch(e){fail(e)}
 },
 inputMemoryTitle(e){if(this.data.busy||this.data.blocked)return;try{this.keepPending(this.working({title:e.detail.value}))}catch(e){fail(e)}},
 inputMemoryText(e){if(this.data.busy||this.data.blocked)return;try{this.keepPending(this.working({text:e.detail.value}))}catch(e){fail(e)}},
 openMemory(e){if(this.data.busy||this.data.blocked)return;
  const m=this.data.draft.memories.find(x=>x.id===e.currentTarget.dataset.id)
  if(m){if(this.data.draft.pending&&(this.data.memoryText||this.data.memoryTitle||this.data.memoryHighlight||this.data.editing||this.data.selected.length)){fail(Error('请先保存或取消当前正在编辑的回忆'));return}try{this.keepPending({editing:m.id,title:m.title,text:m.text,selected:m.photoIds.slice(),...(m.highlight?{highlight:m.highlight}:{})})}catch(e){fail(e)}}
 },
 async cancelMemory(){if(this.data.busy||this.data.blocked)return;try{if(this.data.memoryTitle||this.data.memoryText||this.data.memoryHighlight||this.data.editing||this.data.selected.length){const r=await modal('放弃本次尚未保存的回忆编辑？原已保存的回忆不会改变。');if(!r.confirm)return}this.keepPending(null)}catch(e){fail(e)}},
 saveMemory(){if(this.data.busy||this.data.blocked)return;
   if(this.data.batchStoryOpen||this.data.draft.batchStory){fail(Error('请先完成或退出批量故事编辑'));return}
   try{
    const {editing,selected,memoryTitle,memoryText,memoryHighlight}=this.data
    const d=P.upsertMemory(this.data.draft,{id:editing||L.uid(),photoIds:selected,title:memoryTitle.trim(),text:memoryText.trim(),...(memoryHighlight||this.data.draft.pending?.highlight!==undefined?{highlight:memoryHighlight}:{})})
    d.pending=null;L.write(wx,d);this.setData({editing:'',memoryTitle:'',memoryText:'',...this.highlightView(''),status:'回忆已保存'});this.refresh(d,[])
   }catch(e){fail(e)}
 },
 async deleteMemory(e){if(this.data.busy||this.data.blocked)return;const id=e.currentTarget.dataset.id
   try{const r=await modal('删除这段回忆文字？关联照片会留在草稿，回到生活碎片。');if(!r.confirm)return
    const d=P.clone(this.data.draft);d.memories=d.memories.filter(m=>m.id!==id);if(this.data.editing===id){d.pending=null;this.setData({editing:'',memoryTitle:'',memoryText:'',...this.highlightView('')});L.write(wx,d);this.refresh(d,[])}else this.commit(d)
   }catch(e){fail(e)}
 },
 async clear(){
  if(this.data.busy||this.data.transferMode)return
  try{const r=await modal(this.data.draft.demo?'结束公开素材体验并清除示例草稿？已主动保存到相册的图片不会删除。':'清除当前小程序的全部草稿、回忆文字及本地照片副本？手机原图不会删除。');if(!r.confirm)return;this.refresh(L.clear(wx,this.data.draft),[]);this.resetBatchPreview();this.setData({batchStoryOpen:false});this.setData({editing:'',memoryTitle:'',memoryText:'',...this.highlightView(''),blocked:false,futureOpen:false,batchCaptionText:'',batchPhotoIds:[],status:'草稿已清除'})}catch(e){fail(e)}
 },
 async begin(){
   if(this.data.busy||this.data.blocked||this.data.transferMode)return
   try{
    if(this.data.draft.batchStory)throw Error('还有批量故事尚未确认，请先预览保存或取消')
    if(this.data.missing.length)throw Error('草稿中有 '+this.data.missing.length+' 张本地副本不可读，请修复或移除后再生成')
    if(this.data.memoryText.trim()||this.data.memoryTitle.trim()||this.data.memoryHighlight||this.data.editing){throw Error('还有一段正在编辑的回忆，请先保存或取消')}
    this.pages=P.plan(this.data.draft);this.checked=false;this.canvas=null
    const size=P.RATIOS[this.data.draft.ratio]
    this.setData({step:'preview',autoDensityNote:'',exportSaved:0,exportFailed:0,exportMessage:'',exportCurrentSaved:false,overviewOpen:false,proofing:false,proofMessage:'',proofCount:0,pageCaptionsOpen:false,pageCaptionEdits:[],pageCopyOpen:false,pageCopyFields:[],reviewPages:[],reviewCount:0,reviewWarnings:0,reviewPhotos:0,reviewUnlinked:0,pageCount:this.pages.length,pageIndex:0,canvasHeight:Math.round(664*size[1]/size[0]),busy:true,status:'正在生成第1张'})
    await this.draw(0)
   }catch(e){this.setData({step:'edit',busy:false});fail(e)}
 },
 async draw(index){
  let page=this.pages[index];if(!page)return
  this.setData({busy:true,pageIndex:index,exportCurrentSaved:this.data.reviewPages[index]?.exportState==='saved',status:'正在生成第 '+(index+1)+' 张',ready:false,pageCropPhotos:[],cropCount:0,pageHeroes:[],heroChoice:'',heroId:'',heroWarning:false,pagePalettes:[],pagePaletteChoice:'',copyCustomized:false,alternateAvailable:false,alternateApplied:false,alternateChosen:false})
  try{
    await new Promise(resolve=>wx.nextTick(resolve))
    const canvas=await new Promise((resolve,reject)=>wx.createSelectorQuery().in(this).select('#poster').fields({node:true,size:true}).exec(res=>res&&res[0]&&res[0].node?resolve(res[0].node):reject(Error('画布未就绪'))))
    const [w,h]=P.RATIOS[this.data.draft.ratio];canvas.width=w;canvas.height=h
    if(!this.checked){
     const ctx=canvas.getContext('2d'),d=this.data.draft
     let geometry
     try{geometry=R.preflight(ctx,this.pages,d.ratio)}
     catch(e){
       if(d.count)throw e
       let accepted=false
       if(d.dense){
         let candidate=this.pages,failure=e,normal=null,normalGeometry=null
         try{normal=P.plan({...d,dense:false});normalGeometry=R.preflight(ctx,normal,d.ratio)}catch(_){normal=null}
         while(candidate.length<P.MAX_PAGES&&Number.isInteger(failure.pageIndex)&&candidate[failure.pageIndex]?.photos.length>1){
           candidate=P.splitProblemPage(candidate,failure.pageIndex)
           if(normal&&candidate.length>normal.length){geometry=normalGeometry;this.pages=normal;page=normal[index];this.setData({pageCount:normal.length,autoDensityNote:'当前比例密集排法不比常规更省页，已自动采用常规安全分页，所有照片均保留。'});accepted=true;break}
           try{geometry=R.preflight(ctx,candidate,d.ratio);this.pages=candidate;page=candidate[index];this.setData({pageCount:candidate.length});accepted=true;break}
           catch(nextFailure){failure=nextFailure}
         }
       }
       for(let count=this.pages.length+1;!accepted&&count<=Math.min(P.MAX_PAGES,d.photos.length);count++){
         try{const next=P.plan({...d,count});geometry=R.preflight(ctx,next,d.ratio);this.pages=next;page=next[index];this.setData({pageCount:next.length});accepted=true;break}catch(_){}
       }
       if(!accepted)throw e
     }
     this.buildReview(geometry);this.checked=true
    }
    const images={};for(const p of page.photos)images[p.id]=await downloadImage(canvas,p.path)
    let scratch=null
    try{if(typeof wx.createOffscreenCanvas==='function')scratch=wx.createOffscreenCanvas({type:'2d',width:24,height:24}).getContext('2d')}catch(_){}
    const health=R.render(canvas.getContext('2d'),page,this.data.draft.ratio,images,scratch)
    this.canvas=canvas;this.updateReview(index,{state:'rendered',minSide:Math.round(health.minPhotoSide),small:health.minPhotoSide<150,detail:''});this.setData({pageIndex:index,ready:true,pageCropPhotos:P.pageCropPhotos(page),cropCount:(page.crops||[]).length,pageHeroes:P.pageHeroes(page),heroChoice:page.heroChoice||'',heroId:page.heroId,heroWarning:!!page.heroChoice&&health.heroRelative<.985,pagePalettes:P.pagePalettes(page),pagePaletteChoice:page.paletteChoice||'',copyCustomized:!!page.copyBase,alternateAvailable:!page.heroChoice&&!!health.alternativeAvailable,alternateApplied:!page.heroChoice&&!!health.alternativeApplied,alternateChosen:!page.heroChoice&&page.layoutChoice==='alternate',status:health.minPhotoSide<150?'小图偏小，可增加张数':'第 '+(index+1)+' / '+this.pages.length+' 张 · '+page.photos.length+' 张照片 · '+(page.sections?page.sections.length+' 个独立区块':P.THEMES[page.theme].label)+' · '+health.palette})
  }catch(e){this.updateReview(index,{state:'failed',detail:message(e)});this.setData({ready:false,status:message(e)});throw e}
  finally{this.setData({busy:false})}
 },
 buildReview(geometry){
   const reviewPages=this.pages.map((p,i)=>{
    const names=p.sections?p.sections.map(x=>x.title):[p.chapter||p.title]
    const styleLabel=p.grammar==='four-seasons'?'四季画册':p.grammar==='place-route'?'旅行路线':p.grammar==='contrast-pair'?'反差对照':p.grammar==='month-timeline'?'月份时间轴':p.sections?[...new Set(p.sections.map(x=>P.THEMES[x.theme].label))].join(' / '):P.THEMES[p.theme].label
    const unlinked=p.sections?p.sections.filter(x=>x.group==='unlinked').reduce((n,x)=>n+x.photos.length,0):p.group==='unlinked'?p.photos.length:0
    return {index:i,number:i+1,title:p.title||names.join(' / '),sections:p.sections?names.join(' · '):'',styleLabel,highlights:(p.sections?p.sections:[p]).map(s=>P.highlightLabel(s.highlight)).filter(Boolean).join(' · '),count:p.photos.length,unlinked,
     photos:p.photos.slice(0,3).map(x=>({id:x.id,path:x.path})),extraPhotos:Math.max(0,p.photos.length-3),
     state:'planned',proof:'',proofError:'',exportState:'pending',exportDetail:'',minSide:Math.round(geometry[i].minPhotoSide),small:geometry[i].minPhotoSide<150,detail:''}
   })
   this.setData({reviewPages,reviewCount:0,reviewWarnings:reviewPages.filter(p=>p.small).length,
    reviewPhotos:reviewPages.reduce((n,p)=>n+p.count,0),reviewUnlinked:reviewPages.reduce((n,p)=>n+p.unlinked,0)})
 },
 updateReview(index,patch){
   if(!this.data.reviewPages[index])return
   const reviewPages=this.data.reviewPages.map((p,i)=>i===index?{...p,...patch}:p)
   this.setData({reviewPages,proofCount:reviewPages.filter(p=>p.proof).length,reviewCount:reviewPages.filter(p=>p.state==='rendered').length,reviewWarnings:reviewPages.filter(p=>p.small||p.state==='failed').length,exportSaved:reviewPages.filter(p=>p.exportState==='saved').length,exportFailed:reviewPages.filter(p=>p.exportState==='failed').length,exportCurrentSaved:reviewPages[this.data.pageIndex]?.exportState==='saved'})
 },
 toggleOverview(){
   if(!this.data.busy&&!this.data.exporting&&!this.data.proofing&&!this.data.pageCaptionsOpen&&!this.data.pageCopyOpen&&!this.data.pageCropOpen&&this.data.step==='preview')this.setData({overviewOpen:!this.data.overviewOpen})
 },
 // Make a real contact sheet from completed canvases, not source-photo proxies.
 // Keep only small, temporary files; the full-size canvas is restored afterwards.
 async buildProof(){
   if(this.data.busy||this.data.exporting||this.data.proofing||this.data.pageCaptionsOpen||this.data.pageCopyOpen||this.data.pageCropOpen||this.data.step!=='preview'||!this.data.reviewPages.length)return
   const original=this.data.pageIndex
   this.cancelProof=false
   this.setData({proofing:true,overviewOpen:true,proofMessage:'正在生成全册实渲缩略图…'})
   const [w,h]=P.RATIOS[this.data.draft.ratio],width=360,height=Math.round(width*h/w)
   try{
     // Visit the current page first, then traverse the remaining pages in order.
     const order=[original,...this.pages.map((_,i)=>i).filter(i=>i!==original)]
     for(const i of order){
       if(this.cancelProof)break
       if(this.data.reviewPages[i].proof)continue
       this.setData({proofMessage:'正在生成第 '+(i+1)+' 张 · '+this.data.proofCount+'/'+this.pages.length})
       try{
         if(this.data.pageIndex!==i||!this.data.ready)await this.draw(i)
         if(this.cancelProof)break
         if(!this.data.ready||!this.canvas||this.data.pageIndex!==i)throw Error('画布未完成')
         const output=await new Promise((resolve,reject)=>wx.canvasToTempFilePath({canvas:this.canvas,destWidth:width,destHeight:height,fileType:'jpg',quality:.82,success:resolve,fail:reject},this))
         if(!output?.tempFilePath)throw Error('未生成缩略图')
         this.updateReview(i,{proof:output.tempFilePath,proofError:''})
       }catch(e){this.updateReview(i,{proof:'',proofError:message(e)})}
     }
   }finally{
     let restoreError=''
     if(this.data.pageIndex!==original||!this.data.ready){
       try{await this.draw(original)}catch(e){restoreError=' · 原页面恢复失败：'+message(e)}
     }
     this.setData({proofing:false,busy:false,proofMessage:'实际缩略图 '+this.data.proofCount+'/'+this.pages.length+(this.cancelProof?' · 已停止':this.data.proofCount===this.pages.length?' · 全册完成':' · 可重试未完成页')+restoreError})
   }
 },
 stopProof(){if(this.data.proofing){this.cancelProof=true;this.setData({proofMessage:'正在停止，随后恢复当前页…'})}},
 proofMissing(e){
   const i=Number(e.currentTarget.dataset.index)
   if(this.data.reviewPages[i]?.proof===e.currentTarget.dataset.path)this.updateReview(i,{proof:'',proofError:'临时缩略图已失效，可重新生成'})
 },
 // Switch only this actual poster between two measurably distinct layouts.
 async switchPageLayout(){
   if(this.data.busy||this.data.exporting||this.data.proofing||this.data.pageCaptionsOpen||this.data.pageCopyOpen||this.data.pageCropOpen||!this.data.ready||!this.canvas||this.data.step!=='preview')return
   const index=this.data.pageIndex,old=this.pages[index]
   if(!old||old.sections||old.heroChoice||(!this.data.alternateAvailable&&!this.data.alternateChosen))return
   const alternate=!this.data.alternateChosen
   this.setData({busy:true})
   try{
     const next={...old};if(alternate)next.layoutChoice='alternate';else delete next.layoutChoice
     const health=R.preflight(this.canvas.getContext('2d'),[next],this.data.draft.ratio)[0]
     if(alternate&&!health.alternativeApplied)throw Error('当前照片没有符合可读性要求的另一种构图')
     const already=this.data.reviewPages[index].exportState==='saved'
     if(already){const r=await modal('这张旧版已经保存到相册。换构图后需另存新版，旧版不会自动删除。继续？');if(!r.confirm)return}
     const draft=P.setPageLayout(this.data.draft,old,alternate)
     L.write(wx,draft)
     this.pages=this.pages.map((p,i)=>i===index?next:p)
     this.refresh(draft)
     this.setData({ready:false,proofMessage:'本页构图已更新，可重新生成本页缩略图。',exportMessage:already?'本页旧版仍在相册，请另存新版。':''})
     this.updateReview(index,{state:'planned',proof:'',proofError:'',exportState:'pending',exportDetail:'',detail:'',minSide:Math.round(health.minPhotoSide),small:health.minPhotoSide<150})
     await this.draw(index)
   }catch(e){fail(e)}
   finally{this.setData({busy:false})}
 },
 // Optional source-edge trim, with the kept rectangle visible before commit.
 openPageCrop(){
   if(this.data.busy||this.data.exporting||this.data.proofing||this.data.pageCaptionsOpen||this.data.pageCopyOpen||this.data.pageCropOpen||!this.data.ready||this.data.step!=='preview')return
   const photos=P.pageCropPhotos(this.pages[this.data.pageIndex]);if(!photos.length)return
   this.setData({pageCropOpen:true,pageCropPhotos:photos,overviewOpen:false});this.pickCropPhoto({currentTarget:{dataset:{id:photos[0].id}}})
 },
 pickCropPhoto(e){
   if(this.data.busy||!this.data.pageCropOpen)return
   const p=this.data.pageCropPhotos.find(x=>x.id===e.currentTarget.dataset.id);if(!p)return
   const scale=Math.min(500/p.width,360/p.height)
   this.setData({cropPhoto:p,cropValues:{...p.crop},cropPreviewWidth:Math.round(p.width*scale),cropPreviewHeight:Math.round(p.height*scale)})
 },
 inputCropEdge(e){
   if(this.data.busy||!this.data.pageCropOpen||!this.data.cropPhoto)return
   const key=e.currentTarget.dataset.key,value=Number(e.detail.value)
   if(!P.CROP_SIDES.includes(key)||!Number.isInteger(value)||value<0||value>25)return
   this.setData({cropValues:{...this.data.cropValues,[key]:value}})
 },
 restoreCrop(){if(this.data.pageCropOpen&&!this.data.busy)this.setData({cropValues:P.cropDefault()})},
 closePageCrop(){if(!this.data.busy)this.setData({pageCropOpen:false,cropPhoto:null,cropValues:null})},
 async applyPageCrop(){
   if(!this.data.pageCropOpen||this.data.busy||this.data.exporting||this.data.proofing||!this.data.ready||!this.canvas||!this.data.cropPhoto)return
   const index=this.data.pageIndex,old=this.pages[index],id=this.data.cropPhoto.id,crop=this.data.cropValues
   const current=P.pageCropPhotos(old).find(x=>x.id===id)
   if(!current)return
   if(JSON.stringify(current.crop)===JSON.stringify(crop)){this.closePageCrop();return}
   this.setData({busy:true})
   try{
     const next=P.setPageCrop(this.data.draft,old,id,crop),ctx=this.canvas.getContext('2d')
     const [prior,health]=R.preflight(ctx,[old,next.page],next.draft.ratio)
     if(P.CROP_SIDES.some(k=>crop[k])&&(health.coverage<prior.coverage*.82||health.minPhotoSide<Math.max(90,Math.min(150,prior.minPhotoSide),prior.minPhotoSide*.75)||(old.heroChoice&&prior.heroRelative>=.985&&health.heroRelative<.985)))throw Error('这次裁剪会影响主图或其他照片可读性，已保留原成品。请调小裁剪比例。')
     const already=this.data.reviewPages[index].exportState==='saved'
     if(already){const r=await modal('旧版已保存到相册。裁剪仅改变当前成品，旧版不会删除。继续？');if(!r.confirm)return}
     if(JSON.stringify(L.read(wx))!==JSON.stringify(this.data.draft))throw Error('草稿已在别处更新，请重新打开后修改')
     L.write(wx,next.draft)
     this.pages=this.pages.map((p,i)=>i===index?next.page:p)
     this.refresh(next.draft)
     this.setData({pageCropOpen:false,cropPhoto:null,cropValues:null,ready:false,proofMessage:'本页裁剪已更新，手机及草稿原图未修改。',exportMessage:already?'本页旧版仍在相册，请另存新版。':''})
     this.updateReview(index,{state:'planned',proof:'',proofError:'',exportState:'pending',exportDetail:'',detail:'',minSide:Math.round(health.minPhotoSide),small:health.minPhotoSide<150})
     await this.draw(index)
   }catch(e){fail(e)}finally{this.setData({busy:false})}
 },
 // Pick a visible photo to be the real principal image on this poster.
 async changePageHero(e){
   if(this.data.busy||this.data.exporting||this.data.proofing||this.data.pageCaptionsOpen||this.data.pageCopyOpen||this.data.pageCropOpen||!this.data.ready||!this.canvas||this.data.step!=='preview')return
   const index=this.data.pageIndex,old=this.pages[index],id=e.currentTarget.dataset.id==='auto'?'':e.currentTarget.dataset.id
   if(!old||!P.pageHeroes(old).length||id===(old.heroChoice||''))return
   this.setData({busy:true})
   try{
     const next=P.setPageHero(this.data.draft,old,id),ctx=this.canvas.getContext('2d')
     const [prior,health]=R.preflight(ctx,[old,next.page],next.draft.ratio)
     if(id&&(health.heroRelative<.985||health.coverage<prior.coverage*.82||health.minPhotoSide<Math.max(90,Math.min(150,prior.minPhotoSide),prior.minPhotoSide*.75)))throw Error('这张照片的比例暂不适合做大主图；为保留其他照片的可读性，已保留当前成品。可减少本页照片或选择其他主图。')
     const already=this.data.reviewPages[index].exportState==='saved'
     if(already){const r=await modal('旧版已保存到相册。修改主图后需另存新版，旧版不会删除。继续？');if(!r.confirm)return}
     if(JSON.stringify(L.read(wx))!==JSON.stringify(this.data.draft))throw Error('草稿已在别处更新，请重新打开后修改')
     L.write(wx,next.draft)
     this.pages=this.pages.map((p,i)=>i===index?next.page:p)
     this.refresh(next.draft)
     this.setData({ready:false,proofMessage:'本页主图已更新，原图、顺序及原话保留。',exportMessage:already?'本页旧版仍在相册，请另存新版。':''})
     this.updateReview(index,{state:'planned',proof:'',proofError:'',exportState:'pending',exportDetail:'',detail:'',minSide:Math.round(health.minPhotoSide),small:health.minPhotoSide<150})
     await this.draw(index)
   }catch(e){fail(e)}finally{this.setData({busy:false})}
 },
 // Change only the current page's paper/ink/accent roles; no pixel filters.
 async changePagePalette(e){
   if(this.data.busy||this.data.exporting||this.data.proofing||this.data.pageCaptionsOpen||this.data.pageCopyOpen||this.data.pageCropOpen||!this.data.ready||!this.canvas||this.data.step!=='preview')return
   const index=this.data.pageIndex,old=this.pages[index],name=e.currentTarget.dataset.name==='auto'?'':e.currentTarget.dataset.name
   if(!old||old.sections||name===(old.paletteChoice||''))return
   this.setData({busy:true})
   try{
     const next=P.setPagePalette(this.data.draft,old,name)
     const health=R.preflight(this.canvas.getContext('2d'),[next.page],next.draft.ratio)[0]
     const already=this.data.reviewPages[index].exportState==='saved'
     if(already){const r=await modal('旧版已保存到相册。换色后需另存新版，旧版不会删除。继续？');if(!r.confirm)return}
     if(JSON.stringify(L.read(wx))!==JSON.stringify(this.data.draft))throw Error('草稿已在别处更新，请重新打开后修改')
     L.write(wx,next.draft)
     this.pages=this.pages.map((p,i)=>i===index?next.page:p)
     this.refresh(next.draft)
     this.setData({ready:false,proofMessage:'本页配色已更新；照片、原话和构图保留。',exportMessage:already?'本页旧版仍在相册，请另存新版。':''})
     this.updateReview(index,{state:'planned',proof:'',proofError:'',exportState:'pending',exportDetail:'',detail:'',minSide:Math.round(health.minPhotoSide),small:health.minPhotoSide<150})
     await this.draw(index)
   }catch(e){fail(e)}finally{this.setData({busy:false})}
 },
 // Correct captions beside the actual poster without disturbing other pages.
 openPageCopy(){
   if(this.data.busy||this.data.exporting||this.data.proofing||this.data.pageCaptionsOpen||this.data.pageCopyOpen||this.data.pageCropOpen||this.data.step!=='preview'||!this.data.ready)return
   const page=this.pages[this.data.pageIndex]
   if(!page)return
   this.setData({pageCopyOpen:true,pageCopyFields:P.copyFields(page),overviewOpen:false})
 },
 inputPageCopy(e){
   if(this.data.busy||!this.data.pageCopyOpen)return
   const key=e.currentTarget.dataset.key,value=e.detail.value
   this.setData({pageCopyFields:this.data.pageCopyFields.map(f=>f.key===key?{...f,value}:f)})
 },
 restorePageCopy(){
   if(!this.data.busy&&this.data.pageCopyOpen)this.setData({pageCopyFields:this.data.pageCopyFields.map(f=>({...f,value:f.original}))})
 },
 cancelPageCopy(){if(!this.data.busy)this.setData({pageCopyOpen:false,pageCopyFields:[]})},
 async applyPageCopy(){
   if(!this.data.pageCopyOpen||this.data.busy||this.data.exporting||this.data.proofing||!this.data.ready||!this.canvas)return
   const index=this.data.pageIndex,old=this.pages[index],fields=this.data.pageCopyFields
   this.setData({busy:true})
   try{
     if(!old)throw Error('当前页已变动，请重新打开文案编辑')
     const now=P.copyFields(old)
     if(JSON.stringify(now.map(f=>f.value))===JSON.stringify(fields.map(f=>f.value.trim()))){this.cancelPageCopy();this.setData({pageCopyOpen:false,pageCopyFields:[]});return}
     const next=P.editPageCopy(this.data.draft,old,fields)
     let health
     try{health=R.preflight(this.canvas.getContext('2d'),[next.page],next.draft.ratio)[0]}
     catch(e){throw Error(message(e).replace(/^第 1 张：/,'第 '+(index+1)+' 张：'))}
     const already=this.data.reviewPages[index].exportState==='saved'
     if(already){const r=await modal('旧版已经保存到相册。修改本页后需要另存新版，旧版不会删除。继续？');if(!r.confirm)return}
     if(JSON.stringify(L.read(wx))!==JSON.stringify(this.data.draft))throw Error('草稿已在别处更新，请重新打开后修改')
     L.write(wx,next.draft)
     this.pages=this.pages.map((p,i)=>i===index?next.page:p)
     this.refresh(next.draft)
     this.setData({pageCopyOpen:false,pageCopyFields:[],ready:false,proofMessage:'本页成品文案已修改，原故事保留；可重新生成本页缩略图。',exportMessage:already?'本页旧版仍在相册，请另存新版。':''})
     const names=next.page.sections?next.page.sections.map(x=>x.title):[next.page.chapter||next.page.title]
     this.updateReview(index,{title:next.page.title||names.join(' / '),state:'planned',proof:'',proofError:'',exportState:'pending',exportDetail:'',detail:'',minSide:Math.round(health.minPhotoSide),small:health.minPhotoSide<150})
     await this.draw(index)
   }catch(e){fail(e)}finally{this.setData({busy:false})}
 },
 openPageCaptions(){
   if(this.data.busy||this.data.exporting||this.data.proofing||this.data.pageCaptionsOpen||this.data.pageCopyOpen||this.data.pageCropOpen||this.data.step!=='preview'||!this.data.ready)return
   const page=this.pages[this.data.pageIndex]
   if(!page)return
   this.setData({pageCaptionsOpen:true,pageCaptionEdits:page.photos.map((p,i)=>({id:p.id,path:p.path,number:i+1,caption:p.caption||''})),overviewOpen:false})
 },
 inputPageCaption(e){
   if(!this.data.pageCaptionsOpen||this.data.busy)return
   const id=e.currentTarget.dataset.id,caption=e.detail.value
   this.setData({pageCaptionEdits:this.data.pageCaptionEdits.map(p=>p.id===id?{...p,caption}:p)})
 },
 cancelPageCaptions(){if(!this.data.busy)this.setData({pageCaptionsOpen:false,pageCaptionEdits:[]})},
 async applyPageCaptions(){
   if(!this.data.pageCaptionsOpen||this.data.busy||this.data.exporting||this.data.proofing||!this.data.ready||!this.canvas)return
   const index=this.data.pageIndex,old=this.pages[index],edits=this.data.pageCaptionEdits
   this.setData({busy:true})
   try{
     if(!old||JSON.stringify(old.photos.map(p=>p.id))!==JSON.stringify(edits.map(p=>p.id)))throw Error('当前页已变动，请重新打开图注编辑')
     const changes=edits.filter((p,i)=>p.caption.trim()!==(old.photos[i].caption||''))
     if(!changes.length){this.setData({pageCaptionsOpen:false,pageCaptionEdits:[]});return}
     let draft=this.data.draft
     for(const edit of changes)draft=P.setCaption(draft,edit.id,edit.caption)
     const by=new Map(draft.photos.map(p=>[p.id,p]))
     const photos=part=>part.photos.map(p=>by.get(p.id))
     // Retain all current page/section boundaries and story metadata.
     const next={...old,photos:photos(old),...(old.sections?{sections:old.sections.map(part=>({...part,photos:photos(part)}))}:{})}
     let health
     try{health=R.preflight(this.canvas.getContext('2d'),[next],draft.ratio)[0]}
     catch(e){throw Error(message(e).replace(/^第 1 张：/,'第 '+(index+1)+' 张：'))}
     const already=this.data.reviewPages[index].exportState==='saved'
     if(already){
       const r=await modal('这张旧版已经保存到相册。修改会让本页新版需要重新保存，手机相册中的旧版不会自动删除。继续？')
       if(!r.confirm)return
     }
     // Storage failures and preflight failures leave the existing canvas, review
     // state, and source draft untouched. Only commit after both checks.
     L.write(wx,draft)
     this.pages=this.pages.map((page,i)=>i===index?next:page)
     this.refresh(draft)
     this.setData({pageCaptionsOpen:false,pageCaptionEdits:[],ready:false,proofMessage:'本页图注已修改；可重新生成该页缩略图。',exportMessage:already?'本页旧版仍在相册，请另存新版；其余已保存页不重复写入。':''})
     this.updateReview(index,{state:'planned',proof:'',proofError:'',exportState:'pending',exportDetail:'',detail:'',minSide:Math.round(health.minPhotoSide),small:health.minPhotoSide<150})
     await this.draw(index)
   }catch(e){fail(e)}
   finally{this.setData({busy:false})}
 },
 async jumpPage(e){
   const index=Number(e.currentTarget.dataset.index)
   if(this.data.busy||this.data.exporting||this.data.proofing||this.data.pageCaptionsOpen||this.data.pageCopyOpen||this.data.pageCropOpen||this.data.step!=='preview'||!Number.isInteger(index)||index<0||index>=this.pages.length)return
   this.setData({overviewOpen:false})
   if(index===this.data.pageIndex&&this.data.ready)return
   try{await this.draw(index)}catch(e){fail(e)}
 },
 async previous(){if(!this.data.busy&&!this.data.exporting&&!this.data.proofing&&!this.data.pageCaptionsOpen&&!this.data.pageCopyOpen&&!this.data.pageCropOpen&&this.data.pageIndex>0){try{await this.draw(this.data.pageIndex-1)}catch(e){fail(e)}}},
 async next(){if(!this.data.busy&&!this.data.exporting&&!this.data.proofing&&!this.data.pageCaptionsOpen&&!this.data.pageCopyOpen&&!this.data.pageCropOpen&&this.data.pageIndex+1<this.pages.length){try{await this.draw(this.data.pageIndex+1)}catch(e){fail(e)}}},
 back(){if(!this.data.busy&&!this.data.exporting&&!this.data.proofing&&!this.data.pageCaptionsOpen&&!this.data.pageCopyOpen&&!this.data.pageCropOpen){this.canvas=null;this.setData({step:'edit',exportSaved:0,exportFailed:0,exportMessage:'',exportCurrentSaved:false,overviewOpen:false,proofing:false,proofMessage:'',proofCount:0,pageCaptionsOpen:false,pageCaptionEdits:[],pageCopyOpen:false,pageCopyFields:[],reviewPages:[],reviewCount:0,reviewWarnings:0,reviewPhotos:0,reviewUnlinked:0,status:'可修改草稿后重新生成',ready:false})}},
 async saveCurrentCanvas(index){
  if(this.data.pageIndex!==index||!this.data.ready||!this.canvas)throw Error('当前画布还未完成，未写入相册')
  const [w,h]=P.RATIOS[this.data.draft.ratio]
  const f=await new Promise((resolve,reject)=>wx.canvasToTempFilePath({canvas:this.canvas,destWidth:w,destHeight:h,fileType:'png',success:resolve,fail:reject},this))
  if(!f?.tempFilePath)throw Error('未生成海报文件')
  await L.wxCall(wx.saveImageToPhotosAlbum.bind(wx),{filePath:f.tempFilePath})
  this.updateReview(index,{exportState:'saved',exportDetail:''})
 },
 async saveImage(){
  if(this.data.busy||this.data.exporting||this.data.proofing||this.data.pageCaptionsOpen||this.data.pageCopyOpen||this.data.pageCropOpen||!this.data.ready||!this.canvas)return
  const index=this.data.pageIndex,already=this.data.reviewPages[index]?.exportState==='saved'
  this.setData({busy:true})
  try{
    if(already){const r=await modal('这张本次已保存过，再次保存可能在相册中产生重复图片。仍要保存？');if(!r.confirm)return}
    await privacy();await this.saveCurrentCanvas(index)
    this.setData({exportMessage:'已确认保存 '+this.data.exportSaved+'/'+this.pages.length+' 张'})
    wx.showToast({title:'已保存这张',icon:'success'})
  }catch(e){
    if(!already)this.updateReview(index,{exportState:'failed',exportDetail:message(e)})
    fail(Error(message(e)+'；可检查微信相册权限后重试。'))
  }finally{this.setData({busy:false})}
 },
 async saveAll(){
  if(this.data.busy||this.data.exporting||this.data.proofing||this.data.pageCaptionsOpen||this.data.pageCopyOpen||this.data.pageCropOpen||this.data.step!=='preview'||!this.data.reviewPages.length||this.data.exportSaved===this.data.pageCount)return
  this.cancelExport=false;this.setData({exporting:true,overviewOpen:false,exportMessage:'正在准备相册保存…'})
  let halted=''
  try{
    await privacy()
    for(let i=0;i<this.pages.length;i++){
      if(this.cancelExport)break
      if(this.data.reviewPages[i].exportState==='saved')continue
      this.setData({exportMessage:'正在处理第 '+(i+1)+' 张 · 已确认保存 '+this.data.exportSaved+'/'+this.pages.length})
      if(this.data.pageIndex!==i||!this.data.ready){
       try{await this.draw(i)}
       catch(e){this.updateReview(i,{exportState:'failed',exportDetail:message(e)});continue}
      }
      if(this.cancelExport)break
      try{await this.saveCurrentCanvas(i)}
      catch(e){this.updateReview(i,{exportState:'failed',exportDetail:message(e)});halted=message(e);break}
    }
  }catch(e){halted=message(e)}
  finally{
    const remaining=this.pages.length-this.data.exportSaved
    const summary='已确认保存 '+this.data.exportSaved+'/'+this.pages.length+' 张'+(remaining?' · 还有 '+remaining+' 张未保存':' · 全部完成')
    this.setData({busy:false,exporting:false,exportMessage:summary+(halted?' · 保存暂停：'+halted:this.cancelExport?' · 已停止':this.data.exportFailed?' · 可重试未保存图片':'')})
  }
 },
 stopExport(){
   if(this.data.exporting){this.cancelExport=true;this.setData({exportMessage:'正在停止，已开始的单张保存可能完成…'})}
 }
})
