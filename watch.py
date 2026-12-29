import re,html,subprocess,xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path
from datetime import timedelta

def observation(now, sample):
    topics=[
        ('情绪陪伴',r'emotion|loneliness|companion|mood|friendship|empathy|grief'),
        ('学习行为',r'learn(ing)?|education|student|tutor|flashcard|classroom|literacy|study habit'),
        ('心理与习惯',r'focus|attention|habit|stress|anxiety|mindful|meditat|sleep|motivation|mental health|health app|screen time|procrastinat')]
    result=['<section id="watch"><h2>产品观察</h2><p>先看人的行为，再看产品怎么回应。以下案例与每日新闻分开计数。</p>']
    for key,url,name,case in [
        ('psychology.xml','https://www.sciencedaily.com/rss/mind_brain/psychology.xml','行为研究 · ScienceDaily 报道',
        '<b>更能察觉错误，就会少犯错吗？</b><p>据报道，20 分钟冥想后，与识别错误有关的脑活动增强了。这个指标不能直接说明日常出错次数减少。设计学习工具时，可以分别记录学生是否发现错题，以及下一次能否独立答对。</p><a href="https://www.sciencedaily.com/releases/2026/12/261221234333.htm">查看研究报道 ↗</a>'),
        ('show','https://hnrss.org/show?count=100','新品方案 · Show HN 自述',
        '<b>养一只像素宠物，会让人更愿意运动吗？</b><p>Helio Hub 是一款在手机本地处理数据的健康应用，用像素宠物的成长呈现进展。判断这种设计有没有用，可以看几周后用户的活动量有没有增加。仅凭打开次数无法得出结论。</p><a href="https://news.ycombinator.com/item?id=51103008">查看产品发布帖 ↗</a>')]:
        result.append(f'<h3>{name}</h3><article>案例 · {case}</article>')
        rows=[]
        try:
            data=Path('/tmp/'+key+'.rss').read_bytes() if sample else subprocess.check_output(['curl','-fsSL','--max-time','20','--retry','1',url])
            for item in ET.fromstring(data).findall('./channel/item'):
                title=item.findtext('title','').removeprefix('Show HN: ')
                link=item.findtext('comments') if key=='show' else item.findtext('link')
                if not link or not link.startswith(('https://news.ycombinator.com/item?', 'https://www.sciencedaily.com/')) or link.endswith(('51103008','261221234333.htm')): continue
                tag=next((t for t,r in topics if re.search(r,title,re.I)),None)
                if not tag or re.search('machine learning|deep learning',title,re.I): continue
                date=parsedate_to_datetime(item.findtext('pubDate')).astimezone(now.tzinfo)
                if not timedelta(0)<=now-date<timedelta(days=30): continue
                rows.append(f'<p><small>{date:%m.%d} · {tag}</small><br><a href="{html.escape(link)}">{html.escape(title)} ↗</a></p>')
                if len(rows)==20: break
        except (OSError,subprocess.CalledProcessError,ET.ParseError,ValueError,TypeError) as error:
            print(error)
        result.append(f'<details><summary>近 30 天英文线索 · {len(rows)} 条</summary>'+(''.join(rows) or '本期暂无匹配内容')+'</details>')
    return ''.join(result)+'</section>'
