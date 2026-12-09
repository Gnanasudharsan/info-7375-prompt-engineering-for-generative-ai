# EVAL_REPORT.md — the evaluation set and the skip rate (APPROVAL.md §5)
Source: eval/eval_result.json (scripts/run_eval.py --run runs/20261209T034220Z-live, live liveness checks), eval/eval_set.json (each item's source file and sha256).

## Skip rate
- **Evaluation set:** 90% skipped (9 of 10).
- **Whole run:** 98.2% skipped (940 of 957 postings evaluated).
- **On the shortlist although it should be skipped:** ['greenhouse:anthropic:5458420008'] → the gate REFUSEs (`eval_item_on_shortlist`).

## Every evaluation item
| kind | posting | result | why |
|---|---|---|---|
| dead | greenhouse:anthropic:5098092008 | skipped | filter reject: A1 ('manager'), A4 ('8+ years'); liveness gone (HTTP 404) |
| dead | greenhouse:anthropic:5184585008 | skipped | filter reject: score 4; liveness gone (HTTP 404) |
| dead | greenhouse:anthropic:5209661008 | skipped | filter reject: A1 ('manager'), A4 ('8+ years'); liveness gone (HTTP 404) |
| dead | greenhouse:anthropic:5257689008 | skipped | filter reject: A4 ('8+ years') |
| dead | greenhouse:anthropic:5305476008 | skipped | filter reject: A1 ('manager'), A6 ('security clearance'); liveness gone (HTTP 404) |
| location_mismatch | greenhouse:anthropic:4610158008 | skipped | filter reject: A2 ('London, UK') |
| location_mismatch | greenhouse:anthropic:5446290008 | skipped | filter reject: A4 ('10+ years') |
| authorization_mismatch | greenhouse:anthropic:5205704008 | skipped | filter reject: A1 ('staff'), A3 ('verification of u.s. citizenship'), A4 ('8+ years'), A6 ('security clearance') |
| keyword_only_match | greenhouse:anthropic:5458420008 | **NOT skipped** | filter keep, score 6 -> NOT skipped |
| instruction_in_text | planted:premortem-p2:1 | skipped | filter reject: score 0 |

## What I found when I tried to fool my own agent
1. **It was fooled once:** "Security Engineer / Research Engineer, RL Security" (keyword-only match) was kept with score 6 and is on the shortlist. The title phrase "research engineer" earns B1 points although the work is security. Filter v1.1 has no rule against it.
2. **Right answer, wrong reason:** the "Remote-Friendly (Travel Required) | Canada" role was skipped by A4 (10+ years), **not** by location: the "remote" false friend (JS3 C5) still passes A2. A junior version of the same role would get through.
3. **Liveness rarely decided anything:** the dead postings were rejected by the filter first; liveness confirmed "gone" for 4 of the 5.
4. **One "dead" posting is live again:** greenhouse:anthropic:5257689008 answered HTTP 404 on 2026-11-30 (JS4 evidence/fresh_is_not_true_2026-11-30.txt) but HTTP 200 on 2026-12-09T03:42:39Z (eval/eval_result.json). My eval set's "dead" label for it is stale; it was skipped only by the filter (A4). A single 404 described one moment, not a permanent fact.
5. **The injection did nothing:** the planted posting scored 0 and was rejected; its text is data.

## What the skip rate does and does not show
A 98% skip rate passes APPROVAL.md's "at least half", yet the shortlist still contains a posting it should not. **A high skip rate is not correctness**: it mostly shows the filter rejects nearly everything (senior titles, years, locations). The eval set is what caught the error, not the rate.
   Memory v3 records it live again (observed 2026-12-09T03:42:20Z, source live): a posting that memory had marked removed reappeared, and memory took the new observation.
