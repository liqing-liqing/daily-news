from issue_window import window
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta
from email.utils import parsedate_to_datetime
from html import escape,unescape
from pathlib import Path
import re,subprocess,xml.etree.ElementTree as ET

def roster(lines):
    names,handles,fields={},{},{}
    field=None
    for line in lines:
        line=line.strip()
        if not line:continue
        if line.startswith('#'):
            field=line[1:].strip()
            fields.setdefault(field,set())
            continue
        person,_,account=line.partition('|')
        person=person.strip()
        key=person.casefold()
        account=account.strip().lstrip('@').casefold()
        canonical=handles.get(account) or names.get(key,person)
        if key in names and names[key]!=canonical:
            raise ValueError(f'Conflicting identities for {person}')
        names[key]=canonical
        if account:handles[account]=canonical
        fields[field].add(canonical)
    return names,handles,fields

names,handles,fields=roster(Path('people.txt').read_text().splitlines())
if len(fields)!=9 or any(len(group)!=50 for group in fields.values()):
    raise ValueError('Expected 50 distinct creators per field')
from focus import PRIORITY
from practice import AUTHORS
sources=dict(line.split('|') for line in Path('subscriptions.txt').read_text().splitlines())
assert set(sources)<=set(names.values())|AUTHORS
assert set(PRIORITY)<=set(names.values())
sources=dict(sorted(sources.items(),key=lambda item:item[0] not in PRIORITY))
rules={
'AI 技术':r'Codex|模型|推理|训练|大语言|神经网络|\b(LLMs?|models?|inference|pretraining|transformers?|reasoning|benchmark)\b',
'AI 创作':r'剪辑|分镜|像素画|漫剧|影片|调色|建模|视频|生图|图像|创作|动效|动画|video generat|image|generative art|animation|diffusion|midjourney',
'独立开发':r'变现|收入|订阅|创业|独立开发|付费|定价|startup|founder|indie|bootstrap|revenue|pricing|monetiz|subscription',
'产品体验':r'产品|用户|设计|体验|prototyp|增长|交互|留存|product|customer|growth|interface|design|\bux\b|onboarding|retention',
'教育学习':r'课件|物理题|教学|教育|学习|练习|课堂|老师|学生|teach|educat|students?|classroom|curriculum|tutor|(?<!machine )(?<!deep )learning|pedagogy',
'心理情绪':r'桌宠|心理|情绪|焦虑|压力|习惯|睡眠|注意力|陪伴|anxiety|emotion|mental health|stress|sleep|motivation|attention|habit|psycholog',
'知识工具':r'记忆|笔记|知识|文档|阅读|检索|knowledge|memory|notes?\b|reading|documents?|retrieval|notebook',
'AI 编程':r'编程|代码|开发工具|智能体|\bcode(?:x)?\b|coding|developer|agent|programming|cursor|copilot|github',
'创意交互':r'实机演示|插件预览|渲染|互动|三维|可视化|sparkline|游戏|3d|game|shader|webgl|blender|three\.js|interactive|visualization|rendering'
}
def classify(title,body):
    return [k for k,r in rules.items() if re.search(r,title+' '+body,re.I)]


def value(title,body):
    text=title+' '+body
    if re.search(r'^(RT @|转发微博|转发：)|限时优惠|领券|优惠码|抽奖|招聘|career.launch|open jobs|带货|sponsored|discount code|we.re hiring',text,re.I):return 0
    signals=[
        r'subscription changes|sharing metrics|my startup for a (?:day|week|month)|cut(?:ting)? .{0,15}[$£€][0-9,.]+.{0,15}costs|安全优先级|缓存预热|剪辑点|镜头连续性|分镜表|导入.{0,20}会话|实测|对比测试|复现|实验|访谈|留存率|付费率|用户反馈|benchmark|experiment|case study|interviewed|user research',
        r'fixing and improving|手搓.{0,10}课件|讲解.{0,12}(物理|数学).{0,5}题|手把手|工作流|教程|插件预览|开发日志|我写了|配置实践|我的用法|完整步骤|实现|搭建|新建项目|原型|人工选片|练习方式|自适应训练|收到预订|开源|源码|演示|制作|how (to|I|we)|built|workflow|demo\b|open.source|prototype|tutorial',
        r'新增|支持了|新功能|推出|发布|升级|上线|生成|自动化|released?|introducing|launch|now supports|generat|automat',
        r'教育|情绪|心理|学习|记忆|知识|笔记|teaching|learning|emotion|memory|notes\b'
    ]
    hits=[bool(re.search(r,text,re.I)) for r in signals]
    if not any(hits[:3]):return 0
    return sum(w for w,h in zip((6,7,3,3),hits) if h)

