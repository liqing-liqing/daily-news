import re,html,subprocess,xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path
from datetime import timedelta

def observation(now, sample):
    topics=[
        ('情绪陪伴',r'emotion|loneliness|companion|mood|friendship|empathy|grief'),
        ('学习行为',r'learn(ing)?|education|student|tutor|flashcard|classroom|literacy|study habit'),
        ('心理与习惯',r'focus|attention|habit|stress|anxiety|mindful|meditat|sleep|motivation|mental health|health app|screen time|procrastinat')]
    launches=[]
    result=['<section id="watch"><h2>产品观察</h2><p>先看人的行为，再看产品怎么回应。以下案例与每日新闻分开计数。</p>']
    for key,url,name,case in [
        ('psychology.xml','https://www.sciencedaily.com/rss/mind_brain/psychology.xml','行为研究 · ScienceDaily 报道',
        '<b>更能察觉错误，就会少犯错吗？</b><p>据报道，20 分钟冥想后，与识别错误有关的脑活动增强了。这个指标不能直接说明日常出错次数减少。设计学习工具时，可以分别记录学生是否发现错题，以及下一次能否独立答对。</p><a href="https://www.sciencedaily.com/releases/2026/12/261221234333.htm">查看研究报道 ↗</a>'),
        ('show','https://hnrss.org/show?count=100','新品方案 · Show HN 自述',
        '<b>养一只像素宠物，会让人更愿意运动吗？</b><p>Helio Hub 是一款在手机本地处理数据的健康应用，用像素宠物的成长呈现进展。判断这种设计有没有用，可以看几周后用户的活动量有没有增加。仅凭打开次数无法得出结论。</p><a href="https://news.ycombinator.com/item?id=51103008">查看产品发布帖 ↗</a>')]:
        result.append(f'<h3>{name}</h3><article>案例 · {case}</article>')
        rows=[]
        try:
            data=Path('/tmp/'+key+'.rss').read_bytes() if sample else subprocess.check_output(['curl','-fsSL','--max-time','20','--retry','1',url])
            items=ET.fromstring(data).findall('./channel/item')
            if key=='show': launches=items
            for item in items:
                title=item.findtext('title','').removeprefix('Show HN: ')
                link=item.findtext('comments') if key=='show' else item.findtext('link')
                if not link or not link.startswith(('https://news.ycombinator.com/item?', 'https://www.sciencedaily.com/')) or link.endswith(('51103008','261221234333.htm')): continue
                tag=next((t for t,r in topics if re.search(r,title,re.I)),None)
                if not tag or re.search('machine learning|deep learning',title,re.I): continue
                date=parsedate_to_datetime(item.findtext('pubDate')).astimezone(now.tzinfo)
                if not timedelta(0)<=now-date<timedelta(days=30): continue
                rows.append(f'<p><small>{date:%m.%d} · {tag}</small><br><a href="{html.escape(link)}">{html.escape(title)} ↗</a></p>')
                if len(rows)==20: break
        except (OSError,subprocess.CalledProcessError,ET.ParseError,ValueError,TypeError) as error:
            print(error)
        result.append(f'<details><summary>近 30 天英文线索 · {len(rows)} 条</summary>'+(''.join(rows) or '本期暂无匹配内容')+'</details>')
    return radar(launches,now)+''.join(result)+'</section>'

def radar(items, now):
    cases=[
        ('51103203','jokkebk','把老式电脑搬进 Mac 终端','在 Mac 终端里重现 VT100 等老设备的外观。','如果给写作软件做一台虚拟打字机，哪些操作也应该跟着变？'),
        ('51103123','vmskonakanchi','让建筑图纸留在浏览器里','ProofTakeoff 让用户在浏览器本地从 PDF 图纸中提取工程量。','找一种不方便上传的文件，试着把处理步骤搬到用户电脑上。'),
        ('51102823','gemma76','给 AI 一个设计画布','SkyCanvasPro 为 AI 智能体提供兼容 Figma 的画布。','能否让人直接在草图上圈出要改的部分，省去用文字描述位置的步骤？')]
    out=['<section id="radar"><h2>全球产品与创意雷达</h2><p>首期选读 · 项目介绍来自 Show HN，借鉴思路为编辑解读。</p>']
    for ident,author,title,idea,question in cases:
        out.append(f'<details><summary>{title}</summary><p>{idea}</p><p><b>借鉴思路</b>　{question}</p><a href="https://news.ycombinator.com/item?id={ident}">{author} 的发布帖 ↗</a></details>')
    out.append('<h3>影像与交互实验</h3><p>以下功能来自 GitHub 项目说明，尚未实测。</p>')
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
        if len(links)==14: break
    out.append(f'<details><summary>近七天更多创意 · {len(links)} 条英文原帖</summary>'+(''.join(links.values()) or '暂无可用帖子')+'</details></section>')
    return ''.join(out)
