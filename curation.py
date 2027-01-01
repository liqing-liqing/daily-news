"""Make one reading view from the whole archive. Never re-date a case or delete an issue."""
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from fieldnotes import BLOCKED, EXCLUDE
from fresh import canonical, excluded, title as normalize

DESKS = {
    'opc':'独立创业与变现', 'product':'产品设计与体验', 'ideas':'创意与机会',
    'behavior':'用户心理与行为', 'vertical':'领域产品', 'tech':'新技术与能力',
}
SUBTOPICS = {'education':'教育产品','knowledge':'知识工具','mind':'情绪产品','works':'新作品'}
BUSINESS = re.compile('首单|第一笔|首批用户|付费订阅|付费人数|付费率|自然流量|试用转化|获客|订阅收入|付费用户|付费功能|付费客户|续费|买断|退款|付费转化|流失率|每月收入|月收入|月营收|定价策略|预订者|首批客户|MRR')
BEHAVIOR = re.compile('拖延|成瘾|分心|注意力|打卡|自控|习惯|内疚|使用动机|认知偏差|选择过载|奖励机制|心理负担')
JUNK = re.compile('华尔街|曝光|终极|大礼|资本|市场份额|市值|资本重估|跑分|参数量|融资|上市公司|传闻|爆料|发布会|战报|营销号|领券|促销|故障通报|年度精选|推理榜|排行榜登顶|代金券|年终总结|转发抽|新年快乐|限免|优惠|广告位|译文待校对|https?://|[▁�]|(.{3,14})' + r'\1{2}')
QUALITY = {
    'opc':(BUSINESS, re.compile('客户|用户|试用|首单|收入|成本|订阅|转化|复盘|定价|付费|亏损')),
    'product':(re.compile('交互|体验|用户研究|设计|导航|反馈|测试|原型|动效|访谈|无障碍|等待|对比'),re.compile('用户|选择|按钮|步骤|组件|交互|表单|设计师|任务|误触|操作|界面|比较|页面')),
    'behavior':(BEHAVIOR,re.compile('提醒|干预|研究|任务|完成|实验|使用|练习|用户|行为|选择')),
    'vertical':(re.compile('教学|读写|学习|课程|记忆|课堂|学生|练习|焦虑|情绪|孤独|陪伴|正念|复习|笔记|思维导图|文献|知识库|转写|阅读|写作'),re.compile('比较|研究|反馈|任务|分享|练习|测试|试验|实现|帮助|教师|自动|工具|如何|引导|互动|体验|检索|提取|设置|支持|生成|标注|检验')),
    'ideas':(re.compile('作品|工作流|交互|工具|画布|创作|动画|复刻|浏览器|视频|设计|教程|镜头|原型|制作|插件|演示|模拟器|剪辑|可视化'),re.compile('省去|无需|拖动|分步|改成|自动|搭建|自己做|变成|一步步|复用|只需|重现|演示|比较|试着|借鉴|组合|直接|减少|缩小|不用|无需|播放|生成')),
    'tech':(re.compile('开源|实测|教程|接入|实战|演示|离线|工作流|生成|实时|编辑器|插件|多模态|编程|识别|渲染|脚本|语音|视频|浏览器'),re.compile('实测|复现|拖拽|一键|演示|教程|代码示例|自动|识别|省去|无需|在本地|工作流|对照|不用|直接在|实时|导出')),
}


def section(item):
    text=item['title']+' '+item['body']
    topic=item['topic']
    if not item.get('test'):
        if not item.get('feedback') and BUSINESS.search(text):return 'opc'
        if BEHAVIOR.search(text) and (topic=='mind' or BEHAVIOR.search(item['title'])):return 'behavior'
    if topic in ('knowledge','education','mind'):return 'vertical'
    if topic=='works':return 'ideas'
    return topic


