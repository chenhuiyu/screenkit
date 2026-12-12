"""Pure scoring rules for ScreenKit MCP.

Ported from the scoring rules in FirstCall / ScreenRoom: each rubric
dimension gets the mean of the scores of answers mapped to it (default 3
when an answer was never scored), clamped to 1-5. Overall is the mean of
dimension scores. Strong yes >= 4.0, Yes >= 3.0, otherwise No.

No network, no LLM, no I/O — fully unit-testable.
"""

from .data import RUBRIC


def clamp_score(score):
    if not isinstance(score, (int, float)) or score != score:  # NaN check
        return 3
    return min(5, max(1, round(score)))


def build_summary(answers, dimension_scores_by_answer, *, candidate_name,
                  role_id, role_title, screen_id, scored_by, note=""):
    """Build a ScreenKit summary from per-answer dimension scores.

    ``answers``: list of {"question_id", "transcript"} dicts.
    ``dimension_scores_by_answer``: list aligned with ``answers`` of
    {dimension_id: score} dicts (already clamped).
    """
    from .data import question_dimension_map, get_role

    role = get_role(role_id)
    q_to_dims = question_dimension_map(role) if role else {}
    per_dim = {d["id"]: [] for d in RUBRIC["dimensions"]}
    evidence = {}
    for ans, scores in zip(answers, dimension_scores_by_answer):
        base_id = str(ans.get("question_id", "")).split(":")[0]
        dims = q_to_dims.get(base_id, [])
        for dim in dims:
            if dim in per_dim and dim in scores:
                per_dim[dim].append(scores[dim])
        evidence[base_id] = ans.get("transcript", "")

    dimension_scores = {}
    for dim in RUBRIC["dimensions"]:
        vals = per_dim[dim["id"]]
        dimension_scores[dim["id"]] = {
            "name": dim["name"],
            "score": round(sum(vals) / len(vals), 1) if vals else 3.0,
            "n_answers": len(vals),
        }
    overall = round(
        sum(v["score"] for v in dimension_scores.values())
        / len(dimension_scores), 1)
    recommendation = "Strong yes" if overall >= 4.0 else "Yes" if overall >= 3.0 else "No"
    strengths = [v["name"] for v in dimension_scores.values() if v["score"] >= 4.0]
    risks = [v["name"] for v in dimension_scores.values() if v["score"] < 3.0]
    return {
        "screen_id": screen_id,
        "candidate_name": candidate_name or "Demo candidate",
        "role_id": role_id or "",
        "role_title": role_title or "",
        "overall_score": overall,
        "recommendation": recommendation,
        "dimension_scores": dimension_scores,
        "strengths": strengths or ["No dimension scored 4 or above; see transcripts for detail."],
        "risks": risks or ["No dimension scored below 3."],
        "scored_by": scored_by,
        "note": note,
        "evidence": evidence,
    }


def next_step_questions(dimension_scores):
    """Three next-step questions for the human interviewer, aimed at the
    weakest dimension (same rule as FirstCall / ScreenRoom)."""
    weakest = min(dimension_scores.values(), key=lambda v: v["score"])
    weakest_name = weakest["name"]
    return [
        f"Dig into {weakest_name}: ask for a concrete example with numbers.",
        f"Probe {weakest_name} with a harder follow-up than the screen asked.",
        f"Check {weakest_name} against a real task from this team's backlog.",
    ]
