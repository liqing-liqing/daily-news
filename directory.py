from html import escape
from pathlib import Path
from urllib.parse import quote

def directory():
    rows=[line.split('|') for line in Path('creators.txt').read_text().splitlines()]
    assert len(rows)==len(set(r[1] for r in rows))==40
    cards=[]
    for i,(topic,name,idea,url) in enumerate(rows):
        area='国内' if i<20 else '海外'
        kind='主页或专栏'
        if url=='B':
            kind='B 站搜索'
            url='https://search.bilibili.com/all?keyword='+quote(name)
        if url.startswith('https://x.com/'):kind='X 账号'
        cards.append(f'<article data-zone="{area}" data-topic="{topic}"><div><small>{area} · {topic} · {kind}</small><h4><a href="{escape(url)}">{escape(name)} ↗</a></h4><p>{escape(idea)}</p></div></article>')
    return ('<section id="creators"><h2>博主指南 <small>国内 20 位 · 海外 20 位</small></h2>'
            '<div class="pick"><select aria-label="选择地区" id="zone"><option value="">全部地区</option><option>国内</option><option>海外</option></select>'
            '<select aria-label="选择方向" id="topic"><option value="">全部方向</option>'+''.join('<option>'+topic+'</option>' for topic in dict.fromkeys(r[0] for r in rows))+
            '</select><small>推荐阅读 · 更新见「创作者动态」</small></div>'+''.join(cards)+'</section>')
