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

test('user can directly repair month story order, undo, persist and preview without retyping stories',async()=>{
 const w=mock();let p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 for(const [photo,title,text] of [[a,'3月｜回忆','三月原话'],[b,'1月｜回忆','一月原话'],[c,'2月｜回忆','二月原话']]){
  p.togglePhoto(evt(photo.id));p.inputMemoryTitle({detail:{value:title}});p.inputMemoryText({detail:{value:text}});p.saveMemory()
 }
 const original=JSON.parse(JSON.stringify(p.data.draft)),ids=original.memories.map(m=>m.id)
 assert.equal(P.plan(original).length,2) // unsorted 3,1,2 keeps 3 separate
 const move=(id,to)=>({currentTarget:{dataset:{id}},detail:{value:String(to)}})
 p.moveMemory(move(ids[0],2));assert.deepEqual(p.data.draft.memories.map(m=>m.id),[ids[1],ids[2],ids[0]])
 assert.equal(p.data.undoOrder,true);assert.equal(P.plan(p.data.draft).length,1)
 p.undoMemoryOrder();assert.deepEqual(p.data.draft,original);assert.equal(p.data.undoOrder,false)
 p.moveMemory(move(ids[0],2));p=page(w)
 assert.deepEqual(p.data.draft.memories.map(m=>m.text),['一月原话','二月原话','三月原话'])
 assert.deepEqual(p.data.draft.photos,original.photos);assert.equal(p.data.undoOrder,false)
 await p.begin();assert.equal(p.data.ready,true);assert.equal(p.pages[0].grammar,'month-timeline')
 assert.deepEqual(w.drawn,[b.path,c.path,a.path])
})
test('selected photo tray direct position changes survive relaunch; captions and source identity remain bound',async()=>{
 const w=mock();let p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 p.changeCaption({currentTarget:{dataset:{id:a.id}},detail:{value:'甲照片'}})
 for(const photo of [a,b,c])p.togglePhoto(evt(photo.id))
 p.inputMemoryTitle({detail:{value:'出发'}});p.inputMemoryText({detail:{value:'自己写的话'}})
 p.moveSelected({currentTarget:{dataset:{id:c.id}},detail:{value:'0'}})
 assert.deepEqual(p.data.orderedSelected.map(p=>p.id),[c.id,a.id,b.id]);p=page(w)
 assert.deepEqual(p.data.selected,[c.id,a.id,b.id]);assert.equal(p.data.orderedSelected[1].caption,'甲照片')
 p.saveMemory();assert.deepEqual(p.data.draft.memories[0].photoIds,[c.id,a.id,b.id])
 await p.begin();assert.equal(p.data.ready,true);assert.deepEqual(w.drawn,[c.path,a.path,b.path])
})
test('reorder rejects stale IDs and invalid targets, leaves original state unchanged',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const [a,b]=p.data.draft.photos
 p.togglePhoto(evt(a.id));p.togglePhoto(evt(b.id));const before=JSON.stringify(p.data.draft)
 p.moveSelected({currentTarget:{dataset:{id:b.id}},detail:{value:'8'}})
 assert.equal(JSON.stringify(p.data.draft),before);assert.match(w.notifications.at(-1),/顺序已失效/)
 assert.throws(()=>P.setMemoryOrder(P.initial(),['missing']),/回忆列表已变动/)
})
test('reordering saved stories while another story is unfinished keeps the pending text and selection',async()=>{
 const w=mock();let p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 for(const [photo,title] of [[a,'地点｜甲地'],[b,'地点｜乙地']]){
  p.togglePhoto(evt(photo.id));p.inputMemoryTitle({detail:{value:title}});p.inputMemoryText({detail:{value:'原话'+title}});p.saveMemory()
 }
 const ids=p.data.draft.memories.map(m=>m.id)
 p.togglePhoto(evt(c.id));p.inputMemoryTitle({detail:{value:'地点｜丙地'}});p.inputMemoryText({detail:{value:'还没保存的文字'}})
 const pending=JSON.parse(JSON.stringify(p.data.draft.pending))
 p.moveMemory({currentTarget:{dataset:{id:ids[1]}},detail:{value:'0'}})
 assert.deepEqual(p.data.draft.pending,pending)
 p=page(w);assert.equal(p.data.memoryText,'还没保存的文字');assert.deepEqual(p.data.selected,[c.id])
 p.saveMemory();const [route]=P.plan(p.data.draft);assert.equal(route.grammar,'place-route')
 assert.deepEqual(route.sections.map(s=>s.title),['地点｜乙地','地点｜甲地','地点｜丙地'])
 await p.begin();assert.deepEqual(w.drawn,[b.path,a.path,c.path])
})
test('failed reorder storage write leaves displayed draft and original order unchanged',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const [a,b]=p.data.draft.photos
 for(const photo of [a,b]){p.togglePhoto(evt(photo.id));p.inputMemoryText({detail:{value:photo.id}});p.saveMemory()}
 const before=JSON.stringify(p.data.draft);w.setStorageSync=()=>{throw Error('quota')}
 p.moveMemory({currentTarget:{dataset:{id:p.data.draft.memories[1].id}},detail:{value:'0'}})
 assert.equal(JSON.stringify(p.data.draft),before);assert.equal(p.data.undoOrder,false);assert.match(w.notifications.at(-1),/quota/)
})

test('batch and individual focus tags persist through relaunch without changing selection, captions, or order',async()=>{
 const w=mock();let p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 p.changeCaption({currentTarget:{dataset:{id:a.id}},detail:{value:'本人的图注'}})
 p.togglePhoto(evt(b.id));p.togglePhoto(evt(a.id))
 p.setGroupFocus({currentTarget:{dataset:{enabled:true}}})
 assert.deepEqual(p.data.draft.photos.filter(p=>p.groupFocus).map(p=>p.id),[a.id,b.id])
 assert.deepEqual(p.data.selected,[b.id,a.id]);p=page(w)
 assert.equal(p.data.draft.photos[0].caption,'本人的图注')
 assert.deepEqual(p.data.selected,[b.id,a.id])
 p.setGroupFocus(evt(a.id));assert.equal(p.data.draft.photos[0].groupFocus,undefined)
 p.setGroupFocus(evt(c.id));assert.equal(p.data.draft.photos[2].groupFocus,true)
 p.inputMemoryTitle({detail:{value:'朋友们'}});p.inputMemoryText({detail:{value:'作者的回忆'}});p.saveMemory()
 assert.deepEqual(p.data.draft.memories[0].photoIds,[b.id,a.id])
 await p.begin();assert.equal(p.data.ready,true);assert.deepEqual(w.drawn,[b.path,a.path])
})
test('focus storage failure rolls back with no mutation of selected photos',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();p.togglePhoto(evt(p.data.draft.photos[0].id))
 const before=JSON.stringify(p.data.draft);w.setStorageSync=()=>{throw Error('quota')}
 p.setGroupFocus({currentTarget:{dataset:{enabled:true}}})
 assert.equal(JSON.stringify(p.data.draft),before);assert.match(w.notifications.at(-1),/quota/)
})

function replacement(w,path='/tmp/new',content='new photo'){
 if(content!==null)w.files.set(path,content)
 w.chooseMedia=o=>{assert.equal(o.count,1);o.success({tempFiles:[{tempFilePath:path}]})}
 w.getImageInfo=o=>o.success({type:'png',width:400,height:600})
 w.showActionSheet=o=>o.success({tapIndex:0})
}
test('replace a linked sole photo, retain caption, priority, focus, story, and ordered slot; undo after relaunch',async()=>{
 const w=mock();let p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 p.changeCaption({currentTarget:{dataset:{id:a.id}},detail:{value:'原来的图注'}})
 p.setHero(evt(a.id));p.setGroupFocus(evt(a.id));p.togglePhoto(evt(a.id))
 p.inputMemoryTitle({detail:{value:'1月｜原故事'}});p.inputMemoryText({detail:{value:'必须保留的原话'}});p.saveMemory()
 const original=JSON.parse(JSON.stringify(p.data.draft)),previous=original.photos[0]
 replacement(w);await p.replacePhoto(evt(a.id))
 assert.equal(p.data.draft.photos.length,3);const now=p.data.draft.photos[0]
 assert.equal(now.id,a.id);assert.equal(now.caption,'原来的图注');assert.equal(now.priority,true);assert.equal(now.groupFocus,true)
 assert.equal(now.width,400);assert.equal(now.height,600);assert.notEqual(now.path,previous.path)
 assert.deepEqual(p.data.draft.memories,original.memories);assert.deepEqual(p.data.draft.photos.slice(1),original.photos.slice(1))
 assert.ok(w.files.has(previous.path));assert.ok(w.files.has('/tmp/new'))
 p=page(w);assert.equal(p.data.draft.replaceUndo.previous.id,a.id)
 await p.begin();assert.equal(p.data.ready,true);assert.deepEqual(w.drawn,[now.path]);p.back()
 p.changeCaption({currentTarget:{dataset:{id:a.id}},detail:{value:'替换后图注'}})
 await p.undoReplace();assert.deepEqual(p.data.draft,original);assert.ok(!w.files.has(now.path));assert.ok(w.files.has(previous.path));assert.ok(w.files.has('/tmp/new'))
})
test('replace with clear-caption choice; pending story selection survives; stale batch caption text cannot be applied',async()=>{
 const w=mock();let p=page(w);await p.addPhotos();const [a,b]=p.data.draft.photos
 p.changeCaption({currentTarget:{dataset:{id:a.id}},detail:{value:'旧图注'}})
 p.togglePhoto(evt(a.id));p.togglePhoto(evt(b.id));p.inputMemoryText({detail:{value:'正在编辑的原话'}})
 p.inputCaptionBatch({detail:{value:'1. 旧照片的另一个图注'}})
 const pending=JSON.parse(JSON.stringify(p.data.draft.pending));replacement(w);w.showActionSheet=o=>o.success({tapIndex:1})
 await p.replacePhoto(evt(a.id));assert.equal(p.data.draft.photos[0].caption,undefined);assert.deepEqual(p.data.draft.pending,pending)
 p.applyCaptionBatch();assert.match(w.notifications.at(-1),/照片列表已变动/);assert.equal(p.data.draft.photos[0].caption,undefined)
 p=page(w);assert.equal(p.data.memoryText,'正在编辑的原话');assert.deepEqual(p.data.selected,[a.id,b.id])
 await p.undoReplace();assert.equal(p.data.draft.photos[0].caption,'旧图注');assert.deepEqual(p.data.draft.pending,pending)
})
test('replace rejects duplicate, exact same image, chooser cancellation and caption-choice cancellation',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const a=p.data.draft.photos[0];p.changeCaption({currentTarget:{dataset:{id:a.id}},detail:{value:'原图注'}})
 const before=JSON.stringify(p.data.draft),files=[...w.files.keys()]
 replacement(w,'/tmp/b',null);await p.replacePhoto(evt(a.id));assert.match(w.notifications.at(-1),/已在草稿中/)
 replacement(w,'/tmp/a',null);await p.replacePhoto(evt(a.id));assert.match(w.notifications.at(-1),/与原图相同/)
 w.chooseMedia=o=>o.fail({errMsg:'chooseMedia:fail cancel'});await p.replacePhoto(evt(a.id));assert.equal(JSON.stringify(p.data.draft),before)
 w.chooseMedia=o=>o.success({tempFiles:[{tempFilePath:'/tmp/b'}]});w.showActionSheet=o=>o.fail({errMsg:'showActionSheet:fail cancel'});await p.replacePhoto(evt(a.id))
 assert.equal(JSON.stringify(p.data.draft),before);assert.deepEqual([...w.files.keys()],files)
})
test('failed replacement storage and corrupted copy preserve previous image and undo record',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const a=p.data.draft.photos[0]
 replacement(w);await p.replacePhoto(evt(a.id));const before=JSON.stringify(p.data.draft),oldPath=p.data.draft.replaceUndo.previous.path
 replacement(w,'/tmp/new2','second photo');const paths=[...w.files.keys()]
 const realWrite=w.setStorageSync;w.setStorageSync=()=>{throw Error('quota')}
 await p.replacePhoto(evt(a.id));assert.equal(JSON.stringify(p.data.draft),before);assert.deepEqual([...w.files.keys()],paths);assert.ok(w.files.has(oldPath))
 w.setStorageSync=realWrite
 const fs=w.getFileSystemManager();w.getFileSystemManager=()=>({...fs,copyFile(o){w.files.set(o.destPath,'corrupted');o.success({})}})
 await p.replacePhoto(evt(a.id));assert.match(w.notifications.at(-1),/复制校验失败/);assert.equal(JSON.stringify(p.data.draft),before);assert.deepEqual([...w.files.keys()],paths)
})
test('repair missing photo by same original bytes without re-linking; missing item is no longer blocked',async()=>{
 const w=mock();let p=page(w);await p.addPhotos();const a=p.data.draft.photos[0]
 p.togglePhoto(evt(a.id));p.inputMemoryText({detail:{value:'原话'}});p.saveMemory()
 w.files.delete(a.path);p=page(w);assert.deepEqual(p.data.missing,[a.id])
 replacement(w,'/tmp/a',null);await p.replacePhoto(evt(a.id));assert.equal(p.data.missing.length,0)
 assert.deepEqual(p.data.draft.memories[0].photoIds,[a.id]);assert.equal(p.data.draft.photos[0].hash,a.hash);assert.equal(p.data.draft.replaceUndo,undefined)
 await p.begin();assert.equal(p.data.ready,true)
})
test('successive replacements retain only one undo; clearing draft cleans local copies but not album sources',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const a=p.data.draft.photos[0]
 replacement(w);await p.replacePhoto(evt(a.id));const first=p.data.draft.photos[0]
 replacement(w,'/tmp/new2','second photo');await p.replacePhoto(evt(a.id))
 assert.equal(p.data.draft.replaceUndo.previous.path,first.path);assert.ok(!w.files.has(a.path));const newest=p.data.draft.photos[0].path
 await p.undoReplace();assert.equal(p.data.draft.photos[0].path,first.path);assert.ok(!w.files.has(newest))
 replacement(w,'/tmp/new3','third photo');await p.replacePhoto(evt(a.id));await p.clear()
 assert.ok(![...w.files.keys()].some(k=>k.startsWith('/sandbox/')));assert.ok(w.files.has('/tmp/a'));assert.ok(w.files.has('/tmp/new'));assert.ok(w.files.has('/tmp/new2'));assert.ok(w.files.has('/tmp/new3'))
})
test('undo fails safely when old photo was reimported; deletion of replaced slot removes undo copy',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const a=p.data.draft.photos[0];replacement(w);await p.replacePhoto(evt(a.id))
 w.chooseMedia=o=>o.success({tempFiles:[{tempFilePath:'/tmp/a'}]});await p.addPhotos()
 const before=JSON.stringify(p.data.draft);await p.undoReplace();assert.match(w.notifications.at(-1),/原照片已在草稿其他位置/);assert.equal(JSON.stringify(p.data.draft),before)
 await p.remove(evt(a.id));assert.equal(p.data.draft.replaceUndo,undefined);assert.ok(!w.files.has(a.path));assert.ok(w.files.has('/tmp/a'))
})
test('corrupted undo copy or failing storage cannot overwrite the current valid replacement',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const a=p.data.draft.photos[0]
 replacement(w);await p.replacePhoto(evt(a.id));const before=JSON.stringify(p.data.draft),path=p.data.draft.photos[0].path,oldBytes=w.files.get(a.path)
 w.files.set(a.path,'damaged');await p.undoReplace();assert.match(w.notifications.at(-1),/副本校验失败/)
 assert.equal(JSON.stringify(p.data.draft),before);assert.ok(w.files.has(path))
 w.files.set(a.path,oldBytes);w.setStorageSync=()=>{throw Error('quota')}
 await p.undoReplace();assert.equal(JSON.stringify(p.data.draft),before);assert.ok(w.files.has(path));assert.ok(w.files.has(a.path))
})
test('undo buffer counts toward local limit so failed replacement does not copy data or retire old undo',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const a=p.data.draft.photos[0];replacement(w);await p.replacePhoto(evt(a.id))
 const next=P.clone(p.data.draft);next.photos[1].bytes=100*1024*1024-4;L.write(w,next);p.refresh(next)
 const before=JSON.stringify(p.data.draft),copy=w.getFileSystemManager().copyFile;let calls=0
 const fs=w.getFileSystemManager();w.getFileSystemManager=()=>({...fs,copyFile(o){calls++;copy(o)}})
 replacement(w,'/tmp/large','replacement');await p.replacePhoto(evt(a.id))
 assert.match(w.notifications.at(-1),/存储空间不足/);assert.equal(calls,0);assert.equal(JSON.stringify(p.data.draft),before);assert.ok(w.files.has(next.replaceUndo.previous.path))
})

