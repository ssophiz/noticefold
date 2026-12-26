# Noticefold · preview for the mentor session

The [submitted version](https://github.com/ssophiz/noticefold/commit/fe8f1e60bc4c00d4cc393c957c386c9b30751c28) is the baseline. This preview runs locally. The original walkthrough, screenshots, calendar test and Field notes → Earlier sample refer to that baseline.

## Try the change first

1. On the empty Desk choose **Try a decision question**. The timing of an individual decision is outside the register. The first request ends at the classification check. No filing rule is retrieved.
2. Enter **What size PDF can I upload to the portal?** The preview still proposes a filing channel. This is a mistake. Press Tab and Enter on **No, edit question**. The first request returned a proposed subject only. No lookup, approval or download follows rejection.
3. Type **Where do I send my application?** and choose **Yes, look up rule**. The lookup sends the subject, voucher and date. Open TraceAI to inspect both request traces. Select Review reply, change the text, and watch the save control disappear.
4. Open **Field notes → 32 pairs → Check 64 questions**. Filter by new misses, gains or all questions, then select **Try on desk** for a fresh, interactive check. This exercise uses Repair voucher on 19 Dec 2026.

### How we measured the preview

We score the first proposed subject, including a choice to clarify, before an operator intervenes. The local SDK separately checks decision, value and evidence IDs against the calendar key for a simulated lookup. A wrong subject fails even when a value is correct. The 64-question result compares the submitted pipeline with the frozen preview on one date. One AI writer composed 32 English/Korean pairs from the fictional register with no prior conversation or code. No real applicants participated. Matching prompts are related observations.

| Result | Submitted | Preview |
|---|---:|---:|
| First choice matched / 64 | 34 | 48 |
| Both languages correct / 32 | 14 | 20 |
| Wrong topic on answerable requests / 48 | 4 | 2 |
| No proposal on answerable requests / 48 | 19 | 9 |
| Proposed a topic when none fit / 16 | 7 | 5 |

15 previously missed questions now match. One earlier correct English channel question, P16-en, now prompts for clarification. File sizes and late exceptions still lead to wrong proposals. Those cases need an operator who catches the mistake. Neither this sample nor the test bench measures human performance.

Run `python -X utf8 paired_eval.py` to reproduce this table. `evidence/paired.md` describes how labels were assigned. For the **first, discarded prototype**, `python -X utf8 comparison.py` reproduces 30 to 31 matches on a separate 60-question English set. Its unwanted proposals rose from 6 to 7. Those questions then informed the final revision. Their later scores are development results. The original 32 and 40 questions informed the preview too. Keep original bytes and line endings in the frozen files to run both comparisons.

### What leaves each step

The browser sends typed questions once to the local Python process at `/topic`. The free-text step uses focus.py, the original intent model and a set of scope and filing cues. Its response contains only the proposed topic, reason, context and local trace metadata. `/rule` accepts only a field, date and program. A direct shortcut selects the field explicitly. A click on Notices requests the separate public fictional register. The confirmation step governs the desk workflow. It cannot restrict access to those public records. Previously loaded content and downloads may persist. The model and sample notices are local. No participant data was collected.

**Which notice still counts?** A local, bilingual agent for a fictional voucher desk. A family needs to send an application somewhere. A new flyer says to email a volunteer. The program's correction says to use a portal. Getting this wrong can put private documents in the wrong hands.

Noticefold checks one field at a time, shows the exact quotation and paper reference, and pauses when two valid notices disagree. There is no real application, office, website, recipient or document upload in this demo.

## Run it

Tested with 64-bit Python 3.13 and Chrome on Windows. Package installation needs the internet. The app, the intent model, tracing and evaluation run locally. No API key or account is needed.

Open a terminal in this folder. On Windows, use PowerShell.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -X utf8 app.py
```

On macOS or Linux with Python 3.13 installed, the equivalent commands are below. These platforms have not been tested.

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python app.py
```

Open [the local desk](http://127.0.0.1:8347) in a browser. If 8347 is occupied, use `app.py --port 8348` and change the URL accordingly. Close with Ctrl+C. The first evaluation loads the SDK and may take a few seconds. Running without the dependencies gives only a partial desk. Verify that the console names both Future AGI libraries before judging the demo. Open the Python service URL, not the HTML file on its own.

## Five checks a reviewer can repeat

1. On December 18, type **신청은 어디로 하나요?** and confirm the subject, or use **Where to apply**. N02 page 2 controls. N04 is an unofficial flyer.
2. Click **8 Dec**, then **10 Dec**. On the eighth the portal is announced but not yet open. Only the topic carries over. On the twentieth N07 explicitly suspends intake. The old desk does not revive.
3. Choose **18 Dec** and **Documents**. N01 and N05 disagree. A review note may include both references but cannot propose either requirement. On **19 Dec**, N06 replaces both.
4. Check the **TraceAI** and **Evaluation** tabs. Export the current span list to inspect the attributes. No request text goes into the spans. To try a missing rule, switch to Meal voucher and click Documents.
5. Open **Test bench** and **Run 192 checks**. Replay a disagreement, change the topic or date, then inspect the new decision before saving anything. A user must explicitly confirm the topic to save a supported answer. Nothing is mailed, filed or queued remotely.

## What the agent actually does

The question router in `intent.py` trains locally on 148 English and Korean example phrases. It combines character TF-IDF, nearest neighbors, intent hints and abstention. Its score measures similarity, not calibrated probability. No generative language model writes the answer.

The planner in `agent.py` selects a field, retrieves notices available on the selected day, and follows explicit replacement edges **within that field and program**. An announcement made today can take effect later. Retired rules stay retired. If a field is missing, withdrawn or disputed, the agent switches to review. Otherwise it extracts a curated value. A second pass over the register checks the value, complete set of active IDs, quoted text, replacement links and page metadata against the retrieved rows. A mismatch suppresses the answer and the displayed evidence.

Date shortcuts replay the selected subject. Editing the input invalidates the active selection and save control. The service binds to loopback and skips request logs. Text can stay visible in the tab. Use fictional examples only. A few recognizable personal details are rejected, but the detector is incomplete. Downloads remain on disk.

## Future AGI integration

- [TraceAI](https://github.com/future-agi/traceAI) via [fi-instrumentation-otel](https://pypi.org/project/fi-instrumentation-otel/1.5.2/). `fi_trace.py` creates an FITracer and an isolated OpenTelemetry provider per interactive check. Child spans cover classification, planning, retrieval, resolution, verification, optional human review, answer and evaluation. The exporter is in memory. Only approved categorical fields, counts and flags can be added to span attributes. Raw inputs and outputs are hidden.
- [AI Evaluation](https://pypi.org/project/ai-evaluation/1.1.0/) via `fi.evals.evaluate` with local, case-sensitive equals checks. `fi_checks.py` compares the decision, literal answer and sorted set of source IDs separately. Unavailable checks do not count as passes. The per-question panel grades the **interpreted field**, so selecting the wrong topic can still give a field-level match.
- The local trace, evaluation and test bench screenshots in `evidence/` were captured from the working service. They are local SDK output, not a hosted dashboard. The batch sweep uses the same logic with tracing disabled and real local evaluation enabled.

## Reproduce the measurements

With the project virtual environment selected as `python`, run from this directory.

```sh
python -X utf8 -m unittest discover -v
python -X utf8 test_intent.py
python -X utf8 bench.py
```

The calendar suite checks 32 dates from November 25 to December 26, 2026, across two fictional programs and three fields. Six fixed English and Korean prompts alternate by day. The reference intervals in `bench.py` are separate from `notices.json`. All three checks must match. The reference and fixtures were written within this project.

| Rule | Full matches | What it sees |
|---|---:|---|
| Newest post | 169/192 | Correct topic, any published source |
| Newest official post | 185/192 | Correct topic, only official published notices |
| Noticefold | 192/192 | Inferred topic, effective dates, explicit replacement and abstention |

The seven failures for the official-only rule are four cases of premature activation and three days of conflicting proof requirements. Matching the synthetic key does not show that every real question will be understood.

The router alone matched 29 of 32 separate synthetic queries. It abstained twice on valid requests and mistook an ID address change for a filing question. A later scope rule in the planner catches the known address-change example. The reported 29/32 is the original router result. Training phrases, development cases and holdout examples came from the same development process. Real desk users have not validated this prototype.

## Field notes and a routing error

Open **Field notes**. **Wrong question** reruns the local agent. The previous version treated “in person” as a request for a filing channel. Its portal answer passed the checks for that channel. With the question writer's intended topic, all three checks failed. The corrected routing rule recognizes the question about paperwork, finds a conflict and calls for human review. Expand the panel to compare captured and new traces. `evidence/intent.diff` records the change. `evidence/before-40.json` contains prior results and traces for the misses.

**Real deadline** is a read-only replay of a [closed UK government research tender](https://www.gov.uk/international-development-funding/evaluating-uk-southern-africa-higher-education-research-partnerships). A single official page records an amendment on 29 December 2025. It supplies both the original and revised dates. We manually reconstructed the change at day resolution. There is no independently archived copy of the original page here. The same resolver and verifier run against a separate register. This case is excluded from the synthetic benchmark.

**Earlier sample** shows the remaining errors. A separate agent without access to this project's examples wrote 40 synthetic questions. Before revisions, 37/40 matched. We used the three misses for development. The repeat score of 40/40 only checks the fixes. Another agent without the code or examples wrote 32 new questions. The revised pipeline matched 25/32 on the expected topic, decision, exact value and complete source set. Six misses were requests for clarification. One response-time question was misinterpreted as a filing deadline. In response, the interface now asks the person to confirm the topic before revealing a proposed answer to a free-form question. Preset prompts and previously confirmed topic replays remain direct. The confirmation screen does not change the recorded automatic scores. Both exercises use the **repair voucher on 18 December** and are separate from the earlier router-only 29/32 diagnostic.

Run `python -X utf8 replay.py` to print the evidence. Compare `fresh` with `evidence/audit.json`. Span identifiers and timings vary. The SDK compares fields against a manually structured reference. The surrounding Python checks the topic and the complete decision. The CLI does not transmit any questions.

## Boundaries and authorship

The 11 notices and their page references are fictional, manually structured fixtures. Reviewers can inspect all of them in the Notices tab. Authority, dates, replacement edges and normalized values are supplied as data. There is no PDF parsing, automatic verification of a publisher, real eligibility decision, hosted service or broad open-domain advice. Only the two programs and three fields in this fixture are supported.

OpenAI ChatGPT and Codex led the prototype design, synthetic data creation, implementation, test development, documentation and demo production. The English walkthrough combines an earlier scripted browser run, four captures from the updated local audit and a synthetic voice from OpenAI Sound. No real applicant or office participated.
