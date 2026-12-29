import re,html,subprocess,xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path
from datetime import datetime,timedelta
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from html import escape

feeds={
 'show':('Show HN','https://hnrss.org/show?count=100'),
 'school':('EdSurge','https://www.edsurge.com/articles_rss'),
 'edtech':('教育技术','https://www.educatorstechnology.com/feed'),
 'mood':('伯克利 Greater Good','https://greatergood.berkeley.edu/site/rss'),
 'psychology.xml':('ScienceDaily','https://www.sciencedaily.com/rss/mind_brain/psychology.xml'),
 'product':('Product Talk','https://www.producttalk.org/feed/'),
 'ux':('NN/g','https://www.nngroup.com/feed/rss/'),
 'pm':('Lenny’s Newsletter','https://www.lennysnewsletter.com/feed'),
 'all':('AIHOT','https://aihot.news/feed/all.xml'),
}
people='karpathy AndrewYNg drfeifei sama demishassabis simonw emollick anniemurphypaul AdamMGrant bjfogg nireyal lennysan shreyas levelsio thsottiaux gdb bcherny addyosmani Khazix0918 rohanpaul_ai mustafasuleyman poteto DashHuang elonmusk swyx fchollet ylecun sama simonw'.lower().split()
platforms={'x.com':'X','twitter.com':'X','bilibili.com':'B 站','b23.tv':'B 站','xiaohongshu.com':'小红书','xhslink.com':'小红书','douyin.com':'抖音','youtube.com':'YouTube'}
def clean(s):
    return ' '.join(html.unescape(re.sub('<[^>]*>',' ',s)).split())

def observation(now,sample,selected):
    def read(k):
        try:
            path='/tmp/all.xml' if k=='all' else '/tmp/'+k+'.rss'
            data=Path(path).read_bytes() if sample else subprocess.check_output(['curl','--compressed','-fsSL','--max-time','15','--retry','1',feeds[k][1]])
            return ET.fromstring(data).findall('./channel/item')
        except (OSError,subprocess.CalledProcessError,ET.ParseError) as err:
            print(k,err)
            return []
    with ThreadPoolExecutor(4) as pool:
        data=dict(zip(feeds,pool.map(read,feeds)))
    data['all']+=selected
    out=[('radar','创意雷达',radar(data['show'],now))]
    used=set()
    for key,label,sources in [('education','教育创新',['school','edtech']),('mind','心理与情绪',['mood','psychology.xml']),('product','产品经理',['product','ux','pm']),('voices','名人说',['all'])]:
        rows=[]
        for source in sources:
            for item in data[source]:
                title=clean(item.findtext('title',''))
                link=item.findtext('link','').strip()
                desc=item.findtext('description','')
                tag=feeds[source][0]
                try:
                    raw=item.findtext('pubDate')
                    date=(parsedate_to_datetime(raw) if raw else datetime.fromisoformat(item.findtext('{*}date'))).astimezone(now.tzinfo)
                except (ValueError,TypeError): continue
                if not timedelta(0)<=now-date<timedelta(days=7 if key=='voices' else 30): continue
                if key=='voices':
                    match=re.search(r'href="(https://[^"]+)">阅读原文',desc)
                    if not match: continue
                    link=html.unescape(match[1])
                    u=urlsplit(link)
                    platform=next((v for h,v in platforms.items() if u.hostname==h or (u.hostname or '').endswith('.'+h)),None)
                    author=re.search(r'\(([^()]+)\)',item.findtext('author',''))
                    if not platform or not author: continue
                    if platform=='X':
                        handle=re.fullmatch(r'/([\w]+)/status/\d+/?',u.path)
                        if not handle or handle[1].lower() not in people: continue
                    tag=f'{platform} · {author[1]} · AIHOT 收录'
                    desc=desc.split('</p>')[0]
                if source=='psychology.xml' and not re.search('mental|anxiety|habit|sleep|emotion|focus|attention|stress|mood|motivation|social|lonel|happiness',title,re.I):continue
                if not title or link in used or not link.startswith('https://'):continue
                used.add(link)
                excerpt=clean(desc)
                excerpt=excerpt[:160]+('…' if len(excerpt)>160 else '')
                rows.append((date,f'<article><div><small>{escape(tag)} · {date:%m/%d}</small><h4><a href="{escape(link)}">{escape(title)} ↗</a></h4><p>{escape(excerpt)}</p></div></article>'))
        print(label,len(rows))
        body=''.join(row for _,row in sorted(rows,reverse=True))
        out.append((key,label,f'<section id="{key}"><h2>{label} <small>{len(rows)}</small></h2>'+(body or '<p>暂无可核实的新内容</p>')+'</section>'))
    return out