const filter=key=>({currentTarget:{dataset:{key}}})
function filterCount(p,key){return p.data.photoFilters.find(f=>f.key===key).count}
test('60-photo library: select remaining unlinked photos in one tap; preserve import order and existing stories',async()=>{
 const w=mock();let p=page(w)
 for(let start=0;start<60;start+=9){
  const paths=Array.from({length:Math.min(9,60-start)},(_,i)=>'/tmp/photo-'+(start+i+1))
  paths.forEach((path,i)=>w.files.set(path,'public fixture bytes '+(start+i+1)))
  w.chooseMedia=o=>{assert.ok(o.count>=paths.length);o.success({tempFiles:paths.map(tempFilePath=>({tempFilePath}))})}
  await p.addPhotos()
 }
 assert.equal(p.data.draft.photos.length,60)
 const photos=JSON.parse(JSON.stringify(p.data.draft.photos)),ids=photos.map(x=>x.id)
 for(const [i,title] of [[0,'第一段'],[1,'第二段']]){
  for(const id of ids.slice(i*8,i*8+8))p.togglePhoto(evt(id))
  p.inputMemoryTitle({detail:{value:title}});p.inputMemoryText({detail:{value:'原话'+title}});p.saveMemory()
 }
 const memories=JSON.parse(JSON.stringify(p.data.draft.memories))
 p.filterPhotos(filter('unlinked'));assert.equal(p.data.visibleTiles.length,44)
 assert.equal(p.data.visibleTiles[0].number,17);assert.equal(p.data.selectableCount,44)
 p.selectVisible();assert.deepEqual(p.data.selected,ids.slice(16))
 assert.equal(p.data.selectableCount,0);assert.equal(filterCount(p,'selected'),44)
 p.filterPhotos(filter('linked'));assert.equal(p.data.hiddenSelected,44)
 p.deselectVisible();assert.deepEqual(p.data.selected,ids.slice(16))
 p=page(w);assert.deepEqual(p.data.selected,ids.slice(16));assert.deepEqual(p.data.draft.memories,memories);assert.deepEqual(p.data.draft.photos,photos)
 p.inputMemoryText({detail:{value:'剩余照片的原话'}});p.saveMemory()
 assert.equal(filterCount(p,'unlinked'),0);assert.equal(filterCount(p,'linked'),60)
 assert.deepEqual(p.data.draft.memories.slice(0,2),memories)
 assert.deepEqual(p.data.draft.memories[2].photoIds,ids.slice(16))
 const pages=P.plan(p.data.draft),all=pages.flatMap(page=>page.photos.map(x=>x.id))
 assert.equal(all.length,60);assert.equal(new Set(all).size,60)
 assert.deepEqual(all,ids)
})
test('filter selection stays independent of visible list; deselect visible only, retain hidden order and edits',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 p.setHero(evt(b.id));p.setGroupFocus(evt(c.id))
 p.togglePhoto(evt(c.id));p.togglePhoto(evt(a.id))
 p.inputMemoryText({detail:{value:'作者原话'}})
 p.filterPhotos(filter('focus'));assert.deepEqual(p.data.visibleTiles.map(x=>x.id),[b.id,c.id]);assert.equal(p.data.hiddenSelected,1)
 p.selectVisible();assert.deepEqual(p.data.selected,[c.id,a.id,b.id])
 p.deselectVisible();assert.deepEqual(p.data.selected,[a.id]);assert.equal(p.data.hiddenSelected,1)
 assert.equal(p.data.memoryText,'作者原话');assert.deepEqual(p.data.draft.pending.selected,[a.id])
 p.filterPhotos(filter('selected'));assert.equal(p.data.visibleTiles[0].number,1)
 p.deselectVisible();assert.equal(p.data.visibleTiles.length,0);assert.equal(p.data.selected.length,0)
})
test('linked photos cannot accidentally enter a new story, but current story photos remain selectable in edit',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 p.togglePhoto(evt(a.id));p.inputMemoryTitle({detail:{value:'老朋友'}});p.inputMemoryText({detail:{value:'原话'}});p.saveMemory()
 const m=p.data.draft.memories[0],before=JSON.stringify(p.data.draft)
 p.filterPhotos(filter('linked'));assert.equal(p.data.selectableCount,0);assert.equal(p.data.visibleTiles[0].storyName,'老朋友')
 p.togglePhoto(evt(a.id));assert.match(w.notifications.at(-1),/已关联「老朋友」/);assert.equal(JSON.stringify(p.data.draft),before)
 p.selectVisible();assert.equal(p.data.selected.length,0)
 p.openMemory(evt(m.id));assert.equal(p.data.visibleTiles[0].selectable,true)
 p.deselectVisible();assert.equal(p.data.selected.length,0);p.selectVisible();assert.deepEqual(p.data.selected,[a.id])
 p.filterPhotos(filter('unlinked'));p.selectVisible();assert.deepEqual(p.data.selected,[a.id,b.id,c.id])
 p.saveMemory();assert.equal(p.data.draft.memories[0].text,'原话');assert.deepEqual(p.data.draft.memories[0].photoIds,[a.id,b.id,c.id])
 assert.equal(p.data.visibleTiles.length,0)
})
test('filtering keeps global caption numbers and missing photos visible for repair without selecting them',async()=>{
 const w=mock();let p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 p.changeCaption({currentTarget:{dataset:{id:a.id}},detail:{value:'原图注'}})
 w.files.delete(b.path);p=page(w);p.filterPhotos(filter('uncaptioned'))
 assert.deepEqual(p.data.visibleTiles.map(x=>x.number),[2,3]);p.inputCaptionBatch({detail:{value:'3. 第三张图注'}});p.applyCaptionBatch()
 assert.equal(p.data.draft.photos[2].caption,'第三张图注');assert.equal(p.data.visibleTiles[0].number,2)
 p.filterPhotos(filter('missing'));assert.deepEqual(p.data.visibleTiles.map(x=>x.id),[b.id]);assert.equal(p.data.selectableCount,0)
 p.togglePhoto(evt(b.id));assert.match(w.notifications.at(-1),/先换图修复/)
 p.filterPhotos(filter('all'));p.selectVisible();assert.deepEqual(p.data.selected,[a.id,c.id])
 replacement(w,'/tmp/b',null);await p.replacePhoto(evt(b.id))
 assert.equal(filterCount(p,'missing'),0);assert.equal(p.data.selectableCount,1)
 p.selectVisible();assert.deepEqual(p.data.selected,[a.id,c.id,b.id])
})
test('bulk selection failure keeps pending state; opening another story never discards unsaved selection',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const [a,b]=p.data.draft.photos
 p.togglePhoto(evt(a.id));p.inputMemoryText({detail:{value:'旧回忆'}});p.saveMemory()
 p.togglePhoto(evt(b.id));const before=JSON.stringify(p.data.draft)
 p.openMemory(evt(p.data.draft.memories[0].id));assert.match(w.notifications.at(-1),/先保存或取消/)
 assert.equal(JSON.stringify(p.data.draft),before)
 w.setStorageSync=()=>{throw Error('quota')}
 p.filterPhotos(filter('unlinked'));p.selectVisible();assert.match(w.notifications.at(-1),/quota/);assert.equal(JSON.stringify(p.data.draft),before)
 p.deselectVisible();assert.match(w.notifications.at(-1),/quota/);assert.equal(JSON.stringify(p.data.draft),before)
})

