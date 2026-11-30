"""Run one bounded compilation in an isolated process."""
import json
import sys
from compiler import lex, Parser, Generator, assembly, assemble, run, CompileError


def process(source, execute=True):
    phases = {}
    stage = 'Lexical analysis'
    def rows(data):
        return '\n'.join('  '.join(map(str, row)) for row in data)
    try:
        tokens = lex(source)
        phases['tokens'] = rows([('KIND', 'LEXEME', 'LINE')] + tokens)
        stage = 'Syntax analysis'
        ast = Parser(tokens).program()
        phases['ast'] = json.dumps(ast, indent=2)
        stage = 'Semantic analysis / intermediate code'
        generator = Generator(ast)
        tac = generator.generate()
        phases['symbols'] = rows([('FUNCTION', 'NAME', 'TYPE', 'CATEGORY', 'SLOT')] + generator.symbols)
        phases['tac'] = rows(tac)
        stage = 'Code generation'
        asm = assembly(tac)
        phases['assembly'] = rows(asm)
        stage = 'Assembler'
        machine = assemble(asm)
        phases['machine'] = json.dumps(machine, indent=2)
        if execute:
            stage = 'Runtime'
            output, result = run(machine, limit=20000, max_bits=4096)
            return {'ok': True, 'phases': phases, 'output': '\n'.join(map(str, output)), 'return_value': str(result)}
        return {'ok': True, 'phases': phases, 'output': 'Compilation successful. Execution skipped.'}
    except (CompileError, ValueError, RecursionError) as exc:
        return {'ok': False, 'phases': phases, 'error': str(exc), 'stage': stage}


if __name__ == '__main__':
    request = json.load(sys.stdin)
    print(json.dumps(process(request['source'], request['execute'])))
