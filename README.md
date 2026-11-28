# DSA Course Project

> **One-line hook:** _TODO — the single most interesting finding, in one sentence._

## 🎯 Question & Hypothesis
- **Question:** _TODO_
- **Hypothesis:** _TODO_
- **Why it's novel:** _TODO — what makes this different from the other projects in class?_

## 📦 Data
- **Source:** Personal data — _TODO: which export/record, how and when it was collected._
- **Period covered:** _TODO_
- **Size:** _TODO rows / files_
- **Privacy:** Raw exports are kept out of the repo (`data/raw/` is git-ignored). Only anonymized / aggregated data is committed to `data/processed/`.

## 🛠️ Methods
_TODO — cleaning steps, features, statistical tests / models used, and why._

## 📊 Key Findings
1. _TODO_
2. _TODO_
3. _TODO_

## 🎤 Presentation
_TODO — link to a PDF in `presentation/` (renders on GitHub) or a video / website link._

## 🗂️ Repository Structure
```
├── data/
│   ├── raw/          # original personal exports (NOT committed)
│   └── processed/    # cleaned, anonymized data
├── notebooks/        # exploration & analysis notebooks
├── src/              # reusable Python code
├── reports/figures/  # generated charts
└── presentation/     # slides as PDF, links to video/site
```

## ▶️ Reproduce
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook
```