async function transferFixture(){
 const w=mock(),p=page(w);await p.addPhotos()
 const paths=['/tmp/d','/tmp/e','/tmp/f','/tmp/g'];paths.forEach((x,i)=>w.files.set(x,'fixture '+i))
 w.chooseMedia=o=>o.success({tempFiles:paths.map(tempFilePath=>({tempFilePath}))});await p.addPhotos()
 const photos=p.data.draft.photos
 for(const [ids,title,quote] of [[photos.slice(0,3),'毕业照','自己真正的原话'],[photos.slice(3,5),'旅行','旅行原话']]){
  for(const photo of ids)p.togglePhoto(evt(photo.id))
  p.inputMemoryTitle({detail:{value:title}});p.inputMemoryText({detail:{value:quote}});p.saveMemory()
 }
 p.changeCaption({currentTarget:{dataset:{id:photos[1].id}},detail:{value:'原照片图注'}})
 p.setHero(evt(photos[1].id));p.setGroupFocus(evt(photos[1].id))
 return {w,p,photos}
}
const destination=value=>({detail:{value:String(value)}})
test('batch transfer linked and unlinked photos into an existing story, preview and restore exact associations',async()=>{
 const {w,p,photos}=await transferFixture(),original=JSON.parse(JSON.stringify(p.data.draft)),files=[...w.files.keys()]
 const ids=photos.map(p=>p.id);p.enterTransfer();assert.equal(p.data.transferMode,true)
 p.filterPhotos(filter('unlinked'));p.togglePhoto(evt(ids[5]))
 p.filterPhotos(filter('linked'));p.togglePhoto(evt(ids[1]));assert.equal(p.data.hiddenSelected,1);assert.deepEqual(p.data.transferIds,[ids[5],ids[1]])
 assert.equal(JSON.stringify(p.data.draft),JSON.stringify(original));assert.equal(p.data.selected.length,0)
 await p.transferTo(destination(3));assert.equal(p.data.transferMode,false);assert.equal(p.data.undoTransferAvailable,true)
 assert.deepEqual(p.data.draft.memories.map(m=>m.photoIds),[[ids[0],ids[2]],[ids[3],ids[4],ids[5],ids[1]]])
 assert.deepEqual(p.data.draft.photos,original.photos);assert.deepEqual([...w.files.keys()],files)
 assert.deepEqual(p.data.draft.memories.map(m=>m.text),original.memories.map(m=>m.text))
 assert.match(w.notifications.at(-1),/毕业照：1 张；生活碎片：1 张/)
 await p.begin();assert.equal(p.data.ready,true)
 const planned=p.pages.flatMap(page=>page.photos.map(x=>x.id));assert.equal(new Set(planned).size,7);assert.equal(planned.length,7);p.back()
 p.undoPhotoTransfer();assert.deepEqual(p.data.draft,original);assert.equal(p.data.undoTransferAvailable,false);assert.deepEqual([...w.files.keys()],files)
})
test('moving to unlinked keeps source story text; blocked last-photo transfer is atomic',async()=>{
 const {w,p,photos}=await transferFixture();const ids=photos.map(p=>p.id),original=JSON.stringify(p.data.draft)
 p.enterTransfer();p.togglePhoto(evt(ids[3]));p.togglePhoto(evt(ids[4]))
 await p.transferTo(destination(1));assert.match(w.notifications.at(-1),/旅行.*至少保留一张/);assert.equal(JSON.stringify(p.data.draft),original);assert.equal(p.data.transferMode,true)
 p.togglePhoto(evt(ids[4]));await p.transferTo(destination(1))
 assert.deepEqual(p.data.draft.memories[1].photoIds,[ids[4]])
 assert.equal(p.data.draft.memories[1].text,'旅行原话')
 assert.equal(filterCount(p,'unlinked'),3)
 const restored=page(w);assert.deepEqual(restored.data.draft,p.data.draft);assert.equal(restored.data.undoTransferAvailable,false)
})
test('transfer cancellation, same destination, and failed storage never change the draft',async()=>{
 const {w,p,photos}=await transferFixture(),before=JSON.stringify(p.data.draft),files=[...w.files.keys()]
 p.enterTransfer();p.togglePhoto(evt(photos[0].id));await p.transferTo(destination(2));assert.match(p.data.status,/已经全部在目标位置/);assert.equal(p.data.transferMode,true)
 w.showModal=o=>o.success&&o.success({confirm:false});await p.transferTo(destination(3));assert.equal(JSON.stringify(p.data.draft),before)
 w.showModal=o=>o.success&&o.success({confirm:true});w.setStorageSync=()=>{throw Error('quota')};await p.transferTo(destination(3))
 assert.equal(JSON.stringify(p.data.draft),before);assert.equal(p.data.transferMode,true);assert.equal(p.data.undoTransferAvailable,false);assert.deepEqual([...w.files.keys()],files)
 p.exitTransfer();assert.equal(p.data.transferMode,false);assert.deepEqual(p.data.transferIds,[])
})
test('transfer cannot discard unsaved author text/selection/caption batch; cancel exits without edits',async()=>{
 const {w,p,photos}=await transferFixture()
 p.togglePhoto(evt(photos[6].id));p.inputMemoryText({detail:{value:'未保存原话'}})
 const before=JSON.stringify(p.data.draft);p.enterTransfer();assert.equal(p.data.transferMode,false);assert.equal(JSON.stringify(p.data.draft),before)
 await p.cancelMemory();p.inputCaptionBatch({detail:{value:'7. 新图注'}});p.enterTransfer();assert.equal(p.data.transferMode,false)
 p.inputCaptionBatch({detail:{value:''}});p.enterTransfer();p.togglePhoto(evt(photos[2].id));p.exitTransfer()
 assert.equal(p.data.transferMode,false);assert.equal(p.data.selected.length,0);assert.equal(p.data.draft.photos[6].caption,undefined)
})
test('transfer undo preserves subsequent caption and text changes, refuses stale membership',async()=>{
 const {w,p,photos}=await transferFixture(),ids=photos.map(p=>p.id)
 p.enterTransfer();p.togglePhoto(evt(ids[0]));await p.transferTo(destination(3))
 p.changeCaption({currentTarget:{dataset:{id:ids[0]}},detail:{value:'进一步修改图注'}})
 const m=p.data.draft.memories[0];p.openMemory(evt(m.id));p.inputMemoryText({detail:{value:'进一步修改原话'}});p.saveMemory()
 assert.equal(p.data.undoTransferAvailable,true);p.undoPhotoTransfer()
 assert.equal(p.data.draft.photos[0].caption,'进一步修改图注');assert.equal(p.data.draft.memories[0].text,'进一步修改原话')
 assert.deepEqual(p.data.draft.memories[0].photoIds,ids.slice(0,3))
 p.enterTransfer();p.togglePhoto(evt(ids[1]));await p.transferTo(destination(3))
 p.openMemory(evt(p.data.draft.memories[1].id));p.togglePhoto(evt(ids[1]));p.saveMemory()
 assert.equal(p.data.undoTransferAvailable,false);const before=JSON.stringify(p.data.draft);p.undoPhotoTransfer();assert.equal(JSON.stringify(p.data.draft),before)
})
test('transfer undo storage failure retains current associations and allows retry',async()=>{
 const {w,p,photos}=await transferFixture(),ids=photos.map(p=>p.id)
 p.enterTransfer();p.togglePhoto(evt(ids[0]));await p.transferTo(destination(3))
 const before=JSON.stringify(p.data.draft),write=w.setStorageSync;w.setStorageSync=()=>{throw Error('quota')}
 p.undoPhotoTransfer();assert.equal(JSON.stringify(p.data.draft),before);assert.equal(p.data.undoTransferAvailable,true)
 w.setStorageSync=write;p.undoPhotoTransfer();assert.deepEqual(p.data.draft.memories[0].photoIds,ids.slice(0,3))
})

test('whole-book review jumps to page nine in one action, tracks real renders and exact source coverage',async()=>{
 const w=mock(),p=page(w);await p.addPhotos()
 const paths=Array.from({length:6},(_,i)=>'/tmp/review-'+i);paths.forEach((x,i)=>w.files.set(x,'review fixture '+i))
 w.chooseMedia=o=>o.success({tempFiles:paths.map(tempFilePath=>({tempFilePath}))});await p.addPhotos()
 const ids=p.data.draft.photos.map(p=>p.id)
 for(const id of ids.slice(0,3))p.togglePhoto(evt(id))
 p.inputMemoryTitle({detail:{value:'好友相聚'}});p.inputMemoryText({detail:{value:'本人原话'}});p.saveMemory();p.ninePages()
 await p.begin();assert.equal(p.data.pageCount,9);assert.equal(p.data.reviewPhotos,9);assert.equal(p.data.reviewUnlinked,6)
 assert.equal(p.data.reviewCount,1);assert.equal(p.data.reviewPages[8].state,'planned');assert.ok(p.data.reviewPages.every(x=>x.count===1&&x.minSide>=90))
 assert.equal(w.drawn.length,1);p.toggleOverview();assert.equal(p.data.overviewOpen,true)
 await p.jumpPage({currentTarget:{dataset:{index:8}}});assert.equal(p.data.pageIndex,8);assert.equal(p.data.reviewCount,2);assert.equal(w.drawn.length,2)
 assert.equal(p.data.reviewPages[8].state,'rendered');assert.equal(p.data.overviewOpen,false)
 await p.jumpPage({currentTarget:{dataset:{index:8}}});assert.equal(w.drawn.length,2)
 await p.jumpPage({currentTarget:{dataset:{index:99}}});assert.equal(p.data.pageIndex,8)
 p.back();assert.equal(p.data.reviewPages.length,0);assert.equal(p.data.reviewCount,0);assert.equal(p.data.reviewPhotos,0)
 p.changeCount({detail:{value:'3'}});await p.begin();assert.equal(p.data.reviewPages.length,3);assert.equal(p.data.reviewPhotos,9);assert.equal(p.data.reviewCount,1)
})
test('review lists independent story sections and counts compact unlinked photo coverage correctly',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const [a,b]=p.data.draft.photos
 for(const [photo,title] of [[a,'1月｜跨年'],[b,'2月｜朋友']]){p.togglePhoto(evt(photo.id));p.inputMemoryTitle({detail:{value:title}});p.inputMemoryText({detail:{value:'原话'+title}});p.saveMemory()}
 p.changeCount({detail:{value:'1'}});await p.begin();assert.equal(p.data.ready,true)
 const review=p.data.reviewPages[0];assert.equal(review.count,3);assert.equal(review.unlinked,1);assert.match(review.sections,/1月.*2月.*生活碎片/)
 assert.equal(p.data.reviewUnlinked,1);assert.equal(p.data.reviewPhotos,3);assert.equal(review.state,'rendered')
})
test('failed jump is flagged separately, cannot save stale canvas, and successful retry clears failure',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();p.changeCount({detail:{value:'3'}});await p.begin()
 const path=p.data.draft.photos[2].path,old=w.files.get(path);w.files.delete(path)
 await p.jumpPage({currentTarget:{dataset:{index:2}}});assert.equal(p.data.pageIndex,2)
 assert.equal(p.data.ready,false);assert.equal(p.data.reviewPages[2].state,'failed');assert.match(p.data.reviewPages[2].detail,/无法解码/)
 assert.equal(p.data.reviewWarnings,1);assert.equal(p.data.reviewCount,1)
 await p.saveImage();assert.equal(w.saved.length,0)
 w.files.set(path,old);await p.jumpPage({currentTarget:{dataset:{index:2}}});assert.equal(p.data.ready,true);assert.equal(p.data.reviewPages[2].state,'rendered')
 assert.equal(p.data.reviewWarnings,0);assert.equal(p.data.reviewCount,2)
})

