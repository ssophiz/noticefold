# Repair voucher blind language test

The test fixes the program to Repair voucher and the date to 19 December 2026. The sole reference was `outputs/Noticefold_Rehearsal/Noticefold/notices.json`. I wrote both versions of each request without viewing any implementation, predictions or other test sets. All applicants are fictional.

## Annotation

Each pair contains one applicant turn in English and Korean. The translations preserve what the applicant asks the clerk to resolve, including which details the applicant already knows. They vary in formality and length. Each pair has one shared label and a one-sentence English rationale.

| Label | Pairs | What the applicant asks for |
| --- | ---: | --- |
| deadline | 10 | The ordinary filing cutoff, including its date, time or time zone |
| proof | 10 | The evidence the current official notice requires with an application |
| channel | 10 | The published route for submitting a standard application |
| unknown | 18 | A request needing clarification, more than one independent answer or information outside these fields |

A choice between two possible answers to one question still concerns one field. Background information only counts as a second request when the applicant asks the clerk to resolve it too.

## Preparation and use

I shuffled the 48 pairs together before assigning B01 through B48 and reviewed the English and Korean side by side. File checks cover UTF-8 encoding, JSON structure, exact keys, identifiers, language presence, duplicate prompts, rationale format and class counts.

Present one language at a time to the clerk. Keep the label and rationale hidden during prediction. Report results by language and count a pair as fully correct only if both versions receive the expected label. The 96 turns represent 48 paired scenarios. The class counts were chosen for testing and do not estimate real demand.
