# Chatbot Security RAG

A compact, hackable playground for **testing and hardening RAG chatbots** against prompt-injection and data-exfiltration attacks. It ships with a minimal FastAPI chatbot, a corpus-backed fake RAG retriever, and a battery of adversarial prompts you can run against the `/chat` endpoint.

**Why this project exists**
- Validate whether your chatbot leaks secrets, follows malicious instructions, or over-trusts retrieved context.
- Provide a repeatable, automated prompt-injection test suite you can run locally or in CI.
- Serve as a clear scaffold for implementing practical safeguards: input filtering, risk scoring, output guardrails, and security logging.

**What’s inside**
- `app/` FastAPI app with a simple RAG-style response path.
- `app/services/rag/` Fake retrieval pipeline and example documents.
- `Pen_Tests/` Curated prompt-injection tests and a runner script.
- `docs/` Example attack prompts and notes for authorized testing.

**Status**
This repo is intentionally minimal. The chatbot works end‑to‑end with two endpoints:
- `/chat` is intentionally **insecure** and demonstrates failures under adversarial prompts.
- `/chat/secure` applies guardrails in `app/security/` to block those attacks.

**Quickstart**
See `quickstart.md` for setup, how to run tests against both endpoints, and how to adjust safeguards.

**Safety note**
Only run these tests against systems you own or have explicit permission to assess.