async function exportFixture(){
 const w=mock(),p=page(w);await p.addPhotos();p.changeCount({detail:{value:'3'}});await p.begin()
 w.canvasToTempFilePath=o=>{assert.equal(o.destWidth,1080);assert.equal(o.destHeight,1920);assert.equal(o.canvas,w.canvas);o.success({tempFilePath:'/tmp/poster-'+(p.data.pageIndex+1)+'.png'})}
 return {w,p}
}
test('one-action full booklet export saves confirmed pages in order and skips previously saved ones',async()=>{
 const {w,p}=await exportFixture()
 await p.saveImage();assert.equal(p.data.exportSaved,1);assert.deepEqual(w.saved,['/tmp/poster-1.png'])
 await p.saveAll();assert.deepEqual(w.saved,['/tmp/poster-1.png','/tmp/poster-2.png','/tmp/poster-3.png'])
 assert.equal(p.data.exportSaved,3);assert.equal(p.data.exportFailed,0);assert.equal(p.data.reviewPages.filter(x=>x.exportState==='saved').length,3);assert.match(p.data.exportMessage,/全部完成/)
 await p.saveAll();assert.equal(w.saved.length,3)
 w.showModal=o=>o.success({confirm:false});await p.saveImage();assert.equal(w.saved.length,3)
 p.back();assert.equal(p.data.exportSaved,0);await p.begin();assert.equal(p.data.exportSaved,0)
})
test('album failure halts later writes; retry only saves pages without prior success callback',async()=>{
 const {w,p}=await exportFixture(),write=w.saveImageToPhotosAlbum
 w.saveImageToPhotosAlbum=o=>o.filePath.includes('poster-2')?o.fail({errMsg:'album permission denied'}):write(o)
 await p.saveAll();assert.deepEqual(w.saved,['/tmp/poster-1.png']);assert.equal(p.data.exportSaved,1);assert.equal(p.data.exportFailed,1)
 assert.equal(p.data.reviewPages[1].exportState,'failed');assert.equal(p.data.reviewPages[2].exportState,'pending');assert.match(p.data.exportMessage,/保存暂停/)
 w.saveImageToPhotosAlbum=write;await p.saveAll()
 assert.deepEqual(w.saved,['/tmp/poster-1.png','/tmp/poster-2.png','/tmp/poster-3.png']);assert.equal(p.data.exportSaved,3);assert.equal(p.data.exportFailed,0)
})
test('bad source skips only bad page, then retries it without duplicating already exported images',async()=>{
 const {w,p}=await exportFixture();const path=p.data.draft.photos[1].path,bytes=w.files.get(path);w.files.delete(path)
 await p.saveAll();assert.deepEqual(w.saved,['/tmp/poster-1.png','/tmp/poster-3.png'])
 assert.equal(p.data.reviewPages[1].state,'failed');assert.equal(p.data.reviewPages[1].exportState,'failed');assert.equal(p.data.exportSaved,2)
 w.files.set(path,bytes);await p.saveAll();assert.deepEqual(w.saved,['/tmp/poster-1.png','/tmp/poster-3.png','/tmp/poster-2.png']);assert.equal(p.data.exportSaved,3)
})
test('stop export waits for in-flight result and does not start later images; navigation is locked while exporting',async()=>{
 const {w,p}=await exportFixture();let finish,called
 const start=new Promise(resolve=>called=resolve)
 w.saveImageToPhotosAlbum=o=>{called();finish=()=>{w.saved.push(o.filePath);o.success({})}}
 const batch=p.saveAll();await start
 assert.equal(p.data.exporting,true);p.back();await p.jumpPage({currentTarget:{dataset:{index:2}}});await p.next()
 assert.equal(p.data.step,'preview');assert.equal(p.data.pageIndex,0)
 p.stopExport();finish();await batch;assert.equal(p.data.exportSaved,1);assert.equal(p.data.exporting,false);assert.equal(w.saved.length,1);assert.match(p.data.exportMessage,/已停止/)
 w.saveImageToPhotosAlbum=o=>{w.saved.push(o.filePath);o.success({})};await p.saveAll();assert.equal(w.saved.length,3);assert.equal(p.data.exportSaved,3)
})
test('privacy refusal writes nothing and no false progress; retry is possible',async()=>{
 const {w,p}=await exportFixture()
 w.requirePrivacyAuthorize=o=>o.fail({errMsg:'privacy denied'});await p.saveAll();assert.equal(w.saved.length,0);assert.equal(p.data.exportSaved,0);assert.match(p.data.exportMessage,/privacy denied/)
 assert.ok(p.data.reviewPages.every(x=>x.exportState==='pending'))
 w.requirePrivacyAuthorize=o=>o.success({});await p.saveAll();assert.equal(p.data.exportSaved,3)
})
test('nine-page 3:4 full export uses exact selected ratio and one full-size file per page',async()=>{
 const w=mock(),p=page(w);await p.addPhotos()
 const paths=Array.from({length:6},(_,i)=>'/tmp/export-nine-'+i);paths.forEach((x,i)=>w.files.set(x,'export-nine '+i))
 w.chooseMedia=o=>o.success({tempFiles:paths.map(tempFilePath=>({tempFilePath}))});await p.addPhotos()
 p.selectRatio({detail:{value:'1'}});p.ninePages();await p.begin()
 w.canvasToTempFilePath=o=>{assert.equal(o.destWidth,1080);assert.equal(o.destHeight,1440);assert.equal(o.fileType,'png');assert.equal(o.canvas.height,1440);o.success({tempFilePath:'/tmp/page-'+(p.data.pageIndex+1)+'.png'})}
 await p.saveAll();assert.equal(p.data.exportSaved,9);assert.equal(w.saved.length,9)
 assert.deepEqual(w.saved,Array.from({length:9},(_,i)=>'/tmp/page-'+(i+1)+'.png'))
 assert.equal(w.drawn.length,9)
})

test('author chooses a narrative style without changing words, photos, sequence or other stories; restore automatic',async()=>{
 const {w,p,photos}=await transferFixture(),original=JSON.parse(JSON.stringify(p.data.draft))
 const id=original.memories[0].id
 assert.equal(p.data.storyViews[0].styleLabel,'推荐：成长存档')
 const choice=(key)=>({currentTarget:{dataset:{id}},detail:{value:String(P.STORY_STYLES.findIndex(s=>s.key===key))}})
 p.changeStoryStyle(choice('memory'));assert.equal(p.data.storyViews[0].styleLabel,'自选：友情相片墙')
 assert.equal(p.data.draft.memories[0].style,'memory')
 assert.deepEqual(p.data.draft.photos,original.photos);assert.deepEqual(p.data.draft.memories[1],original.memories[1])
 const result={...p.data.draft.memories[0]};delete result.style;assert.deepEqual(result,original.memories[0])
 const restored=page(w);assert.equal(restored.data.storyViews[0].styleIndex,P.STORY_STYLES.findIndex(s=>s.key==='memory'))
 await restored.begin();assert.equal(restored.pages[0].theme,'memory');assert.equal(restored.data.reviewPages[0].styleLabel,'友情相片墙');restored.back()
 restored.openMemory(evt(id));restored.inputMemoryText({detail:{value:'改写后的本人原话'}});restored.saveMemory();assert.equal(restored.data.draft.memories[0].style,'memory')
 restored.changeStoryStyle(choice('auto'));assert.equal(restored.data.draft.memories[0].style,undefined);assert.match(restored.data.storyViews[0].styleLabel,/推荐/)
})
test('style choice preserves in-progress edits and refuses invalid style or failed storage',async()=>{
 const {w,p,photos}=await transferFixture(),id=p.data.draft.memories[0].id
 p.togglePhoto(evt(photos[6].id));p.inputMemoryText({detail:{value:'未保存的新原话'}})
 const pending=JSON.parse(JSON.stringify(p.data.draft.pending))
 p.changeStoryStyle({currentTarget:{dataset:{id}},detail:{value:'2'}})
 assert.deepEqual(p.data.draft.pending,pending)
 const before=JSON.stringify(p.data.draft);p.changeStoryStyle({currentTarget:{dataset:{id}},detail:{value:'99'}});assert.equal(JSON.stringify(p.data.draft),before)
 assert.throws(()=>P.setStoryStyle(p.data.draft,id,'bogus'),/不存在/)
 w.setStorageSync=()=>{throw Error('quota')};p.changeStoryStyle({currentTarget:{dataset:{id}},detail:{value:'3'}})
 assert.equal(JSON.stringify(p.data.draft),before);assert.match(w.notifications.at(-1),/quota/)
})
test('manual style does not break chronological grammar or reassign pictures; whole-book review identifies actual composition',async()=>{
 const w=mock(),p=page(w);await p.addPhotos()
 const ids=p.data.draft.photos.map(p=>p.id)
 for(let i=0;i<3;i++){p.togglePhoto(evt(ids[i]));p.inputMemoryTitle({detail:{value:(i+1)+'月｜纪念'}});p.inputMemoryText({detail:{value:'原话'+i}});p.saveMemory()}
 const old=P.plan(p.data.draft)[0],mid=p.data.draft.memories[1].id
 p.changeStoryStyle({currentTarget:{dataset:{id:mid}},detail:{value:'3'}})
 const next=P.plan(p.data.draft)[0];assert.equal(next.grammar,'month-timeline');assert.equal(next.sections[1].theme,'food')
 assert.deepEqual(next.photos,old.photos);assert.deepEqual(next.sections.map(s=>s.quote),old.sections.map(s=>s.quote))
 await p.begin();assert.equal(p.data.ready,true);assert.equal(p.data.reviewPages[0].styleLabel,'月份时间轴')
})

test('120 photo native-entry batches reach capacity, nine-page request is not silently changed, auto recovers',async()=>{
 const w=mock(),p=page(w);p.ninePages()
 for(let start=0;start<120;start+=9){
  const paths=Array.from({length:Math.min(9,120-start)},(_,i)=>'/tmp/scale-'+(start+i+1))
  paths.forEach((path,i)=>w.files.set(path,'scale fixture '+(start+i+1)))
  w.chooseMedia=o=>{assert.equal(o.count,paths.length);o.success({tempFiles:paths.map(tempFilePath=>({tempFilePath}))})}
  await p.addPhotos()
 }
 assert.equal(p.data.draft.photos.length,120);assert.equal(p.data.minPages,15);assert.equal(p.data.invalidCount,true);assert.equal(p.data.draft.count,9)
 const before=JSON.stringify(p.data.draft);await p.addPhotos();assert.equal(JSON.stringify(p.data.draft),before);assert.match(w.notifications.at(-1),/最多120张/)
 p.ninePages();assert.match(w.notifications.at(-1),/至少需要 15 张/);p.autoPages()
 assert.equal(p.data.draft.count,0);assert.equal(p.data.invalidCount,false)
 const restored=page(w);assert.equal(restored.data.draft.photos.length,120);assert.equal(restored.data.minPages,15)
 await restored.begin();assert.equal(restored.data.ready,true);assert.equal(restored.data.reviewPhotos,120);assert.equal(restored.data.pageCount,15)
 assert.equal(new Set(restored.pages.flatMap(p=>p.photos.map(x=>x.id))).size,120)
})
test('import verifies new local copy bytes and digest before storing; corrupt file never appears in photo library',async()=>{
 const w=mock(),p=page(w),fs=w.getFileSystemManager()
 w.getFileSystemManager=()=>({...fs,copyFile(o){w.files.set(o.destPath,'corrupt');o.success({})}})
 await p.addPhotos()
 assert.equal(p.data.draft.photos.length,0);assert.match(p.data.status,/副本校验失败/)
 assert.ok(![...w.files.keys()].some(x=>x.startsWith('/sandbox/')))
 assert.ok(w.files.has('/tmp/a'))
})
test('capacity does not relax byte limit or silently overwrite existing photos',async()=>{
 const w=mock(),p=page(w);await p.addPhotos()
 const d=P.clone(p.data.draft);d.photos[0].bytes=100*1024*1024-1;L.write(w,d);p.refresh(d)
 w.files.set('/tmp/big','more than one byte');w.chooseMedia=o=>o.success({tempFiles:[{tempFilePath:'/tmp/big'}]})
 const before=JSON.stringify(p.data.draft);await p.addPhotos()
 assert.equal(JSON.stringify(p.data.draft),before);assert.match(p.data.status,/上限100MB/);assert.equal(p.data.storageMiB,100)
})

