"""Tools the agent can call. Each tool is a plain Python function plus a JSON
schema that describes it to a language model."""

import sympy as sp

TOOLS_SCHEMA = [
    {
        "name": "solve_for",
        "description": (
            "Solve a symbolic equation for one variable. Use Python/sympy syntax "
            "(** for powers, sqrt(), sin(), cos()). Returns the solutions as "
            "expression strings, which may contain other symbols."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "equation": {"type": "string", "description": "Equation with '=', e.g. 'y0 + v0*t - g*t**2/2 = 0'"},
                "variable": {"type": "string", "description": "Variable to solve for, e.g. 't'"},
            },
            "required": ["equation", "variable"],
        },
    },
    {
        "name": "evaluate",
        "description": (
            "Substitute numbers (SI units, angles in radians) into an expression "
            "and return its numeric value."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {"type": "string"},
                "values": {"type": "object", "description": "Map from symbol name to number"},
            },
            "required": ["expression", "values"],
        },
    },
    {
        "name": "verify",
        "description": (
            "Check a candidate answer. Substitutes the numbers into both sides of "
            "the equation and returns the residual. A residual near zero means the "
            "answer satisfies the equation."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "equation": {"type": "string"},
                "values": {"type": "object"},
            },
            "required": ["equation", "values"],
        },
    },
]


def _symbols(names):
    return {n: sp.Symbol(n) for n in names}


def solve_for(equation, variable):
    lhs, rhs = _split(equation)
    syms = _symbols(_free_names(lhs + " + " + rhs) | {variable})
    expr = sp.sympify(lhs, locals=syms) - sp.sympify(rhs, locals=syms)
    solutions = sp.solve(expr, syms[variable])
    return {"solutions": [str(s) for s in solutions]}


def evaluate(expression, values):
    syms = _symbols(values.keys())
    expr = sp.sympify(expression, locals=syms)
    missing = {str(s) for s in expr.free_symbols} - set(values)
    if missing:
        raise ValueError(f"no value given for: {sorted(missing)}")
    subs = {syms[k]: v for k, v in values.items()}
    return {"value": float(expr.subs(subs).evalf())}


def verify(equation, values):
    lhs, rhs = _split(equation)
    syms = _symbols(set(values) | _free_names(lhs + " + " + rhs))
    residual = sp.sympify(lhs, locals=syms) - sp.sympify(rhs, locals=syms)
    subs = {syms[k]: v for k, v in values.items()}
    res = float(residual.subs(subs).evalf())
    return {"residual": res, "ok": abs(res) < 1e-6}


def _split(equation):
    if equation.count("=") != 1:
        raise ValueError("equation must contain exactly one '='")
    lhs, rhs = equation.split("=")
    return lhs, rhs


def _free_names(text):
    return {str(s) for s in sp.sympify(text, evaluate=False).free_symbols} if text.strip() else set()


_DISPATCH = {"solve_for": solve_for, "evaluate": evaluate, "verify": verify}


def run_tool(name, args):
    """Run one tool. Errors are returned as data so the agent can recover."""
    fn = _DISPATCH.get(name)
    if fn is None:
        return {"error": f"unknown tool '{name}'"}
    try:
        return fn(**args)
    except Exception as exc:  # the agent sees the message and can try again
        return {"error": str(exc)}
