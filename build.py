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
urls=set()
for key,label in [('aihot','AIHOT 精选'),('news','科技'),('china','国内'),('world','国际'),('finance','经济'),('society','社会')]:
    tech=key=='news'
    base='https://www.ithome.com/' if tech else 'https://www.chinanews.com.cn/'
    source='IT之家' if tech else '中国新闻网'
    url=base+('rss/' if tech else f'rss/{key}.xml')
    if key=='aihot':
        base='https://aihot.news/'
        source='AIHOT · 数字生命卡兹克'
        url=base+'feed.xml'
    stories={}
    try:
        data=Path('/tmp/'+key+'.xml').read_bytes() if '--sample' in sys.argv else subprocess.check_output(['curl','--compressed','-fsSL','--retry','2','--max-time','30',url])
        items=ET.fromstring(data).findall('./channel/item')
    except (ET.ParseError,subprocess.CalledProcessError) as exc:
        print(key,exc)
        items=[]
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
        stories[title]=(priority,stamp,link,excerpt,original)
    rows=[]
    for title,(_,stamp,link,excerpt,original) in sorted(stories.items(),key=lambda x:x[1][:2],reverse=True):
        reason=select(key,title)
        if not reason: continue
        if original in urls: continue
        urls.add(original)
        extra=f'<a href="{escape(link)}" target="_blank" rel="noopener noreferrer">AIHOT 详情 ↗</a>　' if original!=link else '' 
        seen.add(title)
        rows.append(f'<details><summary>{escape(title)}</summary><p>{escape(excerpt)}</p><p>关注点 · {reason}</p><small>{stamp:%m.%d %H:%M} · {source}　</small>{extra}<a href="{escape(original)}" target="_blank" rel="noopener noreferrer">阅读原文 ↗</a></details>')
    print(label,len(rows))
    nav.append(f'<a href="#{key}">{label} {len(rows)}</a>')
    sections.append(f'<section id="{key}"><h2>{label}　<small>{source}</small></h2>'+(''.join(rows) or '本期暂无入选内容')+'<p><a href="#top">回到目录 ↑</a></p></section>')
if not seen: raise SystemExit('No recent stories')
from watch import observation
nav.insert(0,'<a href="#radar">创意雷达</a><a href="#watch">产品观察</a>')
sections.append(observation(now,"--sample" in sys.argv))
Path('dist').mkdir(exist_ok=True)
Path('dist/index.html').write_text(Path('template.html').read_text().replace('@date',now.strftime('%Y.%m.%d · %H:%M')).replace('@count',str(len(seen))).replace('@feed',''.join(sections)).replace('@nav',''.join(nav)))