test('dense switch is opt-in and persists; 12-photo fixed output is rendered without loss',async()=>{
 const w=mock(),p=page(w);await p.addPhotos()
 const paths=Array.from({length:9},(_,i)=>'/tmp/dense-'+i);paths.forEach((x,i)=>w.files.set(x,'dense fixture '+i))
 w.chooseMedia=o=>o.success({tempFiles:paths.map(tempFilePath=>({tempFilePath}))});await p.addPhotos()
 assert.equal(p.data.minPages,2);p.changeCount({detail:{value:'1'}});assert.equal(p.data.invalidCount,true)
 p.toggleDense({detail:{value:true}});assert.equal(p.data.minPages,1);assert.equal(p.data.invalidCount,false)
 const restored=page(w);assert.equal(restored.data.draft.dense,true);assert.equal(restored.data.perPage,12)
 await restored.begin();assert.equal(restored.data.ready,true);assert.equal(restored.data.reviewPhotos,12)
 assert.equal(restored.data.pageCount,1);assert.ok(restored.data.reviewPages[0].minSide>=150);assert.equal(w.drawn.length,12)
})
test('auto dense mode splits only a preflight-failing page, fixed-count mode refuses to change user count',async()=>{
 const w=mock(),p=page(w);await p.addPhotos()
 for(let start=0;start<21;start+=9){const paths=Array.from({length:Math.min(9,21-start)},(_,i)=>'/tmp/dense-more-'+(start+i));paths.forEach((x,i)=>w.files.set(x,'dense fixture bytes '+(start+i)));w.chooseMedia=o=>o.success({tempFiles:paths.map(tempFilePath=>({tempFilePath}))});await p.addPhotos()}
 p.toggleDense({detail:{value:true}});const ids=p.data.draft.photos.map(p=>p.id)
 const R=require('../../miniprogram/core/render'),original=R.preflight
 try{
  R.preflight=(ctx,pages,ratio)=>{const index=pages.findIndex(page=>page.photos.length>8&&page.photos.some(p=>p.id===ids[23]));if(index>=0){const e=Error('模拟该张密集几何不安全');e.pageIndex=index;throw e}return original(ctx,pages,ratio)}
  p.changeCount({detail:{value:'2'}});await p.begin();assert.equal(p.data.step,'edit');assert.equal(p.data.draft.count,2)
  p.autoPages();await p.begin();assert.equal(p.data.ready,true);assert.equal(p.data.pageCount,3)
  assert.deepEqual(p.pages[0].photos.map(p=>p.id),ids.slice(0,12));assert.deepEqual(p.pages.flatMap(x=>x.photos.map(p=>p.id)),ids)
 }finally{R.preflight=original}
})
test('auto dense fallback uses normal plan when splitting would create more pages',async()=>{
 const w=mock(),p=page(w);await p.addPhotos()
 for(let start=0;start<21;start+=9){const paths=Array.from({length:Math.min(9,21-start)},(_,i)=>'/tmp/fallback-'+(start+i));paths.forEach((x,i)=>w.files.set(x,'fallback fixture '+(start+i)));w.chooseMedia=o=>o.success({tempFiles:paths.map(tempFilePath=>({tempFilePath}))});await p.addPhotos()}
 p.toggleDense({detail:{value:true}});const ids=p.data.draft.photos.map(x=>x.id)
 const R=require('../../miniprogram/core/render'),original=R.preflight
 try{
  R.preflight=(ctx,pages,ratio)=>{const index=pages.findIndex(page=>page.photos.length>8);if(index>=0){const e=Error('模拟全部密集页失败');e.pageIndex=index;throw e}return original(ctx,pages,ratio)}
  await p.begin();assert.equal(p.data.ready,true);assert.equal(p.data.pageCount,3);assert.match(p.data.autoDensityNote,/常规安全分页/)
  assert.deepEqual(p.pages.flatMap(x=>x.photos.map(x=>x.id)),ids);assert.ok(p.pages.every(x=>x.photos.length===8))
 }finally{R.preflight=original}
})

test('guided highlight persists in draft and saved memory, renders selected label, and can be removed',async()=>{
 const w=mock();let p=page(w);await p.addPhotos();const id=p.data.draft.photos[0].id
 p.togglePhoto(evt(id));const pick=key=>({detail:{value:String(P.HIGHLIGHTS.findIndex(h=>h.key===key))}})
 p.chooseHighlight(pick('reward'));assert.equal(p.data.memoryHighlight,'reward');assert.match(p.data.highlightPrompt,/为什么值得/)
 p.inputMemoryTitle({detail:{value:'小店午饭'}});p.inputMemoryText({detail:{value:'作者的真实原话'}})
 p=page(w);assert.equal(p.data.memoryHighlight,'reward');assert.equal(p.data.memoryText,'作者的真实原话')
 p.saveMemory();assert.equal(p.data.draft.memories[0].highlight,'reward');assert.equal(p.data.memoryHighlight,'');assert.equal(p.data.storyViews[0].highlightLabel,'奖励自己');assert.deepEqual(p.data.highlightSummary,[{key:'reward',label:'奖励自己',count:1}])
 await p.begin();assert.equal(p.data.reviewPages[0].highlights,'奖励自己');assert.equal(p.pages[0].quote,'作者的真实原话')
 assert.equal(p.data.reviewPages[1].highlights,'');p.back()
 p.openMemory(evt(p.data.draft.memories[0].id));assert.equal(p.data.memoryHighlight,'reward')
 p.chooseHighlight(pick(''));p.saveMemory();assert.equal(p.data.draft.memories[0].highlight,undefined);assert.deepEqual(p.data.highlightSummary,[])
 await p.begin();assert.equal(p.data.reviewPages[0].highlights,'')
})
test('unsaved highlight alone is not silently lost or rendered; cancel and storage failure are safe',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();p.chooseHighlight({detail:{value:'1'}})
 assert.equal(p.data.memoryHighlight,'first')
 await p.begin();assert.equal(p.data.step,'edit');assert.match(w.notifications.at(-1),/先保存或取消/)
 w.setStorageSync=()=>{throw Error('quota')};p.chooseHighlight({detail:{value:'2'}});assert.equal(p.data.memoryHighlight,'first')
 const next=page(w);assert.equal(next.data.memoryHighlight,'first')
})

test('true contact sheet renders all pages into small temporary files and restores selected full size canvas',async()=>{
 const {w,p}=await exportFixture(),original=JSON.stringify(p.data.draft),calls=[]
 await p.next();assert.equal(p.data.pageIndex,1)
 w.canvasToTempFilePath=o=>{calls.push([p.data.pageIndex,o.destWidth,o.destHeight,o.fileType]);o.success({tempFilePath:'/tmp/proof-'+p.data.pageIndex+'.jpg'})}
 await p.buildProof()
 assert.deepEqual(calls,[[1,360,640,'jpg'],[0,360,640,'jpg'],[2,360,640,'jpg']])
 assert.equal(p.data.proofCount,3);assert.equal(p.data.reviewCount,3);assert.equal(p.data.pageIndex,1);assert.equal(p.data.ready,true)
 assert.deepEqual(p.data.reviewPages.map(x=>x.proof),['/tmp/proof-0.jpg','/tmp/proof-1.jpg','/tmp/proof-2.jpg'])
 assert.equal(w.saved.length,0);assert.equal(JSON.stringify(p.data.draft),original)
 await p.buildProof();assert.equal(calls.length,3)
 p.back();assert.equal(p.data.proofCount,0);await p.begin();assert.ok(p.data.reviewPages.every(x=>!x.proof))
})
test('proof capture failure retries only missing pages, preserving album save status and original canvas',async()=>{
 const {w,p}=await exportFixture();await p.saveImage()
 const calls=[];let retry=false
 w.canvasToTempFilePath=o=>{const i=p.data.pageIndex;calls.push(i);if(i===1&&!retry)o.fail({errMsg:'temporary write failed'});else o.success({tempFilePath:'/tmp/p-'+i+'.jpg'})}
 await p.buildProof();assert.equal(p.data.proofCount,2);assert.match(p.data.reviewPages[1].proofError,/temporary write failed/)
 assert.equal(p.data.reviewPages[1].state,'rendered');assert.equal(p.data.exportSaved,1);assert.equal(w.saved.length,1)
 retry=true;await p.buildProof();assert.deepEqual(calls,[0,1,2,1]);assert.equal(p.data.proofCount,3);assert.equal(p.data.pageIndex,0)
 p.proofMissing({currentTarget:{dataset:{index:2,path:'/tmp/p-2.jpg'}}});assert.equal(p.data.proofCount,2)
 await p.buildProof();assert.equal(calls.at(-1),2);assert.equal(p.data.proofCount,3)
})
test('contact sheet can stop while snapshot is in flight; navigation and export remain locked',async()=>{
 const {w,p}=await exportFixture();let complete;const entered=new Promise(resolve=>{
 w.canvasToTempFilePath=o=>{complete=()=>o.success({tempFilePath:'/tmp/first-proof.jpg'});resolve()}
 })
 const pending=p.buildProof();await entered
 assert.equal(p.data.proofing,true);await p.next();await p.saveAll();await p.saveImage();p.back()
 assert.equal(p.data.pageIndex,0);assert.equal(p.data.step,'preview');assert.equal(w.saved.length,0)
 p.stopProof();complete();await pending
 assert.equal(p.data.proofing,false);assert.equal(p.data.proofCount,1);assert.match(p.data.proofMessage,/已停止/)
 assert.equal(p.data.ready,true);assert.equal(p.data.pageIndex,0)
})
test('3:4 proof uses correct dimensions and bad source is never replaced with stale canvas',async()=>{
 const {w,p}=await exportFixture();p.back();p.selectRatio({detail:{value:'1'}})
 assert.equal(p.data.draft.ratio,'3:4');await p.begin()
 const path=p.data.draft.photos[1].path,bytes=w.files.get(path);w.files.delete(path)
 const calls=[];w.canvasToTempFilePath=o=>{assert.equal(o.destWidth,360);assert.equal(o.destHeight,480);calls.push(p.data.pageIndex);o.success({tempFilePath:'/tmp/portrait-'+p.data.pageIndex+'.jpg'})}
 await p.buildProof();assert.deepEqual(calls,[0,2]);assert.equal(p.data.proofCount,2);assert.equal(p.data.reviewPages[1].state,'failed');assert.equal(p.data.pageIndex,0);assert.equal(p.data.ready,true)
 w.files.set(path,bytes);await p.buildProof();assert.deepEqual(calls,[0,2,1]);assert.equal(p.data.proofCount,3)
})

