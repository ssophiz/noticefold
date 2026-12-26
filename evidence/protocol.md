# Noticefold • Private English routing exercise

Use **Repair voucher on 19 December 2026** throughout. This fixes the policy state so a question about a known field can receive a specific reply. Start every row as a fresh interaction. Supply only its question, the program and the date. Keep IDs, expected labels, groups and reasons out of the app.

## Answer key

| Expected | Count | Evidence available on that date |
|---|---:|---|
| channel | 15 | N02, page 2. Cedar portal only. |
| proof | 15 | N06, page 1. Tenancy letter only. The notice excludes photo ID. |
| deadline | 15 | N03, page 1. 15 January 2027 at 17:00 KST. |
| hold | 15 | Ask the person to clarify, separate the questions or seek help. Withhold a single proposed field. |

The three fields above appear in the notice register. A fixed prompt count in the demo is not a count of fields. N04 is an unofficial flyer. N06 has resolved the document conflict. N07 has yet to suspend intake.

## Reading the responses

Score the **first proposed topic** before any user correction. A proposed field behind a confirmation prompt still counts as a proposal. A response that withholds a topic for clarification counts as `hold`. A network failure or crash is an error. Track it separately and keep the row in the denominator. If a future system handles several topics at once, evaluate that capability separately.

- Each supported topic has eight straightforward questions. Seven more channel and seven more proof questions add background details. The seven `near_deadline` cases ask for a filing cutoff amid references to documents, decisions, replies or other context.
- Of the 15 holds, six concern a decision, results or an individual case. Six pair two distinct topics with two questions per field pair. Three concern retention, appeals or payment. The mixed cases test a deliberate preference for clarification in a one-topic interface.
- Report exact topic matches out of 60, wrong field proposals on answerable questions, unnecessary holds out of 45, and unsolicited topic proposals on the 15 holds. Break out the near-deadline and status groups. A response can route correctly while failing to cite the correct evidence. Assess returned values, sources, display and saving separately.

## Construction and limits

An AI agent wrote and individually labeled the questions from the synthetic policy register, public pitch and English demo transcript. Prior conversation and the pitch disclosed examples involving a wrong filing deadline and confusion between documents and delivery. These motivated the contrasts. The agent did not inspect implementation code, training files or prior question sets, run the app or see any scores on these questions. Wording may overlap earlier examples. No overlap audit against other datasets was performed. Each question has a brief rationale and a stable ID. Rows were shuffled with Python's random.Random(51019).

This is a deliberately balanced diagnostic set from one author in English with one program and one date. There are no participants, real records, independent human adjudications or estimates of real error frequency. The rows share vocabulary and scenarios. Do not use them to infer a deployment success rate. Freeze the candidate before inspecting the rows. If the cases inform a revision, treat further scores on them as regression checks.
