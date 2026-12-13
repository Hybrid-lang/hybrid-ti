# -*- coding=utf-8 -*-
# Hybrid Toy Interpreter
import argparse, sys

# 命令行运行 参数
parser = argparse.ArgumentParser(description='hybrid-ti')
parser.add_argument('path', type=str, help='file path')
args = parser.parse_args()

from frontend import Lexer, Parser
from diagnostics import Reporter
from interpreter import Runner

# 更美观的调试
from pprint import *

code = ""
# 偷懒
f = open(f"example/test{args.path}.hybr", "r", encoding = "utf-8")
code = f.read()
f.close()

if code == "":
    sys.exit(0)

# 源码
print("="*15+" source "+"="*15)
print(code)
print("="*38)
print()

# 错误报告器实例
reporter = Reporter(args.path, code)
lexer = Lexer(code, reporter)
# 分词
lexer.tokenize()

# 拆分后token
tokens = lexer.tokens
print("="*15+" token "+"="*16)
print(tokens)
reporter.emit_all()
print("="*38)
print()

parser = Parser(tokens, reporter)
# 生成AST
parser.build_ast()

# 输出AST
ast = parser.ast
print("="*15+" ast "+"="*18)
pprint(ast)
reporter.emit_all()
print("="*38)
print()

#runner = Runner(ast, reporter)
#reporter.emit_all()
