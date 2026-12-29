const $=s=>document.querySelector(s);
const studies=[
['教育','收藏了很多课，隔周还能独立答对吗？','提取练习研究','https://doi.org/10.1111/j.1467-9280.2006.01693.x','把一次重读换成一道闭卷题。对照组照常复习，七天后用同难度新题比较正确率。','免费做题，提供付费错因诊断。记录看过样例后真实购买的比例，同时看退款与复测表现。'],
['知识工具','记过的灵感，写方案时能找回来吗？','编码特异性研究','https://doi.org/10.1037/h0020071','收藏时多记一句「准备在哪个决策里用」。一周后让用户用自己的资料写提案，对比找到可引用证据的用时。','基础搜索免费。先人工提供一次带出处的项目资料包，记录谁在第二个项目里再次购买。'],
['心理','计划得很细，为什么坐下来还是没开始？','执行意图元分析','https://doi.org/10.1016/S0065-2601(06)38002-1','把「每天学习」改成「午饭后打开第一张复习卡」。与普通提醒比较计划后十分钟内真正开始任务的比例。','先提供免费计划，再测试可任选的每周人工复盘。同步跟踪付费续订和用户自行完成任务的比例。'],
['情绪','一天结束时，能说清自己为什么烦吗？','情绪命名实验','https://doi.org/10.1111/j.1467-9280.2007.01916.x','比较自由记录和可跳过的情绪词提示。问用户是否更容易表达感受，同时看中途退出和不适反馈。','记录、删除和导出免费。用虚构样本展示可选的付费回顾模板，测真实订单。私密记录留在本地，不做诊断。']
];
studies.forEach(([label,title,ref,url,test,pay],i)=>{
 const b=document.createElement('button');b.textContent=label;$('.switch').append(b);
 b.onclick=()=>{
 document.querySelectorAll('.switch button').forEach(t=>t.setAttribute('aria-pressed',t===b));
 $('#problem').innerHTML='<small>设计问题</small><h3>'+title+'</h3><a target="_blank" rel="noopener noreferrer" href="'+url+'">'+ref+' ↗</a>';
 $('#trial').innerHTML='<small>原型实验</small><p>'+test+'</p>';
 $('#price').innerHTML='<small>付费假设 · 待验证</small><p>'+pay+'</p>';
 };
 if(i===0)b.click()
});
let records={};
try{records=JSON.parse(localStorage.getItem('rilan.v1')||'{}')}catch{}
const statusLine=$('#status'),buttons=[];
function persist(){
 try{localStorage.setItem('rilan.v1',JSON.stringify(records))}
 catch{statusLine.textContent='本地保存失败，请先导出收藏。'}
}
function refresh(){
 $('#library').textContent=onShelf?'返回本期':'☆ 我的收藏 '+Object.keys(records).length;
 buttons.forEach(([b,url])=>{
 const active=!!records[url];b.textContent=active?'★':'☆';b.setAttribute('aria-pressed',active);b.title=active?'取消收藏':'收藏';b.setAttribute('aria-label',b.title)
 })
}
let onShelf=false;
for(const card of document.querySelectorAll('main article')){
 const a=card.querySelector('h4 a');if(!a)continue;
 const b=document.createElement('button');b.className='star';card.append(b);
 buttons.push([b,a.href]);
 b.onclick=()=>{
 if(records[a.href]){
 if(records[a.href].note&&!confirm('同时删除收藏笔记？'))return;
 delete records[a.href]
 }else records[a.href]={title:a.textContent,source:card.querySelector('small')?.textContent||'',note:''};
 persist();refresh()
 }
}
refresh();
function shelf(){
 const root=$('#saved');root.replaceChildren();
 if(!Object.keys(records).length)root.textContent='点标题旁的星标，把值得复用的内容留在这里。';
 Object.entries(records).reverse().forEach(([url,item])=>{
 if(!/^https?:\/\//.test(url))return;
 const box=document.createElement('article');
 box.innerHTML='<div><small></small><h4><a target="_blank" rel="noopener noreferrer"></a></h4><textarea aria-label="收藏笔记" placeholder="谁有这个问题？下一步怎么验证？"></textarea></div><button class="star" aria-label="移除收藏">×</button>';
 box.querySelector('small').textContent=item.source;
 const a=box.querySelector('a');a.href=url;a.textContent=item.title;
 const n=box.querySelector('textarea');n.value=item.note;n.oninput=()=>{item.note=n.value;persist()};
 box.querySelector('button').onclick=()=>{if(item.note&&!confirm('同时删除收藏笔记？'))return;delete records[url];persist();refresh();shelf()};
 root.append(box)
 })
}
$('#library').onclick=()=>{onShelf=!onShelf;choose();if(onShelf)shelf();refresh()};
$('#download').onclick=()=>{
 const md=Object.entries(records).map(([url,r])=>'## '+r.title+'\n'+r.source+'\n'+url+'\n\n'+r.note).join('\n\n');
 const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([md],{type:'text/markdown'}));link.download='日览收藏.md';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000)
};
$('#mode').onclick=()=>{$('#mode').textContent=document.body.classList.toggle('compact')?'图文阅读':'精简阅读'};
function filter(key){
 const q=$('#query').value.trim().toLowerCase();
 $('#lab').hidden=onShelf||key!=='#all'||!!q;
 $('#shelf').hidden=!onShelf;
 $('#query').hidden=onShelf;
 $('main').hidden=onShelf;
 let any=false;
 sections.forEach(s=>{
 const included=key==='#all'||'#'+s.id===key;
 let matched=false;
 for(const c of s.querySelectorAll('article,#radar details')){
 c.hidden=(!!q&&!c.textContent.toLowerCase().includes(q)) ||
    (s.id==='creators' && ['zone','topic'].some(k=>$('#'+k).value && $('#'+k).value!==c.dataset[k]));
 if(!c.hidden)matched=true
 }
 const more=s.querySelector('.more');
 if(more){more.open=!!q;more.hidden=!!q&&!more.querySelector('article:not([hidden])')}
 s.hidden=!included||!!q&&!matched&&s.id!=='creators';
 if(!s.hidden&&matched)any=true
 });
 statusLine.textContent=q&&!any&&!onShelf?'本栏目无匹配，试试切换到全部或换个关键词。':''
}
$('#query').oninput=choose;

for(const k of ['zone','topic'])$('#'+k).onchange=()=>filter(location.hash||'#all')
