import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch
from urllib import error, request
import uuid

import lab
import rag
from installer.desktop_runtime import PREFERRED_DEMO_PORT, start_demo


class DesktopDemoTests(unittest.TestCase):
    def test_replay_survives_restart_and_handles_occupied_port(self):
        with tempfile.TemporaryDirectory() as temp, socket.socket() as occupied, (
            patch.multiple(lab, DB=lab.DB, HOOK=lab.HOOK, REPLAY=lab.REPLAY)
        ), patch.object(rag, "QDRANT", rag.QDRANT):
            occupied.bind(("127.0.0.1", PREFERRED_DEMO_PORT))
            occupied.listen()
            state = Path(temp)
            url, close = start_demo(state)
            self.assertNotEqual(url, f"http://127.0.0.1:{PREFERRED_DEMO_PORT}")
            try:
                for lang in ("es", "en"):
                    with request.urlopen(url + "/api/info", timeout=5) as response:
                        info = json.load(response)
                    sample = next(row for row in info["recordings"] if row["lang"] == lang)
                    payload = dict(sample, id=uuid.uuid4().hex, mode="hybrid")
                    req = request.Request(url + "/api/ask", json.dumps(payload).encode(),
                                          {"Origin": url, "Content-Type": "application/json"})
                    with request.urlopen(req, timeout=5) as response:
                        result = json.load(response)
                    self.assertTrue(result["recorded"])
                    self.assertTrue(result["citations"])
                forged = request.Request(url + "/api/info", headers={"Host": "example.invalid"})
                with self.assertRaises(error.HTTPError) as failure:
                    request.urlopen(forged, timeout=5)
                self.assertEqual(failure.exception.code, 403)
            finally:
                close()
            with self.assertRaises(error.URLError):
                request.urlopen(url, timeout=2)
            url, close = start_demo(state)
            try:
                with request.urlopen(url + "/api/runs/" + payload["id"], timeout=5) as response:
                    self.assertEqual(json.load(response)["q"], payload["q"])
            finally:
                close()


if __name__ == "__main__":
    unittest.main()