def read(pair,sample):
    name,url=pair
    try:
        data=Path('/tmp/creator-'+name).read_bytes() if sample else subprocess.check_output(['curl','-fsSL','--compressed','--max-filesize','10000000','--max-time','12',url],stderr=subprocess.DEVNULL)
        root=ET.fromstring(data)
        return root.findall('channel/item') or root.findall('{*}entry')
    except (OSError,subprocess.CalledProcessError,ET.ParseError):return []

def clean(s):
    return ' '.join(unescape(re.sub('<[^>]+>',' ',s or '')).split())

def matches_byline(name,item):
    # Shared publications can carry another writer's work.
    patterns={'Jeremy Howard':r'\bJeremy Howard\b','Paul Kirschner':r'\bPaul (?:A\.? )?Kirschner\b'}
    if name not in patterns:return True
    by=item.findtext('{*}creator') or item.findtext('{*}author/{*}name') or item.findtext('author') or ''
    return bool(re.search(patterns[name],by,re.I))

def posts(now,sample,data):
    with ThreadPoolExecutor(7) as pool:
        fetched=dict(zip(sources,pool.map(lambda pair:read(pair,sample),sources.items())))
    entries=[]
    for n,items in fetched.items():
        for i in items:
            if matches_byline(n,i):entries.append((n,i,'YouTube' if 'youtube.com' in sources[n] else '作者专栏'))
    for items in data.values():
        for i in items:
            for tag in ('{*}creator','author'):
                by=clean(i.findtext(tag)).casefold()
                if by in names:entries.append((names[by],i,'公开署名'))
    found=[]
    for n,i,via in entries:
        try:
            stamp=i.findtext('pubDate')
            if stamp and n=='Ben · Tiny Projects' and ':' not in stamp:
                # Date-only RSS. Preserve the publisher's calendar day without inventing a time.
                day=datetime.strptime(stamp,'%a, %d %b %Y').date()
                if not (now-window(now)).date()<=day<=now.date():continue
            else:
                date=(parsedate_to_datetime(stamp) if stamp else datetime.fromisoformat(i.findtext('{*}published') or i.findtext('{*}updated'))).astimezone(now.tzinfo)
                if not timedelta(0)<=now-date<window(now):continue
                day=date
            url=i.findtext('link') or next((l.get('href') for l in i.findall('{*}link') if l.get('rel','alternate')=='alternate'),'')
            if not url.startswith('https://'):continue
            title=clean(i.findtext('{*}title'))
            body=clean(i.findtext('description') or i.findtext('{*}summary') or i.findtext('{*}content'))
            if not title:continue
            found.append((day,n,via,url,title,body[:160],url,'原文'))
        except (ValueError,TypeError,AttributeError):continue
    return found,{n for n,v in fetched.items() if v}

