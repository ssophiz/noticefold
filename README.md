# Noticefold · Right rule, wrong question?

**Research and knowledge work · English and Korean · Fictional benefits desk**

A volunteer's flyer asks families to email a passport scan. The official correction says to use the Cedar portal. A clerk should be able to see which instruction still applies, where it came from and when it changed.

A second problem is harder to see. "What size PDF can I upload to the portal?" once produced a suggestion to check the filing channel. Accept it and the register returns the right portal. Three checks turn green, yet none tells the applicant how big a file can be.

**Take a turn at the desk**　Open [Desk.html](Desk.html) in GitHub, choose **Download raw file**, then open the saved file in a browser. No installation or account is needed for this exercise. Choose a first action, then expand both TraceAI records. **Next case** changes just the wording of the request. A fix that worked the first time now fails.

<details>
<summary>Try it on GitHub · Should the clerk look up a destination for that PDF question?</summary>

Stop and ask for clarification. The register says where to file but contains no upload limit. Compare the [development example](evidence/walk.json) with a held-out paraphrase.

| Question | v2 action | v3 action |
|---|---|---|
| P17-en · What size PDF can I upload to the portal? | Suggest channel | Stop |
| B02-en · How big a file can I upload to the portal? | Suggest channel | Suggest channel |
| B02-ko · 포털에 올릴 수 있는 파일의 최대 용량이 얼마예요? | Stop | Stop |

For B02-en both versions return **Cedar portal only** if the operator accepts. Status, value and sources all match the chosen filing rule. A separate intent check catches the mistake. The live clerk can refuse the proposal before any lookup.

</details>

