import json,re,subprocess,time
from concurrent.futures import ThreadPoolExecutor
from html import escape,unescape
from pathlib import Path

def extract(page):
    match=re.search(r'<img\b[^>]*?\bsrc=["\x27](?:https:)?(//(?:img\.ithome\.com/newsuploadfiles/|image\.chinanews\.com/cspimp/|i[0-9]\.chinanews\.com\.cn/simg/)[^"\x27<>\s]+?\.(?:jpg|jpeg|webp|png)(?:\?[^"\x27<>\s]*)?)["\x27]',page,re.I)
    return 'https:'+unescape(match[1]) if match else ''

def fetch_photo(url):
    if not re.fullmatch(r'https://www\.(?:chinanews\.com\.cn/[\w/-]+\.shtml|ithome\.com/[0-9/]+\.htm)',url):
        return ''
    time.sleep(.35)
    try:
        data=subprocess.check_output(['curl','--compressed','-fs','--max-time','6','--max-filesize','2000000',url])
    except subprocess.CalledProcessError:
        return ''
    if 'chinanews.com.cn/' in url:
        for encoding in ['utf8','gb18030']:
            page=data.decode(encoding,'ignore')
            body=re.search('<!--正文start-->(.*?)<!--正文end-->',page,re.S)
            if body: return extract(body[1])
        return ''
    page=data.decode('utf8','ignore')
    body=re.search(r'<div[^>]*id="paragraph"[^>]*>(.*?)</div>',page,re.S)
    return extract(body[1]) if body else ''

def photo(url):
    if not url: return ''
    return f'<div class="art"><img src="{escape(url)}" loading="lazy" alt="" referrerpolicy="no-referrer" onerror="this.parentElement.remove()"></div>'

pending=[]
def picture(original,desc):
    src=extract(desc)
    if src: return photo(src)
    pending.append(original)
    return f'<!--photo-{len(pending)-1}-->'

def fill_photos(feed,sample):
    with ThreadPoolExecutor(max_workers=4) as pool:
        images=['']*len(pending) if sample else list(pool.map(fetch_photo,pending))
    print('Article photos',sum(map(bool,images)))
    return re.sub(r'<!--photo-(\d+)-->',lambda m:photo(images[int(m[1])]),feed)

def publish(now,nav,sections,count,sample):
    day=now.date().isoformat()
    from fresh import dedup
    raw,menu,count=dedup(day,Path("archive"),"".join(sections),"".join(nav))
    import focus
    raw,menu,count=focus.arrange(raw)
    data=dict(focused=True,date=now.strftime("%Y.%m.%d · %H:%M"),nav=menu,feed=fill_photos(raw,sample),count=str(count))
    folder=Path('archive')
    if not sample and not count and '<article' not in raw: raise SystemExit('No new edition')
    if not sample:
        folder.mkdir(exist_ok=True)
        (folder/(day+'.json')).write_text(json.dumps(data,ensure_ascii=False))
    issues={p.stem:json.loads(p.read_text()) for p in folder.glob('????-??-??.json')}
    issues[day]=data
    from chinese import render_zh
    from directory import directory
    render_zh(issues)
    guide=directory()
    for issue in issues.values():
        if issue.get('focused'):
            issue['feed']=focus.reading(issue['feed'],issue['date'][:10].replace('.','-'))
        issue['nav']='<a href="#creators">博主指南</a>'+issue['nav']
        issue['feed']+=guide
    days=sorted(issues,reverse=True)
    template=Path('template.html').read_text()
    for slot,file in [('styles','lab.css'),('studio','lab.html'),('scripts','lab.js')]:
        template=template.replace('@'+slot,Path(file).read_text())
    out=Path('dist')
    out.mkdir(exist_ok=True)
    def route(d):return 'index.html' if d==days[0] else d+'.html'
    for i,d in enumerate(days):
        options=''.join(f'<option value="{route(s)}" {"selected" if s==d else ""}>{s}{" · 最新" if s==days[0] else ""}</option>' for s in days)
        def arrow(j,label,icon):
            return f'<a aria-label="{label}" href="{route(days[j])}">{icon}</a>' if 0<=j<len(days) else f'<span aria-disabled="true">{icon}</span>'
        picker=arrow(i+1,'上一期','‹')+f'<select aria-label="选择日期">{options}</select>'+arrow(i-1,'下一期','›')
        fields=dict(issues[d],picker=picker)
        fields['feed']=re.sub(r'<div class="art"><svg.*?</svg>(.*?)</div>',lambda m: '<div class="art">'+m[1].replace('this.remove()', 'this.parentElement.remove()')+'</div>' if m[1] else '',fields['feed'],flags=re.S)
        fields['feed']=re.sub(r'(<small>[^<]+</small><h4>(?:(?!</h4>).)*</h4><p>[^<]*</p>)(<div class="links">.*?</div>)',r'\2\1',fields['feed'])
        page=re.sub('@(picker|date|count|nav|feed)',lambda m:fields[m[1]],template)
        page=re.sub(r'<a href="https?://[^"]+"(?! target=)', lambda m:m[0]+' target="_blank" rel="noopener noreferrer"',page)
        (out/(d+'.html')).write_text(page)
        if not i: (out/'index.html').write_text(page)
