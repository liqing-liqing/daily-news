from html import escape
from pathlib import Path
from urllib.parse import quote

from practice import CASES, SNAPSHOT_ROOT


def example(row):
    area='国内' if 'snapshot' in row else '海外'
    topic=escape(row['topic'])
    platform=escape(row['platform'])
    caption=f"{escape(row['author'])} · {platform} · {topic}"
    series='实战作者'
    if 'snapshot' in row:
        ref=SNAPSHOT_ROOT+quote('快照/'+row['snapshot'])
        snapshot=escape(row['snapshot'][5:10].replace('-','/'))
        details=f'{snapshot} 视频索引'
        if 'followers' in row:
            series='抖音肩部候选'
            count=row['followers']/10000
            details=f'{snapshot} 快照约 {count:.1f} 万粉丝'
        source=f'<small>{escape(row["date"])} · <a href="{ref}">{details} ↗</a></small>'
    else:
        source='<small>作者原作 · 英文</small>'
    return (f'<article data-zone="{area}" data-topic="{topic}" data-series="{series}"><div>'
            f'<small>{caption}</small><h4><a href="{escape(row["url"])}">{escape(row["work"])} ↗</a></h4>'
            f'<p>{escape(row["idea"])}</p>{source}</div></article>')


def directory():
    rows=[line.split('|') for line in Path('creators.txt').read_text().splitlines()]
    assert len(rows)==len(set(r[1] for r in rows))==40
    cards=[example(row) for row in CASES]
    topics=dict.fromkeys([r['topic'] for r in CASES]+[r[0] for r in rows])
    for i,(topic,name,idea,url) in enumerate(rows):
        area='国内' if i<20 else '海外'
        kind='主页或专栏'
        if url=='B':
            kind='B 站搜索'
            url='https://search.bilibili.com/all?keyword='+quote(name)
        if url.startswith('https://x.com/'):kind='X 账号'
        cards.append(f'<article data-series="领域推荐" data-zone="{area}" data-topic="{topic}"><div><small>{area} · {topic} · {kind}</small><h4><a href="{escape(url)}">{escape(name)} ↗</a></h4><p>{escape(idea)}</p></div></article>')
    return (f'<section id="creators"><h2>博主指南 <small>实战作者 {len(CASES)} 位 · 领域推荐 {len(rows)} 位</small></h2>'
            '<div class="pick"><select aria-label="选择作者类型" id="series"><option value="">全部作者</option><option>实战作者</option><option>抖音肩部候选</option><option>领域推荐</option></select>'
            '<select aria-label="选择地区" id="zone"><option value="">全部地区</option><option>国内</option><option>海外</option></select>'
            '<select aria-label="选择方向" id="topic"><option value="">全部方向</option>'+''.join('<option>'+escape(topic)+'</option>' for topic in topics)+
            '</select><small id="guide-count" aria-live="polite"></small></div>'+''.join(cards)+'</section>')
