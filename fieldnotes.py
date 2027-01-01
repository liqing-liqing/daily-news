"""Public first-hand posts and specialist feeds. Keep the publication date and byline."""
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
import json
import re
import subprocess
from urllib.parse import urlsplit, urlencode

from bs4 import BeautifulSoup
import focus
from fresh import excluded

SOURCES = {
    'v2create': ('V2EX', 'https://www.v2ex.com/feed/create.xml'),
    'uxcollective': ('UX Collective', 'https://uxdesign.cc/feed'),
    'wos': ('人人都是产品经理', 'https://www.woshipm.com/feed'),
    'founder': ('创业者访谈', 'https://www.startupsfortherestofus.com/feed'),
    'growth': ('Growth Unhinged', 'https://www.growthunhinged.com/feed'),
    'baymard': ('Baymard', 'https://baymard.com/blog/feed.xml'),
    'plausible': ('Plausible', 'https://plausible.io/blog/feed.xml'),
    'behavior': ('行为科学家', 'https://behavioralscientist.org/feed/'),
}
BLOCKED = re.compile(r'小红书|xiaohongshu|xhslink|rednote\.com', re.I)
EXCLUDE = re.compile(r'邀请码|求互助|返利|薅羊毛|抽奖|优惠码|限时特价|加群|sponsored|giveaway', re.I)
BUSINESS = re.compile(r'获客|试用转化|首批用户|首位客户|付费订阅|自然流量|自然访问|月营收|月流水|付费人数|付费率|每月经常性收入|定价|买断|续费|试用转|付费用户|付费功能|付费客户|退款|首单|客户流失|订阅收入|每月收入|pricing|purchased for [$€£]\d|paying customers?|first (?:customer|sale)|revenue|churn|upsell|acquisition|conversions?|monetiz', re.I)
DESIGN = re.compile(r'交互|设计|体验|表单|用户调研|导航|UX\b|usability|onboarding|design|accessibility|checkout', re.I)
PRODUCT = re.compile(r'学习|情绪|写作|英语|复习|练字|习惯|知识库|笔记|转写|背单词|记忆|专注|提醒|打卡|反馈|焦虑|屏幕时间|识别|无障碍|可视化|flashcard|learn(ing)?|habits?|attention|mindfulness|journaling|transcrib|note.taking|visualiz|friction', re.I)


def excerpt(raw):
    soup=BeautifulSoup(raw, 'html.parser')
    for tag in soup.select('script,style,pre,code,img'):
        tag.decompose()
    parts=re.split(r'Comments URL:|Article URL:|Continue reading on |The post .+? appeared first',soup.get_text(' ',strip=True))
    text=' '.join(re.sub(r'https?://\S+', '', parts[0]).split())
    if len(text)<=230:return text
    # Launch posts often put the price or the failed sales experiment at the end.
    signal=BUSINESS.search(text)
    if signal and signal.end()>215:
        start=max(text.rfind(mark,0,signal.start()) for mark in ('。','！','？','. ','! ','? '))+1
        if signal.start()-start<=100:
            text=text[start:].lstrip()
            if len(text)<=230:return text
    end=max(text.rfind(mark,0,230) for mark in ('。','！','？','. ','! ','? '))
    return text[:end+1] if end>=80 else text[:225].rstrip()+'…'


