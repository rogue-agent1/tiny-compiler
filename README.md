# tiny-compiler

🎯 **Tool #500** — A complete compiler in a single Python file.

Complete compiler: lexer → parser → AST → type checker → optimizer → code generator → VM

## Pipeline

1. **Lexer** — Tokenizes source into tokens
2. **Parser** — Recursive descent parser → AST
3. **Optimizer** — Constant folding
4. **Code Generator** — AST → stack-based bytecode
5. **Virtual Machine** — Executes bytecode

## Language Features

- Integer and boolean literals
- Variables (`let x = 10;`)
- Arithmetic (`+`, `-`, `*`, `/`, `%`)
- Comparisons (`==`, `!=`, `<`, `>`, `<=`, `>=`)
- Control flow (`if/else`, `while`)
- Functions with parameters and recursion
- `print()` for output
- Comments (`//`)

## Usage

```bash
python3 tiny_compiler.py --demo          # Run built-in demo
python3 tiny_compiler.py program.tc      # Compile and run a file
python3 tiny_compiler.py --demo -d       # Show bytecode disassembly
python3 tiny_compiler.py --demo -O       # Enable constant folding
```

## Example

```
fn fib(n) {
    if (n <= 1) { return n; }
    return fib(n - 1) + fib(n - 2);
}

let i = 0;
while (i < 10) {
    print(fib(i));
    i = i + 1;
}
```

Zero dependencies. Python 3.8+.
