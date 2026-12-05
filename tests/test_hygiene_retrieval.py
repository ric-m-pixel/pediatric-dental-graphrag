import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import EvidenceEngine, load_dataset, tokens

class HygieneRetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.e=EvidenceEngine(load_dataset())
    def test_plain_language_questions_retrieve_direct_evidence(self):
        for question, topic in [('brushing','brush'),('flossing','floss'),('How should I brush my teeth?','brush'),('Can my child floss their teeth?','floss')]:
            hits=self.e.search(question,pediatric_only=True)['results']
            self.assertTrue(hits,question)
            self.assertTrue(any(topic in tokens(h['record']['recommended_action']) for h in hits[:6]),question)
            self.assertTrue(all(h['record']['source_id'] in {'S01','S03','S14'} for h in hits))
    def test_combined_question_covers_both_topics(self):
        hits=self.e.search('Can my child brush and floss their teeth?',pediatric_only=True)['results']
        actions=set(t for h in hits[:6] for t in tokens(h['record']['recommended_action']))
        self.assertTrue({'brush','floss'} <= actions)
    def test_unrelated_query_still_abstains(self):
        self.assertFalse(self.e.search('quantum intergalactic spaghetti')['results'])