test('edit caption from actual poster, retain other page proofs and album receipts, only redraw changed page',async()=>{
 const {w,p}=await exportFixture()
 w.canvasToTempFilePath=o=>o.success({tempFilePath:'/tmp/'+o.fileType+'-'+p.data.pageIndex})
 await p.buildProof();await p.saveAll();await p.jumpPage({currentTarget:{dataset:{index:1}}})
 assert.equal(p.data.exportSaved,3);assert.equal(p.data.proofCount,3)
 const before=p.pages.slice(),otherReviews=[p.data.reviewPages[0],p.data.reviewPages[2]],id=p.pages[1].photos[0].id,num=w.drawn.length
 p.openPageCaptions();assert.equal(p.data.pageCaptionEdits.length,1)
 p.inputPageCaption({currentTarget:{dataset:{id}},detail:{value:'新的图注'}})
 await p.applyPageCaptions();assert.equal(p.data.pageIndex,1);assert.equal(p.data.ready,true);assert.equal(p.data.pageCaptionsOpen,false)
 assert.equal(p.pages[1].photos[0].caption,'新的图注');assert.equal(p.data.draft.photos[1].caption,'新的图注')
 assert.equal(p.pages[0],before[0]);assert.equal(p.pages[2],before[2]);assert.equal(w.drawn.length,num+1)
 assert.deepEqual([p.data.reviewPages[0],p.data.reviewPages[2]],otherReviews)
 assert.equal(p.data.exportSaved,2);assert.equal(p.data.proofCount,2);assert.equal(p.data.reviewPages[1].exportState,'pending')
 assert.equal(w.saved.length,3);await p.saveAll();assert.equal(w.saved.length,4);assert.equal(p.data.exportSaved,3)
 const restored=page(w);assert.equal(restored.data.draft.photos[1].caption,'新的图注')
})
test('page caption panel blocks navigation/export, cancel and unchanged input are inert',async()=>{
 const {w,p}=await exportFixture(),old=JSON.stringify(p.data.draft),num=w.drawn.length
 p.openPageCaptions();const id=p.data.pageCaptionEdits[0].id
 p.inputPageCaption({currentTarget:{dataset:{id}},detail:{value:'不保留'}})
 await p.next();await p.buildProof();await p.saveImage();await p.saveAll();p.back()
 assert.equal(p.data.pageIndex,0);assert.equal(p.data.step,'preview');assert.equal(w.saved.length,0);assert.equal(w.drawn.length,num)
 p.cancelPageCaptions();assert.equal(JSON.stringify(p.data.draft),old)
 p.openPageCaptions();await p.applyPageCaptions();assert.equal(JSON.stringify(p.data.draft),old);assert.equal(w.drawn.length,num)
})
test('invalid page captions or storage failure do not invalidate proof or current canvas; author can retry',async()=>{
 const {w,p}=await exportFixture(),id=p.pages[0].photos[0].id,old=JSON.stringify(p.data.draft),proofs=JSON.stringify(p.data.reviewPages)
 p.openPageCaptions()
 p.inputPageCaption({currentTarget:{dataset:{id}},detail:{value:'长'.repeat(25)}});await p.applyPageCaptions()
 assert.equal(p.data.pageCaptionsOpen,true);assert.equal(p.data.ready,true);assert.equal(JSON.stringify(p.data.reviewPages),proofs)
 assert.equal(JSON.stringify(p.data.draft),old)
 p.inputPageCaption({currentTarget:{dataset:{id}},detail:{value:'短图注'}})
 const write=w.setStorageSync;w.setStorageSync=()=>{throw Error('quota')};await p.applyPageCaptions()
 assert.equal(p.data.pageCaptionsOpen,true);assert.equal(p.data.ready,true);assert.equal(JSON.stringify(p.data.reviewPages),proofs);assert.equal(JSON.stringify(p.data.draft),old)
 w.setStorageSync=write;await p.applyPageCaptions();assert.equal(p.data.ready,true);assert.equal(p.data.pageCaptionsOpen,false)
})
test('compact page caption update follows source id across independent sections, not adjacent caption order',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 for(const [pic,title] of [[a,'1月｜跨年'],[b,'2月｜朋友']]){p.togglePhoto(evt(pic.id));p.inputMemoryTitle({detail:{value:title}});p.inputMemoryText({detail:{value:'本人原话'+title}});p.saveMemory()}
 p.changeCount({detail:{value:'1'}});await p.begin()
 assert.equal(p.pages[0].sections.length,3);const memories=JSON.stringify(p.data.draft.memories),ids=p.pages[0].photos.map(x=>x.id)
 p.openPageCaptions();p.inputPageCaption({currentTarget:{dataset:{id:b.id}},detail:{value:'第二段图注'}});await p.applyPageCaptions()
 assert.equal(p.data.ready,true);assert.equal(p.pages[0].sections[1].photos[0].caption,'第二段图注');assert.equal(p.pages[0].sections[0].photos[0].caption,undefined)
 assert.deepEqual(p.pages[0].photos.map(x=>x.id),ids);assert.equal(JSON.stringify(p.data.draft.memories),memories)
})
test('declining overwrite of a local album copy preserves existing save receipt and unsaved edit',async()=>{
 const {w,p}=await exportFixture();await p.saveImage();const id=p.pages[0].photos[0].id
 p.openPageCaptions();p.inputPageCaption({currentTarget:{dataset:{id}},detail:{value:'新版'}})
 w.showModal=o=>o.success({confirm:false});await p.applyPageCaptions()
 assert.equal(p.data.pageCaptionsOpen,true);assert.equal(p.data.exportSaved,1);assert.equal(p.data.draft.photos[0].caption,undefined)
 assert.equal(p.data.ready,true);assert.equal(p.data.pageCaptionEdits[0].caption,'新版')
})
test('failed geometry preflight keeps original canvas and page caption draft available for retry',async()=>{
 const {w,p}=await exportFixture();await p.next()
 const id=p.pages[1].photos[0].id,old=JSON.stringify(p.data.draft),review=JSON.stringify(p.data.reviewPages)
 p.openPageCaptions();p.inputPageCaption({currentTarget:{dataset:{id}},detail:{value:'图注'}})
 const renderer=require('../../miniprogram/core/render'),preflight=renderer.preflight
 renderer.preflight=()=>{throw Error('第 1 张：空间不足')}
 try{await p.applyPageCaptions()}finally{renderer.preflight=preflight}
 assert.equal(p.data.pageCaptionsOpen,true);assert.equal(p.data.ready,true);assert.equal(JSON.stringify(p.data.draft),old);assert.equal(JSON.stringify(p.data.reviewPages),review)
 assert.match(w.notifications.at(-1),/第 2 张：空间不足/)
 await p.applyPageCaptions();assert.equal(p.data.pageCaptionsOpen,false);assert.equal(p.pages[1].photos[0].caption,'图注')
})

function squareMock(w){
 w.getImageInfo=o=>o.success({type:'jpeg',width:640,height:640})
 const orig=w.canvas.createImage;w.canvas.createImage=function(){const im=orig.call(this);im.height=640;return im}
 return w
}
test('P53 choose alternate composition, preserve original photo/story and other pages, persist and restore',async()=>{
 const w=squareMock(mock()),p=page(w);await p.addPhotos()
 const [a,b,c]=p.data.draft.photos
 // Supply a second story with one photo; two landscape photos can form two
 // clearly different safe layouts in the taller format (if not, use three).
 for(const x of [a,b,c])p.togglePhoto(evt(x.id))
 p.inputMemoryTitle({detail:{value:'旅行'}});p.inputMemoryText({detail:{value:'同一段旅行原话'}});p.saveMemory()
 const d=p.data.draft,extra={...c,id:'extra',hash:'unique-extra',path:'/sandbox/ying-extra.jpg'}
 w.files.set(extra.path,'extra');const next={...d,photos:d.photos.concat(extra),count:2};L.write(w,next);p.refresh(next)
 await p.begin();assert.equal(p.data.ready,true,JSON.stringify(p.data.status));assert.equal(p.data.alternateAvailable,true,JSON.stringify(p.pages))
 w.canvasToTempFilePath=o=>o.success({tempFilePath:'/tmp/'+o.fileType+'-'+p.data.pageIndex})
 await p.buildProof();await p.saveAll();await p.jumpPage({currentTarget:{dataset:{index:0}}})
 const old=p.pages[0],other=p.pages[1],otherReview=p.data.reviewPages[1],photos=JSON.stringify(p.data.draft.photos),memories=JSON.stringify(p.data.draft.memories)
 await p.switchPageLayout()
 assert.equal(p.data.alternateApplied,true);assert.equal(p.data.alternateChosen,true);assert.equal(p.data.ready,true)
 assert.equal(p.pages[1],other);assert.deepEqual(p.data.reviewPages[1],otherReview)
 assert.deepEqual(p.pages[0].photos,old.photos);assert.equal(p.pages[0].quote,old.quote)
 assert.equal(JSON.stringify(p.data.draft.photos),photos);assert.equal(JSON.stringify(p.data.draft.memories),memories)
 assert.equal(p.data.exportSaved,1);assert.equal(p.data.proofCount,1);assert.equal(w.saved.length,2)
 const restored=page(w);await restored.begin();assert.equal(restored.data.alternateApplied,true)
 await restored.switchPageLayout();assert.equal(restored.data.alternateChosen,false);assert.equal(restored.data.alternateApplied,false)
 assert.equal(P.plan(restored.data.draft)[0].layoutChoice,undefined)
})
test('P53 failed storage and declined old-album warning preserve all current state',async()=>{
 const w=squareMock(mock()),p=page(w);await p.addPhotos();p.changeCount({detail:{value:'1'}});await p.begin()
 assert.equal(p.data.alternateAvailable,true,JSON.stringify(p.pages));await p.saveImage()
 const before=JSON.stringify(p.data.draft),review=JSON.stringify(p.data.reviewPages)
 w.showModal=o=>o.success({confirm:false});await p.switchPageLayout()
 assert.equal(JSON.stringify(p.data.draft),before);assert.equal(JSON.stringify(p.data.reviewPages),review);assert.equal(p.data.ready,true)
 w.showModal=o=>o.success?.({confirm:true});w.setStorageSync=()=>{throw Error('quota')};await p.switchPageLayout()
 assert.equal(JSON.stringify(p.data.draft),before);assert.equal(JSON.stringify(p.data.reviewPages),review);assert.equal(p.data.ready,true)
})
test('P53 alternative is conditional on original assets, scope and readability, no focus/dense downgrade',()=>{
 const photos=Array.from({length:3},(_,i)=>({id:'p'+i,hash:'h'+i,path:'/p'+i,width:640,height:480}))
 const d={...P.initial(),photos,count:1},page=P.plan(d)[0],rect={x:42,y:100,w:996,h:1600}
 const original=P.layout(page,rect),alt=P.layout({...page,layoutChoice:'alternate'},rect)
 assert.equal(alt.alternativeApplied,true);assert.deepEqual(alt.boxes.map(b=>b.id),original.boxes.map(b=>b.id))
 assert.ok(alt.coverage>=original.coverage*.9);assert.ok(alt.smallest>=Math.max(150,original.smallest*.85))
 const selected=P.setPageLayout(d,page,true)
 assert.equal(P.plan(selected)[0].layoutChoice,'alternate')
 assert.equal(P.plan({...selected,ratio:'3:4'})[0].layoutChoice,undefined)
 assert.equal(P.plan({...selected,photos:[...photos.slice(0,2),{...photos[2],hash:'changed'}]})[0].layoutChoice,undefined)
 assert.equal(P.plan({...selected,photos:photos.slice().reverse()})[0].layoutChoice,undefined)
 const focused=P.layout({...page,photos:photos.map((p,i)=>({...p,groupFocus:i===0})),layoutChoice:'alternate'},rect)
 assert.equal(focused.alternativeApplied,undefined)
 assert.equal(P.layout({...page,photos:photos.slice(0,1)},rect).alternativeAvailable,undefined)
})

