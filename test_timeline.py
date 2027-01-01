"""Regression tests for module history and rerunning a scheduled build."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

import timeline
from focus import arrange,card


def issue(day,*rows):
    feed,nav,count=arrange('<section id="brief">'+''.join(rows)+'</section>')
    return dict(date=day.replace('-','.')+' · 20:10',feed=feed,nav=nav,count=count,focused=True)


def entry(stamp,slug,topic='works',title=None):
    return card(topic,'作者',stamp,'https://example.org/'+slug,title or slug,'正文示例')


class TimelineTest(unittest.TestCase):
    def test_beijing_year_boundary(self):
        self.assertEqual(timeline.stamp('作者 · 12.31 22:16','2027-01-01'),('2026-12-31 22:16',False))
        self.assertEqual(timeline.stamp('01/01','2027-01-01'),('2027-01-01',False))
        self.assertEqual(timeline.stamp('发布帖','2027-01-01'),('2027-01-01',True))

    def test_accumulate_same_day_and_reclassify(self):
        day='2027-01-01'
        old=issue(day,entry('12/30','older'),entry('12/31 08:00','item?utm_source=foo'))
        current=issue(day,entry('12/31 08:00','item','education','新版'),entry('12/31 18:30','new'))
        for _ in range(2):
            current['feed']=timeline.combine(old,current['feed'])
        items=timeline.collect({day:current,'2026-12-30':issue('2026-12-30',entry('12/30','older'))})
        self.assertEqual([(r['title'],r['topic']) for r in items],[('new','works'),('新版','education'),('older','works')])

    def test_legacy_and_excluded_sources(self):
        raw="""<section id="radar"><details><summary>历史作品</summary>
        <p><small>12.30 · 作者</small><br><a href="https://example.org/1">笔记整理工具</a></p>
        <p><small>12.29 · 作者</small><br><a href="https://xhslink.com/x">过滤</a></p></details></section>
        <section id="voices"><article><div><b>作者名</b><div class="post"><small>X · 12/29</small>
        <h4><a href="https://example.org/2">交互课件</a></h4></div></div></article></section>
        <section id="news">"""+entry('12/31','device',title='笔记本电脑处理器发布')+'</section>'
        items=timeline.collect({'2026-12-31':{'feed':raw}})
        self.assertEqual([r['topic'] for r in items],['tech','knowledge','education'])
        self.assertEqual(items[-1]['source'],'作者名 · X')

    def test_seven_calendar_days_and_older_months(self):
        day='2027-01-01'
        old='2026-12-24'
        issues={day:issue(day,entry('01/01','a'),entry('12/26','b'),entry('12/25','c')),
                old:issue(old,entry('12/24','d'))}
        with TemporaryDirectory() as folder,patch('chinese.render_zh'),patch('focus.reading',return_value=''):
            root=Path(folder)
            timeline.publish_library(issues,root,cases=[])
            data=json.loads(BeautifulSoup((root/'index.html').read_text(),'html.parser').select_one('#dataset').string)
            self.assertEqual([r['title'] for r in data['recent']],['a','b'])
            self.assertEqual(len(data['history']),1)
            older=json.loads((root/data['history'][0]['path']).read_text())
            self.assertEqual([r['title'] for r in older],['c','d'])
            self.assertIn('to=2026-12-24',(root/(old+'.html')).read_text())
        self.assertNotIn('</script>',timeline.inline({'text':'</script>'}))
