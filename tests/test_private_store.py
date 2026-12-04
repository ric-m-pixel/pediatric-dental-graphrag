import base64,gzip,hashlib,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from private_store import load_private_corpus,password_matches,auth_stamp

class PrivateStoreTests(unittest.TestCase):
    def settings(self,raw=b'{"records":[]}'):
        return {'gzip_base64':base64.b64encode(gzip.compress(raw)).decode(),'sha256':hashlib.sha256(raw).hexdigest()}
    def test_round_trip(self):
        self.assertEqual(load_private_corpus(self.settings()),b'{"records":[]}')
    def test_invalid_encoding_and_integrity_fail_closed(self):
        for changes in [{'gzip_base64':'invalid'}, {'sha256':'incorrect'}, {'gzip_base64':123}]:
            s=self.settings();s.update(changes)
            with self.assertRaises(ValueError):load_private_corpus(s)
        with self.assertRaises(ValueError):load_private_corpus({})
    def test_expansion_limit(self):
        with patch('private_store.MAX_BYTES',100):
            with self.assertRaises(ValueError):load_private_corpus(self.settings(b'x'*1000))
    def test_password_and_rotation(self):
        self.assertFalse(password_matches('',''))
        self.assertFalse(password_matches('short','short'))
        self.assertFalse(password_matches('wrong','a-long-test-password'))
        self.assertTrue(password_matches('a-long-test-password','a-long-test-password'))
        self.assertNotEqual(auth_stamp('old'),auth_stamp('new'))
if __name__=='__main__':unittest.main()