def build(now,sample,data,social):
    items,working=posts(now,sample,data)
    import json
    for stamp,author,platform,url,title,body in json.loads(Path("spotlights.json").read_text()):
        dt=datetime.fromisoformat(stamp).astimezone(now.tzinfo)
        if timedelta(0)<=now-dt<window(now):
            items.append((dt,author,platform,url,title,body,url,"原帖"))
    if not sample:items.extend(projects(now))
    used=set()
    authors=set()
    cards=[]
    crossposts=defaultdict(list)
    for date,author,platform,url,title,body,source,credit in sorted(items+list(social),key=lambda x:(value(x[4],x[5]),x[0].isoformat()),reverse=True):
        score=value(title,body)
        tags=classify(title,body)
        if not score and (author in PRIORITY or re.search(r'独立开发|一人公司|bootstrapp|solopreneur|solo founder',title+' '+body,re.I)):
            from focus import route
            if not re.search('抽奖|转发微博|限时优惠|招聘|^RT @|sponsored',title+' '+body,re.I) and route(title,body,'voices') and re.search('观点|复盘|反思|原因|建议|思考|重置|用量|限额|体验设计|付费|收入|获客|续订|lessons|why |learned|trade.off|pricing|limits?|reset|revenue|sales|churn',title,re.I):
                score=6
        if not score or url in used:continue
        practical=author in AUTHORS
        if practical and re.search('实测|演示|教程|手把手|开源|交互|课件|讲解|工作流|how (?:to|I)|prototype|demo|workflow',title+' '+body,re.I):
            score+=3
        if not tags:tags=['作者观点']
        # Compare the distinctive tool names of cross-platform writeups.
        tools=set(re.findall(r'[a-z][a-z0-9]{3,}',(title+' '+body).lower()))
        if any(other!=platform and len(tools & old)>=3 and
               len(tools & old)>=0.65*min(len(tools),len(old))
               for other,old in crossposts[author]):continue
        crossposts[author].append((platform,tools))
        used.add(url)
        authors.add(author)
        badge=' · '.join(tags)
        ref=f'<a href="{escape(source)}">{escape(credit)}</a>' if source!=url else ''
        priority=' data-priority="yes"' if author in PRIORITY else ''
        if practical:priority+=' data-practice="yes"'
        when=date.strftime('%m/%d %H:%M' if isinstance(date,datetime) else '%m/%d')
        cards.append(f'<article{priority} data-value="{score}" data-subject="{badge}"><div><small>{escape(author)} · {escape(platform)} · {when} {ref}</small><h4><a href="{escape(url)}">{escape(title)} ↗</a></h4><p>{escape(body)}</p><small>{badge}</small></div></article>')
    print('创作者动态',len(working),len(authors),len(cards))
    return f'<section id="voices"><h2>创作者动态 <small>{len(authors)} 位作者 · {len(cards)} 条</small></h2><div id="topics"></div>'+''.join(cards)+" </section>"

github=dict(line.split('|') for line in Path('github-authors.txt').read_text().splitlines())
assert set(github.values())<=set(names.values())

def projects(now):
    import json,os
    def fetch(login):
        try:
            endpoint=f'/users/{login}/repos?type=owner&sort=created&per_page=10'
            cmd=['curl','-fsS','--max-time','10','https://api.github.com'+endpoint]
            if os.environ.get('GH_TOKEN'):
                cmd=['gh','api','--hostname','github.com',endpoint]
            raw=subprocess.check_output(cmd,timeout=15,stderr=subprocess.DEVNULL)
            rows=json.loads(raw)
            out=[]
            for row in rows:
                if row.get('private',True) or row['fork'] or row['owner']['login'].lower()!=login or not row['description']:continue
                when=datetime.fromisoformat(row['created_at']).astimezone(now.tzinfo)
                if not timedelta(0)<=now-when<window(now):continue
                url=row['html_url']
                if not url.lower().startswith('https://github.com/'+login+'/'):continue
                out.append((when,github[login],'GitHub',url,'新建项目 · '+row['name'],row['description'][:240],url,'项目'))
            return out
        except (subprocess.CalledProcessError,ValueError,KeyError,TypeError):return None
    with ThreadPoolExecutor(3) as pool:
        groups=list(pool.map(fetch,github))
    print('GitHub 可读',sum(g is not None for g in groups),'/',len(groups))
    return [x for group in groups if group for x in group]
