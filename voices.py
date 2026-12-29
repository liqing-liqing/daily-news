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
PEOPLE = set('''karpathy AndrewYNg drfeifei sama demishassabis simonw emollick
anniemurphypaul AdamMGrant bjfogg nireyal lennysan shreyas levelsio thsottiaux
gdb bcherny addyosmani Khazix0918 rohanpaul_ai mustafasuleyman poteto DashHuang
elonmusk swyx fchollet ylecun AravSrinivas adocomplete'''.lower().split())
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
        if not 0<=(now.date()-date).days<7: continue
        count=re.fullmatch(r'(\d+(?:\.\d+)?)\s*(万?)赞',likes)
        if not count or float(count[1])*(10000 if count[2] else 1)<1000: continue
        title=re.sub(r' [一-龥]$', '…', title)
        platform='B 站' if 'bilibili.com/' in url else '抖音'
        yield date,author,platform,url,title,'',BOARD,'热点看板 · '+likes

def feed_posts(now,items):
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
        if not timedelta(0)<=now-date<timedelta(days=7): continue
        platform=next((v for h,v in PLATFORMS.items() if u.hostname==h or (u.hostname or '').endswith('.'+h)),None)
        if not platform or u.username or '/search' in u.path: continue
        author=by[1]
        if platform=='X':
            handle=re.fullmatch(r'/(\w+)/status/\d+/?',u.path)
            if not handle or handle[1].lower() not in PEOPLE: continue
            if handle[1].lower()=='khazix0918': author='数字生命卡兹克'
        if platform=='公众号':
            author=author.removeprefix('公众号：')
            if author not in ('数字生命卡兹克','歸藏','宝玉','刘小排','少楠','张小珺','晚点张小珺'): continue
        title=text(item.findtext('title',''))
        if not title: continue
        summary=text(desc.split('</p>')[0])
        yield date.date(),author,platform,link,title,summary[:160]+('…' if len(summary)>160 else ''),origin,'AIHOT 收录'

def render(now,sample,items):
    groups=defaultdict(list)
    used=set()
    counts=defaultdict(int)
    posts=[*board_posts(now,sample),*feed_posts(now,items)]
    for date,author,platform,url,title,summary,source,credit in sorted(posts,key=lambda p:p[0],reverse=True):
        if url in used: continue
        used.add(url)
        counts[platform]+=1
        body=f'<p>{escape(summary)}</p>' if summary else ''
        groups[author].append(
            f'<div class="post"><small>{escape(platform)} · {date:%m/%d} · <a href="{escape(source)}">{escape(credit)}</a></small>'
            f'<h4><a href="{escape(url)}">{escape(title)} ↗</a></h4>{body}</div>')
    cards=[]
    for author,posts in groups.items():
        other=''
        if len(posts)>1:
            other=f'<details><summary>同一作者另外 {len(posts)-1} 条</summary>{"".join(posts[1:])}</details>'
        cards.append(f'<article><div><b>{escape(author)}</b>{posts[0]}{other}</div></article>')
    print('名人说',dict(counts))
    body=''.join(cards) or '<p>暂无可核实的新内容</p>'
    return f'<section id="voices"><h2>名人说 <small>{len(groups)} 位作者 · {len(used)} 条</small></h2>{body}</section>'
