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
 if(i===(Number($('.picker select').value.slice(8,10))||0)%4)b.click()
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
const types=['研究证据','用户需求','产品案例','工具方法','持续观察'];
const cards=[];
function classify(card,id){
 const t=card.querySelector('h4,summary')?.textContent||'';
 if(card.dataset.reference)return '专题选读';
 if(id==='opc'&&/付费|访谈|订单|获客/.test(t))return types[1];
 if(id==='signals'||/用户反馈|痛点|家长不|困扰/.test(t))return types[1];
 if(/研究发现|研究表明|实验结果|元分析/.test(t+' '+(card.querySelector('p')?.textContent||'')))return types[0];
 if(/教程|方法|技巧|如何|怎么|工作流|指南|实践|入门|策略/.test(t))return types[3];
 if(id==='radar'||/产品|推出|上线|试用|应用|原型|发布|工具/.test(t))return types[2];
 return types[4]
}
for(const s of sections){
 if(s.id==='creators'||(focused&&s.id==='voices'))continue;
 for(const c of s.querySelectorAll('article,#radar details')){
 c.dataset.kind=classify(c,s.id);
 if(c.matches('article')){
 const a=c.querySelector('h4 a');if(!a)continue;
 const title=a.textContent;
 if(focused && !c.dataset.reference && (c.dataset.priority||c.dataset.practice||/ · (X|B ?站|抖音|作者专栏|公众号|YouTube|GitHub|Show HN) · /.test(c.querySelector('small')?.textContent||''))){
   $('#voices').append(c.cloneNode(true))
 }
 if(c.dataset.reference)continue;
 const score=(c.dataset.priority?4:0)+(/3D|工作流|互动案例|创作|作品集/.test(title)?6:0)+Number(c.dataset.value||0)+(/笔记|记忆|学习|情绪|知识|教育|阅读|心理|陪伴|复习|写作|工作流|动画|可视化/.test(title)?6:0)+(/教程|开源|工具|如何|原型|实测|实验|研究发现|生成|自动化|交互|复现|演示/.test(title)?7:0)-(title.length>65?4:0);
 if(/限时|爆料|传闻|优惠|领券|立减|抽奖|到手价|失窃/.test(title))continue;
 if(!focused || (c.querySelector('p')?.textContent.trim().length>=12 && !/译文待校对/.test(title)))
   cards.push({c,title,score,id:s.id,url:a.href});
 if(/笔记|记忆|知识|检索|资料|复习|写作|阅读|文档|闪卡|信息整理/.test(title))$('#knowledge').append(c.cloneNode(true))
 }
 }
}
if(!$('#knowledge article'))$('#knowledge').insertAdjacentHTML('beforeend','<p>本期暂无匹配内容</p>');
const picks=[];
for(const item of cards.sort((a,b)=>b.score-a.score)){
 if(item.score<6||item.id==='signals'||picks.some(x=>x.id===item.id||x.url===item.url))continue;
 picks.push(item);if(picks.length===3)break
}
if(focused){
 const displayed=new Set(picks.map(x=>x.url));
 $('#lab').hidden=true;
 if(!$('#voices article'))$('#voices').insertAdjacentHTML('beforeend','<p>本期没有新的创作者动态。</p>');
 const index=$('#desks');index.hidden=false;
 for(const desk of [...document.querySelectorAll('[data-desk]'),$('#voices')]){
  const b=document.createElement('button');b.type='button';
  const label=desk.dataset.desk||'创作者动态';
  const first=[...desk.querySelectorAll('article h4 a')].find(a=>!displayed.has(a.href));
  if(first)displayed.add(first.href);
  const key=document.createElement('strong');key.textContent=label;
  const preview=document.createElement('span');
  preview.textContent=first?.textContent.replace(/ *↗$/,'')||'查看本期';
  if(first?.closest('article').dataset.reference)preview.textContent='选读 · '+preview.textContent;
  if(desk.id==='voices'){
    const names=[...new Set([...desk.querySelectorAll('[data-priority] small:first-child')].map(el=>el.textContent.split(' · ')[0]))];
    if(names.length)preview.textContent=names.slice(0,3).join('、');
  }
  b.append(key,preview);
  b.onclick=()=>tabs.find(a=>a.hash==='#'+desk.id).click();
  index.append(b)
 }
}
if(!picks.length)$("#lead").textContent="本期暂无重点推荐，可从「浏览主题」查看其他内容。";
picks.forEach(({c,id},i)=>{
 const copy=c.cloneNode(true);
 copy.querySelectorAll('.art,.links,details').forEach(x=>x.remove());
 const headline=copy.querySelector('h4 a');
 headline.textContent=headline.textContent.replace(/ *↗$/,'');
 const meta=copy.querySelector('small');
 meta.textContent='0'+(i+1)+'　/　'+$('#'+id+' h2').firstChild.textContent.trim()+'　·　'+meta.textContent.split(' · ')[0]+(/AI ?HOT 转述/.test(meta.textContent)?' · AI HOT 转述':'');
 if(!i){
 const art=document.createElement('div');art.className='dawn';art.setAttribute('aria-hidden','true');
 let lines='';
 for(let n=0;n<75;n++) lines+='<path d="M-40 '+(246+n*2)+' C142 '+(340-n*2)+' 352 '+(12+n*5)+' 670 '+(185+n*2)+'"/>';
 art.innerHTML='<svg viewBox="0 0 600 360" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="sun" x2="0" y2="1"><stop stop-color="#fffbd5"/><stop offset="1" stop-color="#ff8772"/></linearGradient></defs><circle cx="330" cy="157" r="111" fill="url(#sun)"/><g fill="none" stroke="#4249ae" stroke-width="1.3">'+lines+'</g></svg>';
 copy.append(art)
 }
 $(i?'#duo':'#lead').append(copy)
});
let kind='',lastKey='',subject='';
const topicBar=$('#topics');
if(topicBar){
 const opts=['',...new Set([...document.querySelectorAll('#voices article')].flatMap(c=>(c.dataset.subject||'').split(' · ')))];
 for(const label of opts){
  const b=document.createElement('button');b.textContent=label||'全部主题';
  b.setAttribute('aria-pressed',!label);
  b.onclick=()=>{subject=label;kind='';for(const t of topicBar.children)t.setAttribute('aria-pressed',b===t);filter('#voices')};
  topicBar.append(b)
 }
}


