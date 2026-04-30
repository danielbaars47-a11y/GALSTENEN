# GALSTENEN analysis methods (R)

This document locks the current preferred analysis stack and mirrors team instructions.

## Clinical baseline/descriptive statistics
- Continuous normally distributed variables: unpaired t-test.
- Categorical and nonparametric data: Fisher exact test.
- Normally distributed data: mean ± SD or proportions.
- Nonparametric data: median (IQR).
- Two-sided significance threshold: P < 0.05.
- R version target: **R 4.4.1**.

## Multi-omics processing (reference workflow)

### Transcriptomics (bulk RNA-seq)
- Tissues: liver, subcutaneous fat, visceral fat.
- Reads trimmed/cropped with trimmomatic v0.38.
- High-quality reads mapped to GRCh38 with kallisto v0.46.0 using:
  - `--bias`
  - `-b 100`
  - `--rf-stranded`

### Microbiome metagenomics
- Reads trimmed/quality filtered with fastp v0.23.2 using `--detect_adapter_for_pe`.
- Community composition estimated with Kraken2 v2.1.2.
- Kraken2 index: PlusPF-16 (version 20230605), including RefSeq Archaea, Bacteria, Viruses, Plasmid, Human, Protozoa, and Fungi.
- Ecological metrics in R with:
  - vegan v2.6-6
  - phyloseq v1.48.0
- Differential abundance in R with:
  - DESeq2 v1.44.0
  - Benjamini-Hochberg multiple-testing adjustment

### Metabolomics
- Metabolite concentrations analyzed per sub-pathway.

## Notes
- These are the default methods unless superseded by a protocol amendment.
- Sensitivity analyses should be documented in `docs/decisions.md` before execution.
