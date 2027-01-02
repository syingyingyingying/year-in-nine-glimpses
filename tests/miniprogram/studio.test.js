const test=require('node:test'),assert=require('node:assert/strict')
const fs=require('node:fs'),crypto=require('node:crypto'),P=require('../../miniprogram/core/planner'),L=require('../../miniprogram/core/local')
function mock(){
 const files=new Map([['/tmp/a','one'],['/tmp/b','two'],['/tmp/c','three'],['/tmp/a-copy','one']]),store=new Map(),drawn=[],saved=[],notifications=[]
 const ctx={measureText(s){return {width:Array.from(s).length*parseInt(this.font.match(/(\d+)px/)[1])}},fillText(){},drawImage(im){drawn.push(im.src)}}
 for(const method of ['fillRect','strokeRect','beginPath','moveTo','lineTo','closePath','fill','stroke','setLineDash'])ctx[method]=()=>{}
 const canvas={width:0,height:0,getContext:()=>ctx,createImage(){return {width:640,height:480,set src(p){this._src=p;queueMicrotask(()=>files.has(p)?this.onload():this.onerror())},get src(){return this._src}}}}
 const filesystem={getFileInfo(o){const v=files.get(o.filePath);v?o.success({digest:crypto.createHash('md5').update(v).digest('hex'),size:v.length}):o.fail({errMsg:'missing'})},copyFile(o){files.set(o.destPath,files.get(o.srcPath));o.success({})},accessSync(p){if(!files.has(p))throw Error('missing')},unlinkSync(p){files.delete(p)}}
 const wx={files,store,drawn,saved,notifications,canvas,env:{USER_DATA_PATH:'/sandbox'},getStorageSync:k=>store.get(k),setStorageSync(k,d){store.set(k,JSON.parse(JSON.stringify(d)))},getFileSystemManager:()=>filesystem,getImageInfo(o){o.success({type:'jpeg',width:640,height:480})},requirePrivacyAuthorize:o=>o.success({}),chooseMedia(o){o.success({tempFiles:['/tmp/a','/tmp/b','/tmp/c','/tmp/a-copy'].map(tempFilePath=>({tempFilePath}))})},showModal(o){notifications.push(o.content);o.success&&o.success({confirm:true})},showToast(o){notifications.push(o.title)},nextTick:fn=>queueMicrotask(fn),createSelectorQuery(){const q={in:()=>q,select:()=>q,fields:()=>q,exec:fn=>fn([{node:canvas}])};return q},canvasToTempFilePath(o){assert.equal(o.destWidth,1080);assert.equal(o.destHeight,1920);o.success({tempFilePath:'/tmp/export.png'})},saveImageToPhotosAlbum(o){saved.push(o.filePath);o.success({})}}
 return wx
}
function page(wxapi){
 global.wx=wxapi;let def
 global.Page=x=>{def=x}
 const path=require.resolve('../../miniprogram/pages/studio/index.js');delete require.cache[path];require(path)
 const p={...def,data:JSON.parse(JSON.stringify(def.data)),setData(o){Object.assign(this.data,JSON.parse(JSON.stringify(o)))}}
 p.onLoad();return p
}
const evt=id=>({currentTarget:{dataset:{id}}})
test('mocked mobile entry: import, recover draft, link, preview, export, modify, clear',async()=>{
 const w=mock();let p=page(w)
 await p.addPhotos();assert.equal(p.data.draft.photos.length,3);assert.match(p.data.status,/重复跳过 1/)
 const [a,b,c]=p.data.draft.photos
 p.togglePhoto(evt(a.id));p.togglePhoto(evt(b.id))
 p.inputMemoryTitle({detail:{value:'咖啡时间'}});p.inputMemoryText({detail:{value:'咖啡意外好喝'}})
 p=page(w);assert.equal(p.data.memoryText,'咖啡意外好喝');assert.equal(p.data.selected.length,2)
 p.saveMemory();assert.equal(p.data.draft.memories.length,1)
 p=page(w);p.openMemory(evt(p.data.draft.memories[0].id));assert.equal(p.data.selected.length,2)
 p.togglePhoto(evt(b.id));p.togglePhoto(evt(c.id));p.saveMemory()
 assert.deepEqual(p.data.draft.memories[0].photoIds,[a.id,c.id])
 p.setHero(evt(c.id))
 await p.begin();assert.equal(p.data.step,'preview');assert.equal(p.data.pageCount,2);assert.equal(p.data.ready,true)
 assert.deepEqual(w.drawn.sort(),[a.path,c.path].sort());assert.equal(w.saved.length,0)
 await p.saveImage();assert.equal(w.saved.length,1)
 await p.next();assert.equal(p.data.pageIndex,1);assert.equal(w.drawn.at(-1),b.path)
 p.back();assert.equal(p.data.step,'edit')
 await p.remove(evt(b.id));assert.equal(p.data.draft.photos.length,2);assert.ok(w.files.has('/tmp/b'));assert.ok(!w.files.has(b.path))
 await p.clear();assert.equal(p.data.draft.photos.length,0);assert.ok(w.files.has('/tmp/a'));assert.ok(w.files.has('/tmp/c'))
})
test('storage failure rolls back newly copied files, no mutation of source',async()=>{
 const w=mock();const d=P.initial();w.setStorageSync=()=>{throw Error('quota')}
 await assert.rejects(L.add(w,d,[{tempFilePath:'/tmp/a'}]),/quota/)
 assert.equal(d.photos.length,0);assert.ok(w.files.has('/tmp/a'));assert.ok(![...w.files.keys()].some(x=>x.startsWith('/sandbox/')))
})
test('missing image detected after relaunch; cannot render incomplete draft',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();w.files.delete(p.data.draft.photos[0].path)
 const restored=page(w);assert.equal(restored.data.missing.length,1)
 await restored.begin();assert.equal(restored.data.step,'edit');assert.match(w.notifications.at(-1),/不可读/)
})

