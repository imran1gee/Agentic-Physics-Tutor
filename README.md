# Physics Problem Agent

A small agent that solves an introductory physics problem by choosing tools,
running them, reading the results, and checking its own answer.

Example problem: a ball launched at 20 m/s at 30 degrees. The agent finds the
range, which is about 35.3 m.

## What "agentic" means here

A normal chatbot answers once. An agent works in a loop:

1. It looks at the goal and what it knows so far.
2. It picks a tool and gives it inputs (for example, "solve this equation for t").
3. It reads the tool's output and decides the next step.
4. It repeats until it has an answer, then checks that answer before stopping.

This project shows each of those parts in roughly 200 lines of Python.

## Files

- `tools.py`: the three tools the agent can use.
  - `solve_for` solves an equation symbolically.
  - `evaluate` plugs in numbers.
  - `verify` substitutes a final answer back into the equation to check it.
  - Each tool also has a JSON description, which is what a language model reads
    to decide when to use it.
- `agent.py`: the loop and the two ways to decide the next step.
  - **Claude mode:** if `ANTHROPIC_API_KEY` is set, a Claude model chooses the
    tools and the order.
  - **Scripted mode:** without a key, fixed rules make the same kinds of
    decisions. This is what runs offline and in the tests.
  - Every tool call is printed as a trace so you can see what happened.
- `test_agent.py`: tests for the tools, plus a check that the agent's answer
  matches the standard range formula.

## Run it

```bash
pip install -r requirements.txt
python agent.py            # scripted mode, no key needed
python -m pytest -q        # run the tests
```

To use Claude instead:

```bash
pip install anthropic
export ANTHROPIC_API_KEY=your_key_here
python agent.py
```

Set `AGENT_MODEL` to change the model. It defaults to `claude-haiku-5-5`.

## Why the verify step matters

Language models make arithmetic and algebra mistakes. The agent does not trust
its own answer. It substitutes the result back into the physics equation and
checks that the equation still holds. If it does not, the agent can try again.
This is the most important habit to show in an agent project.

## Limits and next steps

- It handles one problem type (projectile range). Adding more problems means
  adding more scripted steps or more tool descriptions.
- The scripted mode does not reason about the problem. It follows fixed steps.
  The Claude mode does.
- Ideas for extending it: add a unit-checking tool, let the agent read problems
  from a file, add a tool that looks up constants, or compare answers across
  several runs.

# Interactive Physics Tutor (v0.2)

The original CLI solver is retained. The new Streamlit application teaches projectile
motion with an interactive simulation and a small adaptive practice policy.

## Run on your Mac

```bash
cd physics_agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL Streamlit prints (normally http://localhost:8501).

### Explore, learn, practice and ask

- **Explore:** adjust speed, angle, initial height, mass and gravity; use the time
  slider to move the projectile along its trajectory. See position, velocity,
  free-body diagram, and velocity-component plots.
- **Mini lesson:** Newton's second law, velocity decomposition, motion equations,
  time of flight and range derivation. Includes an original 13-second silent
  captioned MP4 animation.
- **Practice:** 5 concept questions. Incorrect answers get a hint, then the policy
  revisits the missed concept. A correct answer marks the concept as mastered.
- **Ask the tutor:** offline intent routing calls validated tools and returns a
  trace. Optional Claude mode selects tool calls dynamically and can respond to
  open-ended questions about the current scenario. Numerical results come from
  a bounded, read-only tool API rather than model-provided executable expressions.

For Claude mode, optionally install `anthropic`, choose the mode in the sidebar,
and supply a key via the environment or the masked field. Configure the model ID
to a supported model in your account. Model requests may incur charges; the
offline tutor needs no key. The model can still make explanation errors.

## Architecture

```text
Streamlit interface -> learner state / tutor policy -> science tools
                            |                            |
                   practice feedback             physics verification
                            |                            |
                       next concept            plots / structured results
```

- `app.py` – Streamlit interface and session state
- `tutor_physics.py` – typed launch inputs, calculation and checking tools
- `tutor_agent.py` – adaptive practice, offline routing, optional LLM tool loop
- `tutor_visuals.py` – trajectory, forces, and velocity plots
- `make_video.py` – reproducible video generator (requires FFmpeg only to regenerate)
- `media/projectile_lesson.mp4` – included original animation
- `test_tutor.py` – six unittest cases including a 144-scenario consistency grid
- `agent.py`, `tools.py`, `test_agent.py` – original command-line prototype

### Tests

```bash
python -m unittest -v test_tutor
python -m pytest -q
```

The new tests cover the analytic range, mass invariance, elevated/zero-height
launches, vertical launches, different planets, invalid inputs, learner state and
tool traces. The current version has a deterministic tutoring policy, not an
autonomous multi-agent research system. The optional model mode needs an API key;
the model integration and full Streamlit browser UI have not been exercised in the
build environment because Streamlit and Anthropic were unavailable there.

The model ignores drag, assumes a constant gravitational field, and models flight
until the ground is reached (not impact). The animation uses a fixed example; the
interactive simulation updates with your controls. Learner mastery is session-only.

## Portfolio roadmap

1. Add a learning objective graph (kinematics, projectile motion, Newton's laws).
2. Add a misconception classifier and compare adaptive tutoring to static lessons.
3. Add evaluation cases for tool selection, unit consistency, incorrect student
   answers, hallucination rate, and grounded explanations.
4. Add independent symbolic/numeric verification and publish reproducibility results.
5. Add simulations for drag and numerical differential-equation solving, then
   extend to inverse problems and more scientific domains.
