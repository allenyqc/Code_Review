from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from langchain_core.prompts import ChatPromptTemplate

try:
    from ast_rules import analyze_with_ast
    from rag_utils import (
        add_line_numbers,
        format_retrieved_docs,
        get_llm,
        load_env,
        load_vector_store,
    )
except ModuleNotFoundError as exc:
    if exc.name not in {"ast_rules", "rag_utils"}:
        raise
    from src.ast_rules import analyze_with_ast
    from src.rag_utils import (
        add_line_numbers,
        format_retrieved_docs,
        get_llm,
        load_env,
        load_vector_store,
    )

PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "你是一个严谨的 Python 代码审查助手。"
            "你只能基于用户提供的代码和检索到的知识库进行判断。"
            "如果没有足够证据，不要编造问题。"
            "输出必须是 JSON 对象，不能附带 Markdown 代码块。",
        ),
        (
            "human",
            """请审查下面的 Python 代码。

要求：
1. 找出真实、具体的问题，优先输出 2-6 条。
2. 每条问题必须指出具体行号。
3. 每条问题必须说明问题、风险和修复建议。
4. 只使用下面提供的知识库和 AST 静态分析结果作为依据。
5. 如果是风格问题，明确说明对应的是 PEP8。
6. AST 已经命中的高置信度问题，不要忽略；可以补充知识库角度的解释，但不要改写事实本身。

请严格输出如下 JSON：
{{
  "summary": "一句话总结",
  "issues": [
    {{
      "line": 0,
      "severity": "high|medium|low",
      "category": "PEP8|Bug Pattern|Reliability|Maintainability",
      "problem": "具体问题",
      "why_it_matters": "风险说明",
      "fix_suggestion": "如何修复",
      "evidence_source": "知识库条目标识或来源"
    }}
  ]
}}

下面是带行号的代码：
{numbered_code}

下面是检索到的知识：
{knowledge_context}

下面是 AST 静态分析结果：
{ast_context}""",
        ),
    ]
)


def read_code(file_path: str) -> str:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Code file not found: {file_path}")
    return path.read_text(encoding="utf-8")


def extract_json(text: str) -> dict:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if not match:
            raise
        return json.loads(match.group(0))


def print_result(result: dict) -> None:
    print("=" * 80)
    print("Review Summary")
    print(result.get("summary", ""))
    print("=" * 80)

    issues = result.get("issues", [])
    if not issues:
        print("No confident issues found.")
        return

    for idx, issue in enumerate(issues, start=1):
        severity = str(issue.get("severity", "unknown")).upper()
        category = issue.get("category", "Unknown")
        print(f"[{idx}] Line {issue.get('line', '?')} | {severity} | {category}")
        print(f"Problem: {issue.get('problem', '')}")
        print(f"Why: {issue.get('why_it_matters', '')}")
        print(f"Fix: {issue.get('fix_suggestion', '')}")
        print(f"Evidence: {issue.get('evidence_source', '')}")
        print("-" * 80)


def format_ast_issues(ast_issues: list[dict]) -> str:
    if not ast_issues:
        return "No AST issues found."

    lines = []
    for idx, issue in enumerate(ast_issues, start=1):
        lines.append(
            f"[AST #{idx}] Line {issue.get('line', '?')} | "
            f"{issue.get('severity', 'unknown')} | {issue.get('category', 'Unknown')} | "
            f"{issue.get('problem', '')} | {issue.get('why_it_matters', '')}"
        )
    return "\n".join(lines)


def merge_issues(ast_issues: list[dict], llm_issues: list[dict]) -> list[dict]:
    merged: list[dict] = []
    seen: set[tuple[int, str]] = set()

    for issue in [*ast_issues, *llm_issues]:
        line = int(issue.get("line", 0) or 0)
        problem = str(issue.get("problem", "")).strip()
        key = (line, problem)
        if key in seen:
            continue
        seen.add(key)
        merged.append(issue)

    return merged


def build_summary(ast_issues: list[dict], llm_summary: str) -> str:
    ast_summary = ""
    if ast_issues:
        ast_summary = f"AST 静态扫描发现 {len(ast_issues)} 个高置信度问题。"

    if ast_summary and llm_summary:
        return f"{ast_summary} {llm_summary}"
    return ast_summary or llm_summary or "未发现有把握的问题。"


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Python code with RAG knowledge base")
    parser.add_argument("--file", required=True, help="Path to the Python file to review")
    parser.add_argument("--top-k", type=int, default=6, help="Number of retrieved knowledge chunks")
    args = parser.parse_args()

    load_env()
    code = read_code(args.file)
    numbered_code = add_line_numbers(code)
    ast_issues = analyze_with_ast(code)
    ast_context = format_ast_issues(ast_issues)

    vector_store = load_vector_store()
    retriever = vector_store.as_retriever(search_kwargs={"k": args.top_k})
    retrieved_docs = retriever.invoke(code)
    knowledge_context = format_retrieved_docs(retrieved_docs)

    llm = get_llm()
    chain = PROMPT | llm
    response = chain.invoke(
        {
            "numbered_code": numbered_code,
            "knowledge_context": knowledge_context,
            "ast_context": ast_context,
        }
    )

    content = response.content if isinstance(response.content, str) else str(response.content)
    result = extract_json(content)
    result["issues"] = merge_issues(ast_issues, result.get("issues", []))
    result["summary"] = build_summary(ast_issues, str(result.get("summary", "")).strip())
    print_result(result)


if __name__ == "__main__":
    main()
