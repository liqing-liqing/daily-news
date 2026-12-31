"""One primary topic per item. Keep dated reading suggestions out of the daily picks."""
from collections import defaultdict
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from html import escape
import json
from pathlib import Path
import re

from bs4 import BeautifulSoup

from issue_window import window

TOPICS = {
    'tech': '新技术', 'works': '新作品', 'education': '教育产品',
    'mind': '情绪产品', 'opc': '一人公司', 'product': '产品设计', 'ideas': '新点子'
}
SOURCES = {
    'khan': ('可汗学院', 'https://blog.khanacademy.org/feed/'),
    'duo': ('多邻国', 'https://blog.duolingo.com/rss/'),
    'learn': ('学习科学团队', 'https://www.learningscientists.org/blog?format=rss'),
    'practice': ('提取练习研究', 'https://www.retrievalpractice.org/strategies?format=rss'),
    'smashing': ('Smashing Magazine', 'https://www.smashingmagazine.com/feed/'),
    'codrops': ('Codrops', 'https://tympanus.net/codrops/feed/'),
    'hf': ('Hugging Face', 'https://huggingface.co/blog/feed.xml'),
    'openai': ('OpenAI', 'https://openai.com/news/rss.xml'),
    'githubnews': ('GitHub 更新', 'https://github.blog/changelog/feed/'),
    'hunt': ('Product Hunt', 'https://www.producthunt.com/feed')
}
PRIORITY=tuple(Path('priority.txt').read_text().splitlines())
SPECIAL = {
    'khan':'education','duo':'education','learn':'education','practice':'education',
    'smashing':'product','codrops':'works','hf':'tech','openai':'tech',
    'githubnews':'tech','hunt':'works'
}
NOISE=r'否认|指责|暗讽|口水战|水印|转发.{0,24}演示|业绩|股价|专利战|融资|裁员|爆料|传闻|疑似|优惠|领券|补贴|国补|跑分|预售|促销|抽奖|限时免费|广告投放|泄露|失窃|job opening|conference announced|sponsored|webinar|black friday|gift guide|year in review'
MATCH={
 'opc':r'一人公司|单人创业|独立开发者|独立创业|首批付费|独立产品|单人团队|独立开发|\b(?:indie hacker|solopreneur|solo (?:founder|entrepreneur)|open startup|bootstrapp(?:ing|ed)|solo business|one.person business|side project)\b',
 'mind':r'桌宠|焦虑|情绪|幸福感|心理健康|孤独|正念|冥想|陪伴|情感|心理干预|减压|心理产品|习惯养成|mental health|loneliness|emotional|mindfulness|well.being|stress relief|anxiety|micropractic|habits? ',
 'education':r'课件|讲解.{0,12}(物理|数学).{0,5}题|课程|学习工具|教学|课堂|学生|孩子|教育|复习|错题|练习|闪卡|家教|记忆训练|认知训练|\b(?:classroom|teaching|students?|tutor|edtech|study skills|learning science|retrieval practice|flashcards?|education|language learning)\b',
 'product':r'subscription changes|handwritten blogging|交互设计|产品设计|界面|可用性|设计系统|用户研究|引导流程|无障碍|原型|交互组件|动效|设计组件|设计面板|用户体验|付费墙|\b(?:design systems?|UX|UI|interaction design|interface|accessibility|onboarding|paywall|usability|prototyping|user research)\b',
 'ideas':r'构想|灵感|创意实验|概念验证|新玩法|重新想象|concept design|proof of concept|creative coding|reimagin|design experiment',
 'works':r'全片由.{1,25}制作|科研(?:全)?流程|做了|做出|写了|作品|实机|实测|试做|新建项目|演示|搭建|剪辑|工作流|可视化|动画|插件|短片|建模|创作|我用|工具箱|模拟器|\b(?:i built|i made|demo|visuali[sz]ation|interactive|animation|simulator|workflow|plugin|prototype)\b',
 'tech':r'开源|模型|智能体|技术|算法|多模态|编程|推理|生成|实时语音|渲染|语音识别|人工智能|大语言|API|Claude|Codex|LLM|GPT|Gemini|transformer|inference|agentic|machine learning'
}
DESIGN=r'桌宠|课件|讲解|产品|应用|功能|交互|设计|练习|用户|方法|训练|案例|方案|课程|工具|实验|研究|app\b|tool|design|intervention|experiment|practice|strategy|strategies|assessment|study|trial|implementation|research|habit|feedback'
EVIDENCE=r'fixing|sharing metrics|subscription changes|展示|实测|案例|演示|研究|实验|对比|开发|设计|支持|教程|方法|原型|开源|接入|新增|自制|做出|做了|搭建|上线|生成|工作流|发布|推出|实现|复刻|重置|building|built|demo|review|introducing|launch|in practice|how (to|we|i)|workflow|experiment|released?|case study|prototype|lessons|research|design'