for(const card of document.querySelectorAll('main article,#front article')){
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
function matchesKind(card,type){
 if(type==='实战作者')return card.dataset.practice==='yes';
 return type==='重点作者'?card.dataset.priority==='yes':card.dataset.kind===type
}
function inGuide(card){
 const series=$('#series').value;
 if(series==='实战作者' ? card.dataset.series==='领域推荐' : series && series!==card.dataset.series)return false;
 return ['zone','topic'].every(k=>!$('#'+k).value || $('#'+k).value===card.dataset[k])
}
function filter(key){
 const q=$('#query').value.trim().toLowerCase();
 const home=key==='#all'&&!q;
 $('#front').hidden=onShelf||!home;
 if(key!==lastKey){kind='';lastKey=key}
 const bar=$('#types');bar.replaceChildren();
 bar.hidden=onShelf||home||key==='#creators'||key==='#all';
 if(!bar.hidden){
 const items=[...$(key).querySelectorAll('[data-kind]')].filter(c=>key!=='#voices'||!subject||(c.dataset.subject||'').includes(subject));
 for(const type of ['','实战作者','重点作者',...types,'专题选读']){
 const size=items.filter(x=>!type||matchesKind(x,type)).length;
 if(type&&!size)continue;
 const b=document.createElement('button');
 b.textContent=(type||'全部')+' '+size;b.setAttribute('aria-pressed',type===kind);
 b.onclick=()=>{kind=type;choose()};bar.append(b)
 }
 }
 $('#shelf').hidden=!onShelf;
 $('#query').hidden=onShelf;
 $('main').hidden=onShelf||home;
 let any=false;
 sections.forEach(s=>{
 const included=(key==='#all'&&s.id!=='knowledge'&&(!focused||s.id!=='voices'))||'#'+s.id===key;
 let matched=false;
 for(const c of s.querySelectorAll('article,#radar details')){
 c.hidden=(key==="#voices"&&!!subject&&!(c.dataset.subject||'').includes(subject))||(!!kind&&!matchesKind(c,kind))||(!!q&&!c.textContent.toLowerCase().includes(q)) ||
    (s.id==='creators' && key==='#creators' && !inGuide(c));
 if(!c.hidden)matched=true
 }
 const more=s.querySelector('.more');
 if(more){more.open=!!q||!!kind;more.hidden=(!!q||!!kind)&&!more.querySelector('article:not([hidden])')}
 for(const h of s.querySelectorAll('h3'))h.hidden=!!kind||!!q;
 s.hidden=!included||!!q&&!matched&&s.id!=='creators'&&s.id!=='voices';
 if(!s.hidden&&matched)any=true
 });
 const count=document.querySelectorAll('#creators article:not([hidden])').length;
 $('#guide-count').textContent=count?count+' 位':'没有符合条件的作者，试试其他筛选';
 statusLine.textContent=q&&!any&&!onShelf?'本栏目无匹配，试试切换到全部或换个关键词。':''
}
$('#query').oninput=()=>filter(lastKey);

for(const k of ['series','zone','topic'])$('#'+k).onchange=()=>filter(lastKey)
