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
    right: AstNode

@dataclass(slots=True)
class BinExpr(AstNode):
    op: str
    left: AstNode
    right: AstNode

@dataclass(slots=True)
class VarExpr(AstNode):
    name: str

@dataclass(slots=True)
class Variable(AstNode):
    kind: str
    name: str
    value: AstNode | None

class Parser:
    __slots__ = ("pos", "tokens", "__len", "prec", "prefix_prec", "line", "col", "ast", "reporter")

    def __init__(self, tokens, reporter):
        self.pos = 0
        self.tokens = tokens
        self.__len = len(tokens)
        # 操作符抓住它右边的操作数的力度
        self.prec = {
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
        self.prefix_prec = 40
        self.line = tokens[0].line
        self.col = tokens[0].col
        self.ast = Root(1, 1, [])
        self.reporter = reporter

        # tmp = []
        # for i in token:
        #    if i.tpye == TokenType.NEWLINE:
        #        self.tokens.append(deepcopy(tmp))
        #        tmp = []
        #    else:
        #        tmp.append(i)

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
    # Pratt表达式解析
    def pratt_expr(self, min_prec=0):
        if self.peek() is None:
            return None

        # 单目运算
        if self.peek().type in (TokenType.PLUS, TokenType.MINUS, TokenType.TILDE_TILDE):
            match self.peek().type:
                case TokenType.PLUS:
                    op = "+"
                case TokenType.MINUS:
                    op = "-"
                case TokenType.TILDE_TILDE:
                    op = "~~"
            start_line, start_col = self.line, self.col
            self.consume()
            right = self.pratt_expr(self.prefix_prec)
            left = UnaryExpr(start_line, start_col, op, right)
        else:
            left = self.parse_primary()

        while True:
            token = self.peek()
            start_line, start_col = self.line, self.col

            # 后面没有了
            if token is None or token.type not in self.prec:
                break

            # 抢不过了，
            if self.prec[token.type] < min_prec:
                break

            self.consume()
            prec = self.prec[token.type]
            next_prec = prec + 1 if token.type != TokenType.STAR_STAR else prec
            right = self.pratt_expr(next_prec)

            match token.type:
                case TokenType.PLUS:
                    op = "+"
                case TokenType.MINUS:
                    op = "-"
                case TokenType.STAR:
                    op = "*"
                case TokenType.STAR_STAR:
                    op = "**"
                case TokenType.SLASH:
                    op = "/"
                case TokenType.SLASH_SLASH:
                    op = "//"
                case TokenType.PERCENT:
                    op = "%"
                case TokenType.EQ_EQ:
                    op = "=="
                case TokenType.BANG_EQ:
                    op = "!="
                case TokenType.GT_EQ:
                    op = ">="
                case TokenType.LT_EQ:
                    op = "<="
                case TokenType.GT:
                    op = ">"
                case TokenType.LT:
                    op = "<"
                case TokenType.AMP_AMP:
                    op = "&&"
                case TokenType.PIPE_PIPE:
                    op = "||"
            left = BinExpr(start_line, start_col, op, left, right)

        return left

    # 原子表达式
    def parse_primary(self):
        token = self.peek()
        start_line, start_col = self.line, self.col

        # 区分flt和int
        if token.type == TokenType.NUM:
            self.consume()
            if "." in token.value:
                return FltLit(start_line, start_col, token.value)
            else:
                return IntLit(start_line, start_col, token.value)
        elif token.type == TokenType.LPAREN:
            self.consume()
            node = self.pratt_expr(0)
            if self.peek() is None or self.peek().type != TokenType.RPAREN:
                self.reporter.error(
                    "E02003",
                    (),
                    token.line,
                    token.col
                )
            self.consume()
            return node
        elif token.type == TokenType.IDENT:
            self.consume()
            return VarExpr(self.line, self.col, token.value)

        return None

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
                self.consume()
                start_line, start_col = self.line, self.col
                # if self.pos + 1 < self.__len:

                nxt = self.peek()
                # 是否有变量名
                if nxt is not None:
                    self.consume()
                    if nxt.type == TokenType.IDENT:
                        if nxt.value not in types:
                            name = nxt.value
                            nnxt = self.peek()
                            v = None
                            self.consume()
                            if nnxt is None:
                                pass
                            elif nnxt.type == TokenType.EQ:
                                v = self.parse_expr()
                            elif nnxt.type == TokenType.NEWLINE:
                                pass
                            else:
                                while True:
                                    self.reporter.error(
                                        "E02012",
                                        (),
                                        self.line,
                                        self.col
                                    )
                                    rub = self.peek()
                                    if rub is None or rub.type == TokenType.NEWLINE:
                                        break
                                    self.consume()
                            node = Variable(start_line, start_col, kind, name, v)
                        else:
                            self.reporter.error(
                                "E02011",
                                (nxt.value,),
                                self.line,
                                self.col
                            )
                    else:
                        self.reporter.error(
                            "E02010",
                            (),
                            self.line,
                            self.col
                        )
                else:
                    self.reporter.error(
                        "E02009",
                        (),
                        self.line,
                        self.col
                    )

            # 忽略空行
            elif token.type == TokenType.NEWLINE:
                self.consume()

            # 表达式兜底
            else:
                node = self.parse_expr()

            self.ast.body.append(node) if node is not None else None

        self.check(self.ast)
