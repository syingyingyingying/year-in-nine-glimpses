// WX private sandbox adapter. No server, HTTP request, account or cloud API.
const P=require('./planner')
const KEY='ying-mini-draft-v1'
function wxCall(api,opts={}){return new Promise((resolve,reject)=>api({...opts,success:resolve,fail:reject}))}
function read(wxapi){
 const d=wxapi.getStorageSync(KEY)
 return d?P.validate(d):P.initial()
}
function write(wxapi,d){P.validate(d);wxapi.setStorageSync(KEY,d);return d}
function pathFor(wxapi,id,type){return wxapi.env.USER_DATA_PATH+'/ying-'+id+'.'+type}
function uid(){return Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,10)}
function validPath(wxapi,path){return typeof path==='string'&&path.startsWith(wxapi.env.USER_DATA_PATH+'/ying-')&&!path.slice(wxapi.env.USER_DATA_PATH.length+1).includes('/') }
function unlink(wxapi,path){if(validPath(wxapi,path)){try{wxapi.getFileSystemManager().unlinkSync(path)}catch(_){}}}
async function add(wxapi,d,items){
 const fs=wxapi.getFileSystemManager(),next=P.clone(d),newPaths=[],duplicates=[],errors=[]
 const hashes=new Set(next.photos.map(p=>p.hash));let fullBytes=next.photos.reduce((n,p)=>n+(p.bytes||0),0)
 for(const item of items){
  if(next.photos.length>=P.MAX_PHOTOS){errors.push('已达60张');break}
  let dest=''
  try{
   const info=await wxCall(fs.getFileInfo.bind(fs),{filePath:item.tempFilePath,digestAlgorithm:'md5'})
   if(!info.digest||!(info.size>0))throw Error('无法读取文件摘要')
   if(hashes.has(info.digest)){duplicates.push(item.tempFilePath);continue}
   if(fullBytes+info.size>100*1024*1024)throw Error('本版草稿上限100MB，建议先整理照片')
   const image=await wxCall(wxapi.getImageInfo.bind(wxapi),{src:item.tempFilePath})
   const type=String(image.type||'').toLowerCase().replace('jpeg','jpg');if(!['jpg','png','webp','gif','bmp'].includes(type))throw Error('暂不支持此照片格式，请选择 JPEG 或 PNG');const id=uid();dest=pathFor(wxapi,id,type)
   await wxCall(fs.copyFile.bind(fs),{srcPath:item.tempFilePath,destPath:dest})
   next.photos.push({id,hash:info.digest,path:dest,width:image.width,height:image.height,bytes:info.size,priority:false})
   hashes.add(info.digest);newPaths.push(dest);fullBytes+=info.size
  }catch(e){if(dest)unlink(wxapi,dest);errors.push(e.message||e.errMsg||'照片导入失败')}
 }
 try{write(wxapi,next)}catch(e){newPaths.forEach(path=>unlink(wxapi,path));throw e}
 return {draft:next,added:newPaths.length,duplicateCount:duplicates.length,errors}
}
function deletePhoto(wxapi,d,id){
 const photo=d.photos.find(p=>p.id===id)
 if(!photo)throw Error('照片已不存在')
 const next=P.removePhoto(d,id);write(wxapi,next)
 unlink(wxapi,photo.path)
 return next
}
function clear(wxapi,d){
 // Only our copies; do not touch the user's actual album.
 const next=P.initial();write(wxapi,next)
 d.photos.forEach(p=>unlink(wxapi,p.path));return next
}
function missing(wxapi,d){
 const fs=wxapi.getFileSystemManager()
 return d.photos.filter(p=>{try{if(!validPath(wxapi,p.path))return true;fs.accessSync(p.path);return false}catch(_){return true}}).map(p=>p.id)
}
module.exports={read,write,add,deletePhoto,clear,missing,wxCall,uid,KEY}
