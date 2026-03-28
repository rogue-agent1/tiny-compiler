#!/usr/bin/env python3
"""tiny_compiler - A complete compiler pipeline from source to execution.

Supports: integers, booleans, variables, arithmetic, comparisons,
if/else, while loops, functions, print. Compiles to bytecode and runs on a stack VM.

This is tool #500. 🎯
"""
import argparse, sys, re

# ═══════════════════════════════════════════════════════════════
# LEXER
# ═══════════════════════════════════════════════════════════════
TOKENS = [
    ("INT", r"\d+"), ("BOOL", r"true|false"),
    ("IF", r"if"), ("ELSE", r"else"), ("WHILE", r"while"),
    ("FN", r"fn"), ("RETURN", r"return"), ("LET", r"let"), ("PRINT", r"print"),
    ("ID", r"[a-zA-Z_][a-zA-Z0-9_]*"),
    ("EQ", r"=="), ("NE", r"!="), ("LE", r"<="), ("GE", r">="),
    ("ASSIGN", r"="), ("LT", r"<"), ("GT", r">"),
    ("PLUS", r"\+"), ("MINUS", r"-"), ("STAR", r"\*"), ("SLASH", r"/"), ("PERCENT", r"%"),
    ("LPAREN", r"\("), ("RPAREN", r"\)"), ("LBRACE", r"\{"), ("RBRACE", r"\}"),
    ("COMMA", r","), ("SEMI", r";"), ("BANG", r"!"),
    ("SKIP", r"[ \t\n]+"), ("COMMENT", r"//[^\n]*"),
]

def lex(source):
    tokens = []; pos = 0
    regex = "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKENS)
    for m in re.finditer(regex, source):
        kind = m.lastgroup; value = m.group()
        if kind in ("SKIP", "COMMENT"): continue
        if kind == "INT": value = int(value)
        elif kind == "BOOL": value = value == "true"
        tokens.append((kind, value))
    tokens.append(("EOF", None))
    return tokens

# ═══════════════════════════════════════════════════════════════
# PARSER → AST
# ═══════════════════════════════════════════════════════════════
class AST: pass
class IntLit(AST):
    def __init__(self, v): self.value = v
class BoolLit(AST):
    def __init__(self, v): self.value = v
class VarRef(AST):
    def __init__(self, n): self.name = n
class BinOp(AST):
    def __init__(self, op, l, r): self.op=op; self.left=l; self.right=r
class UnaryOp(AST):
    def __init__(self, op, e): self.op=op; self.expr=e
class Assign(AST):
    def __init__(self, n, e): self.name=n; self.expr=e
class LetDecl(AST):
    def __init__(self, n, e): self.name=n; self.expr=e
class IfStmt(AST):
    def __init__(self, c, t, e=None): self.cond=c; self.then=t; self.else_=e
class WhileStmt(AST):
    def __init__(self, c, b): self.cond=c; self.body=b
class FnDecl(AST):
    def __init__(self, n, p, b): self.name=n; self.params=p; self.body=b
class FnCall(AST):
    def __init__(self, n, a): self.name=n; self.args=a
class ReturnStmt(AST):
    def __init__(self, e): self.expr=e
class PrintStmt(AST):
    def __init__(self, e): self.expr=e
class Block(AST):
    def __init__(self, s): self.stmts=s

