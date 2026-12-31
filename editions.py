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

    from timeline import combine,publish_library
    issues={p.stem:json.loads(p.read_text()) for p in folder.glob('????-??-??.json')}
    if issues.get(day,{}).get('focused'):
        data['feed']=combine(issues[day],data['feed'])
        data['count']=str(data['feed'].count('<article'))
    if not sample and not count and not issues:raise SystemExit('No news or archives')
    if count or sample:
        issues[day]=data
        if not sample:
            folder.mkdir(exist_ok=True)
            (folder/(day+'.json')).write_text(json.dumps(data,ensure_ascii=False))
    publish_library(issues,Path('dist'))
