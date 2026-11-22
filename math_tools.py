import ast
import math
import operator
import re

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_FUNCS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log10,
    "ln": math.log,
    "abs": abs,
    "round": round,
    "pi": math.pi,
    "e": math.e,
}

def _eval_node(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.Name) and node.id in _FUNCS:
        val = _FUNCS[node.id]
        if isinstance(val, (int, float)):
            return val
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
        func = _FUNCS[node.func.id]
        if callable(func):
            args = [_eval_node(a) for a in node.args]
            return func(*args)
    raise ValueError("Unsupported math expression")

def solve_math(text):
    """Extracts and evaluates arithmetic/scientific expressions accurately."""
    cleaned = text.lower().replace("^", "**").replace("x", "*").replace("×", "*").replace("÷", "/")
    # Match math expressions like '245 * 18', '(50 + 25) / 3', 'sqrt(144)'
    match = re.search(r"([0-9\.\(\)\+\-\*\/\%\s]+|sqrt\([0-9\.]+\)|sin\([0-9\.]+\)|cos\([0-9\.]+\)|log\([0-9\.]+\))", cleaned)
    if not match:
        return None
    expr = match.group(1).strip()
    # Must contain at least one operator or function to count as a math problem
    if not any(op in expr for op in ("+", "-", "*", "/", "%", "sqrt", "sin", "cos", "log")):
        return None
    try:
        tree = ast.parse(expr, mode="eval")
        result = _eval_node(tree.body)
        if isinstance(result, float) and result.is_integer():
            result = int(result)
        return f"{expr} = {result}"
    except Exception:
        return None