def meaningful(item):
    t,b=item['title'],item['body']
    if not item['source'] or len(re.findall('[一-鿿]',t))<3 or len(re.findall('[一-鿿]',b))<18:return False
    if JUNK.search(t+b) or EXCLUDE.search(t+b) or len(t)>68 or len(b)>320:return False
    extra=normalize(b).replace(normalize(t),'')
    if len(extra)<20 or item.get('collected'):return False
    # A price, an endorsement, or a bare release notice alone is not a case.
    if item.get('reference'):return True
    if item.get('feedback'):
        return bool(re.search('希望|每次|无法|找不到|只能|我想|不得不|不方便|看不|没能|丢失|不能|需要|我们|我的',b))
    if 'thsottiaux/status/' in item['url'] and re.search('重置|额度|限额|限制',t+b):return True
    if re.match(r'^(?:[0-9]+[.、]|新年好|大家好.{0,6}新年)',b):return False
    if 'V2EX' in item['source'] and re.search('接前贴|官网：|开源书|新年好',b):return False
    if item['desk']=='product' and not re.search('等待反馈|表单|分组|误触|流程|点击|操作按钮|菜单|访谈|测试|跳转|任务|通知|[用点打]开|输入|关闭|设计思考|可用性|找不到|对比|引导|登陆|登录|用户研究',b):return False
    if item['desk']=='opc':
        concrete=re.search('付费订阅|首批用户|付费人数|试用转化|付费率|订阅收入|付费用户|付费客户|首单|首批客户|流失率|定价策略|转化率|付费功能|买断|客单价|每月收入|月收入|退款|付费转化|续费|月营收|MRR',b)
        if not concrete or not re.search('从.{1,35}到|[0-9]|付费反馈|试卖|尝试|改成|我们|我[把做用]|降[低至]|收[到取]|失去|原因|放弃|停服|停止|决定|免费|试用',b):return False
    if item['desk']=='tech' and re.search('开服|游戏《|上架|确认将登陆|论文|临界点|手段|[？?]$',t):return False
    if item['source'].startswith(('IT之家','IT 之家','AIHOT')) and not re.search('耗时|用时|复刻|对比演示|操作步骤|工作流拆解|实测.{0,24}[0-9]+(?:秒|分钟|次|%)',b):return False
    if item['desk']=='tech' and re.search('芯片|评测榜|显卡|电池|跑分|市占率|登顶|参数|配置曝光|预览客户|曝光',t):return False
    return all(rule.search(t+' '+b) for rule in QUALITY[item['desk']])


def key(url):
    return canonical(url.split('?source=rss')[0])


def valid(row):
    urls=[row['url']]
    if row.get('credit'):urls.append(row['credit'][1])
    if row.get('study',{}).get('related'):urls.append(row['study']['related'][1])
    return (all(url.startswith('https://') and urlsplit(url).hostname and not excluded(url) for url in urls)
            and not BLOCKED.search(' '.join([row['source'],row['title'],row['body'],*urls])))


def edit(items,current,cases=None):
    if cases is None:cases=json.loads(Path('cases.json').read_text())
    notes={key(r['url']):r for r in cases if r['at'][:10]<=current and valid(r)}
    existing={key(row['url']):row for row in items if valid(row)}
    # Prefer the reviewed text, retaining byline flags from the daily index.
    result=[]
    linked={key(r['credit'][1]) for r in notes.values() if r.get('credit')}
    for url,note in notes.items():
        old=existing.pop(url,{})
        item={k:old[k] for k in ('priority','practice','voice','image') if k in old}
        item.update(note,selected=not note.get('catalogOnly',False))
        item['desk']=section(item)
        result.append(item)
    for url,row in existing.items():
        if url in linked:continue
        item=dict(row,desk=section(row))
        if meaningful(item):
            item['selected']=True
            if item['desk']=='opc' and not item.get('feedback'):
                item['proof']='作者自述' if 'Hacker News · 本人回复' in item['source'] else '经营线索'
            elif item.get('credit') and 'AI' in item['credit'][0]:
                item['proof']='平台转述'
        result.append(item)
    return result
