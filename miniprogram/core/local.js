// WX private sandbox adapter. No server, HTTP request, account or cloud API.
const P=require('./planner')
const KEY='ying-mini-draft-v1'
function wxCall(api,opts={}){return new Promise((resolve,reject)=>api({...opts,success:resolve,fail:reject}))}
function read(wxapi){
 const d=wxapi.getStorageSync(KEY)
 return d?P.validate(d):P.initial()
}
function write(wxapi,d){P.validate(d);wxapi.setStorageSync(KEY,d);return d}
const LIMIT=100*1024*1024
function totalBytes(d){return d.photos.reduce((n,p)=>n+(p.bytes||0),0)+(d.replaceUndo?.previous.bytes||0)}
function pathFor(wxapi,id,type){return wxapi.env.USER_DATA_PATH+'/ying-'+id+'.'+type}
function uid(){return Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,10)}
function validPath(wxapi,path){return typeof path==='string'&&path.startsWith(wxapi.env.USER_DATA_PATH+'/ying-')&&!path.slice(wxapi.env.USER_DATA_PATH.length+1).includes('/') }
function unlink(wxapi,path){if(validPath(wxapi,path)){try{wxapi.getFileSystemManager().unlinkSync(path)}catch(_){}}}
async function add(wxapi,d,items){
 const fs=wxapi.getFileSystemManager(),next=P.clone(d),newPaths=[],duplicates=[],errors=[]
 const hashes=new Set(next.photos.map(p=>p.hash));let fullBytes=totalBytes(next)
 for(const item of items){
  if(next.photos.length>=P.MAX_PHOTOS){errors.push('已达'+P.MAX_PHOTOS+'张');break}
  let dest=''
  try{
   const info=await wxCall(fs.getFileInfo.bind(fs),{filePath:item.tempFilePath,digestAlgorithm:'md5'})
   if(!info.digest||!(info.size>0))throw Error('无法读取文件摘要')
   if(hashes.has(info.digest)){duplicates.push(item.tempFilePath);continue}
   if(fullBytes+info.size>LIMIT)throw Error('本版草稿上限100MB，建议先整理照片')
   const image=await wxCall(wxapi.getImageInfo.bind(wxapi),{src:item.tempFilePath})
   const type=String(image.type||'').toLowerCase().replace('jpeg','jpg');if(!['jpg','png','webp','gif','bmp'].includes(type)||!Number.isFinite(image.width)||!Number.isFinite(image.height)||image.width<=0||image.height<=0)throw Error('暂不支持此照片格式，请选择有效 JPEG 或 PNG');const id=uid();dest=pathFor(wxapi,id,type)
   await wxCall(fs.copyFile.bind(fs),{srcPath:item.tempFilePath,destPath:dest})
   const copy=await wxCall(fs.getFileInfo.bind(fs),{filePath:dest,digestAlgorithm:'md5'})
   if(copy.digest!==info.digest||copy.size!==info.size)throw Error('照片副本校验失败，未导入这张')
   next.photos.push({id,hash:info.digest,path:dest,width:image.width,height:image.height,bytes:info.size,priority:false})
   hashes.add(info.digest);newPaths.push(dest);fullBytes+=info.size
  }catch(e){if(dest)unlink(wxapi,dest);errors.push(e.message||e.errMsg||'照片导入失败')}
 }
 try{write(wxapi,next)}catch(e){newPaths.forEach(path=>unlink(wxapi,path));throw e}
 return {draft:next,added:newPaths.length,duplicateCount:duplicates.length,errors}
}
// Copy then verify then persist. Keep one original local copy for durable
// undo, and only retire the older undo after successful storage.
async function replacePhoto(wxapi,d,id,item,keepCaption){
 const fs=wxapi.getFileSystemManager(),old=d.photos.find(p=>p.id===id)
 if(!old||typeof keepCaption!=='boolean'||!item?.tempFilePath)throw Error('请选择有效的替换照片')
 const info=await wxCall(fs.getFileInfo.bind(fs),{filePath:item.tempFilePath,digestAlgorithm:'md5'})
 if(!info.digest||!(info.size>0))throw Error('无法读取替换照片')
 if(d.photos.some(p=>p.id!==id&&p.hash===info.digest))throw Error('这张照片已在草稿中，不能重复使用')
 const oldAvailable=!missing(wxapi,d).includes(id)
 if(oldAvailable&&old.hash===info.digest)throw Error('选中的照片与原图相同')
 if(totalBytes(d)+info.size>LIMIT)throw Error('存储空间不足以安全换图并保留撤销副本，请选较小的照片')
 const image=await wxCall(wxapi.getImageInfo.bind(wxapi),{src:item.tempFilePath})
 const type=String(image.type||'').toLowerCase().replace('jpeg','jpg')
 if(!['jpg','png','webp','gif','bmp'].includes(type)||!Number.isFinite(image.width)||!Number.isFinite(image.height)||image.width<=0||image.height<=0)throw Error('不支持此照片格式，请选择有效 JPEG 或 PNG')
 const dest=pathFor(wxapi,uid(),type),next=P.clone(d),prior=d.replaceUndo?.previous
 try{
  await wxCall(fs.copyFile.bind(fs),{srcPath:item.tempFilePath,destPath:dest})
  const copied=await wxCall(fs.getFileInfo.bind(fs),{filePath:dest,digestAlgorithm:'md5'})
  if(copied.digest!==info.digest||copied.size!==info.size)throw Error('新照片复制校验失败，原照片未改变')
  const p=next.photos.find(x=>x.id===id)
  Object.assign(p,{hash:info.digest,path:dest,width:image.width,height:image.height,bytes:info.size})
  if(!keepCaption)delete p.caption
  delete next.replaceUndo
  if(oldAvailable)next.replaceUndo={previous:P.clone(old),currentHash:p.hash}
  write(wxapi,next)
 }catch(e){unlink(wxapi,dest);throw e}
 if(prior&&!next.photos.some(p=>p.path===prior.path)&&next.replaceUndo?.previous.path!==prior.path)unlink(wxapi,prior.path)
 return next
}
async function undoReplace(wxapi,d){
 const u=d.replaceUndo
 if(!u)throw Error('没有可撤销的换图')
 const old=u.previous,current=d.photos.find(p=>p.id===old.id)
 if(!current||current.hash!==u.currentHash||!validPath(wxapi,old.path))throw Error('换图记录已失效')
 if(d.photos.some(p=>p.id!==old.id&&p.hash===old.hash))throw Error('原照片已在草稿其他位置，需先移除重复照片')
 const fs=wxapi.getFileSystemManager()
 let info
 try{info=await wxCall(fs.getFileInfo.bind(fs),{filePath:old.path,digestAlgorithm:'md5'})}catch(_){throw Error('撤销照片的本地副本已不可读')}
 if(info.digest!==old.hash||(old.bytes!==undefined&&info.size!==old.bytes))throw Error('原照片副本校验失败，当前照片未改变')
 const next=P.clone(d),p=next.photos.find(x=>x.id===old.id)
 // Keep the current author-assigned emphasis and story order, restore
 // the original image metadata and caption as a single unit.
 Object.assign(p,{hash:old.hash,path:old.path,width:old.width,height:old.height,bytes:old.bytes})
 if(old.caption===undefined)delete p.caption;else p.caption=old.caption
 delete next.replaceUndo
 write(wxapi,next);unlink(wxapi,current.path);return next
}
function deletePhoto(wxapi,d,id){
 const photo=d.photos.find(p=>p.id===id)
 if(!photo)throw Error('照片已不存在')
 const next=P.removePhoto(d,id);write(wxapi,next)
 unlink(wxapi,photo.path)
 if(d.replaceUndo?.previous.id===id)unlink(wxapi,d.replaceUndo.previous.path)
 return next
}
function clear(wxapi,d){
 // Only our copies; do not touch the user's actual album.
 const next=P.initial();write(wxapi,next)
 d.photos.forEach(p=>unlink(wxapi,p.path));if(d.replaceUndo)unlink(wxapi,d.replaceUndo.previous.path);return next
}
function missing(wxapi,d){
 const fs=wxapi.getFileSystemManager()
 return d.photos.filter(p=>{try{if(!validPath(wxapi,p.path))return true;fs.accessSync(p.path);return false}catch(_){return true}}).map(p=>p.id)
}
module.exports={LIMIT,totalBytes,read,write,add,replacePhoto,undoReplace,deletePhoto,clear,missing,wxCall,uid,KEY}
