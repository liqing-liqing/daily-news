"""Public video metadata from muchensu77-create/hotspot-tracker. Never fetch media."""
from issue_window import window
from practice import VIDEO_IDS
import csv
import io
import json
import re
import subprocess
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

REPO = 'muchensu77-create/hotspot-tracker'
ROOT = f'https://api.github.com/repos/{REPO}/contents/'
ZONE = timezone(timedelta(hours=8))
BASE = {'B站':'https://www.bilibili.com/video/', '抖音':'https://www.douyin.com/video/'}
FOLLOW = {'3546774797027546':'绘梦_无用师','10712616':'我真是鲨鱼'}
METHOD = re.compile(r'工作流|实机演示|完整教程|开发日志|插件预览|制作过程|实现原理|我写了|我开发|操作演示|交互原型|开源项目|手把手|零基础.{0,10}教程')
TOPIC = re.compile(r'AI|模型|游戏|智能体|学习|教学|动画|建模|视频|教育|心理|编程|知识|交互|GPT|插件|Blender|DeepSeek',re.I)


def fetch(url):
    return subprocess.check_output(['curl','-fsSL','--compressed','--max-time','14',
                                    '--max-filesize','8000000',url],stderr=subprocess.DEVNULL)


def videos(now, names, read=fetch):
    try:
        entries=json.loads(read(ROOT+quote('快照')))
    except (OSError,ValueError,subprocess.CalledProcessError):
        return
    if not isinstance(entries,list):return
    recent={p:[] for p in BASE}
    for item in entries:
        file=item.get('name','') if isinstance(item,dict) else ''
        m=re.fullmatch(r'(\d{4}-\d\d-\d\d_\d{4})_(B站|抖音)\.csv',file)
        if not m:continue
        try:stamp=datetime.strptime(m[1],'%Y-%m-%d_%H%M').replace(tzinfo=ZONE)
        except ValueError:continue
        if timedelta(0)<=now-stamp<window(now):recent[m[2]].append(file)
    seen=set()
    for platform, files in recent.items():
        for file in sorted(files,reverse=True)[:3]:
            path=quote('快照/'+file)
            source=f'https://github.com/{REPO}/blob/main/{path}'
            try:
                data=read(f'https://raw.githubusercontent.com/{REPO}/main/{path}')
                for row in csv.DictReader(io.StringIO(data.decode('utf-8-sig'))):
                    if row.get('平台')!=platform:continue
                    key=row['视频id']
                    if not re.fullmatch(r'BV[a-zA-Z0-9]{10}' if platform=='B站' else r'\d{16,22}',key):continue
                    url=BASE[platform]+key
                    if url in seen or row['链接'].split('?')[0].rstrip('/')!=url:continue
                    try:dt=datetime.strptime(row['发布时间'],'%Y-%m-%d %H:%M').replace(tzinfo=ZONE)
                    except (ValueError,TypeError):continue
                    if not timedelta(0)<=now-dt<window(now):continue
                    author=row['作者'].strip()
                    title=row['标题'].strip()
                    account=VIDEO_IDS.get((platform,author))
                    if account:
                        if row.get('作者id')!=account:continue
                        if re.search('引流|私信|加群|领资料|求投币|限时免费|抽奖|优惠码',title):continue
                        title=re.sub(r'(?:^|\s)#[^\s#]+(?:#[^\s#]+)*',' ',title).strip()
                        title=re.sub(r'(?<=[\u4e00-\u9fff。！…])#.*$','',title).strip()
                    if not author or not title or len(title)>240:continue
                    known=bool(account) or author.casefold() in names or (platform=='B站' and FOLLOW.get(row.get('作者id'))==author)
                    if not known and not (METHOD.search(title) and TOPIC.search(title)):continue
                    if re.search('引流|私信|加群|领资料|求投币|限时免费',title):continue
                    seen.add(url)
                    yield dt.date(),author,platform,url,title,'',source,'视频索引'
            except (OSError,ValueError,KeyError,AttributeError,csv.Error,subprocess.CalledProcessError):
                continue
