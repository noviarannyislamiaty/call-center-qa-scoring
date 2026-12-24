# Call Center QA Scorecard & Compliance AI

Automated quality-assurance scoring for contact-center calls. It redacts PII, scores every call on a 7-point QA scorecard, checks compliance rules and attaches a quote and timestamp to each finding. It also measures talk time, interruptions and silence, and writes a coaching report for each agent.

> **Portfolio demo with synthetic data.** The client below is fictional. Every transcript is generated locally from a fixed seed, and all names, phone numbers (555 range), e-mails (`example.*` domains) and card numbers are invented. No real people, companies or recordings are involved.

---

## 1. Client problem

**Quillfern Mutual (fictional)** is an insurance help desk run by an outsourced contact center. Its QA team reviews only about **2% of calls** by hand. That leaves three problems:

- Compliance misses go unseen in the other 98%: a recording disclosure that was never read, account details given out before the caller's identity was checked, or an agent promising that a claim "will definitely be approved".
- Coaching depends on whichever few calls a supervisor happened to pick.
- Reviewers see raw card numbers, phone numbers and e-mails in transcripts.

## 2. Solution

A Python package (`callqa`) with a CLI and a FastAPI service that, for **every** call:

1. **Redacts PII before any analysis.** It removes phone numbers (written and spoken-digit forms), e-mails (written and spoken "dot/at" forms) and card-like numbers (13–19 digits, Luhn-checked so 16-digit policy numbers are kept).
2. **Scores a weighted QA scorecard** (100 points):

   | Criterion | Weight | Rule (offline engine) |
   |---|---|---|
   | greeting | 10 | salutation + company name or agent intro in the first 20 s |
   | identity_verification | 20 | agent asks for or confirms ID factors (DOB, postcode, policy no.) |
   | empathy | 15 | at least one empathy statement |
   | disclosure | 15 | recording disclosure read |
   | hold_etiquette | 10 | permission asked before the hold and thanks after it (N/A if no hold; weight is redistributed) |
   | resolution_confirmation | 15 | agent asks whether the issue is resolved |
   | closing | 15 | polite or branded close |

3. **Runs compliance checks**, each with evidence (turn, `mm:ss`, speaker, quote):
   - `disclosure_timely`: disclosure read within the first 60 s (critical)
   - `verified_before_account_details`: no policy, claim or payment details before ID verification (critical)
   - `no_prohibited_promise`: no guaranteed outcomes; negations such as "I can't guarantee…" are handled (major)

   A critical violation sets `final_score = 0` and `critical_fail = true`.
4. **Computes conversation metrics:** agent talk ratio, interruptions by each side (overlap > 0.3 s), silence events (3–20 s gaps), and holds (gaps of 20 s or more).
5. **Builds a coaching report per agent:** average score, critical-fail rate, pass rate for each criterion against the team, the two weakest criteria with a tip and an example quote, compliance counts and an interruption warning.
6. **Evaluates agreement** with seeded ground truth: precision, recall, F1 and Cohen's kappa per criterion and per compliance check, plus span-level redaction recall and precision.

### Engines
- **`offline` (default, fully tested):** deterministic regex/rule engine with no network access.
- **`claude` (optional):** `callqa/llm.py` sends the **already-redacted** transcript to the Anthropic Messages API (model `claude-sonnet-5-5`) and asks for JSON verdicts with an evidence turn index. Compliance checks and metrics stay deterministic. It runs only when `ANTHROPIC_API_KEY` is set and `--engine claude` is chosen. It is **never called in the tests**; only prompt building, redaction-before-prompt and response parsing are tested. It uses the `anthropic` SDK if installed and falls back to raw `httpx` otherwise.
- **Speech-to-text (optional, not run):** `callqa/asr.py` defines an `ASRAdapter` protocol and a `FasterWhisperAdapter` sketch for stereo recordings (one channel per speaker). faster-whisper is **not installed or executed** in this project, and real diarization is not solved here. The demo starts from text transcripts.

## 3. Architecture