def parse(item, key, now):
    raw=item.findtext('pubDate')
    dt=parsedate_to_datetime(raw) if raw else datetime.fromisoformat(item.findtext('{*}published') or item.findtext('{*}updated'))
    if not dt.tzinfo:return
    dt=dt.astimezone(now.tzinfo)
    if not timedelta(0)<=now-dt<timedelta(days=7):return
    url=item.findtext('link') or next((a.get('href') for a in item.findall('{*}link') if a.get('rel','alternate')=='alternate'),'')
    title=focus.clean(item.findtext('{*}title')).removeprefix('Show HN: ')
    name=focus.clean(item.findtext('{*}creator') or item.findtext('{*}author/{*}name') or item.findtext('author'))
    raw=item.findtext('{*}encoded') or item.findtext('{*}content') or item.findtext('description') or item.findtext('{*}summary') or ''
    if key=='show':
        url=item.findtext('comments','')
        if not re.fullmatch(r'https://news\.ycombinator\.com/item\?id=\d+',url):return
    if key=='v2create':url=url.split('#')[0]
    if key=='uxcollective':url=url.split('?source=rss')[0]
    if not url.startswith('https://') or not urlsplit(url).hostname or excluded(url):return
    if not title or BLOCKED.search(title+raw+name+url) or EXCLUDE.search(title+raw+name) or re.search(focus.NOISE,title,re.I):return
    body=excerpt(raw)
    if len(body)<32 or body==title:return
    if key in ('show','v2create') and not name:return
    text=title+' '+body
    if BUSINESS.search(text):topic='opc'
    elif key=='behavior':topic='mind'
    elif key in ('uxcollective','baymard') or (DESIGN.search(title) and not re.search("性能设计|架构设计",title)):topic='product'
    elif PRODUCT.search(text):topic=focus.route(title,body,'voices') or 'works'
    else:return
    via='Show HN' if key=='show' else SOURCES[key][0]
    by=name+' · '+via if name and name!=via else via
    return focus.card(topic,by,dt.strftime('%Y-%m-%d %H:%M'),url,title,body)


def candidates(now,data):
    cards=[]
    for key in (*SOURCES,'show'):
        for item in data.get(key,[]):
            try:
                card=parse(item,key,now)
                if card:cards.append(card)
            except (ValueError,TypeError,AttributeError,OverflowError):
                continue
    return ''.join(cards)


# Public HN search is used for discovery only. Always check the actual comment.
CUSTOMERS = re.compile(r"\b(?:my|our|we (?:got|lost|had|have|found)|I (?:got|lost|had|have|found)|the first)\s+(?:first\s+)?(?:(?:[0-9,]+|one|two|three|four|five|ten|few)\s+)?paying (?:customers?|users?)\b",re.I)
CONTEXT = re.compile(r"\b(?:I|we|my|our)\b",re.I)
SALES = re.compile(r"\b(?:built|launched|started|sales|marketing|churn|charged?|shutting|pricing|lost|referrals?|willing|paywall|conversions?|grew|trial|onboarding|acquired|subscriptions?)\b",re.I)


def fetch_json(url):
    return json.loads(subprocess.check_output(['curl','-fsSL','--compressed','--max-time','8','--max-filesize','2000000',url]))


def customer_reports(now,fetch=fetch_json):
    seen=set()
    start=int((now-timedelta(days=7)).timestamp())
    errors=(ValueError,TypeError,KeyError,OverflowError,AttributeError,OSError,subprocess.SubprocessError)
    for query in ('paying customers','paying users'):
        params=urlencode(dict(tags='comment',query=query,numericFilters=f'created_at_i>{start}',hitsPerPage=60))
        try:
            hits=fetch('https://hn.algolia.com/api/v1/search_by_date?'+params)['hits']
        except errors:
            print('HN 客户经验检索失败',query)
            continue
        for hit in hits or []:
            try:
                ident=hit['objectID']
                if ident in seen or not re.fullmatch('[0-9]+',ident):continue
                seen.add(ident)
                brief=hit['comment_text']
                if BLOCKED.search(brief) or not CUSTOMERS.search(brief) or not SALES.search(brief):continue
                post=fetch(f'https://hacker-news.firebaseio.com/v0/item/{ident}.json')
                if (not post or post.get('dead') or post.get('deleted') or post['type']!='comment'
                    or str(post['id'])!=ident or post['by']!=hit['author']):continue
                date=datetime.fromtimestamp(post['time'],now.tzinfo)
                if not timedelta(0)<=now-date<timedelta(days=7):continue
                raw=post['text']
                if BLOCKED.search(raw) or EXCLUDE.search(raw):continue
                paragraphs=[focus.clean(p) for p in re.split('<p>',raw)]
                part=next((p for p in paragraphs if CUSTOMERS.search(p) and CONTEXT.search(p) and SALES.search(p)),None)
                if not part or '@' in part or 'http' in part or len(part)>445 or len(part)<75:continue
                by=post['by']
                url=f'https://news.ycombinator.com/item?id={ident}'
                yield focus.card('opc',by+' · Hacker News · 本人回复',date.strftime('%Y-%m-%d %H:%M'),
                                 url,by+' 谈自己的付费用户',part)
            except errors:
                print('HN 原帖未能核实')
