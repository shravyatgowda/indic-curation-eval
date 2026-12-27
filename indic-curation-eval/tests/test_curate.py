import sys, unittest
sys.path.insert(0, "src")
from curate import clean, dedupe, script_label

class CurateTests(unittest.TestCase):
    def test_redacts_pii(self):
        self.assertEqual(clean("a@b.com 9000000000"), "<EMAIL> <PHONE>")
    def test_script_mix(self):
        self.assertEqual(script_label("ನನ್ನ order"), "kannada+latin")
    def test_dedupe(self):
        kept, _ = dedupe([{"text": "hello world today"}, {"text": "hello world today"}])
        self.assertEqual(len(kept), 1)

if __name__ == "__main__":
    unittest.main()
