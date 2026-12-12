"""Seed data for ScreenKit MCP: fictional company, roles, rubric, questions.

Aster Labs is a fictional company created for this demo. No real hiring
happens here. The rubric and the Applied AI Engineer question bank follow
the interview structure Huiyu Chen built for FirstCall / ScreenRoom
(structured screen, per-dimension rubric, verbatim evidence); the
ML Platform Engineer role and its questions are new for this project.
"""

COMPANY = "Aster Labs"
COMPANY_NOTE = "Aster Labs is a fictional company created for this demo. No real hiring happens here."

RUBRIC = {
    "scale": "1-5 per dimension. 1 = clear no, 3 = meets the bar with gaps, 5 = clearly above bar. Scores are never revealed to the candidate during the screen.",
    "dimensions": [
        {
            "id": "technical_depth",
            "name": "Technical depth",
            "what_it_measures": "Real, specific knowledge of LLM systems: retrieval, ranking, evals, serving — not buzzwords.",
            "levels": {
                "1": "Vague or incorrect claims; cannot explain how their own system worked.",
                "3": "Explains their system correctly; knows standard approaches and trade-offs.",
                "5": "Precise, first-principles reasoning; names failure modes, numbers, and what they would change next time.",
            },
        },
        {
            "id": "problem_solving",
            "name": "Problem-solving / follow-up quality",
            "what_it_measures": "How the candidate reasons when pushed: do follow-up answers get sharper or fall apart?",
            "levels": {
                "1": "Cannot adapt; repeats the same answer or dodges the follow-up.",
                "3": "Engages with the follow-up; gives a reasonable approach with some gaps.",
                "5": "Breaks the problem down, considers alternatives, and states assumptions and how to test them.",
            },
        },
        {
            "id": "communication",
            "name": "Communication clarity",
            "what_it_measures": "Can a non-expert follow the answer in one listen? Structured, concise, concrete.",
            "levels": {
                "1": "Rambling, jargon-heavy, or too short to judge.",
                "3": "Mostly clear; some structure; needs prompting to be concrete.",
                "5": "Crisp and structured: context, decision, result — with a concrete example.",
            },
        },
        {
            "id": "motivation_fit",
            "name": "Motivation / role fit",
            "what_it_measures": "Genuine interest in this role and a realistic view of the work (shipping, evals, production).",
            "levels": {
                "1": "No clear reason for this role; wants any LLM job.",
                "3": "Plausible interest; connects past work to the role at a high level.",
                "5": "Specific, credible fit: names what excites them about this product and what they want to own.",
            },
        },
    ],
}

ROLES = [
    {
        "id": "applied-ai-engineer",
        "title": "Applied AI Engineer",
        "team": "Applied AI — customer-facing LLM products",
        "location": "Singapore (hybrid)",
        "summary": "Build and ship LLM-powered product features end to end: retrieval, evals, guardrails, and production serving. This is the role the first-round screen is for.",
        "interview_focus": "This screen checks whether the candidate has actually shipped LLM products, can reason about retrieval and evals, and can communicate clearly under time pressure — not trivia.",
        "must_haves": [
            "3+ years building production ML / LLM systems in Python",
            "Hands-on retrieval / RAG: embeddings, ranking, and measuring retrieval quality",
            "Experience designing evals for LLM features and shipping model changes safely",
            "Production debugging: latency, cost, quality regressions, and guardrails",
        ],
        "nice_to_haves": [
            "Multimodal models or embedding models",
            "Experience taking an LLM product from 0 to 1",
            "Familiarity with voice / conversational agents",
        ],
        "questions": [
            {
                "id": "q1_build_0_to_1",
                "rubric": ["technical_depth", "communication"],
                "text": "Walk me through an LLM product you built from zero to one. What was the hardest trade-off you made?",
            },
            {
                "id": "q2_retrieval",
                "rubric": ["technical_depth", "problem_solving"],
                "text": "How would you design retrieval for a product catalog with ten million items, where shoppers describe what they want in plain language?",
            },
            {
                "id": "q3_evals",
                "rubric": ["technical_depth", "problem_solving"],
                "text": "How do you use evals to decide whether a new model version is actually better before you ship it?",
            },
            {
                "id": "q4_production",
                "rubric": ["problem_solving", "communication"],
                "text": "Tell me about a time a model got worse in production. How did you find the cause?",
            },
        ],
        "closing_question": {
            "id": "q5_motivation",
            "rubric": ["motivation_fit"],
            "text": "Last one: why this role, and what do you most want to own in the first three months?",
        },
    },
    {
        "id": "ml-platform-engineer",
        "title": "ML Platform Engineer",
        "team": "ML Platform — model serving and training infra",
        "location": "Singapore (hybrid)",
        "summary": "Own the platform other ML engineers build on: model serving, GPU scheduling, feature pipelines and the eval harness that gates every release.",
        "interview_focus": "This screen checks whether the candidate has run ML systems in production at real scale, can reason about latency, cost and reliability trade-offs, and can explain infra decisions to product engineers — not trivia.",
        "must_haves": [
            "3+ years running ML systems in production (serving, batch or streaming)",
            "Hands-on model serving: batching, caching, quantization, autoscaling",
            "Experience with GPU scheduling, cost control and incident response",
            "Strong Python, plus one infra language (Go, Rust or C++)",
        ],
        "nice_to_haves": [
            "Built an eval or experiment platform other teams use",
            "Experience with LLM serving (vLLM, TensorRT-LLM or similar)",
            "Familiarity with Kubernetes and observability tooling",
        ],
        "questions": [
            {
                "id": "q1_serving",
                "rubric": ["technical_depth", "communication"],
                "text": "Walk me through a model serving system you owned. What was the hardest latency or cost trade-off you made?",
            },
            {
                "id": "q2_scale",
                "rubric": ["technical_depth", "problem_solving"],
                "text": "Traffic to your inference endpoint triples overnight. What breaks first, and what do you do in the first hour?",
            },
            {
                "id": "q3_evals_harness",
                "rubric": ["technical_depth", "problem_solving"],
                "text": "How would you design an eval harness that gates model releases — what does it measure, and what stops a bad release?",
            },
            {
                "id": "q4_incident",
                "rubric": ["problem_solving", "communication"],
                "text": "Tell me about a production incident on infra you owned. How did you find the root cause?",
            },
        ],
        "closing_question": {
            "id": "q5_motivation",
            "rubric": ["motivation_fit"],
            "text": "Last one: why this role, and what do you most want to own in the first three months?",
        },
    },
]

TIME_BUDGET_MINUTES = 8
MAX_FOLLOWUPS_PER_QUESTION = 1


def get_role(role_id):
    for role in ROLES:
        if role["id"] == role_id:
            return role
    return None


def all_questions(role):
    """All five screen questions in order (4 core + closing)."""
    return list(role["questions"]) + [role["closing_question"]]


def question_dimension_map(role):
    """Map question id -> rubric dimensions for a role."""
    mapping = {}
    for q in all_questions(role):
        mapping[q["id"]] = list(q.get("rubric", []))
    return mapping
