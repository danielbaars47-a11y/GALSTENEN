# AGENTS instructions for GALSTENEN

Scope: entire repository.

## Purpose
This repo supports collaborative clinical + multiomics analysis planning and implementation for GALSTENEN.

## Language and tooling
- Use **R** as the default implementation language for analyses.
- Prefer reusable code in `R/` and pipeline scripts in `scripts/`.

## Conventions
- Keep protocol decisions synchronized with `GALSTENEN_research_outline.md`.
- Keep computational-method decisions synchronized with `docs/analysis_methods_R.md`.
- Do not commit personal health information or identifiable patient-level data.
- Use clear, descriptive filenames with dates when versioning protocol/spec docs.
- Keep notebooks exploratory; promote stable logic to scripts/functions.
- Prefer small, reviewable PRs.

## Folder intent
- `data/raw/` immutable source extracts (gitignored when needed)
- `data/interim/` cleaned but not final datasets
- `data/processed/` analysis-ready datasets
- `results/` reproducible outputs only
- `metadata/` variable definitions and cohort derivations
- `R/` shared R functions
- `scripts/` stage-based R pipelines

## PR expectations
Include:
1. What changed
2. Why it changed
3. Any data assumptions or cohort-definition impacts