class Parser:
    def __init__(self, tokens): self.tokens=tokens; self.pos=0
    def peek(self): return self.tokens[self.pos]
    def eat(self, kind=None):
        t = self.tokens[self.pos]
        if kind and t[0] != kind: raise SyntaxError(f"Expected {kind}, got {t}")
        self.pos += 1; return t
    def program(self):
        stmts = []
        while self.peek()[0] != "EOF": stmts.append(self.statement())
        return Block(stmts)
    def statement(self):
        k = self.peek()[0]
        if k == "LET":
            self.eat(); name = self.eat("ID")[1]; self.eat("ASSIGN"); expr = self.expression()
            self.eat("SEMI"); return LetDecl(name, expr)
        if k == "IF":
            self.eat(); self.eat("LPAREN"); cond = self.expression(); self.eat("RPAREN")
            then = self.block()
            else_ = None
            if self.peek()[0] == "ELSE": self.eat(); else_ = self.block()
            return IfStmt(cond, then, else_)
        if k == "WHILE":
            self.eat(); self.eat("LPAREN"); cond = self.expression(); self.eat("RPAREN")
            return WhileStmt(cond, self.block())
        if k == "FN":
            self.eat(); name = self.eat("ID")[1]; self.eat("LPAREN")
            params = []
            while self.peek()[0] != "RPAREN":
                params.append(self.eat("ID")[1])
                if self.peek()[0] == "COMMA": self.eat()
            self.eat("RPAREN"); return FnDecl(name, params, self.block())
        if k == "RETURN":
            self.eat(); expr = self.expression(); self.eat("SEMI"); return ReturnStmt(expr)
        if k == "PRINT":
            self.eat(); self.eat("LPAREN"); expr = self.expression(); self.eat("RPAREN")
            self.eat("SEMI"); return PrintStmt(expr)
        if k == "ID" and self.pos+1 < len(self.tokens) and self.tokens[self.pos+1][0] == "ASSIGN":
            name = self.eat("ID")[1]; self.eat("ASSIGN"); expr = self.expression()
            self.eat("SEMI"); return Assign(name, expr)
        expr = self.expression(); self.eat("SEMI"); return expr
    def block(self):
        self.eat("LBRACE"); stmts = []
        while self.peek()[0] != "RBRACE": stmts.append(self.statement())
        self.eat("RBRACE"); return Block(stmts)
    def expression(self): return self.comparison()
    def comparison(self):
        left = self.addition()
        while self.peek()[0] in ("EQ","NE","LT","GT","LE","GE"):
            op = self.eat()[1]; right = self.addition()
            left = BinOp(op, left, right)
        return left
    def addition(self):
        left = self.multiplication()
        while self.peek()[0] in ("PLUS","MINUS"):
            op = self.eat()[1]; right = self.multiplication()
            left = BinOp(op, left, right)
        return left
    def multiplication(self):
        left = self.unary()
        while self.peek()[0] in ("STAR","SLASH","PERCENT"):
            op = self.eat()[1]; right = self.unary()
            left = BinOp(op, left, right)
        return left
    def unary(self):
        if self.peek()[0] == "MINUS": self.eat(); return UnaryOp("-", self.atom())
        if self.peek()[0] == "BANG": self.eat(); return UnaryOp("!", self.atom())
        return self.atom()
    def atom(self):
        k = self.peek()[0]
        if k == "INT": return IntLit(self.eat()[1])
        if k == "BOOL": return BoolLit(self.eat()[1])
        if k == "ID":
            name = self.eat()[1]
            if self.peek()[0] == "LPAREN":
                self.eat(); args = []
                while self.peek()[0] != "RPAREN":
                    args.append(self.expression())
                    if self.peek()[0] == "COMMA": self.eat()
                self.eat("RPAREN"); return FnCall(name, args)
            return VarRef(name)
        if k == "LPAREN":
            self.eat(); expr = self.expression(); self.eat("RPAREN"); return expr
        raise SyntaxError(f"Unexpected token: {self.peek()}")

