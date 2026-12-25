# Deviations from the Method v2 draft

Every place where the study, as run, differs from "Method v2 - draft" (team Drive, CS588 folder).
Each entry: what the draft says, what we do, why, and when it was decided.

- **D1–D6 and O1–O2** concern the pilot (the draft method on manifoldcf and cayenne). Its code, results and
  analyses are on the branch `old-method`; the paths named in those entries refer to that branch.
- **V1–V25** concern methodology v2, the submitted study. Each entry gives its date; V21–V23 were decided after the
  development results were known, and V24–V25 after the test had been run.

## Summary
| # | Topic | Draft | As run | Decided |
|---|---|---|---|---|
| D1 | LLM | Llama 3.1 8B Instruct | Qwen3-8B-AWQ (pinned revision), vLLM 0.35.0 | Team (repo); confirmed 2026-12-15 |
| D2 | LLM questions and facts | Bug type and seriousness; 3 numbers per kind of history (repeat count, most serious 1-3, any unfinished fix / unreported fixes, behavior changes, any workaround or revert) | The repo's 6 yes/no facts (below) | Team (repo); confirmed 2026-12-15 |
| D3 | Hand check | Before the full run, prompt frozen if kappa >= 0.6, revised at most twice | After the full run, as a validation of the frozen prompt | 2026-12-15 |
| D4 | LLM facts in the re-scoring models | Counts / yes-no flags | Sums of the LLM's answer probabilities; yes-counts reported alongside | 2026-12-15 |
| D5 | Comparison for the LLM effect | Model #2 vs model #1 | Also against a control: model #2 with no LLM facts, trained on the same files | 2026-12-15 (addition) |
| D6 | Final test | Freeze everything, then open the newest 3 dates once | **Opened early, before the freeze** (user decision); see below | 2026-12-15 |
| O1 | Selector training target | Per-file "which score was closer to the truth" | Rank-based: change in recall when the file's score is swapped (details open, see below) | Direction decided 2026-12-15 |
| O2 | Re-scoring rule (draft Step 7 scale check) | Chosen files get model #2's score | **Open**: raw / quantile / ratio compared, see below | Pending |

## D1. LLM: Qwen3-8B-AWQ instead of Llama 3.1 8B
- **Draft:** Llama 3.1 8B Instruct + vLLM, temperature 0, fixed format.
- **As run:** Qwen/Qwen3-8B-AWQ at a pinned revision, vLLM 0.35.0, non-thinking mode, greedy decoding,
  JSON structured output, top-20 logprobs, batch-invariant mode. All settings in `02_llm/llm_config.json`.
- **Why:** the LLM step owner's choice in the repo (`02_llm/README.md`, `LLM_RUN.md`); accepted by the team.
  It ran on one 16 GB GPU, and the run is byte-repeatable (checked: 20/20 identical text, token ids and logprobs
  on a second run).
- **Note for the report:** the draft's argument "publicly stated training cutoff (Dec 2023)" was for Llama; the
  limitations section must say what is known about Qwen3's training data, and that it may have seen these
  public Apache projects.

## D2. The LLM questions and the facts built from them
- **Draft:** the LLM labels each past fix's bug type and seriousness and whether the fix was unfinished; Python turns
  that into 3 numbers per kind of history:
  - past bug fixes: same kind of bug keeps coming back (count), most serious bug (1-3), any unfinished fix (yes/no);
  - recent commits: fixes never reported as bugs (count), number of behavior changes, any workaround or revert (yes/no).
- **As run (repo questions, `02_llm/prompts/`, fix_item v2 / commit_message v1):**
  - past bug-fix items: (1) high-risk kind (concurrency, boundary or resource), (2) cause unclear, intermittent or not
    reproduced, (3) fix admitted as partial, temporary or a workaround;
  - recent commit messages: (4) type fix / behavior change / cleanup / unclear, and fact 4 = "fix" with no SmartSHARK
    issue link, (5) admitted workaround, (6) revert (regex `keyword_facts.REVERT`, not the LLM).
  - Per file and date, each fact is summed over the file's items (up to 5 past fixes, up to 10 recent commits):
    `02_llm/llm_facts.py` -> `data/llm/llm_facts.parquet`.