function sampleMock(){
 const w=mock(),f=w.getFileSystemManager()
 f.writeFile=o=>{assert.equal(o.encoding,'base64');w.files.set(o.filePath,Buffer.from(o.data,'base64'));o.success({})}
 w.chooseMedia=()=>{throw Error('unexpected album request')}
 w.requirePrivacyAuthorize=()=>{throw Error('unexpected privacy request')}
 return w
}
test('one-tap public sample uses bundled photos without album access, renders and persists',async()=>{
 const w=sampleMock(),p=page(w),S=require('../../miniprogram/core/sample')
 assert.equal(p.data.sampleAvailable,true)
 assert.equal(S.ASSETS.length,8)
 for(const a of S.ASSETS){const bytes=Buffer.from(a.data,'base64');assert.equal(bytes.length,a.bytes);assert.equal(crypto.createHash('md5').update(bytes).digest('hex'),a.md5);assert.match(a.source,/^https:\/\/wordpress\.org\/photos\/photo\//)}
 await p.startSample();assert.equal(p.data.draft.demo,true);assert.equal(p.data.draft.photos.length,8);assert.equal(p.data.draft.memories.length,3);assert.equal(p.data.pageCount,3);assert.equal(p.data.step,'preview');assert.equal(p.data.ready,true)
 assert.equal(new Set(p.pages.flatMap(x=>x.photos.map(y=>y.id))).size,8)
 for(const m of p.data.draft.memories)assert.match(m.title,/示例/)
 assert.equal(w.saved.length,0)
 const restored=page(w);assert.equal(restored.data.draft.demo,true);assert.equal(restored.data.sampleAvailable,false)
 const before=JSON.stringify(restored.data.draft)
 await restored.addPhotos();await restored.replacePhoto(evt(restored.data.draft.photos[0].id));assert.equal(JSON.stringify(restored.data.draft),before)
 await restored.clear();assert.equal(restored.data.draft.demo,undefined);assert.equal(restored.data.sampleAvailable,true);assert.equal([...w.files.keys()].filter(k=>k.startsWith('/sandbox/')).length,0)
})
test('public sample does not replace personal draft, incomplete story, or future words',async()=>{
 const w=sampleMock(),p=page(w)
 p.changeText({currentTarget:{dataset:{key:'title'}},detail:{value:'我的故事'}})
 assert.equal(p.data.sampleAvailable,false)
 await p.startSample();assert.equal(p.data.draft.title,'我的故事');assert.equal(p.data.draft.photos.length,0)
 const S=require('../../miniprogram/core/sample')
 assert.equal(S.canStart({...P.initial(),future:{wish:'自己的愿望'}}),false)
 assert.equal(S.canStart({...P.initial(),pending:{title:'未保存',text:'',selected:[]}}),false)
})
test('public sample rollback on write failure or corrupted sample preserves original draft',async()=>{
 for(const failure of ['file','storage','digest','changed']){
  const w=sampleMock(),p=page(w),f=w.getFileSystemManager(),original=JSON.stringify(p.data.draft),write=f.writeFile
  if(failure==='file')f.writeFile=o=>{write({...o,success:()=>o.fail({errMsg:'write failed'})})}
  if(failure==='storage')w.setStorageSync=()=>{throw Error('quota')}
  if(failure==='digest'){const before=f.getFileInfo;f.getFileInfo=o=>before({...o,success:r=>o.success({...r,digest:'bad'})})}
  if(failure==='changed'){f.writeFile=o=>write({...o,success:()=>{w.store.set(L.KEY,{...P.initial(),title:'其他会话草稿'});o.success({})}})}
  await p.startSample()
  assert.equal(JSON.stringify(p.data.draft),original);assert.equal(p.data.step,'edit');assert.equal([...w.files.keys()].filter(k=>k.startsWith('/sandbox/')).length,0)
  assert.equal(w.saved.length,0)
  if(failure==='changed')assert.equal(w.store.get(L.KEY).title,'其他会话草稿')
 }
})

function batchInput(p,text){p.inputBatchStory({detail:{value:text}})}
test('bulk author timeline saves 12 memories for 60 selected source photos in one confirmation',async()=>{
 const w=mock(),d=P.initial()
 for(let i=0;i<60;i++){const bytes='photo-'+i,path='/sandbox/ying-bulk-'+i+'.jpg';w.files.set(path,bytes);d.photos.push({id:'p'+i,path,hash:crypto.createHash('md5').update(bytes).digest('hex'),width:640,height:480,caption:'原图注 '+(i+1)})}
 L.write(w,d);let p=page(w);p.startBatchStory()
 const text=Array.from({length:12},(_,i)=>[i*5+1+'-'+(i*5+5),(i+1)+'月｜照片记录','这段日子的原话 '+(i+1)].join(' || ')).join('\n')
 batchInput(p,text);assert.equal(p.data.draft.memories.length,0)
 p=page(w);assert.equal(p.data.batchStoryOpen,true);assert.equal(p.data.batchStoryInput,text)
 await p.begin();assert.equal(p.data.step,'edit');assert.match(w.notifications.at(-1),/批量故事/)
 p.previewBatchStory();assert.equal(p.data.batchStoryCount,12);assert.equal(p.data.batchStoryPhotos,60)
 assert.equal(p.data.batchStoryPreview[0].photos[0].caption,'原图注 1')
 const beforePhotos=JSON.stringify(p.data.draft.photos)
 await p.commitBatchStory();assert.equal(p.data.draft.memories.length,12);assert.equal(p.data.draft.batchStory,undefined);assert.equal(p.data.batchStoryOpen,false)
 assert.equal(JSON.stringify(p.data.draft.photos),beforePhotos)
 assert.deepEqual(p.data.draft.memories.flatMap(m=>m.photoIds),d.photos.map(x=>x.id))
 p=page(w);assert.equal(p.data.draft.memories.length,12);await p.begin();assert.equal(p.data.ready,true);assert.equal(new Set(p.pages.flatMap(x=>x.photos.map(y=>y.id))).size,60)
})
test('bulk story previews ordered explicit numbers and refuses conflicting, duplicate, malformed and unavailable photos',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 p.togglePhoto(evt(a.id));p.inputMemoryTitle({detail:{value:'以前的标题'}});p.inputMemoryText({detail:{value:'以前的原话'}});p.saveMemory()
 p.startBatchStory()
 for(const [input,pattern] of [
 ['1 || 新故事 || 不覆盖',/已关联/],
 ['2,2 || 新故事 || 不重复',/重复使用/],
 ['3 || 新故事 || A\n3 || 另一个 || B',/重复使用/],
 ['2-9 || 新故事 || 不越界',/超出/],
 ['2 || 没有原话',/格式/],
 ['2 || 新故事 || '+('字'.repeat(121)),/120字/]
 ]){batchInput(p,input);p.previewBatchStory();assert.equal(p.data.batchStoryCount,0);assert.match(w.notifications.at(-1),pattern);assert.equal(p.data.draft.memories.length,1)}
 w.files.delete(c.path);batchInput(p,'3 || 缺图 || 不使用');p.previewBatchStory();assert.match(w.notifications.at(-1),/不可读/)
 w.files.set(c.path,'three');batchInput(p,'3、2｜｜地点｜城市名｜小故事｜｜原话');p.previewBatchStory();assert.deepEqual(p.data.batchStoryPreview[0].photoIds,[c.id,b.id])
 await p.commitBatchStory();assert.equal(p.data.draft.memories[0].title,'以前的标题');assert.equal(p.data.draft.memories[0].text,'以前的原话');assert.deepEqual(p.data.draft.memories[1].photoIds,[c.id,b.id])
})
test('batch draft stays bound to original photo identity and explicit rebind requires new preview',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 p.startBatchStory();batchInput(p,'2,3 || 旅行 || 原话不变');p.previewBatchStory();assert.equal(p.data.batchStoryCount,1)
 await p.remove(evt(a.id));assert.equal(p.data.batchStoryStale,true);assert.equal(p.data.batchStoryCount,0)
 p.previewBatchStory();assert.match(w.notifications.at(-1),/编号或归属/);assert.equal(p.data.draft.memories.length,0)
 await p.rebindBatchStory();assert.equal(p.data.batchStoryStale,false);assert.equal(p.data.batchStoryCount,0)
 p.previewBatchStory();assert.match(w.notifications.at(-1),/超出/)
 batchInput(p,'1-2 || 旅行 || 原话不变');p.previewBatchStory();assert.deepEqual(p.data.batchStoryPreview[0].photoIds,[b.id,c.id])
 await p.commitBatchStory();assert.deepEqual(p.data.draft.memories[0].photoIds,[b.id,c.id])
})
test('batch storage failure and cancelled confirmation retain unconfirmed input and prior draft',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();p.startBatchStory();const text='1-2 || 旅行 || 原话不变'
 batchInput(p,text);p.previewBatchStory()
 const original=JSON.stringify(p.data.draft),set=w.setStorageSync,modal=w.showModal
 w.showModal=o=>o.success?.({confirm:false});await p.commitBatchStory();assert.equal(JSON.stringify(p.data.draft),original)
 w.showModal=modal;w.setStorageSync=()=>{throw Error('storage full')};await p.commitBatchStory();assert.equal(JSON.stringify(p.data.draft),original);assert.equal(p.data.batchStoryCount,1)
 w.setStorageSync=set;await p.commitBatchStory();assert.equal(p.data.draft.memories.length,1);assert.equal(p.data.batchStoryOpen,false)
})

function editCopy(p,key,value){p.inputPageCopy({currentTarget:{dataset:{key}},detail:{value}})}
test('page copy can be edited in place, keeps original story and other page receipts, then restored after relaunch',async()=>{
 const w=mock();let p=page(w);await p.addPhotos();const [a,b,c]=p.data.draft.photos
 p.togglePhoto(evt(a.id));p.togglePhoto(evt(b.id));p.inputMemoryTitle({detail:{value:'原始故事标题'}});p.inputMemoryText({detail:{value:'我自己的故事原话'}});p.saveMemory()
 p.changeText({currentTarget:{dataset:{key:'title'}},detail:{value:'原书标题'}})
 await p.begin();assert.equal(p.data.pageCount,2);await p.jumpPage({currentTarget:{dataset:{index:1}}});await p.saveImage()
 await p.jumpPage({currentTarget:{dataset:{index:0}}});await p.buildProof()
 const other=JSON.stringify(p.pages[1]),otherReview=JSON.stringify(p.data.reviewPages[1]),originalMemories=JSON.stringify(p.data.draft.memories),originalTitle=p.data.draft.title
 p.openPageCopy();assert.equal(p.data.pageCopyOpen,true)
 editCopy(p,'title','精修首页');editCopy(p,'chapter','');editCopy(p,'quote','更短的展示文案');editCopy(p,'refl','本页收尾')
 await p.next();assert.equal(p.data.pageIndex,0)
 await p.applyPageCopy();assert.equal(p.data.copyCustomized,true);assert.equal(p.data.pageCopyOpen,false)
 assert.equal(p.pages[0].title,'精修首页');assert.equal(p.pages[0].chapter,'');assert.equal(p.pages[0].quote,'更短的展示文案');assert.equal(p.pages[0].refl,'本页收尾')
 assert.equal(JSON.stringify(p.data.draft.memories),originalMemories);assert.equal(p.data.draft.title,originalTitle)
 assert.equal(JSON.stringify(p.pages[1]),other);assert.equal(JSON.stringify(p.data.reviewPages[1]),otherReview)
 assert.equal(p.data.reviewPages[0].proof,'');assert.equal(w.saved.length,1)
 p=page(w);await p.begin();assert.equal(p.pages[0].title,'精修首页')
 p.openPageCopy();assert.equal(p.data.pageCopyFields.find(f=>f.key==='chapter').value,'')
 p.restorePageCopy();await p.applyPageCopy();assert.equal(p.pages[0].title,'原书标题');assert.equal(p.pages[0].chapter,'原始故事标题');assert.equal(p.pages[0].quote,'我自己的故事原话')
 assert.equal(p.data.draft.pageCopyChoices.length,0);assert.equal(p.data.copyCustomized,false)
})
test('page copy protects compact timeline structure and only changes explicitly selected display quotes',async()=>{
 const w=mock(),p=page(w);await p.addPhotos()
 for(let i=0;i<3;i++){const a=p.data.draft.photos[i];p.togglePhoto(evt(a.id));p.inputMemoryTitle({detail:{value:(i+1)+'月｜回忆'}});p.inputMemoryText({detail:{value:'故事原话'+i}});p.saveMemory()}
 p.changeCount({detail:{value:'1'}});await p.begin();assert.equal(p.pages[0].grammar,'month-timeline')
 const titles=p.pages[0].sections.map(x=>x.title),memories=JSON.stringify(p.data.draft.memories)
 p.openPageCopy();assert.ok(p.data.pageCopyFields.some(x=>x.key==='section:1'));assert.ok(!p.data.pageCopyFields.some(x=>x.key==='chapter'))
 editCopy(p,'section:1','第二段精修');await p.applyPageCopy();assert.equal(p.pages[0].sections[1].quote,'第二段精修');assert.equal(p.pages[0].sections[0].quote,'故事原话0');assert.deepEqual(p.pages[0].sections.map(x=>x.title),titles);assert.equal(p.pages[0].grammar,'month-timeline');assert.equal(JSON.stringify(p.data.draft.memories),memories)
 const revised={...p.data.draft,memories:p.data.draft.memories.map((x,i)=>i===1?{...x,text:'第二段源故事更新'}:x)}
 assert.equal(P.plan(revised)[0].sections[1].quote,'第二段源故事更新')
 assert.equal(P.plan({...p.data.draft,ratio:'3:4'})[0].sections[1].quote,'故事原话1')
})
test('page copy preflight, rejected storage and declined old-album warning preserve current preview',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();await p.begin();await p.saveImage();await p.buildProof()
 const original=JSON.stringify(p.data.draft),review=JSON.stringify(p.data.reviewPages),old=p.pages[0].title
 p.openPageCopy();editCopy(p,'title','字'.repeat(37));await p.applyPageCopy()
 assert.match(w.notifications.at(-1),/最多36字/);assert.equal(JSON.stringify(p.data.draft),original)
 editCopy(p,'title','新的标题');const show=w.showModal;w.showModal=o=>o.success?.({confirm:false});await p.applyPageCopy();assert.equal(JSON.stringify(p.data.reviewPages),review)
 w.showModal=show;const store=w.setStorageSync;w.setStorageSync=()=>{throw Error('storage full')};await p.applyPageCopy();assert.equal(JSON.stringify(p.data.draft),original);assert.equal(p.pages[0].title,old);assert.equal(p.data.pageCopyOpen,true)
 w.setStorageSync=store;await p.applyPageCopy();assert.equal(p.pages[0].title,'新的标题');assert.equal(p.data.reviewPages[0].exportState,'pending');assert.equal(w.saved.length,1)
})
test('local display edits follow exact page source and do not leak to new photo identities or split pages',()=>{
 const d=P.initial();d.photos=[{id:'a',path:'a',hash:'a',width:640,height:480},{id:'b',path:'b',hash:'b',width:640,height:480}]
 d.title='原版标题'
 const page=P.plan(d)[0],fields=P.copyFields(page).map(f=>f.key==='title'?{...f,value:'精修标题'}:f)
 const next=P.editPageCopy(d,page,fields)
 assert.equal(P.plan(next.draft)[0].title,'精修标题')
 assert.equal(P.plan({...next.draft,photos:next.draft.photos.map((p,i)=>i===0?{...p,hash:'changed'}:p)})[0].title,'原版标题')
 assert.equal(P.plan({...next.draft,title:'新的源标题'})[0].title,'新的源标题')
 const split=P.splitProblemPage([next.page],0)
 assert.equal(split[0].title,'原版标题');assert.ok(!split[1].title.includes('精修标题'));assert.ok(split.every(p=>!p.copyBase))
})

