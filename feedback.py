"""First-person reports from public product issue trackers, never popularity votes."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import re
import subprocess

from fieldnotes import BLOCKED, EXCLUDE, fetch_json
from focus import card

PROJECTS = {
    'siyuan-note/siyuan':'思源笔记', 'readest/readest':'Readest',
    'ankidroid/Anki-Android':'AnkiDroid', 'ankitects/anki':'Anki',
    'freeCodeCamp/freeCodeCamp':'freeCodeCamp', 'tasks/tasks':'Tasks.org',
    'koreader/koreader':'KOReader', 'AppFlowy-IO/AppFlowy':'AppFlowy',
    'microsoft/PowerToys':'PowerToys', 'iSoron/uhabits':'Loop 习惯追踪',
}
# Limit the excerpts to descriptions of the task. Skip logs, contact information,
# attachment links, environment dumps and untrusted markup.
NOISE=re.compile(r'crash|segfault|stacktrace|copyright|telemetry|API\b|exception|duplicat(?:e|ed) (?:issue|bug)|translation|译文|翻译|闪退|崩溃|报错|内存|devtool|localhost|data loss|security|vulnerab|exploit|password|\.exe\b',re.I)
PRIVATE=re.compile(r'@|https?://|www\.|[A-Fa-f0-9]{24,}|\d{8,}|(?:[A-Za-z]:\\|/home/|/Users/)|[\w-]{42,}|[<>]|token\b|[^\w]key[:=]',re.I)
NEED=re.compile(r"\b(?:I|I've|we|our|my)\b|我|每次|经常|用户",re.I)
FRICTION=re.compile(r"struggl|hard to|can['’]?t|cannot|have to|need to|only|want to|wish|drain|instead|unable|have trouble|doesn['’]t|do not|does not|no way|without|takes|not be|again|lose|when |every time|需要|只能|无法|找不到|不能|希望|不方便|必须|很难|没法",re.I)
RULES=[
    ('education',r'\b(?:flashcards?|lesson|decks?|learners?|learning|studying|quiz|reviewing|hints?)\b|单词|闪卡|复习|课程|学习|练习|记忆卡'),
    ('mind',r'\b(?:mood|anxiety|habit|focus|distraction|meditation|anxious)\b|分心|焦虑|情绪|习惯|冥想'),
    ('knowledge',r'\b(?:book|books|reading|reader|notebooks?|taking notes|highlighting|bookmark|annotation|epub|pdfs?)\b|书签|划线|阅读|摘录|笔记|批注'),
    ('product',r'notification|task list|reminders?|filters?|calendar|first.time|confus|accessibility|workflow|overdue|screen reader|discoverab|shortcut|one.click|界面|引导|导航|提醒|误触|快捷键|通知|待办|分组'),
]


def report(project,issue,now):
    if ('pull_request' in issue or issue.get('state')!='open'
            or issue.get('user',{}).get('type')!='User'):return
    dt=datetime.fromisoformat(issue['created_at'])
    if dt.tzinfo is None or not timedelta(0)<=now-dt<timedelta(days=7):return
    number=issue['number']
    url=f'https://github.com/{project}/issues/{number}'
    if not str(number).isdigit() or url.casefold()!=issue['html_url'].casefold():return
    title=re.sub(r'^\s*(?:\[(?:fr|feature request|bug|feature)\]|fr:)\s*:?\s*','',issue['title'],flags=re.I).strip()
    by=issue['user']['login']
    raw=issue.get('body') or ''
    if not re.fullmatch(r'[a-zA-Z\d-]{1,39}',by) or not 6<=len(title)<=100 or PRIVATE.search(title):return
    if NOISE.search(title) or BLOCKED.search(title+raw) or EXCLUDE.search(raw):return
    body=re.sub(r'<!--.*?-->|' + chr(96)*3 + r'.*?' + chr(96)*3,'',raw,flags=re.S)
    for para in re.split(r'\n\s*\n|^#{1,6}\s+.*$',body,flags=re.M):
        para=' '.join(para.split())
        if not 32<=len(para)<=445 or para.startswith(('- [','* [','>','_','!','|')):continue
        if NOISE.search(para) or PRIVATE.search(para) or not NEED.search(para) or not FRICTION.search(para):continue
        tag=next((t for t,pattern in RULES if re.search(pattern,title+' '+para,re.I)),None)
        if not tag:continue
        # Knowledge is a subtopic in the public library, not a legacy archive section.
        rendered=card('product' if tag=='knowledge' else tag,
                      by+' · '+PROJECTS[project]+' · GitHub',dt.astimezone(now.tzinfo).strftime('%Y-%m-%d %H:%M'),
                      url,title,para)
        return rendered.replace('<article ',f'<article data-feedback="{tag}" ')


def recent(now,fetch=fetch_json):
    def read(project):
        try:
            issues=fetch('https://api.github.com/repos/'+project+'/issues?state=all&per_page=40&sort=created&direction=desc')
            if not isinstance(issues,list):raise ValueError('missing list')
        except (OSError,ValueError,subprocess.SubprocessError):
            print('未读到产品反馈',project)
            return ''
        cards=[]
        for issue in issues:
            try:
                hit=report(project,issue,now)
                if hit:cards.append(hit)
            except (KeyError,TypeError,ValueError,AttributeError,OverflowError):
                continue
        return ''.join(cards)
    with ThreadPoolExecutor(3) as pool:
        return ''.join(pool.map(read,PROJECTS))
