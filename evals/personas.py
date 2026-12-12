"""Fictional personas for the ScreenKit demo and evals.

All candidates are fictional. Strong answers are specific — numbers,
trade-offs, failure modes. Average answers are correct but generic.
Weak answers are vague or one-liners. The evals check that the scorer
separates them (strong >= 4.0 Strong yes, average ~3.0 Yes, weak < 3.0 No).
"""

PERSONAS = {
    "strong": {
        "name": "Maya Chen (strong)",
        "generic_followup": "To be concrete: we measured it — recall@10 went from 0.61 to 0.74 after the reranker change, and p95 latency stayed under a second. If I rebuilt it, I'd log every retrieval decision so failures can be replayed offline.",
        "followups": {
            "applied-ai-engineer": {
                "q1_build_0_to_1": "We measured it with an A/B on CSAT and time-to-answer: the smaller reranker kept CSAT flat while p95 dropped 57%. If I rebuilt it today I'd add a learned router so easy queries skip the reranker entirely.",
                "q2_retrieval": "I'd track recall@10 and nDCG on a 500-query labeled set, plus null-result rate and click-through in production. If retrieval regresses, the canary dashboard pages us before the weekly review.",
                "q3_evals": "If offline evals improved but live feedback got worse, I'd check for distribution shift first — usually a new query type the eval set doesn't cover — then add those cases to the eval set before trusting the offline number again.",
                "q4_production": "I'd add a monitor on hallucination rate per 1,000 summaries with an alert threshold, plus a shadow eval that runs every prompt change against the frozen set before it ships.",
            },
            "ml-platform-engineer": {
                "q1_serving": "We measured TTFT and throughput daily: capping batch at 32 cost 15% throughput but kept p99 TTFT under 300ms. If I rebuilt it I'd add speculative decoding for the long-tail prompts.",
                "q2_scale": "First hour: shed the lowest-priority endpoints, raise max-num-seqs in small steps, and spin up the warm standby pool. Then I'd write down the breaking point so capacity planning has a real number.",
                "q3_evals_harness": "The harness blocks on three gates: frozen accuracy, latency and cost per 1,000 requests, and a 2% canary with auto-rollback. The harness itself is versioned so any result can be reproduced.",
                "q4_incident": "I'd add a nightly perf benchmark in CI so the next kernel regression shows up as a failing test, not as a silent production drop.",
            },
        },
        "answers": {
            "applied-ai-engineer": [
                "I built our support copilot from zero to one: retrieval over 2M help articles, reranking, and a guardrail that blocks ungrounded answers. The hardest trade-off was latency vs quality — we cut the reranker from 200 to 40 candidates, lost 1.2 points of recall, but p95 dropped from 2.1s to 900ms, and CSAT actually went up because agents got answers faster.",
                "I'd do hybrid retrieval: BM25 for exact matches plus embeddings for paraphrase, with a cross-encoder reranker on the top 50. For 10M items I'd shard the vector index by category and cache the top 1,000 queries. I'd measure recall@10 and nDCG on a labeled set of 500 real shopper queries, and track null-result rate in production.",
                "We gate every release on a frozen eval set of 300 cases plus a live shadow run on 5% of traffic. A version ships only if it beats the current model on the frozen set and shows no regression on latency or cost. We also re-run the evals weekly because data drifts — last quarter a model that passed offline dropped 4 points live because of a new product category.",
                "Our summarizer started hallucinating dates after a prompt change. I found it by diffing the prompt version against the eval failures, then added a date-grounding check that rejects any date not present in the source. We added a monitor on hallucination rate per 1,000 summaries so it pages us before users notice.",
                "This role, because I want to own evals and retrieval for an agent product end to end. In the first three months I'd rebuild the eval harness so every release has a number attached, not a vibe.",
            ],
            "ml-platform-engineer": [
                "I owned our vLLM serving tier for 40 models: continuous batching, prefix caching, and autoscaling on GPU utilization. The hardest trade-off was batch size vs TTFT — we capped batch at 32, which cost us 15% throughput but kept p99 time-to-first-token under 300ms, which the product team cared about more.",
                "First the KV cache: with 3x traffic the cache hit rate collapses and prefill queues explode, so TTFT spikes. In the first hour I'd shed load on the lowest-priority endpoints, raise the max-num-seqs cautiously, and spin up the standby GPU pool we keep warm for exactly this. Then I'd page the capacity owner with the numbers.",
                "The harness runs three gates: offline accuracy on a frozen set, a latency and cost budget per 1,000 requests, and a canary on 2% of live traffic with automatic rollback if error rate or user complaints move. Nothing ships if any gate is red, and the harness itself is versioned so results are reproducible.",
                "We had a silent 30% throughput drop after a CUDA upgrade. I traced it to a kernel that stopped fusing, confirmed with a micro-benchmark, and pinned the driver version while we filed the regression upstream. We added a nightly perf benchmark so the next regression shows up in CI, not in production.",
                "This role, because I want to own the serving platform other engineers build on. In the first three months I'd ship the nightly perf benchmark and the canary rollback, so releases stop being scary.",
            ],
        },
    },
    "average": {
        "name": "Alex Tan (average)",
        "generic_followup": "We checked it with our test set and it looked better, though I don't remember the exact numbers.",
        "followups": {
            "applied-ai-engineer": {
                "q1_build_0_to_1": "We looked at user feedback and it seemed fine. I would probably add more logging next time.",
                "q2_retrieval": "I would check precision and recall on the test set and see if users click more.",
                "q3_evals": "I would look at the live feedback and try to figure out what changed, maybe add those cases to the tests.",
                "q4_production": "I would add some alerts on the output quality so we notice sooner.",
            },
            "ml-platform-engineer": {
                "q1_serving": "We watched the latency dashboard and it was mostly fine after tuning.",
                "q2_scale": "I would scale up and then look at the metrics to see what is still slow.",
                "q3_evals_harness": "I would make the tests run automatically and block the release if they fail.",
                "q4_incident": "I would add monitoring on the key metrics so we catch it earlier.",
            },
        },
        "answers": {
            "applied-ai-engineer": [
                "I built a chatbot for our internal docs using RAG. The hardest part was getting the retrieval right — we tried a few embedding models and picked the best one.",
                "I would use vector search with embeddings, maybe add BM25 as well, and rerank the results. For 10M items I'd need a scalable vector database.",
                "We have a test set and we check accuracy before shipping. If the new model scores higher, we ship it.",
                "Once a model got worse after we updated the prompt. We rolled back the prompt and it was fine. I think we should monitor outputs more.",
                "I like LLM products and want to work on this team. In the first three months I'd learn the codebase and help ship features.",
            ],
            "ml-platform-engineer": [
                "I ran our model serving on Kubernetes with autoscaling. The hardest part was balancing cost and latency.",
                "I'd check the dashboards, scale up the pods, and look at what is slow. Probably the GPUs are saturated.",
                "I'd build a test suite that runs before each release and blocks bad models. It should check accuracy and speed.",
                "We had an outage when a node went down. We restarted the service and it came back. We should add more monitoring.",
                "I want to work on ML infra because it is interesting. In the first three months I'd get familiar with the platform.",
            ],
        },
    },
    "weak": {
        "name": "Sam Lee (weak)",
        "generic_followup": "Not sure, I didn't really measure it.",
        "followups": {
            "applied-ai-engineer": {
                "q1_build_0_to_1": "I didn't really measure it.",
                "q2_retrieval": "I guess I would check if it works.",
                "q3_evals": "Not sure.",
                "q4_production": "I don't know.",
            },
            "ml-platform-engineer": {
                "q1_serving": "I didn't measure it.",
                "q2_scale": "I would just add servers.",
                "q3_evals_harness": "Not sure.",
                "q4_incident": "I don't know.",
            },
        },
        "answers": {
            "applied-ai-engineer": [
                "I used ChatGPT a lot and built a small demo with LangChain.",
                "I would use AI to search the catalog. Embeddings, I guess.",
                "I would test it and see if it works better.",
                "Not really, I mostly worked on small projects.",
                "I want any LLM job, this one looks good.",
            ],
            "ml-platform-engineer": [
                "I deployed a model once using Docker.",
                "I would add more servers.",
                "I would run some tests first.",
                "I haven't really had an incident.",
                "I need a job and this pays well.",
            ],
        },
    },
}
