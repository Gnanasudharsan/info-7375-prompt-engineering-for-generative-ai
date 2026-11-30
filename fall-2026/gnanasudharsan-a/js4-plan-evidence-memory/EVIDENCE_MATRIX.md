# Tool evidence matrix (Chapter 11)
Generator of every claim: scripts/run_js4.py S4 (summary.json), from the board responses. Checks: S5 (checks.json). Results by type: evidence/day2_check_tally.md.

| claim the agent makes | check that supports it | failure it catches | why it fails differently from the generator | ran? |
|---|---|---|---|---|
| **still live** | GET the per-posting API (boards-api.greenhouse.io/v1/boards/anthropic/jobs/<id>), 200 = live, 404/410 = gone | a posting closed after the board list was fetched, or memory that is stale | a separate request to a separate endpoint at a later time; the claim came from the board list | yes, day 2, top 20 kept (Greenhouse only) |
| **removed** (memory said live, today absent) | the same per-posting API must return 404/410; anything else holds it as not_observed | a posting missing from one board response for another reason (truncation, a flaky response) | the claim came from absence in the list; the check asks the posting itself | yes: 5 confirmed 404 (evidence/fresh_is_not_true_2026-11-30.txt) |
| **new** | memory diff: present today, absent from the previous memory version, only for boards whose fetch succeeded | "everything is new" after a failed fetch or a wiped state (CE1) | computed from stored state and board status, not from the summary's text | yes: 71 added, 0 from a failed board |
| **counts in the summary** | scripts/recount.py recounts postings from the raw bodies without importing jobwatch | a summary number that differs from the trace | different code over the raw bytes; shares nothing with the generator except the file | yes, **caught the planted error: claimed 630, recounted 629** |
| **location, sponsorship sentence, pay sentence** | the claim is a verbatim quote; PASS only if the exact text is in that field of the raw body | a quote that was edited, invented, or taken from another posting or field | partly NOT different: the generator takes the quote from the same text the checker searches, so it catches tampering and generator bugs, **not** a quote whose meaning differs from what a reader concludes | yes, all kept postings |
| sponsorship *interpretation* ("sponsors: yes/no") | none; not claimed | — | a model's or my reading is not a check on itself, so the agent makes no such claim | not claimed |

**Checks that ran (≥3):** liveness and removal (per-posting API), recount (independent code), verbatim quote, memory diff. **Planted error:** `--plant-error` set the anthropic count to the true count + 1 and labeled it PLANTED; recount.py FAILED it (630 vs 629), and it was not stored as a fact.

**Limits I am stating:** liveness and removal are Greenhouse-only (Ashby/Lever postings stay unchecked); a 200 page that says "no longer accepting applications" would pass as live; the quote check cannot catch a misreading.
- Of the 65 postings memory v2 marks removed, only 5 were confirmed gone by the per-posting API (the cap); the other 60 rest on absence from today's board list alone.
