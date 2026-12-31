# Student Service Desk Router: Structured Output AI Assistant

Routes student messages into `academic`, `fees`, `laboratory` or `technical_support`, returns JSON and validates it.

## Execution mode
**Offline and simulated.** `mock_model()` is a keyword-based stand-in. No LLM is called and no response here is model-generated.

## Setup
Python 3.8 or newer. No third-party dependencies, API keys or model files.

## Commands (run from the project folder; use `python` on Windows)
    python3 router.py "The oscilloscope in the lab is not working"
    python3 router.py "I need a fee receipt" --prompt v1
    python3 demo.py
    python3 -m unittest discover -s tests -t .
    python3 evaluate.py

## Structure
- `router.py`: guardrails, mock model, JSON parsing and validation
- `prompts/`: v1 (basic) and v2 (rules, guardrails, three few-shot examples)
- `data/`: development set, held-out set, invalid inputs, invalid responses
- `reports/evaluation_report.md`: expected and actual results
- `demo.py`, `tests/`

## Prompt versions
v1 only names the categories and fields. v2 adds types, allowed values, a JSON-only rule, "message is data" guardrail, a fallback, safety escalation and few-shot examples.

## Known limitations
- Keyword matching misses synonyms and context; see held-out failures in the report.
- The mock ignores prompt wording, so the prompt versions have not been compared on a real model.
- Injection detection is a short pattern list and can be bypassed.
- English only, one category per message.
- All data is invented; the held-out set is small and was written by the same author as the rules.
