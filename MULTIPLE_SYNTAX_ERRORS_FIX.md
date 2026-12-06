# Multiple syntax-error reporting

## What changed

The parser previously stopped at the first syntax error because `take()` raised a `CompileError` that ended parsing. The parser now uses panic-mode error recovery:

1. Record the syntax error and its source line.
2. Synchronize at a semicolon, closing brace, end of file, or the beginning of another statement.
3. Continue parsing the next statement.
4. Return all recovered syntax errors to the web dashboard.

If syntax errors are found, compilation stops before semantic analysis and code generation. A partial AST may be shown for debugging, but it is not compiled or executed.

## Example

Input:

```c
int main() {
    int n = 2;
    int isPrime = 1
    while (n <= 5) {
        int divisor = 2
        print(n);
    }
    return 0;
}
```

Expected dashboard error output:

```text
Syntax analysis error
2 syntax error(s) found:
1. Syntax error, line 3: expected ; before while (found on line 4)
2. Syntax error, line 5: expected ; before print (found on line 6)
```

## Files updated

- `compiler.py`: parser error collection, panic-mode synchronization, and CLI error reporting.
- `web_worker.py`: returns all parser errors to the browser as a list and a readable message.
- `web/app.js`: shows the number of syntax errors in the status indicator and marks the parser phase as failed.
- `web/style.css`: styles the failed compiler phase.
- `test_compiler.py` and `test_web.py`: tests that multiple errors are reported.

## Verify locally

```bash
python -m unittest -v
```

Then run the app and try the example above:

```bash
python web_app.py
```

## Scope

This change collects multiple **syntax errors** in one parse. Lexical, semantic, and runtime errors still stop their respective phase at the first error. Recovering from those requires separate phase-specific recovery rules.


## Missing-semicolon line reporting

When a semicolon is missing, the parser discovers it at the next statement or closing brace. The error now points to the previous statement line, where the semicolon belongs, and also shows the line of the token that exposed the problem. For example, a missing semicolon on line 12 followed by `}` on line 13 is reported as:

```text
Syntax error, line 12: expected ; before } (found on line 13)
```
