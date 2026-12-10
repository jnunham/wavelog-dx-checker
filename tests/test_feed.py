"""DXpedition feed for DX Hunter.  Run:  python3 -m unittest discover tests"""
import datetime as dt
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp()
os.environ["STATE_DIR"] = TMP
os.environ.pop("FEED_KEY", None)

import mailwatch  # noqa: E402
import settings  # noqa: E402

RESULT = {"entities": [
    {"dxcc": "Jamaica", "dxcc_id": 82, "start": "2026-12-01", "end": "2026-12-20", "kind": "new",
     "callsigns": "6Y5XX 6Y/W8ABC"},
    {"dxcc": "Sierra Leone", "dxcc_id": 458, "start": None, "end": None, "kind": "need_qsl", "callsigns": "9L1YXX"},
    {"dxcc": "Fiji", "dxcc_id": 176, "start": "2026-11-01", "end": "2026-11-10", "kind": "have", "callsigns": "3D2USU"},
], "unresolved": []}


class ListTests(unittest.TestCase):
    def test_one_entry_per_call(self):
        out = mailwatch.dxpedition_list("ARLD049", "Thu, 3 Dec 2026", RESULT)
        self.assertEqual([s["call"] for s in out["stations"]], ["6Y5XX", "6Y/W8ABC", "9L1YXX", "3D2USU"])
        self.assertEqual(out["stations"][1], {"call": "6Y/W8ABC", "dxcc": "Jamaica", "dxcc_id": 82,
                                              "start": "2026-12-01", "end": "2026-12-20", "kind": "new"})

    def test_finished_stations_left_out(self):
        latest = mailwatch.dxpedition_list("ARLD049", "", RESULT)
        calls = [s["call"] for s in mailwatch.current_stations(latest, dt.date(2026, 12, 10))]
        self.assertEqual(calls, ["6Y5XX", "6Y/W8ABC", "9L1YXX"])  # Fiji ended Nov 10; no dates = still going
        self.assertEqual(mailwatch.current_stations(None), [])


class EndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import app
        cls.srv = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}/api/dxpeditions"
        cfg = mailwatch.config()
        state = mailwatch.load_state(cfg)
        state["latest"] = mailwatch.dxpedition_list("ARLD049", "Thu, 3 Dec 2026", RESULT)
        mailwatch.save_state(cfg, state)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def get(self, key=None):
        req = urllib.request.Request(self.url, headers={"Authorization": f"Bearer {key}"} if key else {})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def test_needs_the_key(self):
        settings.record_success("127.0.0.1")
        self.assertEqual(self.get()[0], 401)
        self.assertEqual(self.get("wrong")[0], 401)
        settings.record_success("127.0.0.1")

    def test_serves_current_stations(self):
        code, body = self.get(settings.feed_key())
        self.assertEqual(code, 200)
        self.assertEqual(body["bulletin"], "ARLD049")
        self.assertIn("6Y/W8ABC", [s["call"] for s in body["stations"]])

    def test_new_key_replaces_old(self):
        old = settings.feed_key()
        new = settings.new_feed_key()
        self.assertNotEqual(old, new)
        self.assertEqual(self.get(old)[0], 401)
        settings.record_success("127.0.0.1")
        self.assertEqual(self.get(new)[0], 200)


if __name__ == "__main__":
    unittest.main()
