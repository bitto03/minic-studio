"""HTTP smoke tests for the cloud-style server, on an ephemeral local port."""
import json
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from web_app import Handler, WORKER_SLOTS


class DeploymentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = 'http://127.0.0.1:' + str(cls.server.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def get(self, path):
        with urlopen(self.url + path, timeout=10) as r:
            return r.read()

    def post(self, source, execute=True):
        request = Request(self.url + '/api/compile',
                          data=json.dumps({'source': source, 'execute': execute}).encode(),
                          headers={'Content-Type': 'application/json'})
        with urlopen(request, timeout=10) as response:
            return json.load(response)

    def test_health(self):
        self.assertEqual(json.loads(self.get('/healthz')), {'status': 'ok'})

    def test_dashboard_assets(self):
        for path in ('/', '/style.css', '/app.js'):
            self.assertTrue(self.get(path))

    def test_http_compile(self):
        examples = json.loads(self.get('/api/examples'))
        self.assertEqual(self.post(examples['demo'])['output'], '30')
        self.assertEqual(self.post(examples['recursion'])['output'], '120')
        self.assertFalse(self.post(examples['error'])['ok'])
        multi_error = self.post(examples['multiple_syntax_errors'])
        self.assertFalse(multi_error['ok'])
        self.assertEqual(len(multi_error['errors']), 2)

    def test_busy(self):
        WORKER_SLOTS.acquire()
        WORKER_SLOTS.acquire()
        try:
            with self.assertRaises(HTTPError) as cm:
                self.post('int main(){return 0;}')
            self.assertEqual(cm.exception.code, 503)
            with cm.exception as response:
                self.assertIn('busy', json.load(response)['error'])
            self.assertEqual(json.loads(self.get('/healthz')), {'status': 'ok'})
        finally:
            WORKER_SLOTS.release()
            WORKER_SLOTS.release()


if __name__ == '__main__':
    unittest.main()
