# Evals — does the scorer separate strong / average / weak?

Run: `python evals/run_evals.py` (real Cohere calls, ~25 total).

## Results — 2026-12-11 (live, Cohere command-a-03-2025, role: Applied AI Engineer)

| Persona | Overall | Recommendation | Technical depth | Problem-solving | Communication | Motivation |
|---|---|---|---|---|---|---|
| Strong (Maya Chen) | 5.0 | Strong yes | 5.0 | 5.0 | 5.0 | 5.0 |
| Average (Alex Tan) | 3.1 | Yes | 2.7 | 3.3 | 3.5 | 3.0 |
| Weak (Sam Lee) | 1.1 | No | 1.0 | 1.0 | 1.5 | 1.0 |

**PASS** — the scorer separates the three fictional personas cleanly
(strong ≥ 4.0, average ~3.0, weak < 3.0). The strong persona also drew
4 adaptive follow-ups from the interviewer; the weak persona's vague
answers were scored 1–1.5, not rounded up to 3.

What separates them is numbers and trade-offs in every answer, not
vocabulary — the same property FirstCall's evals checked. The full
per-answer scores and evidence quotes are in `evals/results.json`
(regenerate with `python evals/run_evals.py`).
