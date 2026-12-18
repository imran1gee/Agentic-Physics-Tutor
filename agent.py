"""A small agent that solves a physics problem by calling tools in a loop.

Two ways to run it:
  * With ANTHROPIC_API_KEY set and the `anthropic` package installed, a Claude
    model decides which tool to call next (real tool use).
  * Without a key, a scripted policy makes the same kind of decisions with
    fixed rules, so the project runs offline and can be tested.

Either way the loop is the same: decide -> call tool -> read result -> decide
again, then verify the answer before finishing.
"""

import json
import math
import os
import sys

from tools import TOOLS_SCHEMA, run_tool

PROBLEM = {
    "text": (
        "A ball is launched from ground level at speed 20 m/s at 30 degrees above "
        "the horizontal. Ignoring air resistance, find its horizontal range."
    ),
    "givens": {"y0": 0.0, "v0": 20.0, "theta": math.radians(30), "g": 9.81},
    "target": "R",
}

SYSTEM_PROMPT = (
    "You solve introductory physics problems using tools. Plan briefly, call "
    "tools to do every calculation (do not do arithmetic in your head), check "
    "your final answer with the verify tool, then reply with the answer, its "
    "units, and one sentence explaining the method."
)


class Trace:
    """Records each step so a person can see what the agent did."""

    def __init__(self):
        self.steps = []

    def record(self, tool, args, result):
        self.steps.append({"tool": tool, "args": args, "result": result})
        print(f"[tool] {tool}({json.dumps(args)})")
        print(f"       -> {json.dumps(result)}")


def act(trace, tool, args):
    result = run_tool(tool, args)
    trace.record(tool, args, result)
    return result


# ---------------------------------------------------------------- scripted mode
def run_scripted(problem, trace):
    """Fixed decisions, but still a loop: each step uses the previous result."""
    g = problem["givens"]

    # Step 1: solve the height equation for the time of flight.
    sol = act(trace, "solve_for", {
        "equation": "y0 + v0*sin(theta)*t - g*t**2/2 = 0",
        "variable": "t",
    })
    if "error" in sol:
        return None

    # Step 2: the equation has two roots. Keep the one that is positive.
    candidates = []
    for expr in sol["solutions"]:
        val = act(trace, "evaluate", {"expression": expr, "values": g})
        if "value" in val and val["value"] > 0:
            candidates.append(expr)
    if len(candidates) != 1:
        return None
    t_expr = candidates[0]

    # Step 3: range = horizontal speed * time of flight.
    range_val = act(trace, "evaluate", {
        "expression": f"v0*cos(theta)*({t_expr})",
        "values": g,
    })
    if "value" not in range_val:
        return None
    R = range_val["value"]

    # Step 4: check the answer against the standard range formula.
    check = act(trace, "verify", {
        "equation": "R - v0**2*sin(2*theta)/g = 0",
        "values": {**g, "R": R},
    })
    if not check.get("ok"):
        return None

    return {"answer": R, "units": "m", "verified": True}


# -------------------------------------------------------------------- LLM mode
def run_llm(problem, trace, client, model, max_steps=10):
    prompt = (
        f"{problem['text']}\n\nGiven values (SI units, theta in radians): "
        f"{json.dumps(problem['givens'])}\nFind: {problem['target']}"
    )
    messages = [{"role": "user", "content": prompt}]

    for _ in range(max_steps):
        response = client.messages.create(
            model=model,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS_SCHEMA,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        tool_calls = [b for b in response.content if b.type == "tool_use"]
        if not tool_calls:  # the model has finished
            text = "".join(b.text for b in response.content if b.type == "text")
            return {"answer_text": text.strip(), "verified": None}

        results = []
        for call in tool_calls:
            result = act(trace, call.name, call.input)
            results.append({
                "type": "tool_result",
                "tool_use_id": call.id,
                "content": json.dumps(result),
            })
        messages.append({"role": "user", "content": results})

    return None  # ran out of steps


# ------------------------------------------------------------------------ main
def main():
    trace = Trace()
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    model = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")

    if api_key:
        try:
            import anthropic
        except ImportError:
            print("anthropic package not installed; falling back to scripted mode.")
            api_key = None

    print("Problem:", PROBLEM["text"], "\n")
    if api_key:
        print(f"Mode: Claude tool use ({model})\n")
        client = anthropic.Anthropic(api_key=api_key)
        answer = run_llm(PROBLEM, trace, client, model)
    else:
        print("Mode: scripted (set ANTHROPIC_API_KEY to use a Claude model)\n")
        answer = run_scripted(PROBLEM, trace)

    print("\nResult:", json.dumps(answer, indent=2) if answer else "no answer")
    print(f"Tool calls made: {len(trace.steps)}")
    return 0 if answer else 1


if __name__ == "__main__":
    sys.exit(main())
