# Audit findings: job-search agent (JS5 packet)

I audited only the text you pasted. I did not have `policy.py`, the JSON records, the tests or `AUDIT.md`/`DECISION.md`, so I could not check any record against its claim. Where a finding depends on what is in those files, it says so.

---

## A. Gates that cannot work as described

**A1. The agent can write its own approval. HIGH**
> APPROVAL §2.1: "recorded in approvals/approvals.jsonl. No one else, and never the agent or Claude."
> Action map: "write inside this folder (runs, state, proposals, approvals, gates, eval) | yes | policy.py"

The approver's identity is just a name string in a file the agent is allowed to write. Nothing like a signature, a key or a separate store stops the agent from writing an approval line, or from deleting a revocation line. The rule "never the agent" is stated but not enforced.

**A2. The fingerprint does not cover the gate's own inputs. HIGH**
> §3: "Changing **any** posting … changes it, so a changed shortlist cannot ride on an old yes."

The fingerprint covers only the proposal. It does not cover `eval/eval_set.json`, `gate_config.json` (the 50% threshold and the budget of 8), or the filter version. All of these are writable under the action map. If someone removes RL Security from the eval set or lowers the threshold, today's REFUSE becomes APPROVE on the same fingerprint, and the old yes still counts.

**A3. The attention budget counts items but not effort. HIGH**
> §6: "One honest review covers at most 8 items (… about 3–5 minutes)"
> CONTROLLED_FAILURE: "re-approved the items, but that took 16 seconds for 8 items … so it is not an honest item review, and I revoked"

The gate accepted 8 items marked reviewed in 16 seconds. The approval at 22:43 came about one minute after the proposal was created (run 03:42:20Z). The operator caught the problem and revoked by hand; the gate did not. Condition §2.5 ("marked reviewed") is a checkbox that cannot tell a real review from a rubber stamp.

**A4. Approval covers the whole proposal, but review covers items, and they conflict. MEDIUM**
> §2.2 fingerprint = the whole proposal; §2.5 "their number is ≤ the attention budget"; §6 "the rest are DEFERred to the next review"; packet/08 "17 postings"

The yes is bound to all 17 items, but only 8 may be reviewed, so 9 unreviewed items sit inside the approved fingerprint. "The next review" for the deferred 9 has no mechanism. They cannot get a new fingerprint without a new proposal, and the proposal expires in 48 hours. The proposal is larger than the budget by design, and the spec does not say whether a proposal of more than 8 items can ever be approved.

**A5. ESCALATE has no way to be cleared, and it contradicts the approver rule. HIGH**
> §4: "This needs **the candidate herself or an immigration advisor**, not me as operator."
> §2.1: "the approver: [operator] … No one else"
> REGISTER: "no one can clear a gate on her behalf (APPROVAL.md §4 escalations stay open)"

Nothing defines who records the advisor's answer, in what file, or how it re-enters the gate. §2.1 forbids anyone except the operator anyway. Since 17 of 17 items are escalated, APPROVE cannot be reached for this persona. The gate has never produced APPROVE and, as specified, never can. So no APPROVE path has been tested.

**A6. Nothing says what APPROVE unlocks. MEDIUM**
> packet/01: "produces a proposal that a human gate must approve before anyone acts. It never applies, emails or messages."

No downstream action reads the gate's result. If an approval triggers nothing, the gate is ceremonial, and the claim that it controls action has no object.

**A7. The liveness condition is inconsistent between documents. MEDIUM**
> §2.6: "Every item's liveness check **in the run** was PASS."
> CONTROLLED_FAILURE: "the gate's **own** liveness re-check (a fresh per-posting API request, not the run's board list)"

The predicate requires only the run's check. The controlled failure relies on a re-check at gate time that §2 does not require. §2 also lists "a later liveness re-check" only as a "stops counting" trigger, with no rule that it must run.

**A8. Some HTTP outcomes have no defined gate answer. MEDIUM**
> §4 DEFER: "a liveness check could not run (timeout)"; REGISTER: "redirects never followed"

