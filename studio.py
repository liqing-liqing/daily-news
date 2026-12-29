from datetime import timedelta
import json,re,subprocess
from pathlib import Path
from html import escape
from urllib.parse import quote

def signals(now,sample):
    rows={}
    for ago in range(3):
        day=now.date()-timedelta(days=ago)
        url=f'https://raw.githubusercontent.com/solarhell/hot-search-crawler/master/data/{day}/summary.json'
        try:
            raw=Path('/tmp/hotsummary').read_bytes() if sample else subprocess.check_output(['curl','-fsSL','--compressed','--max-time','8',url])
            data=json.loads(raw)
            if data.get('date')!=str(day):continue
            for board in data['boards']:
                if board['platform']!='xiaohongshu':continue
                for item in board['items']:
                    title=item['title']
                    if title in rows:continue
                    for tag,pattern in [('教育','课堂|课本|考试|学习|读书|作文|古诗|背诵|考研|英语|亲子'),('知识工具','笔记|复盘|效率|知识|记忆|规划|整理|AI工具'),('心理','拖延|习惯|专注|注意力|自律|心理|睡眠'),('情绪','情绪|焦虑|陪伴|孤独|压力|内耗|治愈')]:
                        if re.search(pattern,title):
                            rows[title]=f'<article><div><small>{tag} · 小红书热搜 · {day:%m/%d}</small><h4><a href="https://www.xiaohongshu.com/search_result?keyword={quote(title)}">{escape(title)} ↗</a></h4></div></article>'
                            break
        except (OSError,subprocess.CalledProcessError,ValueError,KeyError,TypeError):continue
    print('小红书话题',len(rows))
    if not rows:return ''
    return '<section id="signals"><h2>需求线索 <small>近三天 · <a href="https://github.com/solarhell/hot-search-crawler">公开热榜</a></small></h2>'+''.join(rows.values())+'</section>'