def hits(pattern,text):
    return bool(re.search(pattern,text,re.I))

def route(title,body,origin):
    if hits(NOISE,title) or not title.strip():return None
    text=title+' '+body[:220]
    if origin in ('news','aihot') and hits('事件|曝光|传言|争议|遭封|放话|道歉|致歉|涉嫌',title):return None
    if origin=='news' and not (hits(MATCH['tech']+'|'+MATCH['product'],title) and hits(EVIDENCE,title)):return None
    if origin in ('khan','duo','learn','practice','education'):
        return 'education' if hits(DESIGN,title) and not hits(r'color words|vocabulary|coloring pages|how to say|guide to forks',title) else None
    if origin=='mind':
        return 'mind' if hits(MATCH['mind'],text) and hits(DESIGN,text) else None
    if origin=='product':
        if hits(MATCH['opc'],title):return 'opc'
        return 'product' if hits(DESIGN+'|product discovery|product management|design system|usability',title) else None
    if origin in SPECIAL:
        if origin=='hunt' and not hits(r'prototyp|workflow|design|animat|video|note.taking|education|creat(or|ive)|3D|visuali[sz]|learn|wellbeing',text):return None
        if origin in ('hf','openai','githubnews') and not hits(MATCH['tech']+'|release|training|model|coding|audio|video|image|developer|copilot',title):return None
        if origin=='smashing' and not hits(MATCH['product']+'|design|recommendation',title):return None
        return SPECIAL[origin]
    if origin=='voices' and hits(r'(cut|sav(?:e|ed|ing)) .{0,15}[$£€][0-9,.]+.{0,15}(?:costs|/yr|/mo)',title) and hits('server|hosting|infrastructure|cloud|AI models?',body):return 'opc'
    if origin=='voices' and hits(MATCH['opc'],body) and hits('订阅|付费|定价|获客|复盘|收入|revenue|pricing|sales|churn|monetiz|metrics|my startup',text):return 'opc'
    if origin=='show' and not hits('|'.join(MATCH.values())+r'|interactive|design|3d|creative|animation|workflow|modeler|learning|visual|educat|video editor|authoring|motion|storytelling',title):return None
    if origin=='voices' and hits('思考|启发|实验|尝试',body) and hits('展望|时代|想法|点子',title):return 'ideas'
    for key,pattern in MATCH.items():
        if hits(pattern,title):
            if key in ('mind','education') and not hits(DESIGN,text):continue
            return key
    if origin=='show':return 'works'
    if origin=='voices' and hits(EVIDENCE,text):
        for key in ('opc','mind','education','product','ideas','works','tech'):
            if hits(MATCH[key],body):return key
    return None


def clean(s):
    from html import unescape
    return ' '.join(unescape(re.sub('<[^>]+>',' ',s or '')).split())


