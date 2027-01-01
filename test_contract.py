"""Replay recorded requests against a fresh loopback instance of the ETA service."""

import gzip
import json
import unittest
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
from wsgiref.simple_server import make_server

from api import serve

REQUEST_TIMEOUT_SECONDS = 5
RECORDS = Path(__file__).with_name("requests.jsonl.gz")


class EstimateContract(unittest.TestCase):
    def test_recorded_responses(self):
        with make_server("127.0.0.1", 0, serve) as server:
            worker = Thread(target=server.serve_forever)
            worker.start()
            try:
                self.replay(*server.server_address)
            finally:
                server.shutdown()
                worker.join()

    def replay(self, host, port):
        with gzip.open(RECORDS, "rt", encoding="utf-8") as file:
            cases = [json.loads(line) for line in file]
        self.assertTrue(cases, "No recorded requests")
        for case in cases:
            with (
                self.subTest(path=case["path"]),
                closing(HTTPConnection(host, port, timeout=REQUEST_TIMEOUT_SECONDS)) as request,
            ):
                request.request("GET", case["path"])
                response = request.getresponse()
                self.assertEqual(response.status, case["status"])
                self.assertEqual(json.load(response), case["body"])


if __name__ == "__main__":
    unittest.main()
