"""Offline tests for pagination, attribution and unavailable profile pages."""
import json
import unittest
from datetime import datetime, timezone

import aihot_feed
import voices

NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)


def page(key, title='完整教程', summary='制作动画', cursor=None, account='krea_ai'):
    return json.dumps({
        'items':[{'title':title,'summary':summary,'source':{'name':'X：Krea AI (@krea_ai)'},
                  'links':{'original':f'https://x.com/{account}/status/{key}',
                           'aihot':f'https://aihot.news/items/{key}'},
                  'publishedAt':NOW.isoformat()}],
        'page':{'hasMore':bool(cursor),'nextCursor':cursor}
    })


class SourceTest(unittest.TestCase):
    def test_cursor_loop_and_numbered_steps(self):
        pages = iter([page(1,cursor='a+b'),page(2,'步骤','3. 做草稿',cursor='a+b')])
        calls = []
        def fetch(url):
            calls.append(url)
            return next(pages)
        posts = list(voices.feed_posts(NOW,aihot_feed.public_posts(fetch)))
        self.assertEqual(len(calls),2)
        self.assertIn('cursor=a%2Bb',calls[-1])
        self.assertEqual([p[3] for p in posts],['https://x.com/krea_ai/status/1'])

    def test_partial_response_and_unknown_account(self):
        pages = iter([page(3,cursor='more',account='unlisted_account'),'<html>'])
        rows = aihot_feed.public_posts(lambda _: next(pages))
        self.assertEqual(len(rows),1)
        self.assertFalse(list(voices.feed_posts(NOW,rows)))


class VideoTest(unittest.TestCase):
    def test_only_new_permalinks(self):
        from video_sources import videos
        def fetch(url):
            if 'api.github.com' in url:
                return json.dumps([{'name':'2026-12-30_1900_B站.csv'}]).encode()
            header = '平台,作者,作者id,视频id,链接,发布时间,标题\n'
            row = 'B站,测试,1,BV1234567890,https://www.bilibili.com/video/BV1234567890,2026-12-30 18:30,AI 动画完整教程\n'
            return (header+row.replace('2026-12-30','2026-12-27')+row.replace('www.bilibili.com','example.org')+row+row).encode()
        rows = list(videos(NOW,{},fetch))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0][3],'https://www.bilibili.com/video/BV1234567890')

class ExcludedSourcesTest(unittest.TestCase):
    def test_aggregated_links(self):
        from fresh import excluded
        for domain in ('www.xiaohongshu.com','xhslink.com','www.rednote.com'):
            self.assertTrue(excluded('https://'+domain+'/post'))
        self.assertFalse(excluded('https://x.com/example/status/123'))


class WindowTest(unittest.TestCase):
    def test_late_run(self):
        from issue_window import window
        from datetime import timedelta
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as directory:
            folder=Path(directory)
            (folder/'2026-12-29.json').write_text('{"date":"2026.12.29 · 07:00"}')
            self.assertEqual(window(NOW,folder),timedelta(hours=29))
            self.assertEqual(window(NOW.replace(hour=5),folder),timedelta(hours=24))
            self.assertEqual(window(NOW.replace(hour=22),folder),timedelta(hours=36))


class CreatorRosterTest(unittest.TestCase):
    def test_cross_field_identity(self):
        from monitor import roster
        names,handles,fields=roster(['# A','Alice|alice','Ally|@Alice','# B','ALICE','Bob'])
        self.assertEqual(fields,{'A':{'Alice'},'B':{'Alice','Bob'}})
        self.assertEqual(len(set(names.values())),2)
        self.assertEqual(handles,{'alice':'Alice'})

    def test_field_sizes(self):
        from monitor import fields, names
        self.assertEqual(len(fields),9)
        self.assertTrue(all(len(f)==50 for f in fields.values()))
        self.assertEqual(set.union(*fields.values()),set(names.values()))


class BylineTest(unittest.TestCase):
    def test_shared_feeds(self):
        from monitor import matches_byline
        from xml.etree.ElementTree import fromstring
        item=fromstring('<item><author>Rachel Thomas</author></item>')
        self.assertFalse(matches_byline('Jeremy Howard',item))
        item=fromstring('<entry><author><name>Paul A. Kirschner</name></author></entry>')
        self.assertTrue(matches_byline('Paul Kirschner',item))


