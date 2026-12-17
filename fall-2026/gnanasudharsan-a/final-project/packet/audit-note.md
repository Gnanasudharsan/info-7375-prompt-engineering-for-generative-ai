# Audit note

## 1. Predictions, written by me before the review (2026-12-16)
1. **Evaluation limitation:** I expect the reviewer to question whether 12/12 on both datasets demonstrates general reliability. The datasets are small, use synthetic documents, and the held-out questions were exposed to the AI assistant helping with development.
2. **Verifier limitation:** I expect the reviewer to identify that checking whether a quote exists in a document does not prove that it supports the entire claim. Claim [3] during my controlled failure recovery demonstrated this limitation.
3. **Process limitation:** I expect the reviewer to question my initial empty held-out seal and the independence of the question-writing process. Although the seal was corrected before tuning, I wrote both question sets myself and then showed the held-out set to the Claude chat helping me, which limits the strength of the evaluation.

*Correction made before committing: my first draft of prediction 3 wrongly said the questions were drafted with ChatGPT. I wrote all 24 myself.*

## 2. Review
(added after the review runs)