3xx (redirects are not followed), 429, 5xx and malformed bodies fall into neither REFUSE nor DEFER. A transient 5xx or 429 might be read as "gone" (REFUSE) or as "pass".

**A9. Answer precedence is not defined. LOW**

If STOP (DEFER), a fingerprint mismatch (REFUSE) and an escalation all hold at once, §4 does not say which answer wins. An empty proposal (0 items) satisfies every condition vacuously and would APPROVE.

**A10. The pause switch is only partly tested and the agent can remove it. MEDIUM**
> REGISTER: "run_js4.py refuses at S1 before any network (tests/test_js5_stop_switch.py), and the gate DEFERs everything."
> packet/05: "pause (STOP) | me | not used in the run; tested"

The test covers the run at start-up only. The gate's DEFER-on-STOP is not cited as tested, and a STOP created mid-run is not covered. STOP is a file in a folder the agent may write to, so the agent can delete it.

---

## B. Claims not supported by the cited evidence

**B1. The packet's link checks verify a string, not the claim. HIGH**
> "| the gate refused this run's proposal | … | `REFUSE` |"
> "| the pause switch is tested | … | `def test_stop_file_refuses_the_run_before_network` |"
> "| every report claim is traced to a record | CLAIM_GRAPH.md | `traced to its record` |"
> "| kept postings contain no email addresses (measured) | evidence | `distinct email addresses in kept public postings: 0` |"

- A function name existing does not show the test passes.
- `REFUSE` appearing anywhere in a JSON file does not show it is the verdict.
- The CLAIM_GRAPH row is circular: the document's own heading is cited as proof of itself.
- The email row checks a sentence the evidence file says about itself; it does not re-measure anything.

**B2. "Written before" claims are self-dated text in files edited later. HIGH**
> CONTROLLED_FAILURE: "written 2026-12-08, before it is triggered"; APPROVAL: "written before the gate code"; packet/06 and /09: "Predicted before the review"

The same file contains the "Triggered and observed" section, so it was edited after the event. A date string, with no commit hash or timestamped commit for the prediction-only version, cannot show the order of events. The prediction and the trigger were also the same day, minutes apart.

**B3. Nothing shows CLAIM_GRAPH's checks are free of hand-typing. MEDIUM**
> "Every check reads the record; nothing is typed by hand."

The claims and their check predicates in `claims/claims.json` are typed by hand. "check passed" says nothing about what was checked. C4, for example, could check only that a key exists.

**B4. C10 rests on a constant, and the register describes Claude calls the allow-list excludes. HIGH**
> C10: "The agent can only make GET requests to three allow-listed hosts." record: jobwatch/policy.py
> REGISTER: "Claude outputs (worker B verdicts, the plan review)"

- A constant in `policy.py` does not show that every request goes through it.
- If worker B is part of the agent, it calls an LLM API host outside the allow-list, so C10 is false.
- If worker B runs outside the agent, it is an undeclared component that receives posting text and persona data.

Either way the action map and the register do not match.

**B5. The injection test does not exercise the component that could be injected. HIGH**
> EVAL: "The injection did nothing: the planted posting scored 0 and was rejected; its text is data."
> REGISTER Never: "treats posting text as instructions."

A keyword filter cannot follow instructions, so a score of 0 proves nothing about injection. The relevant risk is the LLM step (worker B), and the planted posting was rejected before it would reach that step. The "Never" claim is untested where it matters.

**B6. C7's "independent" checks are not independent of the scenario or the author. MEDIUM**
> "The independent checks that should catch it, neither of which is the proposal writer or my approval record"

- Swapping an id must change the fingerprint, so check 1 could not fail.
- The swapped posting was picked because it was already dead (and already filter-rejected), which guarantees check 2.
- Both checks were written by the same author in the same codebase.

The realistic failure was not tested: a swap to a *live*, plausible posting, or a swap made together with a rewritten approval fingerprint (see A1).

**B7. The controlled-failure outcome did not match the prediction or the planned recovery. LOW–MEDIUM**
> Predicted: "REFUSE, with both reasons". Observed: "plus `reviewed_item_not_in_proposal` … As predicted."
> Planned: "rebuild the proposal from the run's files (its sha256 must equal the original)". Done: "the altered copy was moved out of proposals/"

