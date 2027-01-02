// Batch author-supplied timeline: explicit photo numbering, never inferred.
// A saved fingerprint prevents captions from moving to a different photo.
const P=require('./planner')
const MAX_INPUT=8000
function basis(d){return JSON.stringify([d.photos.map(p=>[p.id,p.hash]),P.associationSnapshot(d)])}
function pendingSingle(d){return !!(d.pending&&(d.pending.editing||d.pending.title||d.pending.text||d.pending.highlight||d.pending.selected.length))}
function setInput(d,text,rebind=false){
 if(typeof text!=='string'||Array.from(text).length>MAX_INPUT)throw Error('批量故事最多8000字')
 if(pendingSingle(d))throw Error('请先保存或取消当前的一段回忆')
 const n=P.clone(d)
 if(!text.trim())delete n.batchStory
 else n.batchStory={input:text,basis:rebind||!d.batchStory?basis(d):d.batchStory.basis}
 return P.validate(n)
}
function numbers(raw,line,count){
 const normalized=raw.replace(/[，、；;]/g,',').replace(/[–—~～－]/g,'-').trim()
 const chunks=normalized.split(',').map(s=>s.trim())
 if(!chunks.length||chunks.some(x=>!x))throw Error('第 '+line+' 行：编号使用逗号或连续范围（如 1-3,5）')
 const out=[]
 for(const chunk of chunks){
  const m=chunk.match(/^(\d{1,3})(?:\s*-\s*(\d{1,3}))?$/)
  if(!m)throw Error('第 '+line+' 行：编号格式不正确')
  const a=Number(m[1]),b=m[2]?Number(m[2]):a
  if(a<1||b<a||b>count)throw Error('第 '+line+' 行：照片编号超出当前范围或倒序范围')
  for(let i=a;i<=b;i++)out.push(i)
 }
 return out
}
function preview(d,missing=[]){
 if(!d.batchStory?.input.trim())throw Error('请先粘贴批量故事')
 if(pendingSingle(d))throw Error('请先保存或取消当前的一段回忆')
 if(d.batchStory.basis!==basis(d))throw Error('照片编号或归属已变化，请重新核对当前编号')
 const used=new Set(d.memories.flatMap(m=>m.photoIds)),seen=new Set(),lost=new Set(missing),records=[]
 const lines=d.batchStory.input.split(/\r?\n/)
 for(let i=0;i<lines.length;i++){
  if(!lines[i].trim())continue
  const line=i+1,parts=lines[i].split(/｜｜|\|\|/).map(s=>s.trim())
  if(parts.length!==3||!parts[0]||!parts[1]||!parts[2])throw Error('第 '+line+' 行：请按 编号 || 标题 || 原话 格式填写')
  const [raw,title,text]=parts
  if(Array.from(title).length>28||Array.from(text).length>120)throw Error('第 '+line+' 行：标题最多28字，原话最多120字')
  const ids=numbers(raw,line,d.photos.length),photos=[]
  for(const number of ids){
   const p=d.photos[number-1]
   if(seen.has(p.id))throw Error('第 '+line+' 行：照片 '+number+' 在本批重复使用')
   if(used.has(p.id))throw Error('第 '+line+' 行：照片 '+number+' 已关联之前的回忆，不会覆盖')
   if(lost.has(p.id))throw Error('第 '+line+' 行：照片 '+number+' 本地副本不可读')
   seen.add(p.id);photos.push({id:p.id,number,path:p.path,caption:p.caption||''})
  }
  records.push({line,title,text,photos,photoIds:photos.map(p=>p.id)})
  if(records.length>24)throw Error('一次最多录入24段回忆，请分批处理')
 }
 if(!records.length)throw Error('请至少写一段回忆')
 return {records,count:records.length,photoCount:seen.size,input:d.batchStory.input,basis:d.batchStory.basis}
}
function commit(d,expected,uid,missing=[]){
 const fresh=preview(d,missing)
 if(!expected||fresh.input!==expected.input||fresh.basis!==expected.basis||JSON.stringify(fresh.records)!==JSON.stringify(expected.records))throw Error('预览已过期，请重新核对')
 const n=P.clone(d)
 for(const r of fresh.records)n.memories.push({id:uid(),title:r.title,text:r.text,photoIds:r.photoIds})
 delete n.batchStory
 return P.validate(n)
}
module.exports={MAX_INPUT,basis,pendingSingle,setInput,preview,commit}
