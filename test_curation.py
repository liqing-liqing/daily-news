import json
import unittest
from datetime import datetime
from pathlib import Path
from xml.etree.ElementTree import fromstring

import curation
import fieldnotes

NOW=datetime.fromisoformat('2027-01-01T09:30:00+08:00')
ROW=dict(at='2026-12-31 19:20',topic='works',title='从头做了一款写作工具',url='https://example.com/post',source='一位作者 · V2EX',body='')


class LibraryTests(unittest.TestCase):
    def test_case_quality(self):
        rows=json.loads(Path('cases.json').read_text())
        self.assertEqual({curation.section(x) for x in rows},set(curation.DESKS))
        self.assertEqual(len(set(curation.key(r['url']) for r in rows)),len(rows))
        for row in rows:
            self.assertTrue(curation.valid(row))
            datetime.fromisoformat(row['at'])
            for field in ('title','source','body','proof','test'):self.assertTrue(row[field].strip())

    def test_keep_unselected_with_link_filter(self):
        raw=[ROW,dict(ROW,url='https://example.com/b',body='转自小红书的创作过程'),
             dict(ROW,url='https://example.com/c',credit=['原帖','https://xhslink.com/x'])]
        keep=curation.edit(raw,'2027-01-01',[])
        self.assertEqual([r['url'] for r in keep],[ROW['url']])
        self.assertFalse(keep[0].get('selected'))

    def test_case_must_keep_publication_date_and_original_url(self):
        reviewed=dict(ROW,topic='opc',proof='作者报价',test='问谁会愿意买',body='未披露付费人数')
        items=[dict(ROW,url=ROW['url']+'?utm_source=a',at='2027-01-01',priority=True)]
        merged=curation.edit(items,'2027-01-01',[reviewed])
        self.assertEqual(len(merged),1)
        self.assertEqual(merged[0]['at'],ROW['at'])
        self.assertTrue(merged[0]['priority'] and merged[0]['selected'])
        self.assertEqual(merged[0]['desk'],'opc')
        self.assertFalse(curation.edit([],'2026-12-20',[reviewed]))

    def test_topic_follows_content(self):
        rows=[dict(ROW,body='用户买断专业版可以批量导出笔记，作者分享了首批客户的付费反馈。'),
              dict(ROW,title='比起强制打卡，能不能靠一次提醒养成习惯？',url=ROW['url']+'/other',
                   body='作者给写作任务加了可以跳过的提醒，比较两组用户次日主动使用的次数。')]
        result=curation.edit(rows,'2027-01-01',[])
        self.assertEqual([r['desk'] for r in result],['opc','behavior'])
        self.assertTrue(all(r.get('selected') for r in result))

    def test_generic_questions_and_game_news_are_not_picks(self):
        rows=[dict(ROW,title='大公司决定重新创业',body='市场前景很好的产品，获客成本是多少？用户愿意支付多少？开发一个新的产品到底能否赚钱？'),
              dict(ROW,topic='tech',url=ROW['url']+'/game',title='游戏《新游戏》确认将登陆平台',source='IT之家',
                   body='记者实测，游戏已经上架并支持自动登录，用户打开浏览器可以在本地登记个人账号。')]
        result=curation.edit(rows,'2027-01-01',[])
        self.assertEqual(len(result),2)
        self.assertFalse(any(x.get('selected') for x in result))

    def test_native_atom_author_and_date(self):
        xml="""<entry xmlns="http://www.w3.org/2005/Atom"><title>我给写作练习做了点改动</title>
        <link href="https://www.v2ex.com/t/123#reply9"/>
        <published>2026-12-31T16:18:01Z</published><author><name>abc</name></author>
        <content>我取消了连续打卡的限制，想看看去掉强制的提醒之后有多少人能主动回来完成写作练习。</content></entry>"""
        card=fieldnotes.parse(fromstring(xml),'v2create',NOW)
        self.assertIn('abc · V2EX · 2027-01-01 00:18',card)
        self.assertNotIn('#reply',card)
        self.assertFalse(fieldnotes.parse(fromstring(xml.replace('2026-12-31','2026-11-30')),'v2create',NOW))
        self.assertFalse(fieldnotes.parse(fromstring(xml.replace('连续打卡','小红书')),'v2create',NOW))
        self.assertNotIn('None',card)

    def test_no_invented_excerpt(self):
        self.assertFalse(fieldnotes.excerpt('<p>Article URL: https://example.org</p><p>Comments URL: https://news.ycombinator.com</p>'))
        self.assertIn('付费功能',fieldnotes.excerpt('做了一个小工具。'*80+'把一批文档一次导出是付费功能。'))

    def test_hn_uses_verified_original_only(self):
        quote='When I built my own product my first two paying customers came back after their free trial and asked for an invoice.'
        hits={'hits':[dict(objectID='10',author='jo',comment_text=quote+' appended text')]}
        post=dict(id=10,type='comment',by='jo',time=int(NOW.timestamp()),text=quote)
        def read(url):
            return hits if 'algolia' in url else post
        def fetch():
            return list(fieldnotes.customer_reports(NOW,read))
        self.assertEqual(len(fetch()),1)
        self.assertIn(quote,fetch()[0])
        self.assertNotIn('appended',fetch()[0])
        post['by']='not-jo'
        self.assertFalse(fetch())
        post.update(by='jo',deleted=True)
        self.assertFalse(fetch())
