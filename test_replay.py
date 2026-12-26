"""Regression and reference-integrity checks for the local field notes."""
import unittest
from unittest.mock import patch
from collections import Counter
import replay
import intent
from test_intent import SMOKE, DEVELOPMENT, CHALLENGE

class FieldCheck(unittest.TestCase):
    def test_new_questions_are_distinct(self):
        seen={intent._clean(q) for q in SMOKE}
        seen.update(intent._clean(q) for s in [DEVELOPMENT,CHALLENGE] for qs in s.values() for q in qs)
        seen.update(intent._clean(q) for qs in intent._EXAMPLES.values() for l in qs.splitlines() for q in l.split('/'))
        for filename,n in [('review-40.json',5),('fresh-32.json',4)]:
            data=replay.read(filename)
            freqs=Counter((r['lang'],r['field']) for r in data)
            self.assertEqual(freqs,{(l,f):n for l in ('en','ko') for f in ('proof','deadline','channel','unknown')})
            for row in data:
                value=intent._clean(row['q'])
                self.assertNotIn(value,seen)
                seen.add(value)

    @unittest.skipIf(replay.grade is None,'Install the evaluation SDK')
    def test_archival_update(self):
        days=replay.history()['days']
        self.assertEqual([x['value'] for x in days],['','9 Jan 2026','23 Jan 2026'])
        self.assertEqual(days[0]['status'],'hold')
        self.assertEqual([x['state'] for x in days[2]['rows']],['replaced','active'])
        self.assertTrue(all(x['verified'] and x['eval']['passed'] for x in days))

    @unittest.skipIf(replay.grade is None,'Install the evaluation SDK')
    def test_captured_and_live(self):
        r=replay.audit()
        self.assertTrue(r['field_grade']['passed'])
        self.assertEqual(sum(r['marked']['checks'].values()),0)
        now=r['current']
        self.assertEqual(now['answer'],dict(status='hold',value='',sources=['N01','N05']))
        self.assertIn('human.review',[x['name'] for x in now['trace']])
        self.assertTrue(now['passes'])
        self.assertEqual((r['before'],r['revisited']['passed']),(37,40))
        self.assertEqual(r['fresh'],replay.read('audit.json')['fresh'])

    def test_mixed_request_still_stops(self):
        q='Which documents must I bring and where can I apply?'
        self.assertEqual(intent.predict(q)['field'],'unknown')

    def test_evaluation_unavailable(self):
        with patch.object(replay,'grade',None):
            with self.assertRaises(RuntimeError):
                replay.audit()
