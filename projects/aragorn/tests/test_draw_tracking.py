import unittest
from draw_tracking import install, summarize

class Fake:
    def __init__(self):
        self.initial=["a","b"]; self.lib=["e","d","c"]; self.round=3
        self.table=self; self.events=[]
    def note(self,event,**kw): self.events.append(dict(event=event,**kw))
    def draw(self,k=1,source=None):
        for _ in range(k):
            if self.lib:self.lib.pop()
    def access(self,name,kind="other"): pass

class DrawTests(unittest.TestCase):
    def test_order_and_source(self):
        install(Fake); g=Fake()
        g.draw(2,"Engine"); g.draw(); g.access("t","tutor")
        r=summarize(g.events)
        self.assertEqual((r["c"]["ordinal"],r["d"]["ordinal"],r["e"]["ordinal"]),(3,4,5))
        self.assertEqual(r["e"]["origin"],"normal")
        self.assertEqual(r["d"]["source"],"Engine")
        self.assertIsNone(r["t"]["ordinal"])
        self.assertEqual(r["a"]["origin"],"opening")

if __name__=="__main__":unittest.main()
