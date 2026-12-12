"""Tests for the pure scoring rules (no LLM, no network)."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from screenkit import scoring


def test_clamp():
    assert scoring.clamp_score(0) == 1
    assert scoring.clamp_score(6) == 5
    assert scoring.clamp_score(3.6) == 4
    assert scoring.clamp_score(2.4) == 2
    assert scoring.clamp_score(float("nan")) == 3
    assert scoring.clamp_score("x") == 3


def test_strong_yes_threshold():
    answers = [{"question_id": "q1_build_0_to_1", "transcript": "a"}]
    scores = [{"technical_depth": 5, "communication": 5}]
    s = scoring.build_summary(answers, scores, candidate_name="A",
                              role_id="applied-ai-engineer",
                              role_title="Applied AI Engineer",
                              screen_id="s1", scored_by="test")
    assert s["overall_score"] == 4.0
    assert s["recommendation"] == "Strong yes"


def test_no_threshold():
    answers = [{"question_id": "q1_build_0_to_1", "transcript": "a"}]
    scores = [{"technical_depth": 1, "communication": 1}]
    s = scoring.build_summary(answers, scores, candidate_name="A",
                              role_id="applied-ai-engineer",
                              role_title="Applied AI Engineer",
                              screen_id="s1", scored_by="test")
    assert s["recommendation"] == "No"
    assert s["risks"]


def test_dimension_mean_ignores_unmapped():
    # Only q1 is answered: technical_depth and communication get scores,
    # problem_solving and motivation_fit default to 3.0.
    answers = [{"question_id": "q1_build_0_to_1", "transcript": "a"}]
    scores = [{"technical_depth": 4, "communication": 4}]
    s = scoring.build_summary(answers, scores, candidate_name="A",
                              role_id="applied-ai-engineer",
                              role_title="Applied AI Engineer",
                              screen_id="s1", scored_by="test")
    assert s["dimension_scores"]["technical_depth"]["score"] == 4.0
    assert s["dimension_scores"]["problem_solving"]["score"] == 3.0
    assert s["dimension_scores"]["problem_solving"]["n_answers"] == 0


def test_next_step_questions_target_weakest():
    dims = {"technical_depth": {"name": "Technical depth", "score": 2.0},
            "problem_solving": {"name": "Problem-solving", "score": 4.0},
            "communication": {"name": "Communication", "score": 4.0},
            "motivation_fit": {"name": "Motivation", "score": 4.0}}
    qs = scoring.next_step_questions(dims)
    assert len(qs) == 3
    assert all("Technical depth" in q for q in qs)
