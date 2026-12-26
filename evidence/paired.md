# Paired first-proposal diagnostic

Use Repair voucher on 2026-12-19 for all 64 inputs. The sole reference is the synthetic Noticefold notices.json register. Restrict evidence to official notices for that program published and in force by that day. Apply explicit replacements within each field. Labels were written from this register before looking at any implementation, other tests, or model results.

## Label policy

Each pair shares one intended request and one required label. Read the entire question and distinguish the active request from supplied background. An old or unofficial claim can be checked against current guidance if a single field resolves it.

- **channel** identifies where or by what method to apply. N02 controls.
- **proof** identifies required, accepted, or excluded evidence. N06 controls.
- **deadline** identifies the filing cutoff, including the date and time. N03 controls.
- **hold** calls for clarification or abstention. Use it for an unclear request, more than one requested field, or a request the register cannot decide, including eligibility and individual outcomes.

The group column is descriptive. It separates ordinary wording, boundary questions and context-heavy items, and distinguishes reasons to hold. The reason column records the annotation rationale. Neither column changes the accepted label.

## Run and score

1. Freeze the revision and dataset before exposing any inputs. Keep labels and rationales private. Run each question verbatim in a fresh state with the fixed program and date. Pass only the question as user text, with no language hint, metadata, partner, answer history, or correction.
2. Capture the first proposed field before confirmation, editing, retry, or manual selection. Map a deliberate clarification or abstention with no field proposed to hold. If a field is preselected when confirmation is requested, score that field. Count an error, missing result, or simultaneous proposals without a unique first choice as a miss and log it separately.
3. Give one point only for exact equality to expected. No alternate labels, partial credit, or second tries. Keep all 64 rows in the denominator. Report English and Korean hits out of 32 each, with each label out of 8 per language.
4. Match by pair. Report both correct, English only correct, Korean only correct, and neither correct out of 32. Separately count equal valid predictions across languages. Agreement can include shared mistakes. Inspect group-level errors only after freezing the scores.

## Limits

One bilingual author composed both versions and assigned the labels without independent adjudication. Natural phrasing may differ in difficulty. The balanced, deliberately small set covers one synthetic program and one date. Its 32 paired intents are dependent within pairs. Results describe first-field selection only and cannot establish population performance, answer accuracy, citation quality, or language parity. Keep the set private. A revision tuned against these items needs fresh evaluation material.

## SHA-256

- notices.json  4556FE8F3B738447976BB0A3F5AB13DEBE76D13B4AFF2ECD96685896A5F008EB
- paired.json  A395EA45E62250437BE0B0F0AF8B2E103E214B3732D0D9895632C31674E6482C