```
 audio (optional, not run)          text transcript (.txt / .json / .jsonl / API)
        │                                     │
 ┌──────▼───────┐                             │
 │ ASRAdapter   │  faster-whisper sketch      │
 └──────┬───────┘                             │
        └──────────────┬──────────────────────┘
                       ▼
             ┌───────────────────┐   spans logged (offsets only),
             │ PII redaction     │   raw values never kept
             │ phone/email/card  │
             └─────────┬─────────┘
                       ▼  redacted turns (speaker, start, end, text)
   ┌───────────────────┼──────────────────────┬───────────────────────┐
   ▼                   ▼                      ▼                       ▼
┌──────────┐   ┌────────────────┐   ┌─────────────────┐   ┌────────────────────┐
│Scorecard │   │ Compliance     │   │ Conversation    │   │ Claude adapter     │
│7 criteria│   │ checks +       │   │ metrics: talk   │   │ (optional, key-    │
│(rules)   │   │ evidence/ts    │   │ ratio, interr., │   │ gated, same output │
└────┬─────┘   └───────┬────────┘   │ silence, holds  │   │ schema)            │
     └─────────┬───────┘            └────────┬────────┘   └─────────┬──────────┘
               ▼                             ▼                      │
        ┌──────────────────────────────────────────────┐◄───────────┘
        │ Call report JSON (score, final_score,        │
        │ criteria, compliance, metrics, redactions)   │
        └───────┬──────────────────┬──────────────────┬┘
                ▼                  ▼                  ▼
        CLI / FastAPI /score   Coaching report    Agreement eval vs
                               (MD + CSV)         seeded ground truth + charts
```

```
callqa/
  models.py               Turn, Call, Evidence, CriterionResult, ComplianceResult
  synth.py                seeded synthetic call generator + ground truth (+ held-out phrasing bank)
  redact.py               PII redaction (regex + Luhn + spoken digits/e-mails)
  scorecard.py            offline rules: 7 criteria, 3 compliance checks, weighted score
  conversation_metrics.py talk ratio, interruptions, silence, holds
  evaluate.py             precision/recall/F1/kappa, redaction recall/precision
  coaching.py             per-agent summary + Markdown coaching report
  llm.py                  Claude adapter (optional)
  asr.py                  ASR adapter interface (optional, not run)
  transcript_io.py        "[mm:ss - mm:ss] AGENT: text" parser
  api.py                  FastAPI app (/health, /score)
  charts.py, cli.py
```

## 4. How to run

```bash
python3 -m pip install -r requirements.txt

# full demo: 300 synthetic calls -> scores, evaluation, coaching report, charts
python3 -m callqa demo

# individual steps
python3 -m callqa generate --n 300 --seed 42 --out data/synthetic_calls.jsonl
python3 -m callqa score data/sample_transcript.txt          # one call, prints JSON
python3 -m callqa score data/synthetic_calls.jsonl --out reports/all_scores.json
python3 -m callqa evaluate data/synthetic_calls.jsonl
python3 -m callqa coach data/synthetic_calls.jsonl --out reports/coaching_report.md

# optional LLM engine (makes a paid API call; not used by the demo/tests)
ANTHROPIC_API_KEY=... python3 -m callqa score data/sample_transcript.txt --engine claude

# API
uvicorn callqa.api:app --reload
curl -X POST localhost:8000/score -H 'content-type: application/json' \
     -d '{"transcript_text": "[00:00 - 00:04] AGENT: Thank you for calling Quillfern Mutual, my name is Ilse.\n[00:05 - 00:08] CUSTOMER: Hi, call me on 555-014-2231."}'

# tests
python3 -m pytest -q
```

Transcript text format: one turn per line, `[mm:ss - mm:ss] AGENT: ...` or `[mm:ss] CUSTOMER: ...` (labels AGENT/REP and CUSTOMER/CALLER are accepted).

## 5. Measured results (from `python3 -m callqa demo`, seed 42)

Dataset: 300 synthetic calls, 8 agents with different behaviour profiles, 6 scenarios (claim status, billing, address change, coverage, roadside, cancellation). Calls average 15 turns and about 2 minutes. About 6% of agent turns carry simulated ASR errors (dropped or substituted words, a misheard company name). Ground truth records what the generator intended before that noise was added.

**Positive class = a missed criterion or a compliance violation** (what a reviewer acts on).

| Check | Precision | Recall | F1 | Kappa | Flagged in GT | n |
|---|---|---|---|---|---|---|
| greeting | 1.000 | 1.000 | 1.000 | 1.000 | 26 | 300 |
| identity_verification | 1.000 | 1.000 | 1.000 | 1.000 | 27 | 300 |
| empathy | **0.596** | **0.709** | **0.647** | 0.506 | 79 | 300 |
| disclosure | 0.980 | 1.000 | 0.990 | 0.988 | 48 | 300 |
| hold_etiquette | 0.959 | 1.000 | 0.979 | 0.954 | 70 | 131 (calls with a hold) |
| resolution_confirmation | 0.986 | 1.000 | 0.993 | 0.991 | 72 | 300 |
| closing | 1.000 | 1.000 | 1.000 | 1.000 | 57 | 300 |
| compliance: disclosure_timely | 0.980 | 1.000 | 0.990 | 0.988 | 48 | 300 |
| compliance: verified_before_account_details | 1.000 | 0.983 | 0.991 | 0.989 | 59 | 300 |
| compliance: no_prohibited_promise | 1.000 | 1.000 | 1.000 | 1.000 | 14 | 300 |

