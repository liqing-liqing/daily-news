"""Translate public feed text locally during publishing. Never send reader data."""
import re, json, html, hashlib, os
from pathlib import Path

CACHE=Path('archive/zh-cache.txt')
def key(s):
    return hashlib.sha256(s.encode()).hexdigest()[:24]

def render_zh(issues):
    cache=json.loads(CACHE.read_text()) if CACHE.exists() else {}
    cache.update(json.loads(Path('editorial.json').read_text()))
    fields=re.compile(r'(<a href="https://[^"]+">|<p>)([^<>]+)(</a>|</p>)')
    def original(m):
        return html.unescape(m[2]).removesuffix(' ↗').strip()
    def needed(s):
        return not re.search('[一-鿿]',s) and bool(re.search('[a-zA-Z]{2}',s))
    todo={original(m) for d in issues.values() for m in fields.finditer(d['feed']) if needed(original(m)) and key(original(m)) not in cache}
    if todo:
        import ctranslate2,sentencepiece
        folder=Path(os.environ.get('ZH_MODEL','/tmp/translate-en_zh-1_9'))
        tokenizer=sentencepiece.SentencePieceProcessor(model_file=str(folder/'sentencepiece.model'))
        translator=ctranslate2.Translator(str(folder/'model'),device='cpu',compute_type='int8',intra_threads=2)
        texts=sorted(todo)
        tokens=[tokenizer.encode(s.replace('AI ','artificial intelligence ')[:450],out_type=str) for s in texts]
        results=translator.translate_batch(tokens,beam_size=3,max_batch_size=16,max_decoding_length=175,repetition_penalty=1.08)
        for s,r in zip(texts,results):
            zh=tokenizer.decode(r.hypotheses[0]).strip()
            zh=re.sub(r'(?<=[一-鿿]) *, *','，',zh)
            zh=re.sub(r'(?<=[一-鿿]) +(?=[一-鿿])','',zh)
            if not re.search('[一-鿿]',zh) or re.search(r'(.{3,12})\1{3}',zh):
                zh='译文待校对'
            cache[key(s)]=zh
    notes=json.loads(Path('reading.json').read_text())
    def guide(m):
        note=notes.get(key(html.unescape(m[2])))
        return m[1]+'<p>设计思考 · '+html.escape(note)+'</p>' if note else m[0]
    def replace(m):
        s=original(m)
        if not needed(s):return m[0]
        zh=cache[key(s)].replace('▁',' ').replace('QQ',' ').strip()
        if m[1]=='<p>' and (zh.startswith('你的每周') or len(re.findall('[a-zA-Z]',zh))>len(zh)*0.35):return ''
        if m[1]=='<p>' and zh=='译文待校对':return ''
        return m[1]+html.escape(zh)+(' ↗' if m[2].endswith(' ↗') else '')+m[3]
    labels={'英文原帖':'条目（中文译文）','Show HN':'创业者作品分享','EdSurge':'教育科技观察','伯克利 Greater Good':'伯克利幸福科学中心','ScienceDaily':'科学日报','Product Talk':'产品探索专栏','Lenny’s Newsletter':'莱尼产品通讯','NN/g':'尼尔森诺曼用户体验研究'}
    for d in issues.values():
        feed=re.sub(r'(<h4><a [^>]+>([^<]+) ↗</a></h4>)<p>[^<]*</p>',guide,d['feed'])
        feed=fields.sub(replace,feed)
        for a,b in labels.items():feed=feed.replace('>'+a+' ·','>'+b+' ·')
        d['feed']=feed.replace('条英文原帖','条 · 中文译文').replace('产品实验 · Show HN','产品实验 · 创业者作品分享')
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(cache,ensure_ascii=False,sort_keys=True,indent=1))