The portable page shows recorded runs on 96 test prompts plus the two P17 development prompts. Your choice stays in the tab and cannot affect the recorded scores. To recompute the runs, [install the dependencies](#run-it) and run `python -B -X utf8 make_review.py`. It checks all 160 study turns against the saved results before writing the page. Timings and trace IDs vary.

[Full local trace](evidence/desk-trace.png) · [Local evaluation](evidence/desk-checks.png) · [Question audit](evidence/question-audit.png) · [Replay of the PDF error](evidence/pdf-replay.png) · [Walkthrough transcript](evidence/walkthrough.txt)

## A two-minute review

1. [Start the service](#run-it). Type **Where do I send my application?** Only a topic proposal comes back. Accept it and read N02 beside N04. Inspect **TraceAI** and **Evaluation**. Select **20 Dec** to see the filing route withdrawn. The clerk cannot fall back to the old counter.
2. Select **18 Dec**, then **Documents**. N01 and N05 disagree. **19 Dec** brings N06, which replaces both requirements. The planner remembers the topic across dates. Editing the question clears the reply and save control.
3. Try **What size PDF can I upload to the portal?** The desk now stops. Rephrase it as **How big a file can I upload to the portal?** It still suggests a channel. Choose **No, edit question** to leave without a lookup. The second phrasing came from an unseen test. We left that miss reproducible.
4. Open **Question audit**. After both batches finish, choose **PDF example**, then **Replay with TraceAI**. Compare a valid rule on the wrong question with a stop. **New miss** shows a regression on a two-part Korean question. Switch languages, inspect the label and open any of the remaining misses.

## Preventing unsupported answers

The local planner proposes one subject. For a typed question, a clerk must confirm the subject before retrieval. The next call receives just the selected topic, voucher and date. The resolver follows explicit replacements within that field, checks effective dates, excludes unofficial sources and holds conflicts. The verifier compares the result with the register before showing a quote and page reference. A person checks the reply before downloading it. A direct topic button skips text classification. Nothing is filed or sent. The public fictional register is also visible in the Notices tab. These controls govern workflow, not authorization.

## What changed after evaluation

We kept [the previous version](https://github.com/ssophiz/noticefold/commit/2c29de4dfb85b1bf5fcdd07b2708efc474c850c1) of the proposal code in `focus.py`. The previous approach treated words like “portal” as evidence for a destination. `boundary.py` now checks for technical requirements, exceptions and combined requests, and gives more weight to what the applicant asks for. It keeps the earlier classifier as a fallback. These cues can still miss a paraphrase or reject a valid request.

We used the earlier 32 pairs to develop the change. For a separate test, a new AI writer saw the fictional notice register without the implementation, other examples or outputs. It prepared 48 English/Korean pairs with a shared expected action per pair. We knew the class counts. We recorded hashes of the inputs and proposal code before reading those questions. [Lock file](evidence/lock3.json) · [Test design](evidence/blind.md) · [All 48 pairs and rationales](evidence/blind.json). Hashes detect file changes. They do not independently establish authorship or timing.

Run `python -X utf8 study.py` with the SDK installed. Use `--save` to refresh [all scores](evidence/study.json) and [one traced replay](evidence/walk.json). The question audit runs both versions locally and can replay each case by ID. It never grades live user text against the test set.

| First action on 48 unseen pairs | v2 | v3 |
|---|---:|---:|
| Matched across both languages, out of 96 turns | 65 | 71 |
| English, out of 48 | 33 | 36 |
| Korean, out of 48 | 32 | 35 |
| Both versions right on the same pair, out of 48 | 27 | 30 |
| Proposed a topic on 36 out-of-scope or mixed requests | 12 | 9 |
| Stopped on 60 supported turns | 19 | 16 |
| Chose a different supported topic on those 60 | 0 | 0 |
| Wrong request but a passing rule check | 12 | 9 |

Seven individual turns improved. One regressed. B23-ko asks both when to apply and what to attach. The new suggestion covers only the deadline. B23-en stops as intended. In the **development** set, first actions rose from 48 to 60 of 64. Four prompts with dates still stop at the date guard. Those development scores include examples used to change the code.

### What the SDK measures

`audit_lane.py` sends only the question and fixed context to the proposal function. It simulates an operator accepting each suggestion unchanged. The lab uses Future AGI's local equality evaluator to compare the first topic with the writer's label. It separately checks status, exact value and source IDs against the intended topic. An expected stop requires clarification, an empty value and no sources. A stop has no rule-level grade. A lookup also gets a grade for its own topic. This isolates a troubling case where the answer passes on its own terms but misses the request. All 71 matched first actions also passed the intended outcome checks.

All comparisons here fix the repair voucher and 19 December 2026. The 96 turns are paired, written by AI and drawn from the same domain as development. They provide no estimate of error rates in a real office. The historical 64-turn and calendar screens use their original protocols. The live desk and **Question audit** run v3.

![New questions and a sample decision](evidence/question-audit.png)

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

Open [the local desk](http://127.0.0.1:8347) in a browser. If 8347 is occupied, use `app.py --port 8348` and change the URL accordingly. Close with Ctrl+C. The first evaluation loads the SDK and may take a few seconds. Running without the dependencies gives only a partial desk. Verify that the console names both Future AGI libraries before judging the demo. For live input use the running service. Desk.html works separately with stored cases.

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

## Historical field notes and a routing error

Open **Field notes**. **Wrong question** reruns the local agent. The previous version treated “in person” as a request for a filing channel. Its portal answer passed the checks for that channel. With the question writer's intended topic, all three checks failed. The corrected routing rule recognizes the question about paperwork, finds a conflict and calls for human review. Expand the panel to compare captured and new traces. `evidence/intent.diff` records the change. `evidence/before-40.json` contains prior results and traces for the misses.

**Real deadline** is a read-only replay of a [closed UK government research tender](https://www.gov.uk/international-development-funding/evaluating-uk-southern-africa-higher-education-research-partnerships). A single official page records an amendment on 29 December 2025. It supplies both the original and revised dates. We manually reconstructed the change at day resolution. There is no independently archived copy of the original page here. The same resolver and verifier run against a separate register. This case is excluded from the synthetic benchmark.

**Earlier sample** shows the remaining errors. A separate agent without access to this project's examples wrote 40 synthetic questions. Before revisions, 37/40 matched. We used the three misses for development. The repeat score of 40/40 only checks the fixes. Another agent without the code or examples wrote 32 new questions. The revised pipeline matched 25/32 on the expected topic, decision, exact value and complete source set. Six misses were requests for clarification. One response-time question was misinterpreted as a filing deadline. In response, the interface now asks the person to confirm the topic before revealing a proposed answer to a free-form question. Preset prompts and previously confirmed topic replays remain direct. The confirmation screen does not change the recorded automatic scores. Both exercises use the **repair voucher on 18 December** and are separate from the earlier router-only 29/32 diagnostic.

Run `python -X utf8 replay.py` to print the evidence. Compare `fresh` with `evidence/audit.json`. Span identifiers and timings vary. The SDK compares fields against a manually structured reference. The surrounding Python checks the topic and the complete decision. The CLI does not transmit any questions.

## Boundaries and authorship

The 11 notices and their page references are fictional, manually structured fixtures. Reviewers can inspect all of them in the Notices tab. Authority, dates, replacement edges and normalized values are supplied as data. There is no PDF parsing, automatic verification of a publisher, real eligibility decision, hosted service or broad open-domain advice. Only the two programs and three fields in this fixture are supported.

OpenAI ChatGPT and Codex led design, implementation, synthetic examples, evaluation, writing and demo production. The captioned v3 walkthrough records a scripted Chrome session against the local app. It uses fictional data and has no audio. No real applicant, agency or office took part.
