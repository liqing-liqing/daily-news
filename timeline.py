"""Rebuild a single topic-first library from the Beijing edition archive."""
from collections import defaultdict
from datetime import date, datetime, timedelta
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
from focus import TOPICS, PRIORITY, route
from fresh import canonical, excluded, title as normalize
from practice import AUTHORS
import curation

MODULES = {**TOPICS, 'knowledge': '知识工具'}
STAMP = re.compile(r'(?<!\d)(?:(\d{4})-)?(\d{2})[./-](\d{2})(?:[ T](\d{2}):(\d{2}))?(?!\d)')
CREATOR = re.compile(r'(?:^| · )(?:X|V2EX|Hacker News|B ?站|抖音|作者专栏|公众号|YouTube|GitHub|Show HN|创业者作品分享)(?: · |$)')
KNOWLEDGE = re.compile(r'笔记(?!本)|截图自动命名|离线转写|思维导图|知识库|知识管理|知识工具|文献检索|资料整理|闪卡|信息整理|阅读工具|读书摘录|双链|知识图谱|复习卡|note.taking|NotebookLM|Obsidian|Notion\b',re.I)
PUBLISHED = {canonical(url):datetime.fromisoformat(dt).strftime('%Y-%m-%d %H:%M')
             for file in ('spotlights.json','highlights.json')
             for dt,_,_,url,*_ in json.loads(Path(file).read_text())}


def stamp(text, collected):
    """Recover the year for old MM/DD labels. Never invent a time."""
    m=STAMP.search(text)
    if m:
        y,month,day,h,minute=m.groups()
        year=int(y or collected[:4])
        if not y and f'{month}-{day}'>collected[5:]:
            year-=1
        try:
            dt=datetime(year,int(month),int(day),int(h or 0),int(minute or 0))
            if dt.date().isoformat()<=collected:
                return dt.strftime('%Y-%m-%d %H:%M' if h else '%Y-%m-%d'),False
        except ValueError:
            pass
    return collected,True


def safe(url):
    return url.startswith('https://') and urlsplit(url).hostname and not excluded(url)


def combine(previous, feed):
    """Refresh matching stories and append missed entries on same-day reruns."""
    if not previous:return feed
    new=BeautifulSoup(feed,'html.parser')
    old=BeautifulSoup(previous['feed'],'html.parser')
    links=set()
    titles=set()
    for card in [*new.select('article'),*old.select('article')]:
        a=card.select_one('h4 a[href]')
        if not a:continue
        url=canonical(a['href'])
        label=normalize(a.get_text())
        if url in links or (len(label)>=8 and label in titles):
            card.decompose()
            continue
        links.add(url)
        titles.add(label)
        section=card.find_parent('section')
        if section and section.parent is old:
            target=new.find('section',id=section['id'])
            if target:target.append(card)
    for group in new.select('section'):
        if group.h2 and group.h2.small:group.h2.small.string=f"{len(group.select('article'))} 条"
    return str(new)


def parts(section):
    for article in section.select('article'):
        posts=article.select('.post')
        if posts:
            for post in posts:
                yield post,post.select_one('h4 a[href]'),article.b.get_text(strip=True) if article.b else ''
        else:
            yield article,article.select_one('h4 a[href]'),''
    if section['id']=='radar':
        for block in section.select('details'):
            if block.find('br'):
                for p in block.select('p:has(br)'):yield p,p.select_one('a[href]'),'Show HN'
            elif block.summary and block.a:
                yield block,block.a,block.a.get_text(strip=True).removesuffix(' ↗')


