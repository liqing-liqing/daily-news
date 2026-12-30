"""Public post links, grouped by author. No copied videos or inferred quotations."""
from collections import defaultdict
from datetime import timedelta
from email.utils import parsedate_to_datetime
from html import escape, unescape
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

BOARD = 'https://muchensu77-create.github.io/hotspot-tracker/'
from monitor import handles,names
# Public author and studio accounts with hands-on production examples.
EXTRA={'aiwarts':'卡尔的AI沃茨','indigox':'indigo','krea_ai':'Krea AI','meshyai':'Meshy',
       'lumalabsai':'Luma AI','pixverse':'PixVerse','elevenlabs':'ElevenLabs','openaidevs':'OpenAI Developers'}
ACCOUNTS={**EXTRA,**handles}
PEOPLE=set(ACCOUNTS)
PLATFORMS = {'x.com':'X','twitter.com':'X','bilibili.com':'B 站','b23.tv':'B 站',
             'xiaohongshu.com':'小红书','xhslink.com':'小红书','douyin.com':'抖音',
             'youtube.com':'YouTube','mp.weixin.qq.com':'公众号'}
TOPICS = re.compile(r'AI|大模型|人工智能|编程|产品设计|机器人|开源|智能体|软件|工作流|交互|心理|情绪|焦虑|孤独|陪伴|专注|学习|作文|课堂|教学|教育|习惯|记忆|创意|动画|自制|教程|Claude|ChatGPT',re.I)
VIDEOS = re.compile(r'<a href="(https://www\.(?:bilibili\.com/video/BV[\w]+|douyin\.com/video/\d+))"[^>]*>\s*<b>[^<]*</b>\s*<span>([^<]+)</span>\s*<em>([^<]+)</em>',re.I)

def text(s):
    return ' '.join(unescape(re.sub('<[^>]*>',' ',s)).split())

def board_posts(now,sample):
    if sample:
        file=Path('/tmp/bilidocs')
        if not file.exists(): return
        page=file.read_text()
        stamp=now
    else:
        try:
            response=subprocess.check_output(['curl','-fsS','--compressed','--max-time','15','--max-filesize','2000000','-i',BOARD])
            header,_,page=response.decode().partition('<')
            modified=re.search(r'(?im)^last-modified: (.+)',header)
            if not modified: return
            stamp=parsedate_to_datetime(modified[1]).astimezone(now.tzinfo)
        except (OSError,subprocess.CalledProcessError,ValueError,TypeError):
            return
    if (now-stamp).days>7: return
    for url,raw,meta in VIDEOS.findall(page):
        parts=unescape(meta).split('　')
        if len(parts)!=3: continue
        author,md,likes=parts
        title=text(raw)
        if not TOPICS.search(title+' '+author) or author in ('人民日报','央视新闻','央视网'): continue
        try:
            month,day=map(int,md.split('-'))
            date=stamp.replace(month=month,day=day).date()
            if date>stamp.date(): date=date.replace(year=date.year-1)
        except ValueError: continue
        if not 0<=(now.date()-date).days<=1: continue
        title=re.sub(r' [一-龥]$', '…', title)
        platform='B 站' if 'bilibili.com/' in url else '抖音'
        yield date,author,platform,url,title,'',BOARD,'热点看板 · '+likes

def _posts(now,items):
    for item in items:
        desc=item.findtext('description','')
        match=re.search(r'href="(https://[^"]+)">阅读原文',desc)
        by=re.search(r'\(([^()]+)\)',item.findtext('author',''))
        origin=item.findtext('link','')
        if not match or not by or not origin.startswith('https://aihot.news/items/'): continue
        link=unescape(match[1])
        try:
            u=urlsplit(link)
            date=parsedate_to_datetime(item.findtext('pubDate')).astimezone(now.tzinfo)
        except (ValueError,TypeError): continue
        if not timedelta(0)<=now-date<timedelta(hours=24): continue
        platform=next((v for h,v in PLATFORMS.items() if u.hostname==h or (u.hostname or '').endswith('.'+h)),None)
        if not platform or u.username or '/search' in u.path: continue
        author=by[1]
        if platform=='X':
            handle=re.fullmatch(r'/(\w+)/status/\d+/?',u.path)
            if not handle or handle[1].lower() not in PEOPLE: continue
            author=ACCOUNTS[handle[1].lower()]
        if platform=='公众号':
            author=author.removeprefix('公众号：')
            if author not in ('数字生命卡兹克','歸藏','宝玉','刘小排','少楠','张小珺','晚点张小珺','卡尔的AI沃茨'): continue
        if author=='晚点张小珺':author='张小珺'
        if author.casefold() not in names and author not in EXTRA.values():continue
        title=text(item.findtext('title',''))
        if not title: continue
        summary=text(desc.split('</p>')[0])
        yield date,author,platform,link,title,summary[:160]+('…' if len(summary)>160 else ''),origin,'AIHOT 收录'

