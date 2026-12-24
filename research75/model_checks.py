import unittest
from research75.models import *

class ModelTests(unittest.TestCase):
    def test_no_template_overlap(self):
        cases,text,labels,folds=data()
        self.assertEqual(len(cases),68)
        self.assertEqual(sorted(i for _,t in folds for i in t),list(range(68)))
        for a,b in folds:self.assertFalse({text[i] for i in a}&{text[i] for i in b})

    def test_edges(self):
        f=graph_features("k=load()\nk.sign(msg)")
        self.assertIn("load:receiver:sign",f)
        self.assertNotIn("load:receiver:sign",graph_features("k=load()\nk=other\nk.sign(msg)"))

    def test_scores(self):
        self.assertEqual(score(np.array(["unknown"]),np.array(["signature"]))["false_on_controls"],1)

    def test_comparable(self):
        a,b,c=[read(STUDY/f"D{d}_PILOT.json") for d in (73,74,75)]
        for result in (b,c):
            self.assertEqual(result["scores"]["rules"],a["scores"]["rules"])
            self.assertEqual([(x["id"],x["fold"]) for x in a["cases"]],[(x["id"],x["fold"]) for x in result["cases"]])
            self.assertEqual(result["parse_failures"],4)
        self.assertEqual(len(b["models"]),3)
        self.assertEqual(len(a["scores"]),5)
        self.assertEqual(len(c["scores"]),3)
