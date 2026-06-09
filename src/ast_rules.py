from __future__ import annotations

import ast
import re
from typing import Any

SNAKE_CASE_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
CAP_WORDS_RE = re.compile(r"^[A-Z][A-Za-z0-9]+$")


def _is_none_literal(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and node.value is None


class StaticRuleChecker(ast.NodeVisitor):
    def __init__(self) -> None:
        self.issues: list[dict[str, Any]] = []
        self._seen: set[tuple[int, str]] = set()

    def add_issue(
        self,
        *,
        line: int,
        severity: str,
        category: str,
        problem: str,
        why_it_matters: str,
        fix_suggestion: str,
        evidence_source: str,
    ) -> None:
        key = (line, problem)
        if key in self._seen:
            return
        self._seen.add(key)
        self.issues.append(
            {
                "line": line,
                "severity": severity,
                "category": category,
                "problem": problem,
                "why_it_matters": why_it_matters,
                "fix_suggestion": fix_suggestion,
                "evidence_source": evidence_source,
            }
        )

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._check_function_name(node)
        self._check_mutable_defaults(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._check_function_name(node)
        self._check_mutable_defaults(node)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        if not CAP_WORDS_RE.match(node.name):
            self.add_issue(
                line=node.lineno,
                severity="low",
                category="PEP8",
                problem=f"类名 `{node.name}` 不符合 CapWords 命名规范。",
                why_it_matters="不一致的命名会降低代码可读性，也会增加团队协作时的理解成本。",
                fix_suggestion="将类名改为 CapWords 风格，例如 `UserManager`。",
                evidence_source="AST rule: class naming convention",
            )
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare) -> None:
        has_none = _is_none_literal(node.left) or any(_is_none_literal(comp) for comp in node.comparators)
        has_eq_style = any(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops)
        if has_none and has_eq_style:
            self.add_issue(
                line=node.lineno,
                severity="low",
                category="PEP8",
                problem="与 `None` 比较时使用了 `==` 或 `!=`，不符合 PEP 8 建议。",
                why_it_matters="`is` 和 `is not` 更能准确表达单例判断语义，也更符合 Python 社区惯例。",
                fix_suggestion="将相关判断改为 `is None` 或 `is not None`。",
                evidence_source="AST rule: compare to None with equality operator",
            )
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is None:
            self.add_issue(
                line=node.lineno,
                severity="medium",
                category="Reliability",
                problem="使用了裸 `except`，会捕获所有异常。",
                why_it_matters="这会吞掉意料之外的错误，掩盖真实故障来源，增加排查难度。",
                fix_suggestion="仅捕获明确的异常类型，并保留日志或继续抛出未预期的异常。",
                evidence_source="AST rule: bare except",
            )
        elif isinstance(node.type, ast.Name) and node.type.id in {"Exception", "BaseException"}:
            self.add_issue(
                line=node.lineno,
                severity="medium",
                category="Reliability",
                problem=f"捕获了过宽的异常类型 `{node.type.id}`。",
                why_it_matters="过宽的异常捕获会隐藏真实问题，也可能把不该吞掉的系统异常一起拦截。",
                fix_suggestion="将异常收窄到预期的具体类型，并对未知异常保留失败信号。",
                evidence_source="AST rule: overly broad exception handling",
            )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
            self.add_issue(
                line=node.lineno,
                severity="high",
                category="Reliability",
                problem=f"调用了危险的内置函数 `{node.func.id}()`。",
                why_it_matters="对动态字符串求值存在明显的安全和可维护性风险，尤其在输入不可信时更危险。",
                fix_suggestion="避免直接执行动态代码，优先使用安全解析方式或显式分发逻辑。",
                evidence_source="AST rule: dynamic code execution",
            )
        self.generic_visit(node)

    def visit_Import(self, node: ast.Import) -> None:
        if len(node.names) > 1:
            self.add_issue(
                line=node.lineno,
                severity="low",
                category="PEP8",
                problem="同一行导入了多个模块，不符合 PEP 8 导入建议。",
                why_it_matters="单行单导入更便于阅读、排序和后续维护。",
                fix_suggestion="将每个导入拆成独立的一行。",
                evidence_source="AST rule: multiple imports on one line",
            )
        self.generic_visit(node)

    def _check_function_name(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        if not SNAKE_CASE_RE.match(node.name):
            self.add_issue(
                line=node.lineno,
                severity="low",
                category="PEP8",
                problem=f"函数名 `{node.name}` 不符合 snake_case 命名规范。",
                why_it_matters="统一命名风格有助于快速理解代码意图，也更符合 Python 社区习惯。",
                fix_suggestion="将函数名调整为 snake_case 风格，例如 `calculate_total`。",
                evidence_source="AST rule: function naming convention",
            )

    def _check_mutable_defaults(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        for default in node.args.defaults:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.add_issue(
                    line=node.lineno,
                    severity="high",
                    category="Bug Pattern",
                    problem="函数使用了可变默认参数。",
                    why_it_matters="可变对象会在多次调用间共享状态，容易引发隐蔽的副作用和数据污染。",
                    fix_suggestion="将默认值改为 `None`，再在函数体内初始化新的列表、字典或集合。",
                    evidence_source="AST rule: mutable default argument",
                )


def analyze_with_ast(code: str) -> list[dict[str, Any]]:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        line = exc.lineno or 1
        return [
            {
                "line": line,
                "severity": "high",
                "category": "Reliability",
                "problem": "代码存在语法错误，无法完成完整的 AST 静态分析。",
                "why_it_matters": "语法错误会阻断后续执行，也会影响其他静态规则的可靠判断。",
                "fix_suggestion": f"先修复语法错误：{exc.msg}",
                "evidence_source": "AST parser: syntax error",
            }
        ]

    checker = StaticRuleChecker()
    checker.visit(tree)
    return sorted(checker.issues, key=lambda issue: (int(issue.get("line", 0)), issue.get("problem", "")))
