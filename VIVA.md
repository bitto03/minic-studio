# Viva preparation
1. Lexer? Converts characters into tokens; skips whitespace/comments.
2. Parser? Recursive descent for statements; precedence climbing for expressions.
3. AST? Nested representation of program structure without punctuation.
4. Symbol table? Tracks names, types, categories, scope owners, storage slots.
5. Semantic analysis? Checks declarations, duplicates, function arity and main.
6. TAC? Explicit intermediate instructions with temporaries and labels.
7. Assembly? Stack operations, arithmetic, control flow.
8. Assembler? Maps mnemonics to numeric opcodes and labels to addresses.
9. Function calls? Save caller frame, bind parameters, restore on return.
10. Multi-pass? Each representation is produced before the next consumes it.
11. Scope? Stack of dictionaries; inner declarations shadow outer ones.
12. Loops? Conditional jump to exit, body, jump back to condition.
13. Errors? Unknown character, missing semicolon, undeclared variable, wrong arity.
14. Limitations? Integer-only subset, no optimizer, virtual CPU not native executable.

## Browser edition
- How is the dashboard connected to the compiler? JavaScript sends source as JSON to POST /api/compile. The Python server starts a worker and sends the returned phase outputs as JSON.
- Does the compiler execute arbitrary Python? No. It parses MiniC and runs the virtual CPU instructions only.
- Why is the application local? The standard-library HTTP server is suitable for a classroom demo, not hardened public hosting.


## Multiple syntax-error reporting (panic-mode recovery)
The parser previously stopped at the first syntax error. It now records a syntax error and synchronizes at a semicolon, closing brace, EOF, or the start of the next statement. It can then continue parsing and report additional syntax errors with line numbers. If syntax errors are present, semantic analysis and code generation do not run because the recovered AST is only partial. This technique is called panic-mode error recovery.
