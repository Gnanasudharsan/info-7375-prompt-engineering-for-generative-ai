# Run predictions — written before any JS4 run (2026-11-30)
Day 1 (--replay saved/20261119T162945Z, worker B skipped): no network; exit 2 (incomplete) because the deliberate 404 board fails;
memory v0 -> v1 with 899 postings (anthropic 638, notion 169, spotify 92), every fact source "replayed", observed_at 2026-11-19T16:29:45Z;
15 kept (all anthropic); quote checks PASS; liveness "not network-checked".
Premortem trigger (on a copy of memory): exactly one writer succeeds; the other gets StaleWrite or LockHeld; the copy ends at the winner's version, unchanged after.
Day 2 (--live --plant-error --plant-injection): about 25-30 requests; exit 2 (404 board and the PLANTED count both make it incomplete); memory v1 -> v2;
counts drift from 638/169/92 after 11 days; the diff shows dozens of removed and added postings; the planted count claim FAILS (claimed = recount + 1);
at least one posting memory lists as live from 2026-11-19 returns 404 on the per-posting API (fresh is not true); the PLANTED injection posting's text
appears only in notes/notes.jsonl posting_text, never in a verdict or in report.md; worker A and worker B disagree on at least one kept posting.
