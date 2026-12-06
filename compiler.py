"""MiniC: integer-only compiler targeting a small virtual CPU."""
import argparse
import json
import re
from pathlib import Path


class CompileError(Exception):
    pass


def lex(source):
    pattern = r'//[^\n]*|\s+|\d+|[A-Za-z_]\w*|==|!=|<=|>=|[+*/%<>=;(),{}-]|.'
    tokens = []
    keywords = {'int', 'if', 'else', 'while', 'return', 'print'}
    for m in re.finditer(pattern, source):
        s = m.group()
        line = source.count('\n', 0, m.start()) + 1
        if s.isspace() or s.startswith('//'):
            continue
        if s.isdigit():
            kind = 'NUM'
        elif re.fullmatch(r'[A-Za-z_]\w*', s):
            kind = s if s in keywords else 'ID'
        elif s in ['==', '!=', '<=', '>='] or s in '+*/%<>=;(),{}-':
            kind = s
        else:
            raise CompileError(f'Lexical error, line {line}: {s!r}')
        tokens.append((kind, s, line))
    return tokens + [('EOF', '', source.count('\n') + 1)]


class Parser:
    """Recursive-descent parser with panic-mode syntax-error recovery.

    When a statement contains a syntax error, the parser records it and
    synchronizes at a semicolon, closing brace, or the start of the next
    statement. This lets it report more than one syntax error per compile.
    """

    STATEMENT_STARTERS = {'int', 'ID', 'print', 'return', 'if', 'while'}

    def __init__(self, tokens):
        self.tokens, self.i = tokens, 0
        self.errors = []

    def at(self, kind):
        return self.tokens[self.i][0] == kind

    def take(self, kind):
        t = self.tokens[self.i]
        if not self.at(kind):
            # A missing semicolon is discovered when the parser reaches the
            # next statement or closing brace. Report the location of the
            # preceding statement (where the semicolon belongs), while also
            # showing the line of the token that exposed the problem.
            sync_tokens = self.STATEMENT_STARTERS | {'}', 'EOF', 'else'}
            if kind == ';' and t[0] in sync_tokens and self.i > 0:
                previous = self.tokens[self.i - 1]
                raise CompileError(
                    f'Syntax error, line {previous[2]}: expected ; before '
                    f'{t[0]} (found on line {t[2]})'
                )
            raise CompileError(
                f'Syntax error, line {t[2]}: expected {kind}, got {t[0]}'
            )
        self.i += 1
        return t[1]

    def error_report(self):
        """Return all syntax errors in a readable, numbered form."""
        heading = f'{len(self.errors)} syntax error(s) found:'
        details = '\n'.join(
            f'{number}. {message}'
            for number, message in enumerate(self.errors, start=1)
        )
        return heading + ('\n' + details if details else '')

    def synchronize_statement(self):
        """Skip invalid input to a safe statement boundary.

        A semicolon is consumed. A closing brace, EOF, or a new statement
        starter is left untouched so the surrounding block can continue.
        """
        if self.at(';'):
            self.i += 1
            return

        if self.at('}') or self.at('EOF') or self.tokens[self.i][0] in self.STATEMENT_STARTERS:
            return

        while not self.at('EOF'):
            kind = self.tokens[self.i][0]
            if kind == ';':
                self.i += 1
                return
            if kind == '}' or kind in self.STATEMENT_STARTERS:
                return
            self.i += 1

    def synchronize_function(self):
        """After a malformed function header, seek the next top-level int."""
        while not self.at('EOF') and not self.at('int'):
            self.i += 1

    def program(self):
        functions = []
        while not self.at('EOF'):
            before = self.i
            try:
                self.take('int')
                name = self.take('ID')
                self.take('(')
                params = []
                if not self.at(')'):
                    while True:
                        self.take('int')
                        params.append(self.take('ID'))
                        if not self.at(','):
                            break
                        self.take(',')
                self.take(')')
                functions.append(('function', name, params, self.block()))
            except CompileError as exc:
                self.errors.append(str(exc))
                self.synchronize_function()

            # Safety guard: every recovery path must make progress.
            if self.i == before and not self.at('EOF'):
                self.i += 1
        return functions

    def block(self):
        self.take('{')
        body = []
        while not self.at('}') and not self.at('EOF'):
            before = self.i
            node = self.statement()
            if node is not None:
                body.append(node)
            # Safety guard in case a future recovery path makes no progress.
            if self.i == before and not self.at('EOF'):
                self.i += 1

        if self.at('}'):
            self.take('}')
        else:
            t = self.tokens[self.i]
            self.errors.append(
                f'Syntax error, line {t[2]}: expected }}, got {t[0]}'
            )
        return body

    def statement(self):
        """Parse one statement; recover and continue after syntax errors."""
        try:
            return self._statement()
        except CompileError as exc:
            self.errors.append(str(exc))
            self.synchronize_statement()
            return None

    def _statement(self):
        if self.at('int'):
            self.take('int')
            name = self.take('ID')
            self.take('=')
            node = ('declare', name, self.expr())
        elif self.at('ID'):
            name = self.take('ID')
            self.take('=')
            node = ('assign', name, self.expr())
        elif self.at('print') or self.at('return'):
            k = self.tokens[self.i][0]
            self.take(k)
            node = (k, self.expr())
        elif self.at('if') or self.at('while'):
            k = self.tokens[self.i][0]
            self.take(k)
            self.take('(')
            cond = self.expr()
            self.take(')')
            body = self.block()
            other = []
            if k == 'if' and self.at('else'):
                self.take('else')
                other = self.block()
            return (k, cond, body, other)
        else:
            t = self.tokens[self.i]
            raise CompileError(
                f'Syntax error, line {t[2]}: invalid statement {t[1]!r}'
            )
        self.take(';')
        return node

    def expr(self, minimum=0):
        precedence = {'==': 1, '!=': 1, '<': 2, '>': 2, '<=': 2, '>=': 2,
                      '+': 3, '-': 3, '*': 4, '/': 4, '%': 4}
        if self.at('NUM'):
            left = ('num', int(self.take('NUM')))
        elif self.at('-'):
            self.take('-')
            left = ('bin', '-', ('num', 0), self.expr(5))
        elif self.at('('):
            self.take('(')
            left = self.expr()
            self.take(')')
        else:
            name = self.take('ID')
            left = ('var', name)
            if self.at('('):
                self.take('(')
                args = []
                if not self.at(')'):
                    while True:
                        args.append(self.expr())
                        if not self.at(','):
                            break
                        self.take(',')
                self.take(')')
                left = ('call', name, args)
        while precedence.get(self.tokens[self.i][0], -1) >= minimum:
            op = self.tokens[self.i][0]
            self.take(op)
            left = ('bin', op, left, self.expr(precedence[op] + 1))
        return left


