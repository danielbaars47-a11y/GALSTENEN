#!/usr/bin/env Rscript
# Render archived jejunal gene and pathway results without fitting models.
# Usage: Rscript --vanilla plot_jejunum.R PROJECT_ROOT BUILD_DIRECTORY

suppressPackageStartupMessages(library(data.table))
suppressPackageStartupMessages(library(ggplot2))
library(grid)

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2L) stop("Usage: plot_jejunum.R PROJECT_ROOT BUILD_DIRECTORY")
project <- normalizePath(args[[1L]], mustWork = TRUE)
out <- file.path(args[[2L]], "rna")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
if (!dir.exists(out)) stop("Unable to create the requested build directory.")
base <- file.path(project, "analysis_2026-11-30_combined_adjusted", "canonical")
threshold <- 0.05
secondary_tissues <- c("Jejunum", "vFat", "subFat")

read_primary <- function(name, columns) {
  keys <- c("tissue", "model", "cohort_variant")
  x <- fread(file.path(base, paste0("rna_", name, ".csv")), select = unique(c(keys, columns)))
  x[tissue %in% secondary_tissues & cohort_variant == "strict_primary" & model == "primary_adjusted"]
}
format_n <- function(n) format(n, big.mark = ",", scientific = FALSE, trim = TRUE)

diag <- read_primary("diagnostics", c("n_cases", "n_controls", "n_samples", "n_genes_tested",
                                     "n_significant_revision_fdr_005", "design"))[tissue == "Jejunum"]
gene_family <- read_primary("differential", c("feature_id", "feature_name", "p_value", "adj_p_value_revision",
                                             "estimate", "wald_ci_low", "wald_ci_high", "testing_family",
                                             "n_model", "contrast"))
pathway_family <- read_primary("pathways", c("collection", "pathway", "method", "estimate", "p_value",
                                            "adj_p_value_revision", "testing_family"))[method == "fgseaMultilevel"]
genes <- copy(gene_family[tissue == "Jejunum"])
kegg <- pathway_family[tissue == "Jejunum" & collection == "KEGG" & is.finite(p_value)]
stopifnot(nrow(diag) == 1L, diag$n_samples == diag$n_cases + diag$n_controls,
          nrow(genes) == diag$n_genes_tested, all(genes$n_model == diag$n_samples),
          all(genes$contrast == "Case - Control"), !anyDuplicated(genes$feature_id),
          !anyDuplicated(kegg$pathway), nrow(kegg) > 0L,
          setequal(gene_family$tissue, secondary_tissues), setequal(pathway_family$tissue, secondary_tissues),
          all(gene_family$testing_family == "supplementary_genes"),
          all(pathway_family$testing_family == "supplementary_pathways"))
pooled_gene_tests <- sum(is.finite(gene_family$p_value))
pooled_set_tests <- sum(is.finite(pathway_family$p_value))
genes <- genes[is.finite(p_value) & is.finite(estimate)]
stopifnot(nrow(genes) > 0L, all(genes$p_value >= 0 & genes$p_value <= 1),
          all(is.finite(genes$adj_p_value_revision)), all(is.finite(kegg$adj_p_value_revision)))

genes[, significant := adj_p_value_revision < threshold]
genes[, log_p := -log10(pmax(p_value, .Machine$double.xmin))]
genes[, label := fifelse(is.na(feature_name) | !nzchar(feature_name), feature_id, feature_name)]
genes[, mark := fifelse(!significant, "Ranked gene", fifelse(estimate >= 0, "Higher in cases", "Lower in cases"))]
setorder(genes, adj_p_value_revision, p_value, feature_id)
hits <- genes[significant == TRUE]
stopifnot(nrow(hits) == diag$n_significant_revision_fdr_005)
ranked <- head(genes, 5L)
ranked[, plot_label := factor(make.unique(label), levels = rev(make.unique(label)))]
sets <- kegg[adj_p_value_revision < threshold][order(estimate)]
set_count <- nrow(sets)
if (!set_count) {
  sets <- head(kegg[order(adj_p_value_revision, p_value, pathway)], 10L)[order(estimate)]
  set_subtitle <- sprintf("%d lowest-ranked q values; none below %.2f", nrow(sets), threshold)
} else {
  set_subtitle <- sprintf("All %s of %s KEGG sets with q < %.2f", format_n(set_count), format_n(nrow(kegg)), threshold)
}
set_names <- tolower(gsub("_", " ", sub("^KEGG_", "", sets$pathway)))
set_names <- paste0(toupper(substr(set_names, 1, 1)), substring(set_names, 2))
sets[, plot_label := factor(set_names, levels = unique(set_names))]
sets[, mark := fifelse(estimate >= 0, "Higher in cases", "Lower in cases")]

