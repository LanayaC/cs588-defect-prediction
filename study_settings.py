"""The study's settings, read by the runners in 04_eval/ (moved here from PROTOCOL.md on 2026-12-21, V23).

A value of "TBD" counts as not decided. settings() returns a copy, all values as strings.
"""
SETTINGS = {
    "label": "label_clean",          # primary label (M2)
    "secondary_label": "label",      # the looser draft label, a sensitivity check (M2)
    "projects": "method",            # the 12 method projects in 01_data/eda/common.py METHOD_PROJECTS (M1)
    "base_learner": "small",         # small LightGBM; chosen by the group 2026-12-19 (V16)
    "ranking": "eq1",                # Equation 1 (V16)
    "training": "per_project",       # each project's models are trained on that project's own dev dates only
    "main_arm": "history",           # the only LLM arm of this study (M9)
    "win_rule_recall": "0.02",       # 2 percentage points of recall (V21)
    "test_shuffles": "100",          # retrained shuffles of the LLM facts on the test dates (V22)
    "budgets": "5, 10, 20, 50, 100", # % of production files whose LLM answers are used (M14; secondary)
    "budget_draws": "20",            # random picks per date and budget
}


def settings() -> dict:
    return dict(SETTINGS)
