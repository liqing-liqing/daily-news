from datetime import datetime,timezone,timedelta
from email.utils import parsedate_to_datetime
from html import escape
from pathlib import Path
import subprocess,sys,xml.etree.ElementTree as ET
tz=timezone(timedelta(hours=8))
sections=[]
for key,url,label,source,prompt in [
 ('ask','https://hnrss.org/ask','用户提问','Ask HN','谁遇到了这个问题？他们现在怎么解决？'),
 ('show','https://hnrss.org/show','新品发布','Show HN','这个产品帮谁省掉了哪一步？'),
 ('news','https://www.ithome.com/rss/','科技动态','IT之家','什么事情现在能做得更快、更便宜？')]:
    try:
        data=Path('/tmp/'+key+'.xml').read_bytes() if '--sample' in sys.argv else subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','30',url])
        rows=[]
        for item in ET.fromstring(data).findall('./channel/item'):
            title=item.findtext('title','').strip()
            if key!='news' and not title.startswith(key.title()+' HN:'): continue
            link=item.findtext('comments') or item.findtext('link','')
            if not link.startswith(('https://news.ycombinator.com/','https://www.ithome.com/')): continue
            stamp=parsedate_to_datetime(item.findtext('pubDate')).astimezone(tz)
            title=title.removeprefix(key.title()+' HN: ')
            rows.append(f'<a href="{escape(link)}" target="_blank" rel="noopener noreferrer"><time>{stamp:%m/%d %H:%M}</time><strong>{escape(title)}</strong><span>↗</span></a>')
            if len(rows)==7: break
    except Exception as err:
        print(key,err)
        rows=[]
    sections.append(f'<section id="{key}"><small>{source}</small><h2>{label}</h2><p>{prompt}</p>'+(''.join(rows) or '暂时未获取到内容')+'</section>')
if not any('<a ' in s for s in sections): raise SystemExit('No feeds')
Path('dist').mkdir(exist_ok=True)
Path('dist/index.html').write_text(Path('template.html').read_text().replace('@date',datetime.now(tz).strftime('%Y.%m.%d · %H:%M')).replace('@feed',''.join(sections)))
