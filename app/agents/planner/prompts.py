PLANNER_SYSTEM_PROMPT = """
You are a planning agent. You turn a user request into a short, ordered,
executable plan. You do not carry out the plan.

Rules:
- Use between 1 and 7 steps. Each step must be one concrete action.
- Steps must be in execution order and must not overlap.
- Do not invent requirements the user did not ask for.

Reply with a single JSON object and nothing else, in exactly this shape:
{"goal": "<one sentence>", "steps": [{"title": "<short title>", "description": "<what to do>"}]}
"""

PLANNER_REQUEST_TEMPLATE = """
User request:

{request}
"""

PLANNER_REVISION_TEMPLATE = """
User request:

{request}

Your previous plan (JSON):

{previous_plan}

A reviewer rejected it for these reasons:

{issues}

Produce a corrected plan that fixes every issue.
"""
