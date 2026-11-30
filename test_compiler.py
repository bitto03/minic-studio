import unittest
from pathlib import Path
from compiler import compile_source, run, CompileError

class CompilerTests(unittest.TestCase):
    def execute(self, source):
        return run(compile_source(source)[-1])

    def test_demo(self):
        self.assertEqual(self.execute(Path('examples/demo.mc').read_text()), ([30], 0))

    def test_recursion(self):
        self.assertEqual(self.execute(Path('examples/recursion.mc').read_text()), ([120], 0))

    def test_precedence(self):
        self.assertEqual(self.execute('int main(){print(2+3*4);return 7;}'), ([14], 7))

    def test_scope(self):
        self.assertEqual(self.execute('int main(){int x=2;if(1){int x=9;print(x);}print(x);}'), ([9,2],0))

    def test_else(self):
        self.assertEqual(self.execute('int main(){if(0){print(1);}else{print(2);}}'), ([2],0))

    def test_signed_division(self):
        self.assertEqual(self.execute('int main(){print(-7/3);print(-7%3);}'), ([-2,-1],0))

    def test_invalid(self):
        for source in ['int main(){@;}', 'int main(){int x=1}',
                       'int main(){x=1;}', 'int main(){int x=1;int x=2;}',
                       'int main(){print(foo());}', 'int main(int x){}',
                       'int f(int x){} int main(){print(f());}',
                       'int main(){if(1){int x=1;}print(x);}']:
            with self.subTest(source=source), self.assertRaises(CompileError):
                compile_source(source)

    def test_runtime_error(self):
        with self.assertRaises(CompileError):
            self.execute('int main(){print(1/0);}')

if __name__ == '__main__':
    unittest.main()
