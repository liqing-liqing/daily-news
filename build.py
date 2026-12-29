from datetime import datetime,timezone,timedelta
from email.utils import parsedate_to_datetime
from html import escape
from pathlib import Path
import subprocess,sys,xml.etree.ElementTree as ET
tz=timezone(timedelta(hours=8))
import re,html
now=datetime.now(tz)
data=Path('/tmp/news.xml').read_bytes() if '--sample' in sys.argv else subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','30','https://www.ithome.com/rss/'])
stories={}
for item in ET.fromstring(data).findall('./channel/item'):
    title=item.findtext('title','').strip()
    link=item.findtext('link','')
    stamp=parsedate_to_datetime(item.findtext('pubDate')).astimezone(tz)
    if not timedelta(0)<=now-stamp<timedelta(days=1): continue
    if not link.startswith('https://www.ithome.com/') or re.search('优惠|国补|领券|到手价|元起|京东|秒杀',title): continue
    excerpt=html.unescape(re.sub('<[^>]*>','',item.findtext('description',''))).strip()
    excerpt=re.sub(r'^IT之家.*?消息[，：]','',excerpt)
    excerpt=re.split('(?<=。)',excerpt)[0]
    if len(excerpt)>115: excerpt=excerpt[:112]+'…'
    if not excerpt: continue
    topic=bool(re.search('AI|智能|模型|软件|应用|微信|支付|浏览器|开源|系统|平台|开发|互联网|算法|数据|微软|谷歌|字节|App|代码',title,re.I))
    stories[title]=(topic,stamp,link,excerpt)
if not stories: raise SystemExit('No recent stories')
rows=[]
for title,(_,stamp,link,excerpt) in sorted(stories.items(),key=lambda x:x[1][:2],reverse=True)[:8]:
    rows.append(f'<article><small>{len(rows)+1:02}　/　{stamp:%m.%d %H:%M} · IT之家</small><h2>{escape(title)}</h2><p>{escape(excerpt)}</p><a href="{escape(link)}" target="_blank" rel="noopener noreferrer">阅读原文 ↗</a></article>')
Path('dist').mkdir(exist_ok=True)
Path('dist/index.html').write_text(Path('template.html').read_text().replace('@date',now.strftime('%Y.%m.%d · %H:%M')).replace('@count',str(len(rows))).replace('@feed',''.join(rows)))
