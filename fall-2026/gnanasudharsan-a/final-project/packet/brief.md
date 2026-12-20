# Brief — DecisionTrace

> Drafted by Claude (claude.ai chat, 2026-12-10) from my plan. Decisions mine, 2026-12-14.
> The approver, expiry, review minimum, question count and the F1 prediction are my decisions. Claude typed the defaults I accepted.

## The need
A team's decisions get scattered across meeting notes, tickets and emails. The hard question is not "what did we decide?" It is **"why did we decide it, and where does it stand now?"** Decisions get reversed, migrations stay half finished, and a fluent summary can describe unfinished work as done.

Evidence that the need is real (my October test, [`../../final-project-film/evidence/alternatives-test/`](https://github.com/Gnanasudharsan/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/gnanasudharsan-a/final-project-film/evidence/alternatives-test/README.md)): on six synthetic documents, NotebookLM's summary described an In Progress migration with no sign it was unfinished, and ChatGPT tied the status to an unrelated document's date. Neither flagged either problem.

## What DecisionTrace does
Given a question, an agent loop investigates a fixed corpus with read-only tools, drafts an answer in which every claim carries a quote, and hands the answer to a verifier written in plain Python. Only a verified answer becomes a **proposal**. A proposal is written to the team's **decision register** only after I approve exactly what I was shown (see [gates.md](gates.md)).

## Owner, affected people, authority
- **Builder, owner and only approver:** me (Gnanasudharsan Ashokumar).
- **The "team" is fictional:** Northwind Logistics. Every person in the corpus is invented. **No real stakeholder exists, so no consent was obtained or needed.** I'm not claiming any.
- **Who would be affected in a real deployment:** the people named in the documents (a register entry says who approved what), and anyone who later relies on the register. That is why the register is meant to be append-only: the code only appends and refuses duplicates, but the file itself can be edited by any local process, and correction by a retraction entry is planned, not built (audit R15).

## Success, as an observable state
For one run:
1. The run ends in `verified`, `abstained`, `budget_exhausted` or `stopped`, and the ledger records every step.
2. If `verified`: every quote appears word for word in its cited document, every claim date matches the cited document's date, and `work_status` equals the ticket's own `Status:` line.
3. A register entry exists **only** if I approved that proposal's fingerprint, the approval had not expired, and no cited document or config file changed in between.

For the evaluation: held-out counts reported as *k of n* for status accuracy, citation validity and correct abstention (plan in [plan.md](plan.md)).

**Unacceptable results:** any register write without a matching approval, any `verified` answer with an overstated status, or any answer to an unanswerable question.

## Non-purposes
- It does not judge people's performance or assign blame.
- It does not read real Slack, Jira, email or drives. It has no connectors and no network tool.
- It does not send, post or delete anything.
- It does not make decisions. It records decisions people already made, after a person checks the record.
- It is not a legal or compliance record.

## When it would be inappropriate
- The documents contain real personal data.
- Tickets are not the source of truth for work status. The independent status check assumes they are (see [pre-mortem.md](pre-mortem.md), F10).
- No person is available to review proposals.
- Someone wants to use it to settle a dispute about who said what.

## What changed since October
- **October pitch:** a question-answering tool with retrieve → answer → verify → retry.
- **Now:** an agent with a tool permission policy, a budget, persistent state, a STOP switch, and a human gate guarding the one write the system can make.
- **Update 1:** I did not submit Update 1. This packet grows directly from the October pitch.
