from datetime import datetime,timezone,timedelta
from email.utils import parsedate_to_datetime
from html import escape
from pathlib import Path
import subprocess,sys,xml.etree.ElementTree as ET
tz=timezone(timedelta(hours=8))
import re,html
now=datetime.now(tz)
sections=[]
nav=[]
seen=set()
from selection import select
from editions import picture,publish
urls=set()
for key,label in [('aihot','AI 前沿'),('news','科技动态')]:
    tech=key=='news'
    base='https://www.ithome.com/' if tech else 'https://www.chinanews.com.cn/'
    source='IT之家' if tech else '中国新闻网'
    url=base+('rss/' if tech else f'rss/{key}.xml')
    if key=='aihot':
        base='https://aihot.news/'
        source='AIHOT'
        url=base+'feed.xml'
    stories={}
    try:
        data=Path('/tmp/'+key+'.xml').read_bytes() if '--sample' in sys.argv else subprocess.check_output(['curl','--compressed','-fsSL','--retry','2','--max-time','30',url])
        items=ET.fromstring(data).findall('./channel/item')
    except (ET.ParseError,subprocess.CalledProcessError) as exc:
        print(key,exc)
        items=[]
    if key=='aihot':
        from aihot_feed import supplement
        if '--sample' not in sys.argv:
            items=supplement(items,now)
        selected=items.copy()
    for item in items:
        title=item.findtext('title','').strip()
        link=item.findtext('link','').strip()
        try: stamp=parsedate_to_datetime(item.findtext('pubDate')).astimezone(tz)
        except (TypeError,ValueError): continue
        if not timedelta(0)<=now-stamp<timedelta(days=1): continue
        if not title or title in seen or not link.startswith(base): continue
        if tech and re.search('优惠|国补|领券|到手价|元起|京东|秒杀',title): continue
        desc=item.findtext('description','')
        original=link
        if key=='aihot':
            match=re.search(r'href="(https?://[^"]+)">阅读原文',desc)
            if match: original=html.unescape(match.group(1))
            desc=desc.split('</p>')[0]
        excerpt=html.unescape(re.sub('<[^>]*>','',desc)).strip()
        excerpt=re.sub(r'^IT之家.*?消息[，：]','',excerpt)
        excerpt=re.sub(r'^中新[社网].{0,24}?日电\s*(?:[（(][^）)]*[）)])?','',excerpt).strip()
        if len(excerpt)>130: excerpt=excerpt[:130]+'…'
        if not excerpt: continue
        priority=tech and bool(re.search('AI|智能|模型|软件|应用|微信|支付|浏览器|开源|系统|平台|开发|互联网|算法|数据|微软|谷歌|字节|App|代码',title,re.I))
        stories[title]=(priority,stamp,link,excerpt,original,desc)
    rows=[]
    more=[]
    for title,(_,stamp,link,excerpt,original,desc) in sorted(stories.items(),key=lambda x:x[1][:2],reverse=True):
        featured=key=='aihot' or select(key,title+' '+excerpt)
        if not featured and re.search('爆料|促销|疑似|传闻',title): continue
        if original in urls: continue
        urls.add(original)
        extra=f'<a href="{escape(link)}" target="_blank" rel="noopener noreferrer">AIHOT 详情 ↗</a>　' if original!=link else '' 
        seen.add(title)
        target=rows if featured else more
        target.append(f'<article>{picture(original,desc)}<div><small>{source} · {stamp:%m/%d %H:%M}</small><h4><a href="{escape(original)}" target="_blank" rel="noopener noreferrer">{escape(title)}</a></h4><p>{escape(excerpt)}</p><div class="links">{extra}<a href="{escape(original)}" target="_blank" rel="noopener noreferrer">阅读原文 ↗</a></div></div></article>')
    total=len(rows)+len(more)
    print(label,len(items),len(rows),len(more))
    if more:
        if not rows: rows.append(more.pop(0))
        if more: rows.append(f'<details class="more"><summary>更多{label} · {len(more)} 条</summary>' + ''.join(more) + '</details>')
    if not rows:
        rows.append('<p>暂未获取到近期精选 · <a href="https://aihot.news/">查看 AIHOT ↗</a></p>' if key=='aihot' else '<p>暂无近期内容</p>')
    nav.append(f'<a href="#{key}">{label} {total}</a>')
    sections.append(f'<section id="{key}"><h2>{label} <small>{total}</small></h2>'+(''.join(rows) or '本期暂无入选内容')+'</section>')
if not seen: print('No recent news, checking author sources')
from watch import observation
for key,label,section in observation(now,"--sample" in sys.argv,selected):
    nav.append(f'<a href="#{key}">{label}</a>')
    sections.append(section)
from studio import signals
trends=signals(now,"--sample" in sys.argv)
if trends:
    sections.insert(0,trends)
    nav.insert(0,'<a href="#signals">需求线索</a>')
publish(now,nav,sections,len(seen),"--sample" in sys.argv)