class Generator:
    """Resolve symbols and emit three-address instructions in a separate pass."""
    def __init__(self, ast):
        self.ast, self.signatures, self.symbols = ast, {}, []
        self.code, self.serial = [], 0

    def fresh(self, prefix):
        self.serial += 1
        return f'{prefix}{self.serial}'

    def emit(self, *args):
        self.code.append(args)

    def declare(self, name, category):
        if name in self.scopes[-1]:
            raise CompileError(f'Semantic error: duplicate {name} in {self.fn}')
        slot = self.fresh('v')
        self.scopes[-1][name] = slot
        self.symbols.append((self.fn, name, 'int', category, slot))
        return slot

    def resolve(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise CompileError(f'Semantic error: undeclared {name} in {self.fn}')

    def expression(self, e):
        k = e[0]
        if k == 'var':
            return self.resolve(e[1])
        t = self.fresh('t')
        if k == 'num':
            self.emit('CONST', t, e[1])
        elif k == 'bin':
            a, b = self.expression(e[2]), self.expression(e[3])
            self.emit('BIN', t, e[1], a, b)
        elif k == 'call':
            name, args = e[1:]
            if self.signatures.get(name) != len(args):
                raise CompileError(f'Semantic error: unknown function or wrong arity: {name}')
            self.emit('CALL', t, name, *[self.expression(a) for a in args])
        return t

    def block(self, body, nested=True):
        if nested:
            self.scopes.append({})
        for s in body:
            k = s[0]
            if k in ('declare', 'assign'):
                value = self.expression(s[2])
                slot = self.declare(s[1], 'local') if k == 'declare' else self.resolve(s[1])
                self.emit('MOV', slot, value)
            elif k in ('print', 'return'):
                self.emit(k.upper(), self.expression(s[1]))
            else:
                start, alternate, end = [self.fresh('@L') for _ in range(3)]
                if k == 'while':
                    self.emit('LABEL', start)
                self.emit('JZ', self.expression(s[1]), alternate)
                self.block(s[2])
                self.emit('JMP', start if k == 'while' else end)
                self.emit('LABEL', alternate)
                if k == 'if':
                    self.block(s[3])
                    self.emit('LABEL', end)
        if nested:
            self.scopes.pop()

    def generate(self):
        for _, name, params, _ in self.ast:
            if name in self.signatures:
                raise CompileError(f'Semantic error: duplicate function {name}')
            self.signatures[name] = len(params)
            self.symbols.append(('global', name, 'int', 'function', str(len(params))))
        if self.signatures.get('main') != 0:
            raise CompileError('Semantic error: int main() required')
        for _, self.fn, params, body in self.ast:
            self.scopes = [{}]
            slots = [self.declare(p, 'parameter') for p in params]
            self.emit('FUNC', self.fn, *slots)
            self.block(body, False)
            # The language defines a fall-through return value of zero.
            self.emit('RET0')
        return self.code


OPS = {'FUNC': 1, 'LOAD': 2, 'STORE': 3, 'PUSH': 4, 'ADD': 5,
       'SUB': 6, 'MUL': 7, 'DIV': 8, 'MOD': 9, 'EQ': 10, 'NE': 11,
       'LT': 12, 'GT': 13, 'LE': 14, 'GE': 15, 'JZ': 16, 'JMP': 17,
       'CALL': 18, 'PRINT': 19, 'RET': 20}
BIN = dict(zip(['+', '-', '*', '/', '%', '==', '!=', '<', '>', '<=', '>='],
               ['ADD', 'SUB', 'MUL', 'DIV', 'MOD', 'EQ', 'NE', 'LT', 'GT', 'LE', 'GE']))


def assembly(tac):
    out = []
    def add(*a):
        out.append(a)
    for k, *a in tac:
        if k in ('FUNC', 'LABEL', 'JMP'):
            add(k, *a)
        elif k == 'CONST':
            add('PUSH', a[1]); add('STORE', a[0])
        elif k == 'MOV':
            add('LOAD', a[1]); add('STORE', a[0])
        elif k == 'BIN':
            add('LOAD', a[2]); add('LOAD', a[3]); add(BIN[a[1]]); add('STORE', a[0])
        elif k == 'CALL':
            for arg in a[2:]:
                add('LOAD', arg)
            add('CALL', a[1], len(a)-2); add('STORE', a[0])
        elif k == 'JZ':
            add('LOAD', a[0]); add('JZ', a[1])
        elif k in ('PRINT', 'RETURN'):
            add('LOAD', a[0]); add('PRINT' if k == 'PRINT' else 'RET')
        elif k == 'RET0':
            add('PUSH', 0); add('RET')
    return out


def assemble(asm):
    labels, pc = {}, 0
    for k, *a in asm:
        if k in ('FUNC', 'LABEL'):
            labels[a[0]] = pc
        if k != 'LABEL':
            pc += 1
    code = []
    for k, *a in asm:
        if k == 'LABEL':
            continue
        if k == 'FUNC':
            a = [int(s[1:]) for s in a[1:]]
        elif k in ('LOAD', 'STORE'):
            a = [int(a[0][1:])]
        elif k in ('JZ', 'JMP', 'CALL'):
            a[0] = labels[a[0]]
        code.append([OPS[k], *a])
    return {'entry': labels['main'], 'code': code}


def run(machine, limit=100000, max_bits=None):
    code, pc = machine['code'], machine['entry']
    stack, frames, local, output = [], [], {}, []
    for _ in range(limit):
        op, *a = code[pc]
        pc += 1
        if op == 1:
            continue
        if op == 2:
            stack.append(local[a[0]])
        elif op == 3:
            local[a[0]] = stack.pop()
        elif op == 4:
            if max_bits and a[0].bit_length() > max_bits:
                raise CompileError('Runtime error: integer size limit exceeded')
            stack.append(a[0])
        elif 5 <= op <= 15:
            y, x = stack.pop(), stack.pop()
            if op in (8, 9):
                if y == 0:
                    raise CompileError('Runtime error: division by zero')
                q = (abs(x)//abs(y)) * (-1 if (x < 0) != (y < 0) else 1)
                z = q if op == 8 else x-q*y
            else:
                z = {5: lambda: x+y, 6: lambda: x-y, 7: lambda: x*y,
                     10: lambda: x==y, 11: lambda: x!=y, 12: lambda: x<y,
                     13: lambda: x>y, 14: lambda: x<=y, 15: lambda: x>=y}[op]()
            if max_bits and int(z).bit_length() > max_bits:
                raise CompileError('Runtime error: integer size limit exceeded')
            stack.append(int(z))
        elif op == 16:
            if stack.pop() == 0:
                pc = a[0]
        elif op == 17:
            pc = a[0]
        elif op == 18:
            target, n = a
            args = stack[-n:] if n else []
            if n:
                del stack[-n:]
            frames.append((pc, local))
            local = dict(zip(code[target][1:], args))
            pc = target
        elif op == 19:
            output.append(stack.pop())
        elif op == 20:
            value = stack.pop()
            if not frames:
                return output, value
            pc, local = frames.pop()
            stack.append(value)
    raise CompileError('Runtime error: instruction limit exceeded')


def compile_source(source):
    tokens = lex(source)
    parser = Parser(tokens)
    ast = parser.program()
    if parser.errors:
        raise CompileError(parser.error_report())
    g = Generator(ast)
    tac = g.generate()
    asm = assembly(tac)
    return tokens, ast, g.symbols, tac, asm, assemble(asm)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('--out', type=Path, default=Path('build'))
    p.add_argument('--run', action='store_true')
    args = p.parse_args()
    try:
        stages = compile_source(args.source.read_text(encoding='utf-8'))
        args.out.mkdir(parents=True, exist_ok=True)
        names = ['tokens.txt', 'ast.json', 'symbols.txt', 'tac.txt', 'program.asm', 'machine.json']
        for name, data in zip(names, stages):
            content = json.dumps(data, indent=2) if name.endswith('.json') else '\n'.join(' '.join(map(str, row)) for row in data)
            (args.out / name).write_text(content+'\n', encoding='utf-8')
            print(f'--- {name} ---\n{content}')
        if args.run:
            output, status = run(stages[-1])
            result = '\n'.join(map(str, output)) + f'\nReturn value: {status}\n'
            (args.out / 'output.txt').write_text(result, encoding='utf-8')
            print('--- execution ---\n'+result)
    except (CompileError, OSError) as exc:
        p.exit(1, str(exc)+'\n')


if __name__ == '__main__':
    main()