def direct(now):
    import json
    from bs4 import BeautifulSoup
    def get(url):
        return subprocess.check_output(['curl','-fsSL','--compressed','--max-time','8','--max-filesize','4000000',url],stderr=subprocess.DEVNULL)
    from datetime import datetime
    yield from red_notes(now,get)
    for mid,expected in [('163637592','老师好我叫何同学'),('313468110','数字生命卡兹克')]:
        try:
            obj=json.loads(get('https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/space?host_mid='+mid))
            for item in obj['data']['items']:
                modules=item['modules']
                by=modules['module_author']
                if str(by['mid'])!=mid or by['name']!=expected or item['type']!='DYNAMIC_TYPE_AV':continue
                dt=datetime.fromtimestamp(by['pub_ts'],now.tzinfo)
                if not timedelta(0)<=now-dt<timedelta(hours=24):continue
                work=modules['module_dynamic']['major']['archive']
                if not re.fullmatch(r'BV\w+',work['bvid']):continue
                url='https://www.bilibili.com/video/'+work['bvid']
                yield dt.date(),by['name'],'B 站',url,work['title'],work.get('desc','')[:160],url,'原作'
        except (ValueError,KeyError,TypeError,subprocess.CalledProcessError):break
    for user in ('thsottiaux','karpathy','sama','emollick','simonw'):
        try:
            page=get('https://syndication.twitter.com/srv/timeline-profile/screen-name/'+user)
            data=json.loads(BeautifulSoup(page,'html.parser').find(id='__NEXT_DATA__').string)
            for row in data['props']['pageProps']['timeline']['entries']:
                post=row['content'].get('tweet')
                if not post or post['user']['screen_name'].lower()!=user or post.get('retweeted_status'):continue
                dt=parsedate_to_datetime(post['created_at']).astimezone(now.tzinfo)
                if not timedelta(0)<=now-dt<timedelta(hours=24) or not post['id_str'].isdigit():continue
                url='https://x.com/'+user+'/status/'+post['id_str']
                title=re.sub(r'https?://\S+','',post['full_text']).strip().splitlines()[0]
                yield dt.date(),handles[user],'X',url,title[:100],post['full_text'][len(title[:100]):][:160],url,'原帖'
        except subprocess.CalledProcessError:
            print('X 公开时间线不可用')
            break
        except (ValueError,IndexError,KeyError,TypeError,AttributeError):continue


def red_notes(now,get):
    """Only use dated notes with public permalinks on the linked author page."""
    from datetime import datetime
    import json
    uid='62c98736000000001501e075'
    page='https://www.xiaohongshu.com/user/profile/'+uid
    try:
        raw=get(page).decode()
        match=re.search(r'window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*;?\s*</script>',raw,re.S)
        if not match:return
        state=json.loads(re.sub(r'(:\s*)undefined(?=\s*[,}])',r'\1null',match[1]))
        user=state['user']
        if user['userPageData']['basicInfo']['nickname']!='数字生命卡兹克':return
        for row in user['notes'][0]:
            card=row.get('noteCard') or {}
            key=card.get('noteId') or row.get('id','')
            if not re.fullmatch('[a-f0-9]{24}',key) or not card.get('time'):continue
            if card.get('user',{}).get('userId')!=uid:continue
            stamp=datetime.fromtimestamp(int(card['time'])/1000,now.tzinfo)
            title=card.get('displayTitle') or card.get('title')
            if title and timedelta(0)<=now-stamp<timedelta(hours=24):
                yield stamp.date(),'数字生命卡兹克','小红书','https://www.xiaohongshu.com/explore/'+key,title,'',page,'作者主页'
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,OverflowError,OSError,subprocess.CalledProcessError):
        return

def feed_posts(now,items):
    # Numbered tutorial steps and the full tutorial can arrive in different feeds.
    unique={}
    for post in _posts(now,items):
        unique.setdefault(post[3],post)
    rows=list(unique.values())
    guides=defaultdict(list)
    for dt,author,platform,url,title,body,source,credit in rows:
        if platform=='X' and re.search('完整教程|完整流程|full tutorial',title,re.I):
            guides[author].append(dt)
    for dt,author,platform,url,title,body,source,credit in rows:
        if platform=='X' and re.match(r'^\d{1,2}[.、]\s+',body) and any(
                abs(dt-guide)<timedelta(minutes=90) for guide in guides[author]):
            continue
        yield dt.date(),author,platform,url,title,body,source,credit
