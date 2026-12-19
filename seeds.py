"""Every random seed in the study, in one place.

Our scripts import their seed from here. The EDA scripts in 01_data/eda/ keep their own
literal seeds; test_repro.py checks that those literals equal the values below.
"""
LIGHTGBM = 42           # 03_models/base_model.py: LightGBM random_state (deterministic=True)
RANDOM_BASELINE = 42    # 04_eval/evaluate_base.py: random reading order, 20 repeats
BOOTSTRAP = 42          # 04_eval/stats.py: commit-level bootstrap intervals (methodology-v2)
POWER = 42              # 04_eval/power.py: simulated test sets
CONTROLS = 42           # 04_eval/arm_controls.py and evaluate_final.py: random columns and shuffles
BUDGET = 42             # 04_eval/budget.py: random picking of the files the LLM reads (20 draws per date)
C2_SAMPLE = 42          # 01_data/eda/06_manual_inputs.py: the frozen 160-item hand-label sample
EDA_RANDOM = 42         # 01_data/eda/03_snapshot_eda.py: random baseline and simulated bootstrap
LINEAGE_SAMPLE = 7      # 01_data/eda/04_lineage_check.py: files sampled for the git --follow check
KEYWORD_EXAMPLES = 42   # 02_llm/keyword_counts.py: printed and saved keyword examples
VLLM = 0                # 02_llm/run_qwen.py: vLLM engine seed (decoding is greedy, temperature 0)
