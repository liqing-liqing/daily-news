import json,re,hashlib
from html import escape
from pathlib import Path

def picture(key,title,desc):
    n=int(hashlib.sha256(title.encode()).hexdigest()[:6],16)
    color=['#174e49','#37548a','#973f31','#5a497d','#93602e'][n%5]
    shapes={
    'aihot':'<g fill="none" stroke="#fff" stroke-width="2">'+''.join(f'<ellipse cx="100" cy="65" rx="69" ry="26" transform="rotate({i*30} 100 65)"/>' for i in range(6))+'</g><circle cx="100" cy="65" r="11"/>',
    'finance':''.join(f'<rect x="{24+i*23}" y="{110-h}" width="15" height="{h}"/>' for i,h in enumerate([20,42,36,62,55,83,94])),
    'news':'<g fill="none" stroke="#fff" stroke-width="3"><rect x="35" y="21" width="130" height="81" rx="6"/><path d="M19 111H181M85 45L68 61L85 77M115 45L132 61L115 77"/></g>',
    'world':'<g fill="none" stroke="#fff" stroke-width="3"><circle cx="100" cy="65" r="48"/><ellipse cx="100" cy="65" rx="22" ry="48"/><path d="M52 65H148M60 40H140M60 90H140"/></g>'}
    shape=shapes.get(key,'<circle cx="136" cy="37" r="19"/><path d="M0 115L63 40L110 100L150 72L200 120V130H0Z"/>')
    svg=f'<svg aria-hidden="true" viewBox="0 0 200 130" fill="#ffda91" style="background:{color}">{shape}</svg>'
    m=re.search(r'<img[^>]*?src="(https://img\.ithome\.com/[^"]+)"',desc)
    photo=f'<img src="{escape(m[1])}" loading="lazy" alt="" referrerpolicy="no-referrer" onerror="this.remove()">' if m else ''
    return '<div class="art">'+svg+photo+'</div>'

def publish(now,nav,sections,count,sample):
    day=now.date().isoformat()
    data=dict(date=now.strftime('%Y.%m.%d · %H:%M'),nav=''.join(nav),feed=''.join(sections),count=str(count))
    folder=Path('archive')
    if not sample:
        folder.mkdir(exist_ok=True)
        (folder/(day+'.json')).write_text(json.dumps(data,ensure_ascii=False))
    issues={p.stem:json.loads(p.read_text()) for p in folder.glob('????-??-??.json')}
    issues[day]=data
    days=sorted(issues,reverse=True)
    template=Path('template.html').read_text()
    out=Path('dist')
    out.mkdir(exist_ok=True)
    for i,d in enumerate(days):
        options=''.join(f'<option value="{s}.html" {"selected" if s==d else ""}>{s}{" · 最新" if s==days[0] else ""}</option>' for s in days)
        def arrow(j,label,icon):
            return f'<a aria-label="{label}" href="{days[j]}.html">{icon}</a>' if 0<=j<len(days) else f'<span aria-disabled="true">{icon}</span>'
        picker=arrow(i+1,'上一期','‹')+f'<select aria-label="选择日期">{options}</select>'+arrow(i-1,'下一期','›')
        fields=dict(issues[d],picker=picker)
        page=re.sub('@(picker|date|count|nav|feed)',lambda m:fields[m[1]],template)
        page=re.sub(r'<a href="https?://[^"]+"(?! target=)', lambda m:m[0]+' target="_blank" rel="noopener noreferrer"',page)
        (out/(d+'.html')).write_text(page)
        if not i: (out/'index.html').write_text(page)
