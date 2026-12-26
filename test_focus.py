import json
import unittest
from unittest.mock import patch
import app, agent, focus, intake, paired_eval, comparison

D=dict(program='repair',day='2026-12-19')

class Preview(unittest.TestCase):
    def test_no_retrieval_before_choice(self):
        with patch.object(agent,'retrieve',side_effect=AssertionError("premature lookup")):
            for q,topic in (("When will I hear back about my application?",'unknown'),
                           ("신청 결과는 언제 알 수 있나요?",'unknown'),
                           ("Where should I send this application?",'channel'),
                           ("신청 마감일은 언제인가요?",'deadline'),
                           ("What do I need to attach?",'proof')):
                ans=focus.prompt(dict(D,question=q))
                self.assertEqual(ans['field'],topic)
                self.assertFalse(set(ans)&{'rows','sources','value','eval'})
                self.assertFalse(set(t['name'] for t in ans['trace'])&{'retrieve','resolve','verify','evaluate'})
                self.assertNotIn(q,json.dumps(ans,ensure_ascii=False))

    def test_question_not_part_of_lookup(self):
        for f in agent.FIELDS:
            payload=dict(D,field=f)
            with self.assertRaises(ValueError):
                intake.chosen(dict(payload,question='What is the deadline?'))
            result=app.perform(intake.chosen(payload))
            self.assertEqual(result['sources'],comparison.SOURCES[f])
            self.assertEqual(result['field'],f)

    def test_requests(self):
        for obj in (None,[],{},dict(D,field='unknown'),dict(D,field=['proof']),dict(D,day='2026-12-90',field='proof')):
            with self.assertRaises(ValueError):intake.chosen(obj)
        for obj in (None,[],{},D,dict(D,question=''),dict(D,question='x'*221),dict(D,question='file',previous='bogus')):
            with self.assertRaises(ValueError):focus.prompt(obj)

    def test_private_examples(self):
        for question in ('Where can I apply? fake@example.invalid', '제 이름은 예시입니다. 신청은 어디로 해요?'):
            data=focus.prompt(dict(D,question=question))
            self.assertEqual(data['reason'],'private')
            self.assertNotIn('fake@',json.dumps(data))
            self.assertNotIn('예시',json.dumps(data,ensure_ascii=False))

    def test_pairs_and_source_ids(self):
        with patch.object(agent,'retrieve',side_effect=AssertionError("early lookup")):
            for row in paired_eval.cases():
                a=focus.prompt(dict(D,question=row['question']))
                self.assertIn(a["status"],['confirm','clarify'])
                self.assertFalse(set(a)&{'rows','sources','value','eval'})
                self.assertNotIn(row['question'],json.dumps(a,ensure_ascii=False))

    @unittest.skipIf(comparison.bench.grade is None,"Requires local SDK")
    def test_reproduce_both_reports(self):
        for run,base,new,n in ((comparison.compare,30,31,60),(paired_eval.paired,34,48,64)):
            report=run()
            self.assertEqual(report['total'],n)
            for k,count in (('submitted',base),('candidate',new)):
                self.assertEqual(report[k]['match'],count)
                self.assertEqual(report[k]['complete'],count)
                self.assertEqual(sum(report[k][x] for x in ['wrong_topic','unnecessary','overreach'])+count,n)
