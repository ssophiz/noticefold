import unittest
from unittest.mock import patch
import study

class QuestionAudit(unittest.TestCase):
    def test_lock_and_bilingual_pairs(self):
        sets = study.inputs()
        self.assertEqual([len(s) for s in sets.values()], [96, 64])
        self.assertEqual(sum(r['expected']=='unknown' for r in sets['blind']), 36)
        with patch.object(study,'LOCK','bad'):
            with self.assertRaises(RuntimeError):
                study.verify()

    def test_audit_cannot_grade_arbitrary_text(self):
        with self.assertRaises(ValueError):
            study.walk("a real question")

    def test_every_sample_replays(self):
        scores = study.compare()
        self.assertEqual(scores, study.read("study.json"))
        for panel in scores.values():
            for version in study.VERSIONS:
                v = panel["summary"][version]
                self.assertEqual(v["en"]+v["ko"], v["intent"])
                self.assertEqual(v["intent"], v["complete"])
                self.assertEqual(v["wrongPass"], v["other"]+v["overreach"])

    def test_fix_and_counterexample(self):
        for key, before, after in [("P17-en",False,True),("B02-en",False,False),("B23-ko",True,False)]:
            r = study.walk(key)
            for tag,goal in [("before",before),("after",after)]:
                x = r[tag]
                self.assertEqual(x["intent"], goal)
                self.assertEqual(x["complete"], goal)
                self.assertEqual(x["lookups"], int(not goal))
                self.assertEqual(x["own"], None if goal else True)
                self.assertNotIn(r["question"],str(x))
                self.assertTrue(x["intakeTrace"])
                self.assertEqual(bool(x["ruleTrace"]),not goal)