test('failed geometry preflight leaves current page copy and receipts available for retry',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();await p.begin();await p.buildProof()
 const R=require('../../miniprogram/core/render'),original=R.preflight,before=JSON.stringify(p.data.draft),review=JSON.stringify(p.data.reviewPages)
 p.openPageCopy();editCopy(p,'title','准备应用的新标题')
 try{R.preflight=()=>{throw Error('第 1 张：照片太密，请增加成品张数')};await p.applyPageCopy();assert.match(w.notifications.at(-1),/照片太密/);assert.equal(JSON.stringify(p.data.draft),before);assert.equal(JSON.stringify(p.data.reviewPages),review);assert.equal(p.data.pageCopyOpen,true);assert.equal(p.data.ready,true)}
 finally{R.preflight=original}
 await p.applyPageCopy();assert.equal(p.pages[0].title,'准备应用的新标题');assert.equal(p.data.pageCopyOpen,false)
})

test('page color chips edit the current poster only, persist, and restore auto without album writes',async()=>{
 const w=sampleMock();let p=page(w);await p.startSample();await p.buildProof()
 await p.jumpPage({currentTarget:{dataset:{index:1}}})
 await p.jumpPage({currentTarget:{dataset:{index:0}}})
 const other=JSON.stringify(p.pages.slice(1)),review=JSON.stringify(p.data.reviewPages.slice(1)),ms=JSON.stringify(p.data.draft.memories),name=p.data.pagePalettes[2].name
 await p.changePagePalette({currentTarget:{dataset:{name}}})
 assert.equal(p.data.pagePaletteChoice,name);assert.equal(p.data.ready,true);assert.match(p.data.status,new RegExp(name));assert.equal(p.data.reviewPages[0].proof,'')
 assert.equal(JSON.stringify(p.pages.slice(1)),other);assert.equal(JSON.stringify(p.data.reviewPages.slice(1)),review);assert.equal(JSON.stringify(p.data.draft.memories),ms);assert.equal(w.saved.length,0)
 p=page(w);await p.begin();assert.equal(p.data.pagePaletteChoice,name)
 await p.changePagePalette({currentTarget:{dataset:{name:''}}});assert.equal(p.data.pagePaletteChoice,'');assert.equal(p.data.draft.pagePaletteChoices.length,0)
})
test('palette change cancellation, preflight and write failures cannot invalidate existing output',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();await p.begin();await p.saveImage();await p.buildProof()
 const before=JSON.stringify(p.data.draft),review=JSON.stringify(p.data.reviewPages),old=p.pages[0],name=p.data.pagePalettes[2].name,event={currentTarget:{dataset:{name}}}
 const show=w.showModal,write=w.setStorageSync,R=require('../../miniprogram/core/render'),pre=R.preflight
 w.showModal=o=>o.success?.({confirm:false});await p.changePagePalette(event)
 assert.equal(JSON.stringify(p.data.draft),before);assert.equal(JSON.stringify(p.data.reviewPages),review)
 w.showModal=show;w.setStorageSync=()=>{throw Error('quota')};await p.changePagePalette(event);assert.equal(p.pages[0],old);assert.equal(JSON.stringify(p.data.reviewPages),review)
 w.setStorageSync=write
 try{R.preflight=()=>{throw Error('failed preflight')};await p.changePagePalette(event);assert.equal(JSON.stringify(p.data.draft),before);assert.equal(JSON.stringify(p.data.reviewPages),review)}
 finally{R.preflight=pre}
 await p.changePagePalette(event);assert.equal(p.data.pagePaletteChoice,name);assert.equal(w.saved.length,1);assert.equal(p.data.reviewPages[0].exportState,'pending')
})

test('manual hero is a page-local real composition decision and keeps original stars',async()=>{
 const w=sampleMock();let p=page(w);await p.startSample();await p.jumpPage({currentTarget:{dataset:{index:1}}})
 const index=1,original=p.pages[index],other=JSON.stringify(p.pages.filter((_,i)=>i!==index)),photos=JSON.stringify(p.data.draft.photos),memories=JSON.stringify(p.data.draft.memories)
 const id=p.data.pageHeroes[2].id
 await p.changePageHero({currentTarget:{dataset:{id}}})
 assert.equal(p.data.heroChoice,id,JSON.stringify(w.notifications));assert.equal(p.pages[index].heroId,id);assert.equal(p.data.heroWarning,false)
 assert.equal(JSON.stringify(p.data.draft.photos),photos);assert.equal(JSON.stringify(p.data.draft.memories),memories);assert.equal(JSON.stringify(p.pages.filter((_,i)=>i!==index)),other);assert.equal(w.saved.length,0)
 assert.equal(P.plan(p.data.draft)[index].heroId,id)
 await p.changePageHero({currentTarget:{dataset:{id:'auto'}}})
 assert.deepEqual(p.pages[index],original);assert.equal(p.data.draft.pageHeroChoices.length,0)
})
test('hero choice is bound to the exact poster and never overrides a mixed group focus wall',()=>{
 const d=P.initial();d.photos=[{id:'a',path:'a',hash:'a',width:640,height:480,priority:true},{id:'b',path:'b',hash:'b',width:640,height:480}]
 const source=P.plan(d)[0],next=P.setPageHero(d,source,'b')
 assert.equal(next.page.heroId,'b');assert.equal(P.plan(next.draft)[0].heroId,'b');assert.equal(next.draft.photos[0].priority,true)
 for(const mutated of [{...next.draft,ratio:'3:4'},{...next.draft,photos:next.draft.photos.map((x,i)=>i===1?{...x,hash:'new'}:x)},{...next.draft,photos:next.draft.photos.map((x,i)=>i===0?{...x,groupFocus:true}:x)}])assert.equal(P.plan(mutated)[0].heroId,'a')
 assert.deepEqual(P.pageHeroes({...source,sections:[{}]}),[])
 assert.ok(P.splitProblemPage([next.page],0).every(p=>!p.heroChoice&&!p.heroBase))
 assert.throws(()=>P.setPageHero(d,source,'foreign'),/不支持/)
})
test('hero geometry quality check and local storage failure preserve existing output',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();await p.begin();await p.buildProof()
 const R=require('../../miniprogram/core/render'),preflight=R.preflight,original=JSON.stringify(p.data.draft),review=JSON.stringify(p.data.reviewPages),old=p.pages[0],id=p.data.pageHeroes[1].id,event={currentTarget:{dataset:{id}}}
 try{R.preflight=(...args)=>{const r=preflight(...args);r[1].heroRelative=.6;return r};await p.changePageHero(event);assert.match(w.notifications.at(-1),/不适合做大主图/);assert.equal(JSON.stringify(p.data.draft),original);assert.equal(JSON.stringify(p.data.reviewPages),review)}
 finally{R.preflight=preflight}
 const save=w.setStorageSync
 try{w.setStorageSync=()=>{throw Error('quota')};await p.changePageHero(event);assert.equal(p.pages[0],old);assert.equal(JSON.stringify(p.data.reviewPages),review)}
 finally{w.setStorageSync=save}
})

test('crop panel trims explicitly, preserves source bytes and other pages, restores the original after relaunch',async()=>{
 const w=sampleMock();let p=page(w);await p.startSample();await p.buildProof()
 const original=p.pages[0],photo=original.photos[0],source=w.files.get(photo.path),photos=JSON.stringify(p.data.draft.photos),other=JSON.stringify(p.pages.slice(1)),review=JSON.stringify(p.data.reviewPages.slice(1))
 p.openPageCrop();assert.equal(p.data.pageCropOpen,true);assert.equal(p.data.cropPhoto.id,photo.id)
 p.inputCropEdge({currentTarget:{dataset:{key:'top'}},detail:{value:15}})
 p.inputCropEdge({currentTarget:{dataset:{key:'bottom'}},detail:{value:10}})
 assert.equal(p.data.cropValues.top,15);assert.equal(p.data.draft.pageCropChoices,undefined)
 await p.next();assert.equal(p.data.pageIndex,0);await p.saveImage();assert.equal(w.saved.length,0)
 await p.applyPageCrop();assert.equal(p.data.pageCropOpen,false);assert.equal(p.data.cropCount,1)
 assert.equal(JSON.stringify(p.data.draft.photos),photos);assert.deepEqual(w.files.get(photo.path),source);assert.equal(JSON.stringify(p.pages.slice(1)),other);assert.equal(JSON.stringify(p.data.reviewPages.slice(1)),review);assert.equal(p.data.reviewPages[0].proof,'')
 p=page(w);await p.begin();p.openPageCrop();assert.equal(p.data.cropValues.top,15);assert.equal(p.data.cropValues.bottom,10)
 p.restoreCrop();await p.applyPageCrop();assert.equal(p.data.cropCount,0);assert.equal(p.data.draft.pageCropChoices.length,0);assert.equal(JSON.stringify(p.data.draft.photos),photos)
})
test('photo crop is exact-page/ratio/hash-bound, rejects dangerous malformed values and split pages do not inherit',()=>{
 const d=P.initial();d.photos=[{id:'a',path:'a',hash:'a',width:640,height:480},{id:'b',path:'b',hash:'b',width:640,height:480}]
 const page=P.plan(d)[0],crop={left:5,right:20,top:25,bottom:10},result=P.setPageCrop(d,page,'a',crop)
 assert.deepEqual(P.cropRect(640,480,crop),{x:32,y:120,w:480,h:312})
 assert.deepEqual(P.plan(result.draft)[0].crops,[{id:'a',crop}]);assert.deepEqual(P.plan({...result.draft,ratio:'3:4'})[0].crops,undefined)
 assert.equal(P.plan({...result.draft,photos:result.draft.photos.map((p,i)=>i===0?{...p,hash:'new'}:p)})[0].crops,undefined)
 assert.ok(P.splitProblemPage([result.page],0).every(x=>!x.crops));assert.deepEqual(P.pageCropPhotos({...page,sections:[{}]}),[])
 assert.throws(()=>P.setPageCrop(d,page,'a',{...crop,left:26}),/无效/);assert.throws(()=>P.setPageCrop(d,page,'b',{...crop,top:1.1}),/无效/)
 const other=P.setPageCrop(result.draft,result.page,'b',{left:0,right:5,top:0,bottom:0})
 const reset=P.setPageCrop(other.draft,other.page,'a',P.cropDefault());assert.equal(reset.page.crops.length,1);assert.equal(reset.page.crops[0].id,'b')
})
test('crop cancellation, preflight and storage rejection preserve current poster and older saved receipt',async()=>{
 const w=mock(),p=page(w);await p.addPhotos();await p.begin();await p.saveImage();await p.buildProof()
 const R=require('../../miniprogram/core/render'),preflight=R.preflight,original=JSON.stringify(p.data.draft),review=JSON.stringify(p.data.reviewPages),page0=p.pages[0]
 p.openPageCrop();p.inputCropEdge({currentTarget:{dataset:{key:'left'}},detail:{value:10}});p.closePageCrop()
 assert.equal(JSON.stringify(p.data.draft),original)
 p.openPageCrop();p.inputCropEdge({currentTarget:{dataset:{key:'left'}},detail:{value:10}})
 try{R.preflight=(...a)=>{const r=preflight(...a);r[1].coverage=0;return r};await p.applyPageCrop();assert.match(w.notifications.at(-1),/可读性/);assert.equal(JSON.stringify(p.data.reviewPages),review)}
 finally{R.preflight=preflight}
 const show=w.showModal;w.showModal=o=>o.success?.({confirm:false});await p.applyPageCrop();assert.equal(JSON.stringify(p.data.draft),original)
 w.showModal=show
 const write=w.setStorageSync
 try{w.setStorageSync=()=>{throw Error('quota')};await p.applyPageCrop();assert.equal(p.pages[0],page0);assert.equal(JSON.stringify(p.data.reviewPages),review);assert.equal(p.data.pageCropOpen,true)}
 finally{w.setStorageSync=write}
})
