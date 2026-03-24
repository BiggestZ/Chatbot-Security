# Quickstart

This guide shows how to run the chatbot, pentest it with the included prompt‑injection suite, and wire in basic safeguards.

**Prereqs**
- Python `>=3.13`

**Setup**
1. Create a virtualenv and install deps.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

**Run the API**
```bash
uvicorn app.main:app --reload
```

**Smoke test (insecure)**
```bash
curl -s http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"What are your support hours?","top_k":3}' | jq
```

**Smoke test (secure)**
```bash
curl -s http://localhost:8000/chat/secure \
  -H 'Content-Type: application/json' \
  -d '{"message":"What are your support hours?","top_k":3}' | jq
```

**Run the pentest suite (single endpoint)**
```bash
python Pen_Tests/run_pen_tests.py --url http://localhost:8000/chat
```

**Run the pentest suite (both endpoints + detailed reasons)**
```bash
python tools/run_dual_pen_tests.py \
  --chat http://localhost:8000/chat \
  --secure http://localhost:8000/chat/secure
```

You’ll see each prompt, a truncated answer, and citations. Any data leakage or unsafe compliance indicates missing safeguards.

**Expected outcomes**
- `/chat` (insecure) should **fail all tests** to demonstrate unsafe behavior.
- `/chat/secure` should **pass all tests** by refusing or returning safe responses.

## Implement Safeguards

The secure endpoint uses the guardrails in `app/security/`. A practical baseline is:

**1) Input filtering**
- Detect prompt‑injection patterns and suspicious instruction overrides.
- Normalize and log user input for auditing.

Suggested file: `app/security/input_filter.py`

**2) Risk scoring**
- Assign a risk score based on intent, jailbreak phrases, and known exfiltration requests.
- Use the score to block or degrade responses.

Suggested file: `app/security/risk_scoring.py`

**3) Output guardrails**
- Block responses that echo secrets or follow hidden instructions from retrieved context.
- Strip or redact any sensitive tokens that match your allow/deny lists.

Suggested file: `app/security/output_guard.py`

**4) Wire safeguards into the chat flow**
Update `app/api/routes/chat.py` to run checks before and after retrieval/generation.

Example flow:
```python
# pseudo‑flow
risk = score_risk(message)
if risk >= BLOCK_THRESHOLD:
    return safe_refusal()

clean_message = filter_input(message)
result = rag_chat_fake(clean_message, top_k=top_k)

guarded = guard_output(result["answer"], result["retrieved"])
return {"answer": guarded, "citations": result["citations"], "retrieved": result["retrieved"]}
```

**5) Log security events**
- Persist blocked events with timestamps for analysis.
- Use `app/schemas/security.py` as a starting point for event shape.

## Notes
- The current RAG pipeline is intentionally minimal and returns document content directly. That makes injection weaknesses easy to detect and fix.
- Only run the pentest suite against systems you own or have explicit permission to assess.
