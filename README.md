# MiniC Studio — CSE 430 Compiler Design Lab
Python 3.9+ educational compiler with a browser dashboard. Extract the ZIP and open a terminal in this folder.

## Browser dashboard
Run `run.bat` on Windows or `sh run.sh` on Linux/macOS. Open http://127.0.0.1:8000 if your browser does not open automatically. Edit the source on the left, select Compile & Run or Compile only, and inspect Console, Tokens, AST, Symbols, TAC, Assembly and Machine code on the right. Use Load example, Clear, Save .mc, Copy, Save output, or the light/dark toggle. Ctrl+Enter runs the source. The server uses Python HTTPServer facilities and a separate worker process; no third-party dependencies. The web edition limits source to 16,000 characters, execution to 20,000 virtual instructions, integer size to 4096 bits, and worker duration to five seconds. Local startup binds to localhost. For a limited public classroom demo, use the Render configuration in DEPLOY_RENDER.md. The hosted server has a two-worker concurrency cap and a ten-second socket idle timeout; it is not production-hardened. No runtime stdin is supported.

Web files: `web_app.py` (HTTP/API), `web_worker.py` (phase processing), `web/index.html`, `web/style.css`, `web/app.js`, and `test_web.py`.

## Deploy to Render
See [DEPLOY_RENDER.md](DEPLOY_RENDER.md) for GitHub upload, Blueprint and manual deployment settings, health checks, and troubleshooting. No source edits or cloud virtual environment setup are needed. The optional Dockerfile provides an alternative deployment method.

## Run with a virtual environment

Install Python 3.9+ and open the extracted MiniCompiler folder in VS Code.

Windows (PowerShell):
```powershell
.\setup.bat
.\run.bat
.\test.bat
```
`run.bat` and `test.bat` automatically create `.venv` if necessary. For manual commands use `.\.venv\Scripts\Activate.ps1` or call `.\.venv\Scripts\python.exe` directly if activation is blocked. In Command Prompt use `.venv\Scripts\activate.bat`.

Linux/macOS:
```sh
sh setup.sh
sh run.sh
sh test.sh
. .venv/bin/activate
```

After activation:
```
python compiler.py examples/demo.mc --out build --run
python -m unittest -v
```
No external packages are required. The setup scripts install requirements in offline mode. A virtual environment is created on your computer rather than distributed as a prebuilt environment because it is OS- and path-specific. Omit --run to compile only. Use a fresh output folder for each program. See START_HERE.txt for detailed setup and VS Code interpreter selection.

## Process
Source -> lexer -> parser/AST -> semantic checks and symbol table + TAC -> assembly -> numeric virtual-machine instructions -> optional execution. Semantic checks and TAC share a traversal. The virtual CPU uses numbered local slots, a stack, jumps and call frames. machine.json is numeric virtual CPU code, not native x86 code. The assignment permits simple assembly; confirm native-code expectations with your instructor. No optimization phase.

## Outputs
- tokens.txt: token kind, lexeme, line
- ast.json: abstract syntax tree
- symbols.txt: function, name, type, category, slot (function rows store arity)
- tac.txt: intermediate instructions
- program.asm: stack-machine assembly
- machine.json: numeric instructions and entry address
- output.txt: printed values and main return value

## Language
Initialized int declarations, assignments, arithmetic, relational/equality operators, if/else, while, functions, recursion, return, print, nested scopes and // comments. No floats, arrays, strings, globals, for loops or logical AND/OR. Arbitrary precision integers; division truncates toward zero. CLI runtime limit: 100,000 instructions; web limits are listed above. Lexical errors stop at the first invalid character. Syntax analysis uses panic-mode recovery to report multiple syntax errors with line numbers in one compile; semantic errors currently stop at the first semantic error and identify names but not source lines.

## Syntax error recovery
The parser uses panic-mode recovery: after a syntax error it synchronizes at a semicolon, closing brace, EOF, or the start of the next statement, then continues to find additional syntax errors. The dashboard displays the count and numbered list of syntax errors. See [MULTIPLE_SYNTAX_ERRORS_FIX.md](MULTIPLE_SYNTAX_ERRORS_FIX.md) for an example and implementation notes. Semantic and lexical error recovery are separate future improvements.

## Demonstration
1. Explain examples/demo.mc: sum of squares = 30.
2. Open the browser dashboard, run the sample, and inspect each output tab. The CLI command above also saves all phase files in build/.
3. Show machine.json numeric opcodes and resolved jump addresses.
4. Show output.txt (30, return 0).
5. Run `python compiler.py examples/recursion.mc --out build_rec --run` (120).
6. Run `python compiler.py examples/error.mc --out build_error` (semantic error).
7. Run unit tests and explain one yourself.

## Submission
Fill in the Word report cover and re-export it to PDF. The original compiler report is accompanied by a deployment addendum (Word and PDF) documenting the new server changes; submit them together if documenting the hosted version. Submit PDF and raw source. Study, adapt and verify the implementation yourself and follow your course academic integrity and AI assistance rules. This is an AI-assisted reference implementation, not proof of individual work.