- **Why:** the questions were rewritten in the repo after the draft (chosen from keyword counts of candidate labels on
  the oldest and middle dates, `02_llm/keyword_counts.py`); the team treats the repo questions as authoritative.
- **Consequence:** "most serious (1-3)" and "number of behavior changes" are no longer facts. The behavior-change type is
  still in the answers and could be added later if wanted.

## D3. Hand check after the full run
- **Draft:** two teammates label 20 files (40 in the older steps) before the full run; if kappa >= 0.6 with each other and
  with the LLM the prompt is frozen, otherwise it is revised at most twice. Fallback: if the commit prompt fails twice,
  drop RQ2.
- **As run:** the full LLM run was done first (2026-12-15, prompts frozen as in the repo). The hand check (SQ2) is done
  last, as a measurement of how reliable the frozen prompt is.
- **Why:** team decision (2026-12-15). Re-running the LLM is cheap (~7 min) if the hand check forces a prompt
  change, but any change would have to be reported as a revision.
- **Consequence:** the hand check can no longer silently tune the prompt. If it fails, we report it, and either keep the
  results with that caveat or revise the prompt once, re-run, and report both.

## D4. Probability sums instead of yes-counts in the re-scoring models
- **Draft:** model #2 = LightGBM on the 6 basic facts + 3 LLM numbers (counts and yes/no flags).
- **As run:** the 3 LLM numbers per kind of history are **sums of the LLM's answer probabilities** over the file's items
  (`llm_high_risk_kind_p`, `llm_cause_unclear_p`, `llm_partial_fix_p`; `llm_unlinked_fix_p` = sum of P(type = fix) over
  commits with no issue link, `llm_workaround_p`; revert stays a regex count). The yes-count version is reported
  alongside as a sensitivity check. Code: `03_models/rescore_model.py` (`MAIN = "p"`).
- **Why (middle dates only):** AUC on files with that history, LLM effect = model minus the control of D5
  (fixed run trained on oldest dates / rolling run trained on all earlier dates):

  | | yes-counts | probability sums |
  |---|---|---|
  | manifoldcf, past fixes (899 file-dates, 36 later fixed) | -0.024 / -0.008 | +0.016 / +0.017 |
  | manifoldcf, recent commits (696, 36) | -0.017 / -0.018 | +0.043 / +0.040 |
  | cayenne, past fixes (2,257, 48) | +0.013 / -0.010 | +0.073 / +0.086 |
  | cayenne, recent commits (4,500, 73) | -0.011 / -0.011 | +0.034 / +0.031 |

  The yes-counts never beat the control; the sums help in every case. Adding the item count to the count model does not
  close the gap, so the gain is not just "files with more history". Likely reason: most items are "no", so counts are
  mostly 0, while the probabilities keep how strongly the LLM leaned.
- **Caveats:** few positives (36-73 per row), so each number is uncertain; the two runs overlap and are not independent
  evidence. Much of the sum can come from small probabilities, so the facts are "graded LLM leaning", not "number of
  items the LLM flagged"; the report should describe them that way.
- **Decided:** 2026-12-15, on middle dates, before the freeze (earlier the same day we had planned the yes-counts as main).

## D5. Control model for the LLM effect (addition)
- **Draft:** compare model #2 (with LLM facts) to model #1 (base); "same settings, so any change comes from the LLM's facts".
- **As run:** model #2 is trained only on files that have that kind of history, so it differs from model #1 in the
  training files too. We add a control: the same model with the 6 basic facts only, trained on the same files
  (`rescore_<kind>_ctrl`). The LLM effect is model #2 vs the control.
- **Why:** without it, part of the gain is from the narrower training set. Example, manifoldcf past fixes: base 0.728 AUC,
  control 0.779, counts 0.755. Against the base, the counts looked like a +0.03 gain; against the control they are -0.02.

