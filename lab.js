'use strict';
const $=s=>document.querySelector(s);
const data=JSON.parse($('#dataset').textContent);
const topics=data.topics, modules=Object.keys(topics);
const day=86400000;
function today(){return new Date(Date.now()+8*3600000).toISOString().slice(0,10)}
function shift(d,n){return new Date(Date.parse(d)+n*day).toISOString().slice(0,10)}
const chunks=new Map();
let rows=[],moduleId='all',kind='',limit=30,loading=false,failed=false,request=0;
let range,from,to;
const records=readShelf();
function readShelf(){
 try{return JSON.parse(localStorage.getItem('rilan.v1')||'{}')||{}}catch{return {}}
}
function element(tag,text,cl){
 const e=document.createElement(tag);
 if(text!==undefined)e.textContent=text;
 if(cl)e.className=cl;
 return e
}
function button(text,fn,cl){
 const b=element('button',text,cl);b.type='button';b.onclick=fn;return b
}
function link(title,url){
 const a=element('a',title);
 if(/^https:\/\//i.test(url)){a.href=url;a.target='_blank';a.rel='noopener noreferrer'}
 return a
}
function internal(title,id,cl){
 const a=element('a',title,cl);a.href='#'+id;return a
}
function updateStars(){
 $('#library').textContent=moduleId==='saved'?'返回阅读':'☆ 收藏 '+Object.keys(records).length;
 document.querySelectorAll('.star').forEach(b=>{
  const saved=!!records[b.dataset.url];
  b.textContent=saved?'★':'☆';
  b.setAttribute('aria-pressed',saved);
  b.title=saved?'取消收藏':'收藏';
  b.setAttribute('aria-label',b.title+' · '+b.dataset.title)
 })
}
function persist(){
 try{localStorage.setItem('rilan.v1',JSON.stringify(records))}
 catch{$('#status').textContent='本地保存失败，请先导出收藏。'}
}
function star(row){
 const b=button('',()=>{
  if(records[row.url]){
   if(records[row.url].note&&!confirm('同时删除收藏笔记？'))return;
   delete records[row.url]
  }else records[row.url]={title:row.title,source:row.source,note:''};
  persist();
  if(moduleId==='saved')shelf();
  updateStars()
 },'star');
 b.dataset.url=row.url;b.dataset.title=row.title;
 return b
}
function shelf(){
 const root=$('#saved');root.replaceChildren();
 if(!Object.keys(records).length)root.textContent='点标题旁的星标，把值得复用的内容留在这里。';
 for(const [url,r] of Object.entries(records).reverse()){
  if(!/^https?:\/\//i.test(url))continue;
  const article=element('article'),h=element('h4'),note=element('textarea');
  h.append(link(r.title,url));
  note.value=r.note||'';note.placeholder='记下想借鉴的地方';note.setAttribute('aria-label','收藏笔记');
  note.oninput=()=>{r.note=note.value;persist()};
  article.append(element('small',r.source),h,note,star({...r,url}));root.append(article)
 }
}
$('#download').onclick=()=>{
 const md=Object.entries(records).map(([url,r])=>'## '+r.title+'\n'+r.source+'\n'+url+'\n\n'+(r.note||'')).join('\n\n');
 const a=element('a');a.href=URL.createObjectURL(new Blob([md],{type:'text/markdown'}));
 a.download='日览收藏.md';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
};
const types=['研究证据','用户需求','产品案例','工具方法','持续观察'];
function classify(row){
 const t=row.title;
 if(row.reference)return '专题选读';
 if(row.topic==='opc'&&/付费|访谈|订单|获客/.test(t))return types[1];
 if(/用户反馈|痛点|家长不|困扰/.test(t))return types[1];
 if(/研究发现|研究表明|实验结果|元分析/.test(t+row.body))return types[0];
 if(/教程|方法|技巧|如何|怎么|工作流|指南|实践|入门|策略/.test(t))return types[3];
 if(row.topic==='works'||/产品|推出|上线|试用|应用|原型|发布|工具/.test(t))return types[2];
 return types[4]
}
function matches(row,type){
 if(type==='实战作者')return row.practice;
 if(type==='重点作者')return row.priority;
 return !type||classify(row)===type
}
function filters(items){
 const bar=$('#types');bar.replaceChildren();
 const options=['','实战作者','重点作者',...types,'专题选读'];
 for(const type of options){
  const n=type?items.filter(x=>matches(x,type)).length:items.length;
  if(type&&!n&&kind!==type)continue;
  const b=button((type||'全部')+' '+n,()=>{kind=type;limit=30;render()});
  b.setAttribute('aria-pressed',type===kind);bar.append(b)
 }
}
function story(r,preview){
 const box=element('article'),meta=element('small'),h=element('h4');
 box.dataset.at=r.at;box.dataset.kind=classify(r);
 for(const flag of ['priority','practice','reference'])if(r[flag])box.dataset[flag]='yes';
 const when=element('time',(r.collected?'收录 ':'')+(r.at.slice(0,4)===today().slice(0,4)&&range==='7'?r.at.slice(5):r.at));
 when.dateTime=r.at.replace(' ','T')+(r.at.length>10?'+08:00':'');
 meta.append(when);
 if(r.source)meta.append(element('span',r.source));
 if(r.credit&&!preview)meta.append(link(r.credit[0]+' ↗',r.credit[1]));
 h.append(link(r.title,r.url));
 if(r.image&&!preview){
  const img=element('img');img.loading='lazy';img.alt='';img.referrerPolicy='no-referrer';img.src=r.image;
  img.onerror=()=>img.remove();box.append(img)
 }
 box.append(meta,h);
 if(r.body&&r.body!==r.title)box.append(element('p',r.body));
 box.append(star(r));
 return box
}
function group(id,items,overview){
 const s=element('section');s.id=id;
 if(overview){
  const h=element('h2'),a=internal('',id);
  a.append(element('span',topics[id]),element('small',items.length?'全部 '+items.length+' 条 →':'查看模块 →'));
  h.append(a);s.append(h)
 }
 const displayed=items.slice(0,overview?3:limit);
 displayed.forEach(r=>s.append(story(r,overview)));
 if(!items.length){
  const p=element('p',$('#query').value?'当前模块没有匹配内容。':'所选范围内没有内容。','empty');
  if(range!=='all')p.append(button('查看全部历史',()=>changeRange('all',null,null,id)));
  else if(kind||$('#query').value)p.append(button('清除筛选',()=>{kind='';$('#query').value='';render()}));
  s.append(p)
 }else if(!overview&&items.length>limit){
  s.append(button('再看 '+Math.min(30,items.length-limit)+' 条　↓',()=>{
   const pos=limit;limit+=30;render();
   $('#feed article:nth-of-type('+(pos+1)+') h4 a')?.focus({preventScroll:true})
  },'more'))
 }
 return s
}
function guide(q){
 let count=0;
 const series=$('#series').value;
 for(const c of document.querySelectorAll('#creators article')){
  const selected=series==='实战作者'?c.dataset.series!=='领域推荐':!series||series===c.dataset.series;
  c.hidden=!selected||!['zone','topic'].every(k=>!$('#'+k).value||$('#'+k).value===c.dataset[k])||!c.textContent.toLowerCase().includes(q);
  if(!c.hidden)count++
 }
 $('#guide-count').textContent=count?count+' 位':'没有符合条件的作者，试试其他筛选'
}
function render(){
 const root=$('#feed'),q=$('#query').value.trim().toLowerCase();
 root.replaceChildren();$('#types').replaceChildren();$('#status').replaceChildren();
 if(moduleId==='creators')guide(q);
 else if(moduleId==='saved')shelf();
 else if(loading)$('#status').textContent='正在读取历史内容…';
 else if(failed)$('#status').append('历史内容暂时无法加载。',button('重试',load));
 else{
  const all=moduleId==='all';
  root.className=all?'overview':'detail';
  let found=rows.filter(r=>(all||(moduleId==='voices'?r.voice:r.topic===moduleId))&&(!q||[r.title,r.source,r.body].join(' ').toLowerCase().includes(q)));
  if(all){
   for(const id of modules){
    const list=found.filter(r=>r.topic===id);
    if(!q||list.length)root.append(group(id,list,true))
   }
   if(q&&!found.length)$('#status').textContent='没有匹配内容，试试其他关键词或扩大时间范围。'
  }else{
   if(found.length||kind)filters(found);
   root.append(group(moduleId,found.filter(r=>matches(r,kind)),false))
  }
 }
 updateStars()
}
function validDay(s){
 return /^\d{4}-\d{2}-\d{2}$/.test(s)&&Number.isFinite(Date.parse(s))&&shift(s,0)===s
}
function readLocation(){
 const params=new URLSearchParams(location.search);
 range=['all','30'].includes(params.get('range'))?params.get('range'):'7';
 to=today();from=range==='all'?data.start:shift(to,1-Number(range));
 const a=params.get('from'),b=params.get('to');
 if(validDay(a)&&validDay(b)&&a<=b&&b<=today()){range='custom';from=a;to=b}
 const alias={news:'tech',aihot:'tech',radar:'works',watch:'product'};
 const hash=location.hash.slice(1);
 moduleId=[...modules,'voices','creators','saved'].includes(hash)?hash:(Object.hasOwn(alias,hash)?alias[hash]:'all')
}
function changeRange(value,a,b,id=moduleId){
 const url=new URL(location.href);
 for(const k of ['from','to','range'])url.searchParams.delete(k);
 if(value==='custom'){url.searchParams.set('from',a);url.searchParams.set('to',b)}
 else if(value!=='7')url.searchParams.set('range',value);
 url.hash=id;history.pushState(null,'',url);
 load()
}
function toggleCalendar(open){
 $('#dates').hidden=!open;$('#custom').setAttribute('aria-expanded',open);
 if(open){
  $('#from').value=from;$('#to').value=to;
  $('#from').max=$('#to').max=today();
  $('#from').focus()
 }
}
async function fetchChunk(info){
 if(!chunks.has(info.path)){
  const response=await fetch('./'+info.path+'?v='+encodeURIComponent(data.updated));
  if(!response.ok)throw new Error('History '+response.status);
  chunks.set(info.path,await response.json())
 }
 return chunks.get(info.path)
}
async function load(){
 const ticket=++request,previous=moduleId;
 readLocation();
 const guideMode=moduleId==='creators',saved=moduleId==='saved',all=moduleId==='all';
 if(previous!==moduleId && !(previous==='all'&&modules.includes(moduleId)))$('#query').value='';
 kind='';limit=30;failed=false;
 toggleCalendar(false);
 $('#hero').hidden=guideMode||saved;
 $('#modules').hidden=guideMode||saved;
 $('#feed').hidden=guideMode||saved;
 $('#tools').hidden=saved;
 $('#period').hidden=$('#mode').hidden=guideMode;
 $('#directory').hidden=!guideMode;
 $('#shelf').hidden=!saved;
 $('#query').placeholder=guideMode?'搜索作者或作品':all?'搜索所有模块':'搜索当前模块';
 const heading=topics[moduleId]||{all:'模块总览',creators:'博主指南',voices:'创作者动态',saved:'我的收藏'}[moduleId];
 $('#heading').textContent=heading;document.title=heading+' · 日览';
 const span=from.replaceAll('-','.')+' – '+to.replaceAll('-','.');
 $('#updated').textContent=span+'　·　'+data.updated.slice(5).replace(' · ',' ')+' 更新';
 for(const b of document.querySelectorAll('[data-range]'))b.setAttribute('aria-pressed',b.dataset.range===range);
 $('#custom').setAttribute('aria-pressed',range==='custom');
 for(const a of document.querySelectorAll('nav a')){
  a.toggleAttribute('aria-current',a.hash.slice(1)===moduleId)
 }
 const selected=guideMode||saved?[]:data.history.filter(f=>f.first<=to&&f.last>=from);
 loading=selected.some(chunk=>!chunks.has(chunk.path));
 if(loading)render();
 window.scrollTo(0,0);
 try{
  const historyRows=await Promise.all(selected.map(fetchChunk));
  if(ticket!==request)return;
  rows=data.recent.concat(...historyRows).filter(r=>r.at.slice(0,10)>=from&&r.at.slice(0,10)<=to);
 }catch{
  if(ticket!==request)return;
  failed=true
 }
 loading=false;render()
}
for(const [id,name] of Object.entries(topics))$('#modules').append(internal(name,id));
for(const b of document.querySelectorAll('[data-range]'))b.onclick=()=>changeRange(b.dataset.range);
$('#custom').onclick=()=>toggleCalendar($('#dates').hidden);
$('#close').onclick=()=>toggleCalendar(false);
$('#dates').onsubmit=e=>{
 e.preventDefault();
 const a=$('#from').value,b=$('#to').value;
 if(a>b){$('#to').setCustomValidity('结束日期不能早于开始日期');$('#to').reportValidity();return}
 changeRange('custom',a,b)
};
$('#dates').oninput=()=>$('#to').setCustomValidity('');
$('#query').oninput=()=>{limit=30;render()};
for(const id of ['zone','topic','series'])$('#'+id).onchange=render;
$('#mode').onclick=()=>{
 const compact=document.body.classList.toggle('compact');
 $('#mode').textContent=compact?'图文阅读':'精简阅读';$('#mode').setAttribute('aria-pressed',compact)
};
let lastModule='all';
function go(id){
 if(id==='all')$('#query').value='';
 history.pushState(null,'','#'+id);load()
}
$('#library').onclick=()=>{
 if(moduleId==='saved')go(lastModule);
 else{lastModule=moduleId;go('saved')}
};
document.addEventListener('click',e=>{
 const a=e.target.closest('a[href^="#"]');
 if(!a||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
 e.preventDefault();
 if(a.hash==='#top')window.scrollTo(0,0);
 else go(a.hash.slice(1))
});
window.addEventListener('popstate',load);
for(const c of document.querySelectorAll('#creators article')){
 const a=c.querySelector('h4 a');
 c.append(star({title:a.textContent,source:c.querySelector('small').textContent,url:a.href}))
}
for(let n=0;n<14;n++){
 const path=document.createElementNS('http://www.w3.org/2000/svg','path');
 path.setAttribute('d','M0 '+(70+n*2)+' Q80 '+(87-n*2)+' 166 '+(58+n*2.4)+' T316 '+(64+n*2.1)+' Q378 '+(81-n)+' 448 '+(44+n*4));
 $('#waves').append(path)
}
load();
