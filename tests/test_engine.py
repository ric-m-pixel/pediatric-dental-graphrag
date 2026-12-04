import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import EvidenceEngine,load_dataset,answer_markdown
class RetrievalTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.e=EvidenceEngine(load_dataset())
 def test_no_hit_abstains(self):
  for q in ['', 'quantum intergalactic spaghetti']:
   p=self.e.search(q);self.assertFalse(p['results']);self.assertIn('No sufficiently matching',answer_markdown(p))
 def test_evidence_integrity(self):
  for q in ['platelet counts extraction','chlorhexidine mucositis','orthodontic timing','fluoride','CAR T cytopenia']:
   p=self.e.search(q);self.assertTrue(p['results'],q)
   for h in p['results']:self.assertEqual(h['record'],self.e.records[h['record']['record_id']])
 def test_source_filter(self):
  p=self.e.search('mucositis',source_ids=['S03']);self.assertTrue(p['results']);self.assertTrue(all(h['record']['source_id']=='S03' for h in p['results']))
 def test_pediatric_filter(self):
  p=self.e.search('fluoride',pediatric_only=True);self.assertTrue(p['results']);self.assertTrue(all(h['record']['source_id'] in {'S01','S03','S14'} for h in p['results']))
 def test_review_filter(self):
  p=self.e.search('mucositis',include_flagged=False);self.assertTrue(p['results']);self.assertTrue(all(h['record']['extraction_status']!='needs_human_review' for h in p['results']))
 def test_graph_ablation(self):
  on=self.e.search('mucositis',use_graph=True,k=25);off=self.e.search('mucositis',use_graph=False,k=25)
  self.assertTrue(any(h['graph_boost']>0 for h in on['results']));self.assertTrue(all(not h['graph_paths'] and h['graph_boost']==0 for h in off['results']))
 def test_tension_retrieval(self):
  p=self.e.search('palifermin',source_ids=['S01']);self.assertTrue(any(i['issue_id']=='I01' for i in p['issues']))
 def test_answer_extracts_existing_actions(self):
  p=self.e.search('platelet count');answer=answer_markdown(p)
  for h in p['results'][:6]:self.assertIn(h['record']['recommended_action'],answer)
 def test_graph_links_exist(self):
  for i in self.e.issues.values():
   for rid in i['record_ids']:self.assertTrue(self.e.graph.has_edge(i['issue_id'],rid))
if __name__=='__main__':unittest.main()