def radar(items, now):
    cases=[
        ('51103203','jokkebk','把老式电脑搬进 Mac 终端','在 Mac 终端里重现 VT100 等老设备的外观。','如果给写作软件做一台虚拟打字机，哪些操作也应该跟着变？'),
        ('51103123','vmskonakanchi','让建筑图纸留在浏览器里','ProofTakeoff 让用户在浏览器本地从 PDF 图纸中提取工程量。','找一种不方便上传的文件，试着把处理步骤搬到用户电脑上。'),
        ('51102823','gemma76','给 AI 一个设计画布','SkyCanvasPro 为 AI 智能体提供兼容 Figma 的画布。','能否让人直接在草图上圈出要改的部分，省去用文字描述位置的步骤？')]
    out=['<section id="radar"><h2>全球产品与创意雷达</h2><h3>产品实验 · Show HN</h3>']
    for ident,author,title,idea,question in cases:
        out.append(f'<details><summary>{title}</summary><p>{idea}</p><p><b>借鉴思路</b>　{question}</p><a href="https://news.ycombinator.com/item?id={ident}">{author} 的发布帖 ↗</a></details>')
    out.append('<h3>影像与交互 · GitHub 项目自述</h3>')
    for repo,title,idea,question in [
        ('fournarin/claymation','随手画，变成黏土定格动画','用 three.js 把手绘图形变成会动的黏土造型。','儿童画画工具能否让孩子画完主角，再给它编一段故事？'),
        ('EddizEge/nobody','一张能从 8 岁拖到 90 岁的脸','在浏览器里拖动年龄、捏脸或改变天气，看虚拟人物实时变化。','把抽象的数值变成肉眼可见的变化，能不能帮助学生理解时间尺度？'),
        ('michaelheina/threejs-cinematic-skill-for-agents','把一张图变成实时三维场景','给 AI 智能体一张参考图，用 three.js 构建有镜头感的实时场景。','做产品演示时，能否让用户自己选视角，探索感兴趣的细节？')]:
        out.append(f'<details><summary>{title}</summary><p>{idea}</p><p><b>借鉴思路</b>　{question}</p><a href="https://github.com/{repo}">{repo.split("/")[0]} 的项目 ↗</a></details>')
    links={}
    for item in items:
        link=item.findtext('comments','')
        title=item.findtext('title','')
        if not link.startswith('https://news.ycombinator.com/item?id=') or not title.startswith('Show HN: '): continue
        if any(link.endswith(c[0]) for c in cases): continue
        try: date=parsedate_to_datetime(item.findtext('pubDate')).astimezone(now.tzinfo)
        except (TypeError,ValueError): continue
        if not timedelta(0)<=now-date<timedelta(days=7): continue
        author=item.findtext('{http://purl.org/dc/elements/1.1/}creator','')
        links[link]=f'<p><small>{date:%m.%d} · {html.escape(author)}</small><br><a href="{html.escape(link)}">{html.escape(title[9:])} ↗</a></p>'
    out.append(f'<details><summary>近七天更多创意 · {len(links)} 条英文原帖</summary>'+(''.join(links.values()) or '暂无可用帖子')+'</details></section>')
    return ''.join(out)
