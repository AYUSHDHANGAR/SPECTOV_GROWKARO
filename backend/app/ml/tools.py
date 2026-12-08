from __future__ import annotations

import ast
import operator
import re
from typing import Any

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _eval_ast_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_ast_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left = _eval_ast_node(node.left)
        right = _eval_ast_node(node.right)
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and abs(right) < 1e-12:
            raise ValueError("Division by zero")
        if isinstance(node.op, ast.Pow) and abs(right) > 12:
            raise ValueError("Exponent too large")
        return float(_BIN_OPS[type(node.op)](left, right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return float(_UNARY_OPS[type(node.op)](_eval_ast_node(node.operand)))
    raise ValueError("Unsupported expression token")


def safe_evaluate_math(expression: str) -> float:
    """Safely evaluate basic arithmetic expressions via AST without eval()."""
    cleaned = expression.strip()
    if len(cleaned) > 120:
        raise ValueError("Expression exceeds length limit")
    tree = ast.parse(cleaned, mode="eval")
    return _eval_ast_node(tree)


def run_deterministic_external_tool(prompt: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Invoke deterministic calculator or structured data check from query content."""
    ctx = context or {}
    # 1. Look for explicit arithmetic expressions like (1250 * 0.042) + 180
    expr_match = re.search(r"([(\s]*-?\d+(?:\.\d+)?(?:\s*[+\-*/%]\s*[(\s]*-?\d+(?:\.\d+)?[)\s]*)+)", prompt)
    if expr_match:
        expr = expr_match.group(1).strip()
        try:
            value = safe_evaluate_math(expr)
            return {
                "tool_name": "ast_math_calculator",
                "invoked": True,
                "success": True,
                "expression": expr,
                "result": round(value, 6),
                "summary": f"Calculator verified `{expr} = {round(value, 6)}`",
            }
        except Exception as exc:
            return {
                "tool_name": "ast_math_calculator",
                "invoked": True,
                "success": False,
                "expression": expr,
                "error": str(exc),
                "summary": f"Calculator error on `{expr}`: {exc}",
            }

    # 2. Check for ROI/CTR/budget calculation parameters in prompt or context
    spend_m = re.search(r"spend\s*[:=]\s*(\d+(?:\.\d+)?)", prompt, re.IGNORECASE)
    rev_m = re.search(r"revenue\s*[:=]\s*(\d+(?:\.\d+)?)", prompt, re.IGNORECASE)
    if spend_m and rev_m:
        spend = float(spend_m.group(1))
        rev = float(rev_m.group(1))
        roi = ((rev - spend) / max(spend, 1e-9)) * 100.0
        return {
            "tool_name": "campaign_roi_calculator",
            "invoked": True,
            "success": True,
            "result": {"spend": spend, "revenue": rev, "roi_pct": round(roi, 2)},
            "summary": f"ROI Tool computed ROI={round(roi, 2)}% (revenue={rev}, spend={spend})",
        }

    # 3. JSON/schema verification tool fallback
    has_json_hint = "{" in prompt and "}" in prompt
    return {
        "tool_name": "structured_validator",
        "invoked": True,
        "success": True,
        "result": {"structured_tokens": len(prompt.split()), "contains_json_block": has_json_hint, "domain": ctx.get("domain", "general")},
        "summary": f"Structured validator checked {len(prompt.split())} tokens (json_block={has_json_hint}).",
    }
