# -*- coding=utf-8 -*-
from dataclasses import dataclass
from .kinds import TokenType

# 一些AST节点
@dataclass(slots=True)
class AstNode:
    line: int
    col: int

@dataclass(slots=True)
class Root(AstNode):
    body: list[AstNode]

@dataclass(slots=True)
class IntLit(AstNode):
    value: str

@dataclass(slots=True)
class FltLit(AstNode):
    value: str

@dataclass(slots=True)
class UnaryExpr(AstNode):
    op: str
    right: AstNode | None

@dataclass(slots=True)
class BinExpr(AstNode):
    op: str
    left: AstNode | None
    right: AstNode | None

@dataclass(slots=True)
class VarExpr(AstNode):
    name: str

@dataclass(slots=True)
class Variable(AstNode):
    kind: str
    name: str
    value: AstNode | None

class Parser:
    __slots__ = ("pos", "tokens", "__len", "lbp", "prefix_lbp", "nud", "led", "line", "col", "ast", "reporter")

    def __init__(self, tokens, reporter):
        self.pos = 0
        self.tokens = tokens
        self.__len = len(tokens)
        # 操作符左绑定力
        self.lbp = {
            TokenType.PIPE_PIPE: 1,         # ||
            TokenType.AMP_AMP: 2,           # &&
            TokenType.TILDE_TILDE: 3,       # ~~
            TokenType.EQ_EQ: 10,            # ==
            TokenType.BANG_EQ: 10,          # !=
            TokenType.GT: 10,               # >
            TokenType.LT: 10,               # <
            TokenType.GT_EQ: 10,            # >=
            TokenType.LT_EQ: 10,            # <=
            TokenType.PLUS: 20,             # +
            TokenType.MINUS: 20,            # -
            TokenType.STAR: 30,             # *
            TokenType.SLASH: 30,            # /
            TokenType.SLASH_SLASH: 30,      # //
            TokenType.PERCENT: 30,          # %
            TokenType.STAR_STAR: 50         # **
        }
        # 前缀绑定力
        self.prefix_lbp = 40
        # 开头操作表
        self.nud = {
            TokenType.NUM: self.nud_num,                    # 数字
            TokenType.LPAREN: self.nud_lparen,              # (
            TokenType.IDENT: self.nud_ident,                # 标识符
            TokenType.PLUS: self.nud_plus,                  # +
            TokenType.MINUS: self.nud_minus,                # -
            TokenType.TILDE_TILDE: self.nud_tilde_tilde     # ~~
        }
        # 中间或结尾操作表
        self.led = {
            TokenType.PIPE_PIPE: self.led_pipe_pipe,        # ||
            TokenType.AMP_AMP: self.led_amp_amp,            # &&
            TokenType.EQ_EQ: self.led_eq_eq,                # ==
            TokenType.BANG_EQ: self.led_bang_eq,            # !=
            TokenType.GT: self.led_gt,                      # >
            TokenType.LT: self.led_lt,                      # <
            TokenType.GT_EQ: self.led_gt_eq,                # >=
            TokenType.LT_EQ: self.led_lt_eq,                # <=
            TokenType.PLUS: self.led_plus,                  # +
            TokenType.MINUS: self.led_minus,                # -
            TokenType.STAR: self.led_star,                  # *
            TokenType.SLASH: self.led_slash,                # /
            TokenType.SLASH_SLASH: self.led_slash_slash,    # //
            TokenType.PERCENT: self.led_percent,            # %
            TokenType.STAR_STAR: self.led_star_star         # **
        }
        self.line = tokens[0].line
        self.col = tokens[0].col
        self.ast = Root(1, 1, [])
        self.reporter = reporter

    # 偷看当前token
    def peek(self):
        return self.tokens[self.pos] if self.pos < self.__len else None

    # 吃掉当前token
    def consume(self):
        token = self.peek()

        if token is None:
            return None

        self.pos += 1

        now = self.peek()
        if now is not None:
            self.line = now.line
            self.col = now.col
        else:
            self.line = None
            self.col = None

        return token

    # 跳过一行
    def skip_line(self):
        while True:
            token = self.peek()

            if token is None or token.type == TokenType.NEWLINE:
                break

            self.consume()

    # nud函数
    def nud_num(self):
        token = self.peek()
        self.consume()
        if "." in token.value:
            return FltLit(token.line, token.col, token.value)
        else:
            return IntLit(token.line, token.col, token.value)
    def nud_lparen(self):
        token = self.peek()
        self.consume()
        node = self.pratt_expr(0)
        # 错误的符号会抛弃一行
        if self.peek() is None or self.peek().type != TokenType.RPAREN:
            self.reporter.error(
                "E02003",
                (),
                token.line,
                token.col
            )
            self.skip_line()
        else:
            self.consume()
        return node
    def nud_ident(self):
        token = self.peek()
        self.consume()
        return VarExpr(token.line, token.col, token.value)
    def nud_plus(self):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.prefix_lbp)
        return UnaryExpr(token.line, token.col, "+", right)
    def nud_minus(self):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.prefix_lbp)
        return UnaryExpr(token.line, token.col, "-", right)
    def nud_tilde_tilde(self):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.prefix_lbp)
        return UnaryExpr(token.line, token.col, "~~", right)

    # led函数
    def led_pipe_pipe(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "||", left, right)
    def led_amp_amp(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "&&", left, right)
    def led_eq_eq(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "==", left, right)
    def led_bang_eq(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "!=", left, right)
    def led_gt(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, ">", left, right)
    def led_lt(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "<", left, right)
    def led_gt_eq(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, ">=", left, right)
    def led_lt_eq(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "<=", left, right)
    def led_plus(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "+", left, right)
    def led_minus(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "-", left, right)
    def led_star(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "*", left, right)
    def led_slash(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "/", left, right)
    def led_slash_slash(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "//", left, right)
    def led_percent(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type])
        return BinExpr(token.line, token.col, "%", left, right)
    def led_star_star(self, left: AstNode):
        token = self.peek()
        self.consume()
        right = self.pratt_expr(self.lbp[token.type] - 1)
        return BinExpr(token.line, token.col, "**", left, right)

    # Pratt表达式解析
    def pratt_expr(self, rbp=0) -> AstNode | None:
        # 处理表达式的第一个token
        begin_tok = self.peek()
        if begin_tok is None:
            return None
        if begin_tok.type in self.nud:
            left = self.nud[begin_tok.type]()
        else:
            # 错误的符号会抛弃一行
            self.reporter.error(
                "E02014",
                (),
                self.line,
                self.col
            )
            self.skip_line()
            return None

        if self.peek() is None:
            return left

        # 当前运算符和上一个运算符进行绑定力的比拼
        while True:
            if (self.peek() is None or
                self.peek().type == TokenType.NEWLINE or
                self.peek().type == TokenType.RPAREN):
                break
            elif self.peek().type in self.led:
                if self.lbp[self.peek().type] > rbp:
                    left = self.led[self.peek().type](left)
                else:
                    break
            else:
                # 错误的符号会抛弃一行
                self.reporter.error(
                    "E02015",
                    (),
                    self.line,
                    self.col
                )
                self.skip_line()
                break
                # return None
        return left

    def parse_expr(self):
        node = self.pratt_expr()
        token = self.peek()

        if token is not None:
            if token.type == TokenType.RPAREN:
                self.consume()
                self.reporter.error(
                    "E02004",
                    (),
                    token.line,
                    token.col
                )
                self.skip_line()

        return node

    def check(self, now):
        t = type(now)
        if t is type(None):
            return False

        if t is Root:
            for i in now.body:
                if self.check(i) is False:
                    self.reporter.error(
                        "E00001",
                        (),
                        now.line,
                        now.col
                    )

        if t is UnaryExpr:
            if self.check(now.right) is False:
                self.reporter.error(
                    "E02005",
                    (),
                    now.line,
                    now.col
                )

        if t is BinExpr:
            if self.check(now.left) is False:
                self.reporter.error(
                    "E02006",
                    (),
                    now.line,
                    now.col
                )
            if self.check(now.right) is False:
                self.reporter.error(
                    "E02007",
                    (),
                    now.line,
                    now.col
                )
        return True

    def build_ast(self):
        types = ("int", "flt")
        while True:
            token = self.peek()
            if token is None:
                break

            node = None

            # 变量
            if token.type == TokenType.IDENT and token.value in types:
                kind = token.value
                start_line, start_col = self.line, self.col
                self.consume()
                # if self.pos + 1 < self.__len:

                nxt = self.peek()
                # 是否有变量名
                if nxt is not None:
                    # 变量名是不是标识符
                    if nxt.type == TokenType.IDENT:
                        # 要求变量名不属于类型名
                        if nxt.value not in types:
                            self.consume()
                            # 变量名
                            name = nxt.value
                            nxt_nxt = self.peek()
                            v = None
                            # 看有没有等于号
                            if nxt_nxt is None:
                                pass
                            elif nxt_nxt.type == TokenType.EQ:
                                self.consume()
                                v = self.parse_expr()
                                if v is None:
                                    # 赋值为空时报错
                                    self.reporter.error(
                                        "E02016",
                                        (),
                                        nxt_nxt.line,
                                        nxt_nxt.col
                                    )
                                    self.skip_line()
                            elif nxt_nxt.type == TokenType.NEWLINE:
                                self.consume()
                            else:
                                # 报错第一个字符，然后剩下的抛弃
                                self.reporter.error(
                                    "E02012",
                                    (),
                                    self.line,
                                    self.col
                                )
                                self.skip_line()
                            node = Variable(start_line, start_col, kind, name, v)
                        else:
                            self.reporter.error(
                                "E02011",
                                (nxt.value,),
                                self.line,
                                self.col
                            )
                            self.skip_line()
                    else:
                        self.reporter.error(
                            "E02010",
                            (),
                            self.line,
                            self.col
                        )
                        self.skip_line()
                else:
                    self.reporter.error(
                        "E02009",
                        (),
                        start_line,
                        start_col
                    )
                    self.skip_line()

            # 忽略空行
            elif token.type == TokenType.NEWLINE:
                self.consume()

            # 表达式兜底
            else:
                node = self.parse_expr()

            self.ast.body.append(node) if node is not None else None

        self.check(self.ast)
