import unittest
from pathlib import Path
from web_app import compile_request

class WebTests(unittest.TestCase):
    def test_demo(self):
        r = compile_request(Path('examples/demo.mc').read_text(), True)
        self.assertTrue(r['ok'])
        self.assertEqual(r['output'], '30')
        self.assertEqual(len(r['phases']), 6)
    def test_compile_only(self):
        r = compile_request('int main(){print(1/0);}', False)
        self.assertTrue(r['ok'])
        self.assertNotIn('return_value', r)
    def test_error(self):
        r = compile_request('int main(){print(x);}', True)
        self.assertFalse(r['ok'])
        self.assertIn('ast', r['phases'])

    def test_reports_multiple_syntax_errors(self):
        source = '''int main() {
    int n = 2;
    int isPrime = 1
    while (n <= 5) {
        int divisor = 2
        print(n);
    }
    return 0;
}'''
        result = compile_request(source, True)
        self.assertFalse(result['ok'])
        self.assertEqual(len(result['errors']), 2)
        self.assertIn('line 3: expected ; before while (found on line 4)', result['errors'][0])
        self.assertIn('line 5: expected ; before print (found on line 6)', result['errors'][1])
        self.assertEqual(result['failed_phase'], 'ast')

    def test_infinite_loop(self):
        r = compile_request('int main(){while(1){} }', True)
        self.assertIn('instruction limit', r['error'])
    def test_integer_limit(self):
        r = compile_request('int main(){int x=2;while(1){x=x*x;}}', True)
        self.assertIn('integer size limit', r['error'])
    def test_empty(self):
        self.assertFalse(compile_request('', True)['ok'])