def entries(day, issue):
    soup=BeautifulSoup(issue['feed'],'html.parser')
    for section in soup.select('section[id]'):
        origin=section['id']
        if origin not in {*MODULES,'radar','news','aihot','voices'}:continue
        for block,link,by in parts(section):
            if not link or not safe(link['href']) or any(excluded(a['href']) for a in block.select('a[href]')):continue
            title=(block.summary or link).get_text(strip=True).removesuffix(' ↗').strip()
            if not title:continue
            body=' '.join(p.get_text(' ',strip=True) for p in block.select('p') if not p.find('br')).strip()
            meta=block.small.get_text(' ',strip=True) if block.small else ''
            published,fallback=stamp(PUBLISHED.get(canonical(link['href'])) or block.get('data-published') or meta,day)
            source=' · '.join(x for x in (by,STAMP.sub('',meta).strip(' ·')) if x)
            source=re.sub(r'\s*·\s*·\s*',' · ',source).strip(' ·')
            source=re.sub(r'\s*(?:视频索引|热点看板.*)$','',source).strip(' ·')
            if not issue.get('focused'):
                if origin=='radar':topic=route(title,body,'show') or 'works'
                elif origin=='news' and re.search('显示器|显卡|处理器|笔记本电脑|手机壳|游戏本',title):topic='tech'
                elif origin in ('news','aihot','voices'):
                    topic=route(title,body,origin) or ('ideas' if origin=='voices' else 'tech')
                else:topic=origin
            else:
                topic=origin
            if topic in ('tech','works','ideas','product') and KNOWLEDGE.search(title):
                topic='knowledge'
            if topic not in MODULES:continue
            item=dict(topic=topic,at=published,source=source,title=title,url=link['href'],body=body)
            if block.get('data-feedback') in MODULES:
                item.update(topic=block['data-feedback'],proof='用户反馈',feedback=True)
            if fallback:item['collected']=True
            if block.has_attr('data-reference'):item['reference']=True
            if block.has_attr('data-priority') or source.split(' · ')[0] in PRIORITY:item['priority']=True
            if block.has_attr('data-practice') or source.split(' · ')[0] in AUTHORS:item['practice']=True
            if not item.get('reference') and (origin=='voices' or item.get('priority') or item.get('practice') or CREATOR.search(source)):
                item['voice']=True
            if block.img and safe(block.img.get('src','')):item['image']=block.img['src']
            ref=block.select_one('small a[href],.links a[href]')
            if ref and ref['href']!=item['url'] and safe(ref['href']):
                item['credit']=[ref.get_text(strip=True).removesuffix(' ↗'),ref['href']]
                item['source']=source.replace(ref.get_text(strip=True),'').strip(' ·')
            yield item


def collect(issues):
    seen=set()
    titles=set()
    items=[]
    for day in sorted(issues,reverse=True):
        # Prefer the full article to a sparse radar link in the same legacy issue.
        for item in sorted(entries(day,issues[day]),key=lambda x:not bool(x['body'])):
            link=canonical(item['url'])
            text=normalize(item['title'])
            if link in seen or (len(text)>=8 and text in titles):continue
            seen.add(link)
            titles.add(text)
            items.append(item)
    return sorted(items,key=lambda x:x['at'],reverse=True)


def inline(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')


def publish_library(issues, out, cases=None):
    from chinese import render_zh
    from directory import directory
    from focus import reading,arrange
    current=max(issues)
    out.mkdir(parents=True,exist_ok=True)
    render_zh(issues)
    items=collect(issues)
    # References are dated works in their own right. Include each at most once.
    refs=reading(arrange('')[0],current)
    links={canonical(x['url']) for x in items}
    for row in entries(current,{'feed':refs,'focused':True}):
        key=canonical(row['url'])
        if key not in links:
            links.add(key)
            items.append(row)
    items=curation.edit(items,current,cases)
    items.sort(key=lambda x:x['at'],reverse=True)
    start=(date.fromisoformat(current)-timedelta(days=6)).isoformat()
    latest=[]
    history=defaultdict(list)
    for item in items:
        if item['at'][:10]>=start:latest.append(item)
        else:history[item['at'][:7]].append(item)
    chunks=[]
    for month,rows in history.items():
        filename=f'history-{month}.json'
        (out/filename).write_text(inline(rows))
        chunks.append(dict(path=filename,last=rows[0]['at'][:10],first=rows[-1]['at'][:10]))
    data=dict(updated=issues[current]['date'],start=items[-1]['at'][:10] if items else current,
              caseDates={r['study']['id']:r['at'][:10] for r in items if r.get('study')},
              topics=curation.DESKS,subtopics=curation.SUBTOPICS,recent=latest,history=chunks)
    guide=re.sub(r'<a href="https?://[^"]+"',lambda m:m[0]+' target="_blank" rel="noopener noreferrer"',directory())
    fields={'styles':Path('lab.css').read_text(),'scripts':Path('lab.js').read_text(),
            'studio':Path('lab.html').read_text(),'guide':guide,'data':inline(data)}
    page=re.sub(r'@(styles|scripts|studio|guide|data)\b',lambda m:fields[m[1]],Path('template.html').read_text())
    (out/'index.html').write_text(page)
    # Keep saved edition URLs working, including their original topic fragment.
    for day in issues:
        since=(date.fromisoformat(day)-timedelta(days=6)).isoformat()
        path=f'./?from={since}&to={day}'
        (out/(day+'.html')).write_text('<!doctype html><meta charset="utf-8"><title>日览</title>'
            f'<a href="{escape(path)}">查看历史内容</a><script>location.replace("{path}"+location.hash)</script>')
    print('模块库',len(items),'近 7 天',len(latest))