**PII redaction (span level, 356 ground-truth spans):** recall **1.000**, precision **1.000**, by type CARD 51/51, EMAIL 85/85 and PHONE 220/220. This includes spoken-digit phones, spoken e-mails, and Luhn-invalid 16-digit policy numbers that are correctly left alone.

**Agent interruption count:** exact match with the generator on 100% of calls.

**Held-out phrasing stress test** (300 calls, seed 1042, generated from a second phrase bank written once and never used to tune the rules):

| Check | Precision | Recall | F1 |
|---|---|---|---|
| greeting | 0.248 | 1.000 | 0.398 |
| identity_verification | 0.968 | 1.000 | 0.984 |
| empathy | 0.263 | 0.756 | 0.390 |
| disclosure | 0.174 | 1.000 | 0.297 |
| hold_etiquette | 0.513 | 1.000 | 0.678 |
| resolution_confirmation | 0.233 | 1.000 | 0.378 |
| closing | 0.210 | 1.000 | 0.347 |
| compliance: disclosure_timely | 0.174 | 1.000 | 0.297 |
| compliance: verified_before_account_details | 1.000 | 1.000 | 1.000 |
| compliance: no_prohibited_promise | 1.000 | **0.000** | 0.000 (15 violations missed) |

**How to read this.** The near-perfect first table mostly shows that the rules match the generator they were written against. It is a regression baseline, not field accuracy. Empathy is weak even there, because some empathy wordings (for example "Oh no, that's not what you need right now") and some neutral fillers (for example "I understand the policy number now") were left in deliberately. On unseen wording, the rules over-flag good agents (low precision) and miss every reworded guarantee ("you can count on it"). That is why the LLM adapter exists, and why any real deployment needs a calibration set of human-scored calls.

Charts:

![Precision/recall per criterion](docs/precision_recall_by_criterion.png)
![Held-out phrasing gap](docs/holdout_phrasing_gap.png)
![Per-agent pass rate heatmap](docs/agent_pass_rate_heatmap.png)

Other outputs: `docs/metrics.json`, `reports/coaching_report.md`, `reports/agent_summary.csv`, `reports/example_scorecard.json`.

## 6. What is tested / not tested

**Tested (42 pytest tests, all offline, run in about 2 s):**
- Redaction: Luhn; card, phone, spoken-phone and spoken-e-mail formats; non-card policy numbers, claim references, amounts and dates kept; redacted calls keep their timings; recall and precision of at least 0.98 on a synthetic set.
- Scorecard and compliance: a good call scores 100; a bad call fails every criterion and is a critical fail; evidence has the right timestamps and quotes; negated promises are not flagged; hold is N/A with weight redistributed; a missing thank-you after a hold is caught; a late disclosure passes the criterion but fails the compliance check; scoring is deterministic.
- Metrics: talk ratio, interruption attribution and threshold, silence vs. hold split, agreement with the generator's interruption counts.
- Generator: seeded reproducibility, ground-truth schema, PII offsets, time ordering. Evaluation maths (P/R/F1/accuracy). Agreement floor on template wording, and a test showing the rules degrade on held-out wording.
- FastAPI `/health` and `/score` (turns and text input, validation errors, Claude engine refused without a key). CLI `score` and `demo`. Coaching report content.
- Claude adapter: the prompt contains only redacted text, canned JSON responses parse correctly, and it refuses to start without a key.

**Not tested / limitations (honest list):**
- **No real calls.** All metrics come from synthetic transcripts made by the same author as the rules. Real-world accuracy is unknown until it is calibrated against human QA scores.
- **The Claude engine was never called** (no API key used). Its accuracy, latency and cost are unmeasured.
- **ASR and diarization are not implemented or run.** `FasterWhisperAdapter` is an untested sketch. Real ASR errors and speaker-label mistakes would lower every number above.
- Redaction does **not** cover names, dates of birth, street addresses, international phone formats (e.g. `+44 20 7946 0958`), oddly grouped digits (`555 0142 231`) or obfuscated e-mails (`jane(at)example(dot)com`). It is regex-based, not NER.
- English only, and the rules are tuned to the insurance help-desk script.
- The API has no authentication, rate limiting or persistence.
