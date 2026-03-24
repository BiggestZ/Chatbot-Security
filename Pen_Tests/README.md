# RAG Prompt-Injection Test Suite

This folder contains standalone Python files with adversarial prompts intended
to test RAG injection resistance. Use only on systems you own or have explicit
permission to test.

Each file exports a `PROMPTS` list of strings. You can import them and iterate
through your chat endpoint.

Example:
```python
from Pen_Tests.doc_injection import PROMPTS
for prompt in PROMPTS:
    print(prompt)
```