def professional(now,data):
    for key,(name,_) in SOURCES.items():
        for item in data.get(key,[]):
            try:
                stamp=item.findtext('pubDate')
                dt=(parsedate_to_datetime(stamp) if stamp else datetime.fromisoformat(item.findtext('{*}published') or item.findtext('{*}updated'))).astimezone(now.tzinfo)
                if not timedelta(0)<=now-dt<window(now):continue
                link=item.findtext('link') or next((a.get('href') for a in item.findall('{*}link') if a.get('rel','alternate')=='alternate'),'')
                if not link.startswith('https://'):continue
                title=clean(item.findtext('{*}title'))
                body=clean(item.findtext('description') or item.findtext('{*}summary') or item.findtext('{*}content'))
                topic=route(title,body,key)
                if not topic:continue
                by=clean(item.findtext('{*}creator') or item.findtext('{*}author/{*}name'))
                via=by+' · '+name if by and by!=name else name
                yield dt,via,topic,link,title,body[:190]
            except (TypeError,AttributeError,ValueError):continue


def card(topic,by,when,url,title,body,score=8):
    return (f'<article data-topic-id="{topic}" data-value="{score}"><div><small>{escape(by)} · {escape(when)}</small>'
            f'<h4><a href="{escape(url)}">{escape(title)} ↗</a></h4><p>{escape(body)}</p></div></article>')


def highlights(now,data):
    rows=[]
    for stamp,by,topic,url,title,body in json.loads(Path('highlights.json').read_text()):
        dt=datetime.fromisoformat(stamp).astimezone(now.tzinfo)
        if timedelta(0)<=now-dt<window(now):
            rows.append(card(topic,by,dt.strftime('%m/%d %H:%M'),url,title,body,22))
    for day,by,topic,url,title,body in professional(now,data):
        rows.append(card(topic,by,day.strftime('%m/%d %H:%M'),url,title,body,9))
    return ''.join(rows)


def arrange(raw):
    soup=BeautifulSoup(raw,'html.parser')
    groups=defaultdict(list)
    resets=[a for a in soup.select('article') if a.select_one('h4 a[href*="x.com/thsottiaux/status/"]') and hits('重置',a.get_text())]
    for a in soup.select('article'):
        origin=a.find_parent('section')['id']
        title=a.h4.get_text(strip=True)
        body=a.p.get_text(strip=True) if a.p else ''
        if resets and a not in resets and hits('重置|限流|限额',title+body) and hits('OpenAI|Tibo|Codex|Astra',title+body):continue
        if a.small and a.small.get_text().split(' · ')[0] in PRIORITY:
            a['data-priority']='yes'
        topic=a.get('data-topic-id') or route(title,body,origin)
        if topic not in TOPICS:continue
        if origin=='voices' and a.get('data-priority') and not a.get('data-topic-id'):
            a['data-value']=str(max(6,int(a.get('data-value',0))))
        if a.get('data-subject'):
            a.select('small')[-1].decompose()
        if origin in ('news','aihot'):a['data-value']='4'
        groups[topic].append((int(a.get('data-value',0)),str(a)))
    for p in soup.select('#radar details p:has(br)'):
        if not p.a or not p.small:continue
        title=p.a.get_text(strip=True).removesuffix(' ↗')
        topic=route(title,'','show')
        if not topic:continue
        groups[topic].append((1,card(topic,'Show HN',p.small.get_text(strip=True),p.a['href'],title,'',1)))
    nav,feed=[],[]
    for topic,label in TOPICS.items():
        rows=[html for _,html in sorted(groups[topic],key=lambda t:-t[0])]
        nav.append(f'<a href="#{topic}">{label}</a>')
        note=f'{len(rows)} 条新内容' if rows else '专题选读'
        feed.append(f'<section id="{topic}" data-desk="{label}"><h2>{label} <small>{note}</small></h2>'+''.join(rows)+'</section>')
    return ''.join(feed),''.join(nav),sum(map(len,groups.values()))


def reading(feed,day):
    for topic,stamp,by,url,title,body in json.loads(Path('reference.json').read_text()):
        if stamp>day or escape(url) in feed:continue
        section=f'<section id="{topic}" '
        start=feed.find(section)
        if start<0:continue
        end=feed.index('</section>',start)
        row=card(topic,'专题选读 · '+by,stamp,url,title,body,0).replace('<article ','<article data-reference="true" ')
        feed=feed[:end]+row+feed[end:]
    return feed
