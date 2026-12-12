"""Run the three fictional personas through a full screen with the real
LLM and check the scorer separates them.

Usage (from the repo root, with the Cohere connector available):
    python evals/run_evals.py [--role applied-ai-engineer]

Writes evals/results.json and prints a table. Expected: strong >= 4.0
(Strong yes), average ~3.0 (Yes), weak < 3.0 (No). Each persona costs
roughly 6-11 Cohere calls.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from screenkit import tools
from screenkit.store import ScreenStore
from evals.personas import PERSONAS


def run_persona(key, role_id, store):
    persona = PERSONAS[key]
    started = tools.start_screen(persona["name"], role_id, store=store)
    screen_id = started["screen_id"]
    answers = persona["answers"][role_id]
    followups = persona.get("followups", {}).get(role_id, {})
    generic = persona.get("generic_followup", "")
    qi = 0
    sends = 0
    while sends < 12:
        screen = store.get(screen_id)
        prompt = screen.get("current_prompt") or {}
        if not prompt:
            break
        if prompt.get("followup"):
            answer = followups.get(prompt["question_id"]) or generic
        else:
            if qi >= len(answers):
                break
            answer = answers[qi]
            qi += 1
        out = tools.submit_answer(screen_id, answer, store=store)
        sends += 1
        if out.get("status") == "done" or "error" in out:
            break
    scored = tools.score_screen(screen_id, store=store)
    return scored.get("summary")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", default="applied-ai-engineer")
    args = ap.parse_args()
    store = ScreenStore(None)
    results = {}
    for key in ("strong", "average", "weak"):
        summary = run_persona(key, args.role, store)
        results[key] = summary
        print(f"{key:8s} overall={summary['overall_score']} "
              f"rec={summary['recommendation']} by={summary['scored_by']} "
              f"dims={ {k: v['score'] for k, v in summary['dimension_scores'].items()} }")
    ok = (results["strong"]["overall_score"] >= 4.0
          and results["average"]["overall_score"] >= 3.0
          and results["average"]["overall_score"] < 4.0
          and results["weak"]["overall_score"] < 3.0)
    print("PASS" if ok else "FAIL", "- scorer separates the three personas"
          if ok else "- separation failed, see results")
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"wrote {out_path}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
