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

    def test_no_profile_data(self):
        self.assertFalse(list(voices.red_notes(NOW,lambda _: b'<html></html>')))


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