test('mobile entry packs three separately authored memories into one preview without losing photos',async()=>{
 const w=mock(),p=page(w);await p.addPhotos()
 const ids=p.data.draft.photos.map(x=>x.id)
 for(let i=0;i<ids.length;i++){
  p.togglePhoto(evt(ids[i]))
  p.inputMemoryTitle({detail:{value:'回忆'+i}})
  p.inputMemoryText({detail:{value:'自己的原话'+i}})
  p.saveMemory()
 }
 p.ninePages();assert.equal(p.data.draft.count,9)
 p.changeCount({detail:{value:'1'}});assert.equal(p.data.draft.count,1)
 await p.begin();assert.equal(p.data.ready,true);assert.equal(p.data.pageCount,1)
 assert.equal(p.pages[0].sections.length,3)
 assert.equal(w.drawn.length,3);assert.equal(new Set(w.drawn).size,3)
 assert.equal(p.pages[0].summary.memories,3)
 await p.saveImage();assert.equal(w.saved.length,1)
})

test('optional caption grid editing saves and restores same photo text; removal does not move labels',async()=>{
 const w=mock();let p=page(w);await p.addPhotos();const [a,b]=p.data.draft.photos
 p.toggleCaptions();assert.equal(p.data.captionMode,true)
 p.changeCaption({currentTarget:{dataset:{id:a.id}},detail:{value:'第一张照片'}})
 p.changeCaption({currentTarget:{dataset:{id:b.id}},detail:{value:'另一张照片'}})
 p=page(w);assert.equal(p.data.draft.photos[0].caption,'第一张照片')
 assert.equal(p.data.draft.photos[1].caption,'另一张照片')
 await p.remove(evt(a.id));assert.equal(p.data.draft.photos[0].id,b.id)
 assert.equal(p.data.draft.photos[0].caption,'另一张照片')
 await p.begin();assert.equal(p.data.ready,true)
})

test('batch numbered captions can be pasted, applied and reloaded from the real draft entry',async()=>{
 const w=mock();let p=page(w);await p.addPhotos()
 p.toggleCaptions();p.inputCaptionBatch({detail:{value:'3. 第三张图\n1. 第一张图'}});p.applyCaptionBatch()
 assert.equal(p.data.batchCaptionText,'');p=page(w)
 assert.equal(p.data.draft.photos[2].caption,'第三张图')
 assert.equal(p.data.draft.photos[0].caption,'第一张图')
 assert.equal(p.data.draft.photos[1].caption,undefined)
})

test('batch caption paste cannot silently shift after a photo was removed',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const a=p.data.draft.photos[0]
 p.inputCaptionBatch({detail:{value:'2. 第二张照片'}})
 await p.remove(evt(a.id));p.applyCaptionBatch()
 assert.ok(p.data.draft.photos.every(p=>p.caption===undefined));assert.match(w.notifications.at(-1),/照片列表已变动/)
})

test('future answers survive relaunch, are private by default, and are optional in preview',async()=>{
 const w=mock();let p=page(w);await p.addPhotos()
 p.toggleFuture();assert.equal(p.data.futureOpen,true)
 p.changeFuture({currentTarget:{dataset:{key:'wish'}},detail:{value:'多去看海'}})
 p.changeFuture({currentTarget:{dataset:{key:'first'}},detail:{value:'周末散步'}})
 p=page(w);assert.equal(p.data.draft.future.wish,'多去看海')
 assert.equal(p.data.draft.futureShare,false)
 await p.begin();assert.equal(p.pages.at(-1).future,undefined)
 p.back();p.toggleFutureShare({detail:{value:true}})
 await p.begin();assert.equal(p.data.ready,true);assert.equal(p.pages.at(-1).future.length,2)
 await p.saveImage();assert.equal(w.saved.length,1)
 p.back();p.toggleFutureShare({detail:{value:false}})
 assert.deepEqual(p.data.draft.future,{wish:'多去看海',first:'周末散步'})
 assert.equal(P.plan(p.data.draft).at(-1).future,undefined)
})