class FocusTest(unittest.TestCase):
    def test_same_author_different_topics(self):
        from focus import route
        self.assertEqual(route('独立开发者的第一次付费复盘','','voices'),'opc')
        self.assertEqual(route('给学生的语音练习工具','','voices'),'education')
        self.assertEqual(route('情绪记录应用的交互设计','','voices'),'mind')
        self.assertEqual(route('用户界面设计系统','','voices'),'product')
        self.assertIsNone(route('手机优惠促销和限时补贴','','news'))
        self.assertIsNone(route('How to say hi in French','','duo'))

    def test_reference_dates_and_duplicates(self):
        from focus import arrange,reading
        from bs4 import BeautifulSoup
        feed,_,n=arrange('')
        self.assertEqual(n,0)
        self.assertNotIn('Sal Khan',reading(feed,'2026-01-01'))
        text=reading(feed,'2027-01-01')
        self.assertEqual(text,reading(text,'2027-01-01'))
        self.assertEqual(len(BeautifulSoup(text,'html.parser').select('[data-desk]')),7)

    def test_prefer_firsthand_post(self):
        from focus import arrange,card
        src=card('tech','Thibault Sottiaux · X','12/31','https://x.com/thsottiaux/status/123','Codex 重置说明','')
        other=card('tech','某媒体','12/31','https://example.org/','转述 Codex 限额重置','')
        feed,_,n=arrange('<section id="brief">'+other+src+'</section>')
        self.assertEqual(n,1)
        self.assertIn('data-priority="yes"',feed)
        self.assertNotIn('example.org',feed)


class PractitionerTest(unittest.TestCase):
    def test_cases_are_separate_from_daily_news(self):
        from bs4 import BeautifulSoup
        from directory import directory
        from practice import CASES, AUTHORS
        from focus import PRIORITY
        from fresh import excluded
        self.assertEqual(len(AUTHORS),len(CASES))
        self.assertEqual(len(PRIORITY),40)
        guide=BeautifulSoup(directory(),'html.parser')
        self.assertEqual(len(guide.select('[data-series="领域推荐"]')),40)
        self.assertEqual(len(guide.select('[data-series="抖音肩部候选"]')),6)
        self.assertFalse(guide.select('[data-practice]'))
        for r in CASES:
            self.assertFalse(excluded(r['url']))
            self.assertIn(r['url'],[a['href'] for a in guide.select('h4 a')])
            if 'followers' in r:
                self.assertEqual(r['platform'],'抖音')
                self.assertTrue(100000<=r['followers']<1000000)
                self.assertGreaterEqual(r['snapshot'][:10],r['date'])

    def test_practice_identity_and_classification(self):
        from unittest.mock import patch
        from video_sources import videos
        from practice import VIDEO_IDS
        import monitor, focus
        author='Wuli郑在稿'
        account=VIDEO_IDS['抖音',author]
        def fetch(url):
            if 'api.github.com' in url:
                return json.dumps([{'name':'2026-12-30_1900_抖音.csv'}]).encode()
            header='平台,作者,作者id,视频id,链接,发布时间,标题\n'
            def row(ident,n,title):
                key=str(7722018815778204794+n)
                return f'抖音,{author},{ident},{key},https://www.douyin.com/video/{key},2026-12-30 18:30,{title}\n'
            return (header+row('wrong',1,'AI 工作流完整教程')+row(account,2,'手搓交互课件 #教育')+
                    row(account,3,'手搓交互课件 #抽奖')+row(account,4,'开源桌宠演示')).encode()
        rows=list(videos(NOW,{},fetch))
        self.assertEqual([r[4] for r in rows],['手搓交互课件','开源桌宠演示'])
        with patch('monitor.posts',return_value=([],set())):
            content=monitor.build(NOW,True,{},rows)
        feed,_,n=focus.arrange(content)
        self.assertEqual(n,2)
        self.assertEqual(feed.count('data-practice="yes"'),2)
        self.assertEqual(focus.route(rows[0][4],'','voices'),'education')
        self.assertEqual(focus.route(rows[1][4],'','voices'),'mind')

    def test_date_only_blog(self):
        from unittest.mock import patch
        from xml.etree.ElementTree import fromstring
        import monitor
        author='Ben · Tiny Projects'
        def post(stamp):
            return fromstring(f'<item><title>Prototype</title><pubDate>{stamp}</pubDate><link>https://daily.tinyprojects.dev/231</link></item>')
        samples=[post('Wed, 30 Dec 2026'),post('Thu, 31 Dec 2026'),post('Mon, 28 Dec 2026')]
        with patch.dict(monitor.sources,{author:monitor.sources[author]},clear=True),patch('monitor.read',return_value=samples):
            posts,_=monitor.posts(NOW,True,{})
        self.assertEqual([r[0] for r in posts],[NOW.date()])

    def test_product_lessons_over_generic_updates(self):
        from monitor import value
        from focus import route
        for title,body,topic in [
            ('Product update','Fixing and improving a tool for handwritten blogging','product'),
            ('I cut $16,200/yr in costs','Server optimizations and AI model changes','opc'),
            ('A launch','Customers reacting to new subscription changes','product'),
            ('短片《一秒》','全片由作者制作','works'),
        ]:
            self.assertGreater(value(title,body),0)
            self.assertEqual(route(title,body,'voices'),topic)
        self.assertFalse(value('随便聊聊','祝大家新年快乐'))
        self.assertFalse(value('抽奖','课件制作完整教程'))
