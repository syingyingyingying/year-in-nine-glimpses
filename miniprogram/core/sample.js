// Bundled CC0 photos; fictional captions are explicitly labelled as sample.
// No network, album permission, remote model or private inputs.
const P=require('./planner'), L=require('./local')
const ASSETS=[require('../demo/photo1'),require('../demo/photo2'),require('../demo/photo3'),require('../demo/photo4'),require('../demo/photo5'),require('../demo/photo6'),require('../demo/photo7'),require('../demo/photo8')]
const STORIES=[
 {title:'示例｜抬头看天',text:'忙完也别忘了抬头，月亮和飞鸟都在。',style:'scrapbook',highlight:'ordinary',indices:[0,1]},
 {title:'示例｜收集好看的颜色',text:'颜色可比今天的待办清单丰富多了。',style:'season',highlight:'happy',indices:[2,3,4]},
 {title:'示例｜散步遇见的小事',text:'不赶时间的散步，路边还有意外来客。',style:'travel',highlight:'explore',indices:[5,6,7]}
]
function canStart(d){
 return !d.demo&&!d.photos.length&&!d.memories.length&&!d.replaceUndo&&!d.batchStory&&!d.pending&&!String(d.title||'').trim()&&!String(d.reflection||'').trim()&&!Object.values(d.future||{}).some(v=>String(v).trim())&&!d.futureShare
}
async function start(wxapi,d){
 if(!canStart(d))throw Error('已有自己的草稿，示例不会覆盖它')
 const fs=wxapi.getFileSystemManager(),paths=[],next=P.initial()
 Object.assign(next,{demo:true,scope:4,ratio:d.ratio,count:3,title:'YING 公开素材体验',reflection:'每个普通日子，都可以有自己的故事。'})
 try{
  for(const a of ASSETS){
   const id=L.uid(),path=wxapi.env.USER_DATA_PATH+'/ying-'+id+'.jpg'
   paths.push(path)
   await L.wxCall(fs.writeFile.bind(fs),{filePath:path,data:a.data,encoding:'base64'})
   const info=await L.wxCall(fs.getFileInfo.bind(fs),{filePath:path,digestAlgorithm:'md5'})
   if(info.digest!==a.md5||info.size!==a.bytes)throw Error('示例图片校验失败')
   next.photos.push({id,hash:a.md5,path,width:a.width,height:a.height,bytes:a.bytes,caption:a.caption,priority:false})
  }
  next.memories=STORIES.map((s,i)=>({id:'sample-'+(i+1),title:s.title,text:s.text,style:s.style,highlight:s.highlight,photoIds:s.indices.map(n=>next.photos[n].id)}))
  // Another page/session may have created a private draft while loading.
  const current=L.read(wxapi)
  if(JSON.stringify(current)!==JSON.stringify(d))throw Error('草稿已改变，未写入示例')
  L.write(wxapi,next)
  return next
 }catch(e){for(const path of paths){try{fs.unlinkSync(path)}catch(_){}}throw e}
}
module.exports={canStart,start,ASSETS}
