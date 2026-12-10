# GALLSTONEY figure and table atlas

`build_atlas.py` builds one offline HTML report from the corrected combined BARIA and DIABAR release. The atlas follows the six main figures and two main tables in the 9 December 2026 manuscript. It also presents the associated supplement and the tissue-specific, clinical and matched liver–plasma results.

## Build and open

Run from the directory containing `build_atlas.py` and its companion scripts. Set `PROJECT_ROOT` to a local copy of the GALLSTONEY results archive with the versioned folders listed below. `OUTPUT_HTML` is the destination file on your computer.

```sh
PROJECT_ROOT=../GALLSTONEY
OUTPUT_HTML=./gallstoney-atlas.html
python3 build_atlas.py --project-root "$PROJECT_ROOT" --output "$OUTPUT_HTML"
```

The build uses Python 3.11 or later with `pypdf`, `pypdfium2` and `Pillow`, and `Rscript` with `data.table`, `ggplot2` (3.5 or later), `ragg`, `svglite` and `readxl`. `Rscript` must be on the executable search path, and the R packages must be available to a `--vanilla` session. Use the same runtime and fonts for matching plot typography. Keep the companion scripts and HTML template together.

Open the resulting file directly in a modern desktop browser with `DecompressionStream` support. The file embeds the figures and compressed CSV tables. Search, table paging and CSV downloads run locally with JavaScript enabled. Opening the finished report requires only the HTML file.

The DIABAR ultrasound tally reads the 24 March 2026 CASTOR workbook and the combined cohort freeze locally. The default workbook path is `../Data/raw/DIABAR CASTOR export 24-03-26.xlsx` relative to the project root. To use the same workbook at a different location, append `--diabar-workbook "$DIABAR_WORKBOOK"` to the build command. Only aggregate scan and result counts enter the HTML.

## Local release inputs

Preserve these paths relative to `PROJECT_ROOT`.

| Local source | Content used |
|---|---|
| `analysis_2026-11-02_combined_cohorts/internal/frozen_all_metadata.rds` | Protected participant-level freeze used to cross-check the DIABAR ultrasound tally locally |
| `analysis_2026-11-30_combined_adjusted/` | Canonical adjusted result tables, diagnostics, publication artwork and manuscript evidence table |
| `publication_2026-12-08_nature_figure_gallery/` | Reviewed figure artwork and aggregate data for cohort overlap, RNA, plasma and faecal displays |
| `docs/manuscript/revision_2026-12-08_combined/` | `GALLSTONEY_manuscript_2026-12-09_combined_v3.docx` and `GALLSTONEY_supplementary_material_2026-12-08.pdf` |
| `publication_2026-11-30_rna_composites_v3/` | RNA annotation, over-representation and leading-edge tables |
| `publication_2026-12-01_harmonized_rna_figures/`, `publication_2026-12-01_liver_go_transporters/` and `publication_2026-12-01_pathway_figures/` | Additional pathway and transporter artwork, sensitivity estimates and supplementary figure data |

Page 8 of `GALLSTONEY_supplementary_material_2026-12-08.pdf` supplies the full Table S1, including RNA and plasma pathway comparisons, the procedure sensitivity and the bootstrap counts for the matched analysis.

The script repository supplies the renderer. The original result files and manuscript artwork belong to the separate GALLSTONEY archive. Keep the release inputs, generated HTML and intermediate tables in the approved research workspace.

## What the scripts reproduce

`plot_jejunum.R` draws the jejunal gene effects and KEGG results. `plot_clinical_plasma.R` draws clinical visit contrasts, matched liver–plasma correlations and the provider-annotated primary and secondary bile acid features. The two scripts read archived model estimates and confidence intervals. `tables.py` splits the aggregate tables for browsing and checks that exported row counts match the inputs. The build reuses the saved multiple-testing corrections. RNA inference uses `adj_p_value_revision`, with one gene-testing family for liver and a pooled family for the three secondary tissues. Bile acid q values use the full plasma feature family.

The repository's earlier research outline describes a BARIA-focused proposal. The completed analysis pooled eligible BARIA and DIABAR participants using cohort-qualified identifiers. Strict controls required negative one- and two-year ultrasounds and no qualifying case event. Cases could qualify by a positive follow-up ultrasound or a qualifying clinical or surgical event. The completed release also includes jejunal RNA, MetaPhlAn species profiles with adjusted CLR abundance comparisons, and individual fasting plasma features. The unadjusted community-level microbiome tests are identified separately in their figure legend.

Rebuilding the report renders stored results. Reproducing the original statistical fits requires the protected cohort freeze, assay inputs, archive dependencies and run instructions in `analysis_2026-11-30_combined_adjusted/REPRODUCING.md`.
