"""Tests for the core tools with the stubbed LLM (no network, no spend).

Run with SCREENKIT_LLM_STUB=1 so llm.chat returns canned JSON.
"""

import os
import sys

os.environ["SCREENKIT_LLM_STUB"] = "1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from screenkit import tools
from screenkit.store import ScreenStore


def _fresh():
    return ScreenStore(None)


def test_list_roles():
    out = tools.list_roles()
    assert out["company"] == "Aster Labs"
    assert len(out["roles"]) == 2


def test_unknown_role():
    out = tools.start_screen("X", "nope", store=_fresh())
    assert "error" in out and "known_roles" in out


def test_full_screen_flow_stub():
    store = _fresh()
    started = tools.start_screen("Demo", "applied-ai-engineer", store=store)
    assert started["status"] == "in_progress"
    assert started["question_number"] == 1
    sid = started["screen_id"]

    # 5 answers (4 core + closing); stub LLM never asks follow-ups.
    for i in range(5):
        out = tools.submit_answer(sid, f"answer {i} with some detail", store=store)
        if i < 4:
            assert out["status"] == "in_progress", out
        else:
            assert out["status"] == "done", out

    scored = tools.score_screen(sid, store=store)
    assert scored["status"] == "scored", scored
    summary = scored["summary"]
    assert summary["recommendation"] in ("Strong yes", "Yes", "No")
    assert summary["scored_by"] in ("llm-rubric", "heuristic-fallback")
    assert summary["next_step_questions"]

    again = tools.get_summary(sid, store=store)
    assert again["summary"]["screen_id"] == sid


def test_score_unfinished_screen_errors():
    store = _fresh()
    started = tools.start_screen("Demo", "ml-platform-engineer", store=store)
    out = tools.score_screen(started["screen_id"], store=store)
    assert "error" in out


def test_empty_answer_rejected():
    store = _fresh()
    started = tools.start_screen("Demo", "applied-ai-engineer", store=store)
    out = tools.submit_answer(started["screen_id"], "   ", store=store)
    assert "error" in out


def test_unknown_screen():
    out = tools.get_screen("scr-doesnotexist", store=_fresh())
    assert "error" in out


def test_dispatch_unknown_tool():
    out = tools.dispatch("nope", {})
    assert "error" in out and "known_tools" in out
