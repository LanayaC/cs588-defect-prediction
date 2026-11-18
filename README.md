# CS588 - Budget-Aware File-Level Defect Prediction

CS588 course project, Bilkent University (Fall 2026).

We predict which production Java files will receive a validated bug fix in the
next 6 months. A LightGBM model scores every file; then, under a fixed budget,
an LLM reads the history of only 10% of files and turns it into extra features.
We test whether this improves recall at 20% of lines of code.

## Status
Setting up. Data download in progress. No results yet.

## Folders
| Folder | What it is for |
|---|---|
| `01_data/` | Export SmartSHARK data, build snapshots, labels and basic facts |
| `02_llm/` | Prompts and scripts for the LLM history features |
| `03_models/` | Base model, 2 selectors, 2 re-scoring models |
| `04_eval/` | Methods A/B/C, baselines, placebo, recall at 20% LOC |
| `hand_labels/` | The 20-file manual check of LLM answers |

## Reproducing the study (planned)
1. **Data source:** SmartSHARK 2.2, small version
   (https://doi.org/10.25625/MLODEH, release page:
   https://smartshark.github.io/dbreleases/). Needs MongoDB 4.4.
   We use the 2 manually validated projects with the most validated bug fixes.
2. **Data prep** (`01_data/`): export to CSV, build snapshots and labels.
3. **Base model + selectors** (`03_models/`).
4. **LLM features** (`02_llm/`): Qwen3-8B-AWQ on vLLM, non-thinking mode,
   temperature 0. Needs an NVIDIA GPU.
5. **Re-scoring + evaluation** (`03_models/`, `04_eval/`).

Exact commands, package versions and random seeds will be added here as each
script is written.

## Where things run
- **Data + models:** the lab's Linux server (CPU only)
- **LLM:** a separate machine with an NVIDIA GPU (not decided yet)
- **Teammates without server access:** code from GitHub, data CSVs from a
  dated zip on the team Google Drive

## Team rules
- Work on your own branch; merge into `main` when your part runs.
- Never commit data (CSVs, databases, model files, LLM outputs).
- The Data owner posts the CSV column names early, so others can start
  on a small fake table.