A third, unpredicted reason appeared, yet the report says "as predicted". The planned rebuild was not done: the untouched original was reused, so nothing shows the proposal can be rebuilt from the run files. It is also unclear how the gate tied `…_TAMPERED.json` (a different filename) to the original run_id and approval.

**B8. C5 (all 17 escalated) suggests the escalation rule fires on boilerplate. MEDIUM**
> C5: "All 17 proposal items were escalated to the candidate or an immigration advisor."

17 of 17 suggests the rule matches company-wide sponsorship boilerplate rather than judging each item. Alternatively, the shortlist is all one board. If any Ashby or Lever posting is escalated by the Greenhouse-style wording, the detector is wrong. The packet does not show the shortlist's board mix or which text triggered each escalation.

**B9. C11's date mixes time zones. LOW**
> C11: "still gone on 2026-12-09"

The check ran at 2026-12-09T03:42:39Z, which is 2026-12-08 in ET, the zone every other document uses.

---

## C. Places the evidence could be wrong

**C1. The eval measures only "should skip", so a reject-everything filter passes. HIGH**
> §5: "postings the agent **should skip**"; §2.4: "skip rate is ≥ 50%"; EVAL: "98.2% skipped (940 of 957)"

No item is a posting the agent *should keep*, and none of the 940 rejections was sampled for wrong rejections. A filter that rejects all 957 postings scores 100% on both measures and clears §2.4. The report admits "a high skip rate is not correctness", yet the gate still uses the skip rate as a pass condition.

