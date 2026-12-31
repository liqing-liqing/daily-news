"""Build each issue against earlier Beijing dates, not earlier builds today."""
from bs4 import BeautifulSoup
from urllib.parse import parse_qsl,urlsplit,urlencode
from collections import defaultdict
import re,json

def canonical(url):
    u=urlsplit(url)
    query=sorted((k,v) for k,v in parse_qsl(u.query) if not k.lower().startswith(('utm_','fbclid','gclid','spm','ref_src')))
    host=(u.hostname or '').removeprefix('www.')
    if host in ('x.com','twitter.com') and '/status/' in u.path:
        return 'x:'+u.path.split('/status/')[1].split('/')[0]
    return host+u.path.rstrip('/')+'?'+urlencode(query)

def title(s):
    return re.sub(r'[^a-z0-9一-鿿]+','',s.lower().replace('人工智能','ai').replace('正式发布','发布'))

class Index:
    def __init__(self):
        self.links=set()
        self.titles=set()
        self.grams=defaultdict(set)
    def add(self,url,raw):
        link=canonical(url)
        text=title(raw)
        if link in self.links or (len(text)>=8 and text in self.titles):return False
        self.links.add(link)
        self.titles.add(text)
        if len(text)<12:return True
        grams={text[i:i+3] for i in range(len(text)-2)}
        counts=defaultdict(int)
        for g in grams:
            for old in self.grams[g]:counts[old]+=1
        duplicate=False
        for old,common in counts.items():
            if common<0.52*min(len(grams),len(old)-2):continue
            if set(re.findall(r'\d+',old))!=set(re.findall(r'\d+',text)):continue
            if any(t in text and t not in old for t in ('实测','评测','教程','复现','修复','更新','对比','实战','开源','benchmark','review','tutorial')):continue
            if common>=0.50*max(len(grams),len(old)-2) or old in text:
                duplicate=True
                break
        if not duplicate:
            for g in grams:self.grams[g].add(text)
        return not duplicate

def excluded(url):
    host=(urlsplit(url).hostname or '').rstrip('.').lower()
    return any(host==domain or host.endswith('.'+domain)
               for domain in ('xiaohongshu.com','xhslink.com','rednote.com'))

def dedup(day,folder,feed,nav):
    idx=Index()
    for p in sorted(folder.glob('????-??-??.json')):
        if p.stem>=day:continue
        old=BeautifulSoup(json.loads(p.read_text())['feed'],'html.parser')
        for a in old.select('h4 a, #radar a'):idx.add(a['href'],a.get_text())
    soup=BeautifulSoup(feed,'html.parser')
    menu=BeautifulSoup(nav,'html.parser')
    # Third-party aggregators may still link to excluded platforms.
    for card in soup.select('article, #radar details'):
        if any(excluded(a['href']) for a in card.select('a[href]')):
            card.decompose()
    news=0
    for sid in ['brief','voices','aihot','news','education','product','mind','radar']:
        s=soup.find(id=sid)
        if not s:continue
        tab=menu.find(href='#'+sid)
        if sid=='radar':
            for d in s.select('details'):
                if not d.find('br'):
                    a=d.find('a')
                    if a and not idx.add(a['href'],d.summary.get_text()):d.decompose()
                else:
                    for p in d.find_all('p'):
                        if p.a and not idx.add(p.a['href'],p.a.get_text()):p.decompose()
                    n=len(d.find_all('a'))
                    if n:d.summary.string=f'新收录创意 · {n} 条'
                    else:d.decompose()
            for h in s.find_all('h3'):
                if not h.find_next_sibling() or h.find_next_sibling().name!='details' or not h.find_next_sibling().find('summary') or h.find_next_sibling().find('br'):h.decompose()
            if not s.find('details'):s.append('本期没有新的创意作品。')
            continue
        for card in s.find_all('article'):
            a=card.select_one('h4 a')
            if a and not idx.add(a['href'],a.get_text()):card.decompose()
        more=s.select_one('.more')
        if more:
            m=len(more.find_all('article'))
            if not m:more.decompose()
            elif not s.find('article',recursive=False):more.summary.decompose();more.unwrap()
            else:more.summary.string=f'更多科技动态 · {m} 条'
        n=len(s.find_all('article'))
        if sid in ('aihot','news'):
            news+=n
            tab.string=re.sub(r'\d+$',str(n),tab.get_text())
        if not n:
            s.decompose();tab.decompose();continue
        if sid=='brief':continue
        if sid=='voices':
            authors={a.small.get_text().split(' · ')[0] for a in s.find_all('article')}
            s.h2.small.string=str(n)
        elif s.h2.small:s.h2.small.string=str(n)
        if not n and not s.find('p',recursive=False):s.h2.insert_after('本期暂无新增，往期可通过日期查看。')
    return str(soup),str(menu),news
