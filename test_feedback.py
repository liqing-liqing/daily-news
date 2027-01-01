"""Editorial cases and first-party user reports must remain distinct from sales."""
from datetime import datetime
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import curation
import feedback
from focus import arrange
from timeline import collect

NOW=datetime.fromisoformat('2027-01-01T18:00:00+08:00')
REPO='readest/readest'
ISSUE=dict(number=12,html_url='https://github.com/readest/readest/issues/12',
           user=dict(login='reader',type='User'),created_at='2026-12-31T20:12:00Z',state='open',
           title='阅读时怎样调亮屏幕',body='我付费订阅之后，每次看书想调整亮度都需要离开当前页面，我希望能在阅读页里直接完成。')


class FeedbackTests(unittest.TestCase):
    def test_content_wins_over_repository_and_payment_words(self):
        card=feedback.report(REPO,ISSUE,NOW)
        feed,_,_=arrange('<section id="brief">'+card+'</section>')
        rows=collect({'2027-01-01':dict(feed=feed,focused=True)})
        result=curation.edit(rows,'2027-01-01',[])
        self.assertEqual(len(result),1)
        item=result[0]
        self.assertEqual(item['at'],'2027-01-01 04:12')
        self.assertEqual((item['topic'],item['desk']),('knowledge','vertical'))
        self.assertEqual(item['proof'],'用户反馈')
        self.assertTrue(item.get('selected'))
        self.assertIn('reader · Readest',item['source'])

    def test_do_not_mirror_private_data_or_promotions(self):
        for change in [dict(state='closed'),dict(user=dict(login='bot',type='Bot')),
                       dict(pull_request={}),dict(created_at='2027-01-05T00:02:00Z'),
                       dict(created_at='2025-01-05T00:02:00Z'),dict(title='https://example.com/file'),
                       dict(html_url='https://example.org/issues/12'),dict(body='Suggest an improvement'),
                       dict(body=ISSUE['body']+' user@example.org'),dict(body=ISSUE['body']+' https://xhslink.com/a'),
                       dict(body=ISSUE['body']+' 我的电话 13500000000'),dict(body=ISSUE['body']+' 加群')]:
            with self.subTest(change=change):
                self.assertFalse(feedback.report(REPO,dict(ISSUE,**change),NOW))

    def test_bad_feeds_do_not_block_other_projects(self):
        def read(url):
            if REPO in url:return [None,{},ISSUE]
            raise ValueError()
        with patch.dict(feedback.PROJECTS,{REPO:'Readest','x/y':'X'},clear=True):
            self.assertEqual(feedback.recent(NOW,read).count('<article'),1)

    def test_which_studies_are_recent(self):
        cases=json.loads(Path('cases.json').read_text())
        studies=[row for row in cases if row.get('study')]
        ids=[row['study']['id'] for row in studies]
        self.assertEqual(len(ids),len(set(ids)))
        for row in studies:
            s=row['study']
            self.assertIn(s['kind'],('need','design','business'))
            self.assertRegex(s['id'],r'^[a-z][a-z0-9-]*$')
            self.assertTrue(s['focus'] and s['limit'] and row['test'])
            self.assertEqual(len(s['parts']),3)
            self.assertTrue(all(title and body for title,body in s['parts']))
        self.assertFalse(curation.valid(dict(studies[0],study={'related':['ref','https://xhslink.com/a']})))
        before=curation.edit([],'2026-12-31',cases)
        self.assertNotIn('winklingo',[i['study']['id'] for i in before if 'study' in i])
        self.assertIn('buffer',[i['study']['id'] for i in before if 'study' in i])