## O1. Open: selector training target
- **Draft:** for each eligible file on a middle date, "which score was closer to the truth": improvement =
  |base - label| - |re-score - label|; the selector (ridge) learns to predict it.
- **Problem found:** about 97% of files are negatives and model #2 scores are lower on average (base over-predicts on
  files with history: manifoldcf past fixes base 0.074 vs real rate 0.040; cayenne 0.064 vs 0.021). So this
  improvement is mostly a calibration effect: it is positive on average even where the ranking (AUC) gets worse. A
  selector trained on it learns "where the base over-predicts", not "where the LLM helps the ranking".
- **Also affects re-scoring (draft Step 7 scale check):** swapping a re-score into the base ranking lowers the file's
  score partly from the scale difference alone.
- **To decide before the selectors are trained.** Options: a rank-based target (change in the file's rank or in recall
  when its score is swapped), log-loss difference, or recalibrating model #2 to model #1's scale first.

### O1 update (2026-12-15): rank-based target, first results
- **Decided (direction):** the target is rank-based. A file's improvement is the change in the date's recall@20% LOC
  (Eq. 1 ranking) when only that file's base score is replaced by its re-score. The aim: lift later-fixed files that sit
  just below the 20% line above it. Code: `03_models/selector.py` (local branch `selector-rank-target`, uncommitted).
- **Problem:** with one swap at a time and 5-29 later-fixed files per date, almost no file crosses the line. Non-zero
  targets per project and kind: 3-24 out of 696-4,500 eligible files (raw rule: 8,000 files, 2 positive). A ridge
  selector cannot learn from that; the dev results below are close to noise.
- **Denser option tested:** average the change over reading budgets 10%, 11%, ..., 30% (the draft already reports 10%
  and 30%). Non-zero targets (quantile rule): manifoldcf fix 40 (+18), commit 44 (+25); cayenne fix 208 (+90),
  commit 273 (+119). Same meaning (crossing the reading line), but around the 20% line rather than exactly on it.

## O2. Open: re-scoring rule (how a re-score replaces the base score)
- **Draft Step 7:** chosen files get model #2's score; model #2 must be on a similar scale to model #1; the rule is
  chosen on the middle dates and frozen before the test.
- **Problem:** raw re-scores are lower than base scores on eligible files (see O1), so a swap almost only pushes files down.
- **Rules compared** (`selector.new_scores`):
  - raw: the re-score as is;
  - quantile: among the date's eligible files, the file gets the base score found at its re-score rank (the LLM re-orders
    the eligible files; the base scale is kept exactly);
  - ratio: base x re-score / control (only the LLM facts' relative effect moves the score).
- **Mean recall@20% LOC on middle dates** (selectors leave-one-date-out; budget 10% of files; single-line target):

  | | none | A fix | B fix | A commit | B commit | C |
  |---|---|---|---|---|---|---|
  | manifoldcf raw | 0.264 | 0.158 | 0.264 | 0.219 | 0.252 | 0.280 |
  | manifoldcf quantile | 0.264 | 0.175 | 0.247 | 0.252 | 0.297 | 0.280 |
  | manifoldcf ratio | 0.264 | 0.219 | 0.236 | 0.269 | 0.280 | 0.236 |
  | cayenne raw | 0.259 | 0.226 | 0.247 | 0.294 | 0.229 | 0.253 |
  | cayenne quantile | 0.259 | 0.301 | 0.247 | 0.294 | 0.287 | 0.287 |
  | cayenne ratio | 0.259 | 0.257 | 0.247 | 0.270 | 0.222 | 0.259 |

  ("none" here uses the rolling base model, so it differs from the fixed base evaluation.) Few positives per date: these
  differences are within noise. Quantile is the only rule that keeps the base scale by construction.

## D6. Final test opened early (2026-12-15)
- **Draft:** freeze models, prompts and rules, then open the newest 3 dates once.
- **As run:** opened on 2026-12-15 at the user's request, **before** the open decisions (O1 target, O2 swap rule,
  more training dates) were settled. Any change made after this point was made with the test results known and
  must be reported as such. Code: `04_eval/final_labels.py`, `04_eval/final_test.py`.
