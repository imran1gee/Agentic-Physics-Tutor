"""Socratic tutoring policy with tool traces; optional model-directed tool calls."""
import json
from tutor_physics import TOOL_SCHEMA, call_tool

QUESTIONS = [
    {"id":"force", "prompt":"After the ball leaves the hand, which force acts on it?",
     "options":["Gravity only, downward","Gravity and a forward launch force","No force at the highest point"],
     "answer":0, "hint":"Once contact ends, no hand pushes the ball. Ignore air resistance.",
     "lesson":"Only gravity acts during flight. Velocity can be nonzero even with no forward force.",
     "tool":"free_body"},
    {"id":"acceleration","prompt":"At the highest point, what is the acceleration?",
     "options":["Zero","Downward with magnitude g","Horizontal with magnitude g"],"answer":1,
     "hint":"The vertical velocity becomes zero at the apex. Does gravity disappear?",
     "lesson":"Vertical velocity changes sign at the apex, but acceleration remains downward throughout flight.",
     "tool":"free_body"},
    {"id":"horizontal","prompt":"Why does horizontal velocity stay constant?",
     "options":["The ball is massless","The horizontal force is zero","Gravity pushes it forward"],"answer":1,
     "hint":"Use Newton's second law in the horizontal direction.",
     "lesson":"With no horizontal force, a_x = 0, so v_x is constant.","tool":"free_body"},
    {"id":"mass","prompt":"If we double the mass but keep the launch unchanged, what happens to the trajectory?",
     "options":["It becomes shorter","It becomes longer","It stays the same"],"answer":2,
     "hint":"Compare gravitational force mg with the acceleration F/m.",
     "lesson":"Force doubles, but inertia doubles as well; acceleration is unchanged.","tool":"free_body"},
    {"id":"range","prompt":"On level ground at fixed launch speed, which angle maximizes range?",
     "options":["30 degrees","45 degrees","90 degrees"],"answer":1,
     "hint":"The level-ground range is proportional to sin(2 theta).",
     "lesson":"sin(2 theta) is largest at 2 theta = 90 degrees, so theta = 45 degrees. This applies when launch and landing heights match.","tool":"projectile_summary"}
]

def next_question(progress):
    """Revisit a missed concept before advancing; None means mastery."""
    return next((q for q in QUESTIONS if not progress.get(q["id"],False)), None)

def grade(launch, question, choice):
    evidence = call_tool(launch, question["tool"], {})
    correct = choice == question["answer"]
    return {"correct":correct, "feedback":question["lesson"] if correct else question["hint"],
            "tool":question["tool"],"evidence":evidence}

def scripted_reply(launch, question, time_s):
    """Intent routing, not an LLM: only the named supported concepts."""
    q = question.lower()
    trace = []
    def run(name, args=None):
        args = args or {}
        result = call_tool(launch,name,args)
        trace.append({"tool":name,"arguments":args,"result":result})
        return result
    if any(w in q for w in ["force","gravity","acceleration","mass","weight","newton"]):
        f = run("free_body")
        answer = f"Only gravity acts in flight. The weight is {abs(f['force_y_N']):.2f} N downward. Newton's second law gives aₓ = 0 and aᵧ = {f['ay_m_s2']:.2f} m/s². Changing mass does not change acceleration."
    elif any(w in q for w in ["apex","highest","height","peak"]):
        s = run("projectile_summary")
        answer = f"The vertical speed becomes zero at t = {s['apex_time_s']:.2f} s. Maximum height is {s['max_height_m']:.2f} m, measured from the ground. Gravity still acts at this point."
    elif any(w in q for w in ["velocity","position","speed","time now","current","horizontal","vertical"]):
        s = run("state_at_time", {"time_s":time_s})
        answer = f"At t = {s['time_s']:.2f} s, position is ({s['x_m']:.2f}, {s['y_m']:.2f}) m and velocity is ({s['vx_m_s']:.2f}, {s['vy_m_s']:.2f}) m/s. Gravity changes vertical velocity, not horizontal velocity."
    elif any(w in q for w in ["range","distance","land","flight","angle"]):
        s = run("projectile_summary")
        answer = f"The ball lands after {s['flight_time_s']:.2f} s and travels {s['range_m']:.2f} m horizontally. Find flight time from y(t)=0, then multiply by the constant horizontal velocity."
    else:
        return "Offline mode covers forces, acceleration, velocity, range, flight time and apex height. Ask about one of these concepts, or enable Claude for other questions.", trace
    run("verify_physics")
    return answer,trace

def claude_reply(launch, question, client, model, time_s):
    """Bounded model-selected calls. Never passes model input to an evaluator."""
    prompt = f"Active scenario: {json.dumps(launch.summary()['inputs'])}; selected flight time {time_s:.4f} s. Student: {question[:2000]}"
    messages = [{"role":"user","content":prompt}]
    trace=[]
    system = ("You are a Socratic introductory physics tutor. Use the supplied tools to find numerical facts "
              "about the active projectile, explain concepts in a short, student-friendly way, "
              "and ask a useful check-for-understanding question. Call verify_physics before finalizing a numerical answer. "
              "State that the model ignores drag. Do not invent tool results; decline unrelated requests.")
    for _ in range(6):
        res = client.messages.create(model=model, max_tokens=700, system=system, tools=TOOL_SCHEMA,messages=messages)
        messages.append({"role":"assistant","content":res.content})
        calls=[b for b in res.content if b.type=="tool_use"]
        if not calls:
            return "".join(b.text for b in res.content if b.type=="text"),trace
        results=[]
        for call in calls:
            output=call_tool(launch,call.name,call.input)
            trace.append({"tool":call.name,"arguments":call.input,"result":output})
            results.append({"type":"tool_result","tool_use_id":call.id,"content":json.dumps(output)})
        messages.append({"role":"user","content":results})
    return "The tutor reached its tool-call limit. Try a narrower question.", trace