colors <- c("Lower in cases" = "#316885", "Higher in cases" = "#A84727", "Ranked gene" = "#5B6571")
shapes <- c("Lower in cases" = 25L, "Higher in cases" = 24L, "Ranked gene" = 1L)
paper <- theme_classic(base_size = 11, base_family = "Helvetica") + theme(
  axis.title = element_text(size = 10, color = "#222F3C"), axis.text = element_text(size = 9, color = "#222F3C"),
  plot.title = element_text(size = 13, face = "bold"), plot.subtitle = element_text(size = 10, color = "#48545B", margin = margin(b = 9)),
  axis.line = element_line(colour = "#87929B", linewidth = .32), axis.ticks = element_line(colour = "#87929B", linewidth = .32),
  plot.margin = margin(7, 14, 9, 10), legend.position = "none"
)
volcano <- ggplot(genes, aes(estimate, log_p)) +
  geom_point(colour = "#8A959D", alpha = .38, size = .8, shape = 16, stroke = 0) +
  geom_vline(xintercept = 0, linetype = 3, linewidth = .35, color = "#505C65") +
  geom_point(data = hits, aes(shape = mark, fill = mark, colour = mark), size = 3) +
  geom_text(data = head(hits, 5L), aes(label = label, colour = mark), hjust = -.26, size = 3.3, fontface = "bold", check_overlap = TRUE) +
  scale_shape_manual(values = shapes) + scale_fill_manual(values = colors) + scale_colour_manual(values = colors) +
  scale_y_continuous(expand = expansion(mult = c(.01, .08))) +
  labs(title = "a   Gene expression", subtitle = sprintf("%s genes tested", format_n(nrow(genes))),
       x = expression(log[2]*" fold change, cases vs controls"), y = expression(-log[10]*" (Wald P)")) + paper

effects <- ggplot(ranked, aes(estimate, plot_label, colour = mark)) +
  geom_vline(xintercept = 0, linetype = 3, linewidth = .35, color = "#505C65") +
  geom_segment(aes(x = wald_ci_low, xend = wald_ci_high, yend = plot_label), linewidth = .65) +
  geom_point(aes(shape = mark, fill = mark), size = 2.9) + scale_shape_manual(values = shapes) +
  scale_colour_manual(values = colors) + scale_fill_manual(values = colors) +
  labs(title = "b   Gene effects", subtitle = sprintf("%d lowest q values with pointwise 95%% Wald CIs", nrow(ranked)),
       x = expression(log[2]*" fold change, cases vs controls"), y = NULL) + paper

enrichment <- ggplot(sets, aes(estimate, plot_label, colour = mark)) +
  geom_vline(xintercept = 0, color = "#687580", linewidth = .35) +
  geom_segment(aes(x = 0, xend = estimate, yend = plot_label), linewidth = .8) +
  geom_point(aes(shape = mark, fill = mark), size = 3) + scale_shape_manual(values = shapes) +
  scale_fill_manual(values = colors) + scale_colour_manual(values = colors) +
  labs(title = "c   KEGG enrichment", subtitle = set_subtitle, x = "Normalized enrichment score", y = NULL) +
  paper + theme(axis.ticks.y = element_blank(), axis.line.y = element_blank(), axis.text.y = element_text(size = 9.4))

ragg::agg_png(file.path(out, "jejunum.png"), width = 12.5, height = max(7.8, .40 * nrow(sets)),
              units = "in", res = 190, background = "white")
grid.newpage()
pushViewport(viewport(layout = grid.layout(2, 2, widths = unit(c(.48,.52), "null"), heights = unit(c(.55,.45), "null"))))
print(volcano, vp = viewport(layout.pos.row = 1, layout.pos.col = 1))
print(effects, vp = viewport(layout.pos.row = 2, layout.pos.col = 1))
print(enrichment, vp = viewport(layout.pos.row = 1:2, layout.pos.col = 2))
popViewport()
invisible(grDevices::dev.off())

hit_summary <- sprintf("%s genes met q < %.2f.", format_n(nrow(hits)), threshold)
if (nrow(hits) == 1L) {
  hit_summary <- sprintf("%s was the sole gene with q < %.2f (log2 fold change %.3f, 95%% Wald CI %.3f to %.3f, q = %.3g).",
                         hits$label, threshold, hits$estimate, hits$wald_ci_low, hits$wald_ci_high, hits$adj_p_value_revision)
}
caption <- paste(
  sprintf("Jejunal RNA expression and pathway enrichment in %d cases and %d strict controls (combined BARIA and DIABAR).", diag$n_cases, diag$n_controls),
  "a. Each point represents a gene in the adjusted DESeq2 case-minus-control comparison.", hit_summary,
  sprintf("b. The %d genes with the lowest revised q values are shown with pointwise 95%% Wald confidence intervals. Ties are resolved by raw P value and feature identifier.", nrow(ranked)),
  "Triangles identify discoveries. Upward triangles indicate positive effects and downward triangles indicate negative effects. Open circles denote other ranked genes.",
  sprintf("c. %s. Sets are ordered by signed fgsea normalized enrichment score.", set_subtitle),
  sprintf("The archived primary model uses %s.", diag$design),
  sprintf("Revised Benjamini–Hochberg correction pools %s gene tests and, separately, %s fgsea pathway tests across visceral and subcutaneous adipose tissue and jejunum. The pathway family includes all archived collections.", format_n(pooled_gene_tests), format_n(pooled_set_tests))
)
writeLines(caption, file.path(out, "README.txt"))