- **Labels:** rebuilt from the exported tables with the rule of `01_data/build_snapshots.py`, but with SmartSHARK's
  rename records only: the git repos (git-detected renames) are not on this machine. On the oldest and middle dates,
  where the stored labels are known, the rebuild agrees on 99.99% (manifoldcf) and 99.97% (cayenne) of rows; it misses
  1 of 297 and 6 of 365 positives.
- **cayenne 2017-01-01 is unusual:** 350 of 1,899 files are positive (18%, vs 1-3% elsewhere). Three large commits that
  SmartSHARK marks as validated bug fixes touch 198, 119 and 65 files (the first is "Global Modeler update and bug
  fixing", a tangled commit). The label rule is kept as is; results are also shown without this date.
- **Setup:** base and re-scoring models trained on all oldest + middle dates; selectors as fit on the middle dates;
  budget 10% of files (57-200 calls per date); all three swap rules; placebo = C with LLM facts shuffled between files
  (20 shuffles); 95% paired bootstrap over files within dates (1,000 repeats).
- **Pooled recall at 20% LOC over the 3 test dates:**

  | Project, rule | positives | none | random | A | near line | B | C | placebo |
  |---|---|---|---|---|---|---|---|---|
  | manifoldcf, raw | 38 | 0.263 | 0.171 | 0.158 | 0.158 | 0.158 | 0.237 | 0.287 |
  | manifoldcf, quantile | 38 | 0.263 | 0.171 | 0.158 | 0.158 | 0.158 | 0.237 | 0.288 |
  | manifoldcf, ratio | 38 | 0.263 | 0.299 | 0.289 | 0.289 | 0.316 | 0.316 | 0.311 |
  | cayenne, raw | 422 | 0.206 | 0.198 | 0.204 | 0.204 | 0.204 | 0.209 | 0.204 |
  | cayenne, quantile | 422 | 0.206 | 0.200 | 0.204 | 0.201 | 0.206 | 0.201 | 0.196 |
  | cayenne, ratio | 422 | 0.206 | 0.196 | 0.190 | 0.197 | 0.206 | 0.201 | 0.203 |
  | cayenne without 2017-01-01, quantile | 72 | 0.208 | 0.217 | 0.250 | 0.250 | 0.208 | 0.222 | 0.229 |

- **Main comparison C - A (95% interval):** manifoldcf quantile +0.079 [-0.033, +0.156]; cayenne quantile -0.002
  [-0.027, +0.030]. **C - placebo:** manifoldcf quantile -0.051 [-0.094, +0.049]; cayenne quantile +0.005 [-0.008, +0.017].
  All intervals include 0 (`outputs/04_eval/final_test_differences.csv` has every rule and comparison).
- **Reading against the draft's win rule** (C beats A and the placebo by >= 2 points, interval above 0): **not met** in
  either project under any rule. On manifoldcf C beats A by about 8 points but the placebo does as well or better, which
  is the draft's outcome 3 ("not the LLM's reading"); re-scoring with recent-commit history (A, B) lowers recall there
  below no LLM at all. On cayenne all methods are within 1 point of each other.

## Methodology v2 (decided 2026-12-18 to 2026-12-19, after the pilot test was opened)
All of the changes below were decided **after** the pilot test (manifoldcf, cayenne) was opened on 2026-12-15 (D6). This is why the test moves to the 12 hand-labelled projects, whose newest dates are still closed. V1–V23 were decided on development dates only, before the test was opened; V24 and V25 were decided after the test had been run.

The full list, with the old and new method and the reason for each, is in `IMPLEMENTED_METHODOLOGY.md`. The evidence is in `analysis_2026-12-16/IMPLEMENTATION_PLAN.md` on the branch `old-method`.

| # | Draft / pilot | Methodology v2 | Change |
|---|---|---|---|
| V1 | Test: newest 3 dates of manifoldcf and cayenne | Newest 3 dates of the 12 method projects; the pilot is reported separately | M1 |
| V2 | Label `label` | `label_clean` (primary), `label` (sensitivity) | M2 |
| V3 | One split, pooled recall, file bootstrap, smaller-file tie-break | Rolling over middle dates, mean over project-dates, commit-level bootstrap, random tie-break | M3 |
| V4 | Baselines: random, placebo | 7 simple rankings on every date | M4 |
| V5 | Win rule 2 points; C vs A and placebo; 3 rules × 6 comparisons | Win rule from a power simulation; one primary comparison in `PROTOCOL.md`, frozen before the test | M5 |
| V6 | LightGBM 200 trees, 31 leaves; Equation 1 | Candidates chosen on dev dates (small LightGBM with early stopping, logistic regression, percentiles); score per line, Equation 1 and classify-before-sort compared | M6, M7 |
| V8 | Facts are sums of probabilities (**D4 withdrawn**) | any/share per file; values below 0.001 set to 0; sums as a sensitivity check only | M10 |
| V9 | Answer before evidence; pilot keys masked | Evidence first (`fix_item` v3, `commit_message` v2); keys of all 12 projects masked | M11 |
| V10 | Re-scoring models + swap rules (**O2 withdrawn**) | One model on all files; LLM facts are extra columns | M12 |
| V11 | Control model; placebo not retrained (D5) | Counts, random columns, non-LLM version, rounded facts, retrained shuffles | M13 |
| V12 | Ridge selectors A/B/C, 10% of files (**O1 withdrawn**) | 2026-12-18: paused. **2026-12-19:** budget curves at 5, 10, 20, 50 and 100% of files; the files with the highest base score against random files; one LLM run, answers of unpicked files hidden; no learned picking | M14 |
| V13 | Hand check after the full run (D3) | Back to the draft's order: hand check before the full run, for the new prompt versions | M11 |
| V15 | LLM: Qwen3-8B-AWQ on our GPU (D1) | Unchanged as the study's model. **2026-12-19:** a hosted backend (`02_llm/run_openrouter.py`, Qwen3.5-9B on OpenRouter) exists for machines without a GPU. If the final run uses it, that is a deviation and is reported with its run id. **Decided 2026-12-19:** the study's answers come from Qwen3-8B (the pinned model); the hosted answers are provisional only | – |
| V16 | Phase 3 rule (M6): among the pairs as good as the best, take the simplest; on the 12 projects that is logistic regression + per line (0.231) | **2026-12-19:** the group chose small LightGBM + Equation 1, the best pair on the dev dates (recall at 20% 0.287, `label_clean`). Why: 10 of the 12 pairs counted as "as good", so the rule came down to "take the simplest"; logistic regression + per line was in that set only because its results vary more from date to date (logistic regression + Equation 1, at 0.236, was not); small/eq1 also has a much higher AP (0.184 against 0.043) and reads about 19 files at 20% of lines instead of about 126. Its lead is not clear (+0.056, interval −0.014 to +0.126, Wilcoxon p 0.10; it is behind on ant-ivy, commons-math and commons-net). Decided on Phase 3 results; the history arm had already been run with the rule's pick, on provisional hosted answers (it failed). Neither base beats past fixes (0.314), so the `llm` row must also beat past fixes. `select_base.py` writes both picks (`rule_choice`, `choice`) | M6 |
| V17 | (V13) Hand check before the full run | **2026-12-20** We ran Qwen3-8B on the full history input set before completing the two-reviewer check. Human validation is pending. We retained the existing prompts and marked this run provisional. | M11 |
| V18 | Compact JSON output (`disable_any_whitespace` in `llm_config.json`) | **2026-12-20** The run requested compact JSON. The verification report found extra spacing in 14,478 of 14,487 distinct responses. All responses parsed. The effect on answer content is unknown. We retained this run. | – |
| V19 | Phase 5 rows (M13) | **2026-12-20** After the [evidence audit](release_2026-12-20/README.md) and before downstream evaluation of Qwen3-8B, we planned an exploratory comparison omitting `llm_cause_unclear_any` and `llm_cause_unclear_share`. Of 439 affirmative answers, 33 quoted wording present in the prompt and absent from the input. The primary comparison remains unchanged. | M13 |
| V20 | Budget curves: top against random (V12, M14) | **2026-12-20** Added a third strategy, boundary: Qwen reads the files nearest the 20% inspection cutoff of the base ranking. Its main comparisons, at the 5% budget on `label_clean`, are boundary minus top, then boundary minus random. The plan was saved at 22:17 Istanbul time, before any downstream Qwen3-8B result. Top against random is unchanged. Results: `release_2026-12-20/development_results.md`. | M14 |
| V21 | (V5) Win rule from the power simulation: the smallest difference with power ≥ 0.8, never smaller | **2026-12-21** The win rule is set to 0.02 (2 percentage points of recall, the draft's value), not derived from the simulation. Set after the development results were known and before the test was opened. A win still needs the lower end of the 95% interval above 0. `power.py` was also corrected: the simulated new method now loses files as well as gaining them (the 2026-12-19 version overstated power). | M5 |
| V22 | Test rules in PROTOCOL.md section 3 (M5, M13) | **2026-12-21** Set after the development results and before the test was opened: claiming that the LLM helps in practice also needs `llm` to beat past fixes; 100 test shuffles instead of 20 (with 20, one shuffle reaching `llm` already fails the 5% rule); the wording of each outcome; the test runs despite the Phase 5 FAIL, once, with every start logged; a kappa below 0.6 is reported as a limitation and the LLM answers are kept; the boundary strategy (V20) and the comparison without `cause_unclear` (V19) stay development-only. | M5, M13 |
| V23 | PROTOCOL.md, frozen and committed before the test; the test code refuses to run until then (V5, M5) | **2026-12-21** Removed, before the test was opened: PROTOCOL.md, `protocol.py` and the freeze check. The settings moved unchanged to `study_settings.py`. The test was therefore not frozen in advance. The rules in V22 still say how the result is read, but a repeated run is now logged and warned about, not refused. | M5 |
| V24 | Two research questions: does the LLM's reading of file history help, and which files should it read under a budget | **2026-12-24** Restated as three: RQ1, can LightGBM beat simple rules? RQ2, does reading file history help? RQ3, how many files should Qwen read? Restated after the test had been run. No analysis, setting or win rule changed: RQ1 is the comparison with the 7 simple rankings that every result table already holds (M4), and RQ2 and RQ3 are the former two questions. | M4, M13, M14 |
| V25 | (V1) The pilot is reported separately in the test | **2026-12-24** The pilot (manifoldcf, cayenne) is not reported with the test: `evaluate_final.py` covers the 12 method projects only. The pilot method, its test (opened early, D6) and its analyses are kept on the branch `old-method`. Decided after the test had been run. | M1 |
| V26 | (V15, V17) Qwen3-8B-AWQ through vLLM 0.35.0 on Linux | **2026-12-22** The 20 December answers were not available on the machine that ran the test, so Qwen3-8B was rerun locally on Windows (RTX 5070, 12 GB), where vLLM does not run. Engine: llama.cpp `llama-server` b13628 (CUDA 13.5). Model: the official `Qwen/Qwen3-8B-GGUF` Q4_K_M at revision `7c41481f`, SHA-256 checked. Same inputs (14,491, rebuilt from the 12-project export), prompts, schemas, greedy decoding, top-20 logprobs and thinking off, through `02_llm/run_openrouter.py --config 02_llm/llm_config_local.json`. Different engine and 4-bit format from the pinned run, so the answers can differ from the 20 December ones: on the development dates `llm` scores 0.286 with them, against 0.285 with the vLLM answers. The test labels were opened on 2026-12-22 (`build_snapshots.py --open-test`); the rebuilt development rows are identical to the earlier snapshot files. The test used these answers and `study_settings.py` unchanged (`release_2026-12-22/`). | M11 |

V7 and V14 are not listed: they introduced a second LLM arm and withdrew it before it was run. The study's only LLM arm reads file history, as in the draft.
