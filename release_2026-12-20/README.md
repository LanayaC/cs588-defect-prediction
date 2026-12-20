# Release 2026-12-20: Qwen3-8B history inference and evidence audit

20 December 2026 · 12 projects · Provisional

We ran the history prompts on the full input set before the two-reviewer agreement check. This departs from V13 and is recorded as V17 in `deviations_from_draft.md`. Human validation is pending, so every result here is provisional. The open-report arm (M8) was excluded. At this checkpoint we had not evaluated the new features against development outcomes or opened final test labels.

## Inference

We used `Qwen/Qwen3-8B-AWQ` (revision `4da05a8edb55c6046cce958586c33b61da07bb79`), vLLM 0.35.0, commit_message v2 and fix_item v3. The reference implementation is [4d26308](https://github.com/LanayaC/cs588-defect-prediction/tree/4d26308c4663a6b36e1feda69a7a5f7c7ab4f348/02_llm). The provisional run used a separate launcher on one NVIDIA L40S.

All 14,491 input IDs (12,465 commits and 2,026 fixes) had complete, valid JSON responses. Four additional IDs shared rendered requests after truncation, giving 14,487 distinct request keys. All 160 review items reproduced their earlier answers, probabilities and quotes. This checks repeatability. Classification accuracy remains unverified.

### Run verification

- **Compact JSON (V18).** The configuration requested compact JSON with `disable_any_whitespace`. The verification report found extra spacing in 14,478 of 14,487 distinct responses. All responses parsed. The effect on answer content is unknown.
- **Runtime settings.** The configuration requested `raw_logprobs`, but the log did not confirm this setting. Log evidence for batch invariance was indirect.

The team keeps the answers, raw responses and run records in a private backup.

## Evidence audit

We checked the quotes automatically. Human review is pending.

A quote counted as unmatched if it was non-empty and could not be found in the input after whitespace normalization. The denominator for each rate is the number of non-empty quotes for that field.

| Field | Non-empty quotes | Unmatched | Rate |
|---|---:|---:|---:|
| type | 12,368 | 78 | 0.6% |
| high_risk_kind | 1,522 | 126 | 8.3% |
| partial_fix | 527 | 72 | 13.7% |
| cause_unclear | 484 | 119 | 24.6% |

Of the 395 mismatches, 204 differed only in formatting, 43 joined separate passages, 37 matched prompt wording absent from the input, and 111 remained unresolved.

For `cause_unclear`, 100 of 439 affirmative answers had unmatched quotes and two had empty quotes. Of the 100, 33 repeated prompt wording absent from the input. Of those 33, 28 had a model probability of at least 0.90. Quote mismatches alone do not establish that the corresponding answers were incorrect.

## Feature sensitivity and next comparison

The features use answer probabilities. The quotes serve as an audit trail. In a sensitivity check on the oldest and middle dates, we set the 33 flagged affirmative probabilities to zero together in memory. This changed features for 1,001 file-date observations across eight projects, 7.5% of those with a past fix. The maximum probability feature decreased by more than 0.5 for 750 observations. Three inputs reached 817 of the 1,001 observations. We used the zeros only for this sensitivity check and retained the original probabilities for the primary experiment.

After this audit and before seeing any downstream Qwen3-8B results, we recorded an exploratory comparison (V19) dropping only `llm_cause_unclear_any` and `llm_cause_unclear_share`. We will compare it with the full history model on the same rolling development folds using small LightGBM, Equation 1 and recall at 20% of lines of code. The primary comparison remains the full history model against the base model.
