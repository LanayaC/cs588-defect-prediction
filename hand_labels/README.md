# hand_labels: hand check of the LLM answers (Phase 4b step 2, M11)

**Status: done 2026-12-22**, after the full LLM run (V17), against the local Qwen3-8B answers (V26).

## The check
- **Sample:** 160 items from the 12 projects' oldest dates: 140 commit messages and 20 fix items.
- **Reviewers:** A and B answered the prompts' questions independently, without seeing Qwen's answers. They labelled
  the files `CS588_Reviewer_A_labeled.xlsx` and `CS588_Reviewer_B_labeled.xlsx`, which are kept outside the
  repository.
- **Extraction:** their answers were copied to `reviewer_A.csv` and `reviewer_B.csv`: input_id, kind, answers. One
  of B's ids had a trailing space; `agreement.py` strips it.
- **Script:** `agreement.py` computes Cohen's kappa with a 95% bootstrap interval (2,000 resamples, seed 42) and
  the raw agreement, for A–B, A–Qwen and B–Qwen. Its output is `agreement.csv`.
- **Rule (RUNNING.md, Phase 4b step 2):** kappa ≥ 0.6.

## Results

| Question | Items | A–B kappa (95%) | A–Qwen | B–Qwen | A–B raw agreement |
|---|---:|---|---|---|---:|
| `type` (commits) | 140 | **0.61** (0.51, 0.71) | 0.70 (0.60, 0.79) | 0.72 (0.62, 0.81) | 74% |
| `high_risk_kind` | 20 | 0.77 (0.00, 1.00) | 0.48 | 0.62 | 95% |
| `cause_unclear` | 20 | 0.00 | 0.00 | 0.46 | 95% |
| `partial_fix` | 20 | 0.23 (−0.17, 0.74) | 0.86 | 0.17 | 80% |

Answer counts:

| Question | A | B | Qwen |
|---|---|---|---|
| `type` | 51 behaviour change, 51 cleanup, 36 fix, 2 unclear | 64 behaviour change, 36 fix, 32 cleanup, 8 unclear | 66 behaviour change, 37 fix, 37 cleanup |
| `high_risk_kind` | 3 yes of 20 | 2 yes of 20 | 4 yes of 20 |
| `cause_unclear` | 0 yes of 20 | 1 yes of 20 | 3 yes of 20 |
| `partial_fix` | 4 yes of 20 | 2 yes of 20 | 5 yes of 20 |

## Reading
- **Commit type** (140 items, used for the `llm_type_share_*` facts): it meets the rule, just. The two reviewers
  agree at kappa 0.61, and the lower end of the interval is 0.51. Qwen agrees with each reviewer at least as well
  as they agree with each other (0.70 and 0.72). Most disagreements are between cleanup and behaviour change.
- **Fix questions** (20 items): too few items, and "yes" is rare, so kappa says little.
  - `high_risk_kind`: A–B 0.77, but the interval runs from 0.00 to 1.00.
  - `cause_unclear`: kappa is 0 because A answered "no" to all 20. The two reviewers still give the same answer on
    19 of the 20 items. Qwen says "yes" 3 times, A never and B once.
  - `partial_fix`: the reviewers agree poorly (0.23) and fail the rule. Qwen agrees with A (0.86) but not with B
    (0.17).
- **What this means for the results:** the commit-type facts are about as reliable as a person's labels. The
  fix-item facts cannot be validated with 20 items, and `partial_fix` fails the rule. RUNNING.md says a failed prompt
  is revised at most twice and both versions are reported. That was not possible here, because the full run and
  the test came first: report it as a limitation.