# ═══════════════════════════════════════════════════════════════
# OPTIMIZER (constant folding)
# ═══════════════════════════════════════════════════════════════
def optimize(node):
    if isinstance(node, BinOp):
        left = optimize(node.left); right = optimize(node.right)
        if isinstance(left, IntLit) and isinstance(right, IntLit):
            ops = {"+":lambda a,b:a+b, "-":lambda a,b:a-b, "*":lambda a,b:a*b,
                   "/":lambda a,b:a//b if b else 0, "%":lambda a,b:a%b if b else 0}
            if node.op in ops: return IntLit(ops[node.op](left.value, right.value))
            cops = {"==":lambda a,b:a==b,"!=":lambda a,b:a!=b,"<":lambda a,b:a<b,
                    ">":lambda a,b:a>b,"<=":lambda a,b:a<=b,">=":lambda a,b:a>=b}
            if node.op in cops: return BoolLit(cops[node.op](left.value, right.value))
        return BinOp(node.op, left, right)
    if isinstance(node, Block): return Block([optimize(s) for s in node.stmts])
    if isinstance(node, IfStmt):
        return IfStmt(optimize(node.cond), optimize(node.then),
                      optimize(node.else_) if node.else_ else None)
    if isinstance(node, WhileStmt): return WhileStmt(optimize(node.cond), optimize(node.body))
    if isinstance(node, LetDecl): return LetDecl(node.name, optimize(node.expr))
    if isinstance(node, Assign): return Assign(node.name, optimize(node.expr))
    if isinstance(node, PrintStmt): return PrintStmt(optimize(node.expr))
    if isinstance(node, ReturnStmt): return ReturnStmt(optimize(node.expr))
    if isinstance(node, FnDecl): return FnDecl(node.name, node.params, optimize(node.body))
    return node

# ═══════════════════════════════════════════════════════════════
# CODE GENERATOR → Bytecode
# ═══════════════════════════════════════════════════════════════
PUSH, POP, ADD, SUB, MUL, DIV, MOD, NEG = range(8)
EQ, NE, LT, GT, LE, GE, NOT = range(8, 15)
LOAD, STORE, JMP, JZ, CALL, RET, PRINT_OP, HALT = range(15, 23)
OP_NAMES = ["PUSH","POP","ADD","SUB","MUL","DIV","MOD","NEG",
            "EQ","NE","LT","GT","LE","GE","NOT",
            "LOAD","STORE","JMP","JZ","CALL","RET","PRINT","HALT"]

class Compiler:
    def __init__(self):
        self.code = []; self.functions = {}; self.locals_stack = [{}]
    def emit(self, op, arg=None):
        self.code.append(op)
        if arg is not None: self.code.append(arg)
        return len(self.code) - (2 if arg is not None else 1)
    def compile(self, node):
        if isinstance(node, IntLit): self.emit(PUSH, node.value)
        elif isinstance(node, BoolLit): self.emit(PUSH, 1 if node.value else 0)
        elif isinstance(node, VarRef): self.emit(LOAD, node.name)
        elif isinstance(node, BinOp):
            self.compile(node.left); self.compile(node.right)
            ops = {"+":ADD,"-":SUB,"*":MUL,"/":DIV,"%":MOD,
                   "==":EQ,"!=":NE,"<":LT,">":GT,"<=":LE,">=":GE}
            self.emit(ops[node.op])
        elif isinstance(node, UnaryOp):
            self.compile(node.expr)
            if node.op == "-": self.emit(NEG)
            elif node.op == "!": self.emit(NOT)
        elif isinstance(node, LetDecl):
            self.compile(node.expr); self.emit(STORE, node.name)
        elif isinstance(node, Assign):
            self.compile(node.expr); self.emit(STORE, node.name)
        elif isinstance(node, PrintStmt):
            self.compile(node.expr); self.emit(PRINT_OP)
        elif isinstance(node, IfStmt):
            self.compile(node.cond)
            jz_addr = self.emit(JZ, 0)
            self.compile(node.then)
            if node.else_:
                jmp_addr = self.emit(JMP, 0)
                self.code[jz_addr + 1] = len(self.code)
                self.compile(node.else_)
                self.code[jmp_addr + 1] = len(self.code)
            else:
                self.code[jz_addr + 1] = len(self.code)
        elif isinstance(node, WhileStmt):
            loop_start = len(self.code)
            self.compile(node.cond)
            jz_addr = self.emit(JZ, 0)
            self.compile(node.body)
            self.emit(JMP, loop_start)
            self.code[jz_addr + 1] = len(self.code)
        elif isinstance(node, FnDecl):
            self.functions[node.name] = {"addr": None, "params": node.params}
            jmp_addr = self.emit(JMP, 0)
            self.functions[node.name]["addr"] = len(self.code)
            for p in reversed(node.params): self.emit(STORE, p)
            self.compile(node.body)
            self.emit(PUSH, 0); self.emit(RET)
            self.code[jmp_addr + 1] = len(self.code)
        elif isinstance(node, FnCall):
            for a in node.args: self.compile(a)
            self.emit(CALL, node.name)
        elif isinstance(node, ReturnStmt):
            self.compile(node.expr); self.emit(RET)
        elif isinstance(node, Block):
            for s in node.stmts: self.compile(s)
    def finish(self):
        self.emit(HALT)
        return self.code, self.functions

# ═══════════════════════════════════════════════════════════════
# VIRTUAL MACHINE
# ═══════════════════════════════════════════════════════════════
class VM:
    def __init__(self, code, functions):
        self.code=code; self.functions=functions
        self.stack=[]; self.call_stack=[]; self.env=[{}]; self.ip=0; self.output=[]
    def run(self, max_steps=100000):
        steps = 0
        while self.ip < len(self.code) and steps < max_steps:
            op = self.code[self.ip]; self.ip += 1; steps += 1
            if op == PUSH: self.stack.append(self.code[self.ip]); self.ip += 1
            elif op == POP: self.stack.pop()
            elif op == ADD: b,a = self.stack.pop(), self.stack.pop(); self.stack.append(a+b)
            elif op == SUB: b,a = self.stack.pop(), self.stack.pop(); self.stack.append(a-b)
            elif op == MUL: b,a = self.stack.pop(), self.stack.pop(); self.stack.append(a*b)
            elif op == DIV: b,a = self.stack.pop(), self.stack.pop(); self.stack.append(a//b if b else 0)
            elif op == MOD: b,a = self.stack.pop(), self.stack.pop(); self.stack.append(a%b if b else 0)
            elif op == NEG: self.stack.append(-self.stack.pop())
            elif op == EQ: b,a = self.stack.pop(), self.stack.pop(); self.stack.append(int(a==b))
            elif op == NE: b,a = self.stack.pop(), self.stack.pop(); self.stack.append(int(a!=b))
            elif op == LT: b,a = self.stack.pop(), self.stack.pop(); self.stack.append(int(a<b))
            elif op == GT: b,a = self.stack.pop(), self.stack.pop(); self.stack.append(int(a>b))
            elif op == LE: b,a = self.stack.pop(), self.stack.pop(); self.stack.append(int(a<=b))
            elif op == GE: b,a = self.stack.pop(), self.stack.pop(); self.stack.append(int(a>=b))
            elif op == NOT: self.stack.append(int(not self.stack.pop()))
            elif op == LOAD:
                name = self.code[self.ip]; self.ip += 1
                for scope in reversed(self.env):
                    if name in scope: self.stack.append(scope[name]); break
                else: self.stack.append(0)
            elif op == STORE:
                name = self.code[self.ip]; self.ip += 1
                self.env[-1][name] = self.stack.pop()
            elif op == JMP: self.ip = self.code[self.ip]
            elif op == JZ:
                addr = self.code[self.ip]; self.ip += 1
                if not self.stack.pop(): self.ip = addr
            elif op == CALL:
                name = self.code[self.ip]; self.ip += 1
                fn = self.functions[name]
                self.call_stack.append(self.ip)
                self.env.append({})
                self.ip = fn["addr"]
            elif op == RET:
                self.env.pop()
                self.ip = self.call_stack.pop()
            elif op == PRINT_OP:
                val = self.stack.pop(); self.output.append(str(val)); print(val)
            elif op == HALT: break
        return self.output

def disassemble(code, functions):
    fn_addrs = {f["addr"]: name for name, f in functions.items()}
    ip = 0
    while ip < len(code):
        prefix = f"  {fn_addrs[ip]}:" if ip in fn_addrs else ""
        if prefix: print(prefix)
        op = code[ip]
        if op in (PUSH, LOAD, STORE, JMP, JZ, CALL):
            print(f"  {ip:4d}: {OP_NAMES[op]:8s} {code[ip+1]}"); ip += 2
        else:
            print(f"  {ip:4d}: {OP_NAMES[op]}"); ip += 1

# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════
DEMO = """
// Tiny Compiler Demo - Tool #500! 🎯
fn fib(n) {
    if (n <= 1) {
        return n;
    }
    return fib(n - 1) + fib(n - 2);
}

fn factorial(n) {
    let result = 1;
    let i = 2;
    while (i <= n) {
        result = result * i;
        i = i + 1;
    }
    return result;
}

// Fibonacci
let i = 0;
while (i < 10) {
    print(fib(i));
    i = i + 1;
}

// Factorial
print(factorial(10));

// Arithmetic
let x = (3 + 4) * 2 - 1;
print(x);
"""

def main():
    p = argparse.ArgumentParser(description="Tiny Compiler - complete pipeline (#500)")
    p.add_argument("file", nargs="?", help="Source file")
    p.add_argument("-d","--disasm", action="store_true", help="Show bytecode")
    p.add_argument("--demo", action="store_true", help="Run demo program")
    p.add_argument("-O","--optimize", action="store_true", help="Enable optimizer")
    a = p.parse_args()
    if a.file:
        with open(a.file) as f: source = f.read()
    elif a.demo or not a.file:
        source = DEMO
    else:
        p.print_help(); return

    print("═" * 50)
    print("  TINY COMPILER — Tool #500 🎯")
    print("  Lexer → Parser → AST → Optimizer → Codegen → VM")
    print("═" * 50)

    # Lex
    tokens = lex(source)
    print(f"\n[1/5] Lexer: {len(tokens)} tokens")

    # Parse
    parser = Parser(tokens)
    ast = parser.program()
    print(f"[2/5] Parser: AST built ({len(ast.stmts)} top-level statements)")

    # Optimize
    if a.optimize:
        ast = optimize(ast)
        print(f"[3/5] Optimizer: constant folding applied")
    else:
        print(f"[3/5] Optimizer: skipped (-O to enable)")

    # Compile
    compiler = Compiler()
    compiler.compile(ast)
    code, functions = compiler.finish()
    print(f"[4/5] Codegen: {len(code)} bytecode instructions, {len(functions)} functions")

    if a.disasm:
        print("\nBytecode:")
        disassemble(code, functions)

    # Execute
    print(f"\n[5/5] VM: executing...\n{'─'*30}")
    vm = VM(code, functions)
    output = vm.run()
    print(f"{'─'*30}")
    print(f"\nDone! {len(output)} values printed.")

if __name__ == "__main__": main()
