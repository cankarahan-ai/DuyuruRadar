import unittest
import json
import core
from experiment import summary
from evaluate import score,metrics

class Evaluation(unittest.TestCase):
    def test_cases(self):
        cases=json.loads((core.ROOT/'tests/cases.json').read_text(encoding='utf8'))
        self.assertEqual([8,4],[sum(c['split']==s for c in cases) for s in ('geliştirme','sınama')])
        for c in cases:
            raw=dict(events=[dict(kind=k,line=n) for k,n,d,t in c['expected']])
            self.assertTrue(score(c['expected'],core.validate(raw,core.lines_of(c['text'])))['exact'])

    def test_summary(self):
        def row(ok):
            return {'rows':[dict(case=dict(name='Test'),exact=ok,fp=int(not ok))]}
        self.assertIn('düzeltilen senaryolar — Test', summary(dict(runs=dict(v1=row(False),v2=row(True)))))
        self.assertIn('kaybedilen senaryolar — Test', summary(dict(runs=dict(v1=row(True),v2=row(False)))))

    def test_f1(self):
        self.assertEqual(metrics([dict(tp=12,fp=3,fn=2,exact=False)])['f1'],0.828)