**C2. The eval set overlaps with the filter's design data. HIGH**
> §5: "mostly real cases from my own earlier evidence" (JS3 audit, JS3 C5, JS3 v1 #42)

Filter rules A2, A3 and A4 were likely written in response to these same JS3 cases. That would inflate the 90% eval score. Nothing in the packet shows the eval items were held out from filter development.

**C3. Skips for the wrong reason count as passes. MEDIUM**
> "location_mismatch | …5446290008 | skipped | filter reject: A4 ('10+ years')"
> "dead | …5257689008 | skipped | filter reject: A4 ('8+ years')" (and this posting is live)

Scoring ignores the reason. Of the "9 of 10", at least two passed for reasons unrelated to their category, and the dead postings were all rejected by the filter before liveness was ever tested. Liveness has no real test in the eval.

**C4. The eval's dead items were probably not in the live pipeline. MEDIUM**

A posting that returns 404 would not appear in a fresh board list. "Skipped by the filter" for these items most likely means the filter ran on cached text, not on the run's pipeline. EVAL also does not say whether the 10 eval items are inside or outside the 957.

**C5. A single 404 is treated as decisive, and the evidence shows it is not. MEDIUM**
> EVAL #4: "answered HTTP 404 on 2026-11-30 … but HTTP 200 on 2026-12-09"; §4 REFUSE: "an item failed liveness"

The 2026-11-30 404 may have been transient, or the posting was reposted under the same id. Either way, one response is not reliable ground truth. The gate still REFUSEs the whole 17-item proposal on one 404, with no retry or confirmation rule.

**C6. The eval covers only one board. MEDIUM**

All 9 real eval items are `greenhouse:anthropic`. Nothing tests the Ashby (Notion) or Lever (Spotify) parsing of location, pay or sponsorship, yet those boards feed the shortlist.

**C7. The "remote" false friend is known and still open. MEDIUM**
> "the 'remote' false friend (JS3 C5) still passes A2. A junior version of the same role would get through."

This is a known way for a wrong job to reach the shortlist, and the gate has no rule that compensates for it.

**C8. The memory timestamp likely comes from the board list, not a per-posting check. LOW**
> "Memory v3 records it live again (observed 2026-12-09T03:42:20Z, source live)" vs eval's "HTTP 200 on 2026-12-09T03:42:39Z"

The memory timestamp equals the run start time. The paragraph also sits under an unrelated heading, which suggests it was pasted in afterwards.

---

## D. Missing refusal paths

**D1.** Nothing refuses when `eval_set.json`, `gate_config.json` or the filter version changed after the proposal was made (see A2). **HIGH**

**D2.** Nothing refuses or flags when review time is below the budget; it was caught only by hand (see A3). **HIGH**

**D3.** Nothing refuses when an approval line lacks valid authorship (see A1). It is also undefined what "latest" means in C8, "the latest approval line … is a revocation": file order or timestamp? **MEDIUM**

**D4.** No REFUSE/DEFER for 3xx, 429, 5xx, or a liveness response from a host other than the one requested (see A8). **MEDIUM**

**D5.** No refusal for an `expires_at` the agent sets beyond 48 hours. The proposal writer sets it, and only the fingerprint, not the value, ties the yes to it. **LOW**

**D6.** No path for when an escalation *is* answered (see A5). **MEDIUM**

---

## E. Privacy and governance gaps

**E1. Third parties' names are republished on GitHub, and the removal promise cannot be kept. MEDIUM**
> REGISTER: "people at employers … possibly named in public posting text I keep as raw evidence | none obtained; the text is public"; contest: "I remove the posting's raw file"

"Public" does not mean consent to re-host. The people named do not know they are there, so a contest path they cannot discover is not real. "Remove the raw file" by `git rm` leaves the data in history, as the register itself admits.

**E2. The email-only measurement understates personal data. MEDIUM**
> "Measured, not assumed: the kept public postings contain 0 email addresses"

Names, phone numbers and profile URLs of recruiters were not measured, and the register admits names are possible. Zero emails is presented as if it settled the personal-data question.

**E3. Transcripts are not "machine only". MEDIUM**
> "Claude Code and claude.ai conversation transcripts | personal | **my machine only** (~/.claude) | … | delete ~/.claude/projects/<folder>"

claude.ai conversations live on Anthropic's servers, and Claude Code sends its content to the API. Deleting the local folder does not delete them. Their retention follows the provider's policy, not "my machine's retention".

**E4. Data sent to Claude is missing from the register. MEDIUM**
> "Claude outputs … contain no personal data"

This is asserted, not measured. The *inputs* sent to Claude (posting text that may include names, persona data) are not registered as a flow to an outside processor.

**E5. Deletion is planned but not committed or verified. MEDIUM**
> "kept how long: until the course ends (Dec 2026) | how deleted: git rm + push; git history keeps them"

No date is set, no history rewrite is committed to, and nothing checks for forks or clones. The operator's name in `approvals.jsonl` on a GitHub fork (public?) is affected by the same history problem.

**E6. One person holds every role. MEDIUM**
> "Decides what the agent may do: me … Can pause it: me … The instructor or a TA can ask me to pause"

The same person writes the gate, sets its config, is the only approver, revokes, writes the eval set, and writes the audit. No one else can pause it directly or review changes to `gate_config.json`. The CLAIM_GRAPH and AUDIT are self-audits.

**E7. Moving to real use would bring in data the register says is never present. MEDIUM**
> REGISTER: "My real résumé, contacts, tracker | never in this project"; packet/10: "the decision about my own use"

Real use would bring real résumé data and sensitive immigration/visa status (needed by the ESCALATE logic), plus sharing with an immigration advisor. None of this has a label, a storage rule, a retention period or a deletion method. "Never in this project" is also asserted, not measured.

**E8. "No such code exists" is asserted without evidence. LOW–MEDIUM**
> Action map: "apply, email, message, log in, send a draft | never | no such code exists"

No search or scan is cited. "Send a draft" also implies drafts exist, and drafts appear nowhere else in the register.

**E9. Broken diagram. LOW**
> `C12["C12: UNSUPPORTED"] --> NO RECORD["no record"]`

A node id with a space is invalid Mermaid, so the graph that is meant to show the removed claim will not render.
reviewed by claude -p (fresh session, /tmp, no repo access) on Wed Dec  9 03:54:08 UTC 2026, 2.1.340 (Claude Code)
