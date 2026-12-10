# Regenerate clinical, liver–plasma integration and bile-acid figures from aggregate results.
# Usage: Rscript --vanilla plot_clinical_plasma.R PROJECT_ROOT BUILD_DIRECTORY
# Dependencies: R, ggplot2 >= 3.5.0, svglite, and ragg.
# Inputs: cohort flow, clinical contrasts, integration results and diagnostics, and
# plasma metabolite associations under the specified release canonical directory.
# Outputs: BUILD_DIRECTORY/nonrna/{clinical,integration,bile_acids}.{png,svg,txt}.

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2L) {
  stop("Usage: Rscript plot_clinical_plasma.R PROJECT_ROOT BUILD_DIRECTORY", call. = FALSE)
}
project_root <- normalizePath(args[[1]], mustWork = TRUE)
root <- file.path(project_root, "analysis_2026-11-30_combined_adjusted", "canonical")
out <- file.path(args[[2]], "nonrna")
if (!dir.exists(out) && !dir.create(out, recursive = TRUE)) {
  stop("Could not create figure directory: ", out, call. = FALSE)
}

# Prefer the project environment when it exists. An external R library also works.
project_library <- file.path(project_root, "analysis_2026-10-27_no_camera", "runtime", "library")
if (dir.exists(project_library)) .libPaths(c(project_library, .libPaths()))
library(ggplot2)
library(grid)

save_figure <- function(plot, name, width, height) {
  ggsave(file.path(out, paste0(name, ".svg")), plot, device = svglite::svglite, bg = "white", width = width,
    height = height)
  ggsave(file.path(out, paste0(name, ".png")), plot, device = ragg::agg_png, bg = "white", width = width,
    height = height, dpi = 145)
}
# Clinical outcomes: stored raw-scale visit contrasts and reported model intervals.
clinical <- read.csv(file.path(root, "clinical_results.csv"))
clinical <- subset(clinical, analysis == "raw_primary")
outcomes <- c(twl_percent = "Total weight loss (pp)", bmi = "BMI (kg/m²)", hba1c_percent = "HbA1c (pp)",
  ggt = "GGT (U/L)", ast = "AST (U/L)", alt = "ALT (U/L)", total_cholesterol = "Total cholesterol (mmol/L)",
  ldl_cholesterol = "LDL cholesterol (mmol/L)", hdl_cholesterol = "HDL cholesterol (mmol/L)", triglycerides = "Triglycerides (mmol/L)",
  crp = "CRP (mg/L)")
stopifnot(
  nrow(clinical) > 0, !anyDuplicated(clinical[c("outcome", "visit")]),
  setequal(unique(clinical$outcome), names(outcomes)),
  all(clinical$ci_low <= clinical$estimate & clinical$estimate <= clinical$ci_high),
  all(is.finite(clinical$adj_p_value))
)
flow <- subset(read.csv(file.path(root, "cohort_flow.csv")), cohort_variant == "strict_primary")
group_sizes <- tapply(flow$n, flow$group, sum)
stopifnot(all(c("Case", "Control") %in% names(group_sizes)),
          all(clinical$n_cases <= group_sizes[["Case"]]),
          all(clinical$n_controls <= group_sizes[["Control"]]))
clinical$outcome_label <- factor(clinical$outcome, levels = names(outcomes), labels = outcomes)
clinical$time <- factor(clinical$visit, levels = c("year2", "year1", "baseline"), labels = c("Year 2",
  "Year 1", "Baseline"))
minimal <- theme_classic(base_size = 12, base_family = "Helvetica") + theme(text = element_text(colour = "#1d3039"),
  axis.text = element_text(colour = "#273b44"), axis.line = element_line(colour = "#82969e", linewidth = 0.32),
  axis.ticks = element_line(colour = "#82969e", linewidth = 0.32), strip.background = element_blank(),
  strip.text = element_text(hjust = 0, face = "bold", size = 11, margin = margin(b = 7)), plot.margin = margin(10,
    13, 9, 10), panel.spacing = grid::unit(1.3, "lines"))
clinical_plot <- ggplot(clinical, aes(y = time, x = estimate)) + geom_vline(xintercept = 0, colour = "#899ba3",
  linetype = 2, linewidth = 0.4) + geom_segment(aes(x = ci_low, xend = ci_high, yend = time), colour = "#1c5269",
  linewidth = 0.85) + geom_point(shape = 21, fill = "#17698b", colour = "white", stroke = 0.35, size = 2.9) +
  facet_wrap(~outcome_label, scales = "free_x", ncol = 3, axes = "all_y") + scale_y_discrete(drop = FALSE,
  expand = expansion(add = 0.65)) + scale_x_continuous(n.breaks = 4, expand = expansion(mult = 0.08)) +
  labs(x = "Adjusted mean difference (cases minus controls)", y = NULL) + minimal + theme(axis.line.y = element_blank(),
  axis.ticks.y = element_blank(), axis.text.y = element_text(size = 9), axis.text.x = element_text(size = 9),
  axis.title.x = element_text(margin = margin(t = 9)))
save_figure(clinical_plot, "clinical", 11, 8.5)
fdr_count <- function(n) if (n == 0L) "None" else as.character(n)
clinical_caption <- sprintf(paste(
  "Points show adjusted case-minus-control mean differences and pointwise 95%% confidence intervals",
  "from the archived repeated-measures GLS models. The source population comprised %d cases and",
  "%d strict controls. Available counts vary by outcome and visit. Baseline BMI and weight loss were",
  "not modeled as outcomes. Each panel uses its own horizontal scale. For weight loss and HbA1c, pp",
  "denotes percentage points. %s of the %d visit contrasts met FDR <0.05."
), group_sizes[["Case"]], group_sizes[["Control"]],
   fdr_count(sum(clinical$adj_p_value < .05)), nrow(clinical))
writeLines(clinical_caption, file.path(out, "clinical.txt"))

# Liver–plasma integration: preserve each original testing family.
integration <- read.csv(file.path(root, "integration_results.csv"))
diagnostics <- read.csv(file.path(root, "integration_diagnostics.csv"))
model_keys <- c("primary_partial", "secondary_group_adjusted")
stopifnot(setequal(integration$model, model_keys), setequal(diagnostics$model, model_keys),
          !anyDuplicated(diagnostics$model), !anyNA(integration$adj_p_value),
          !anyDuplicated(integration[c("rna_pathway", "metabolomics_pathway", "model")]))
diagnostics <- diagnostics[match(model_keys, diagnostics$model), ]
for (i in seq_len(nrow(diagnostics))) {
  fit <- integration[integration$model == diagnostics$model[i], ]
  stopifnot(nrow(fit) == diagnostics$n_pairs[i],
            length(unique(fit$rna_pathway)) == diagnostics$n_rna_sets[i],
            length(unique(fit$metabolomics_pathway)) == diagnostics$n_metabolomics_sets[i],
            all(fit$n_model == diagnostics$n_complete[i]))
}
stopifnot(all(diagnostics$n_complete == diagnostics$n_controls + diagnostics$n_cases),
          length(unique(diagnostics$n_pairs)) == 1L, length(unique(diagnostics$n_cases)) == 1L,
          length(unique(diagnostics$n_controls)) == 1L)
pair_hits <- vapply(model_keys, function(key) sum(integration$adj_p_value[integration$model == key] < .05), integer(1))
pair_text <- if (length(unique(pair_hits)) == 1L) {
  sprintf("%s of the %d pairs per model met FDR <0.05.", fdr_count(pair_hits[1]), diagnostics$n_pairs[1])
} else {
  sprintf("Of %d pairs, %d met FDR <0.05 in the primary model and %d in the group-adjusted model.",
          diagnostics$n_pairs[1], pair_hits[1], pair_hits[2])
}
hallmark_labels <- function(x) {
  x <- tolower(gsub("_", " ", sub("^HALLMARK_", "", x)))
  x <- paste0(toupper(substr(x, 1, 1)), substring(x, 2))
  special <- c(Dna = "DNA", E2f = "E2F", G2m = "G2M", `Il2 stat5` = "IL2 STAT5", `Il6 jak stat3` = "IL6 JAK STAT3",
    Kras = "KRAS", Mtorc1 = "mTORC1", Myc = "MYC", P53 = "p53", `Pi3k akt mtor` = "PI3K AKT mTOR",
    Tgf = "TGF", Tnfa = "TNFα", nfkb = "NFκB", Uv = "UV", ` dn$` = " down")
  for (k in names(special)) x <- gsub(k, special[[k]], x)
  x
}
hallmark_order <- sort(unique(integration$rna_pathway))
integration$hallmark <- factor(integration$rna_pathway, levels = rev(hallmark_order), labels = rev(hallmark_labels(hallmark_order)))
integration$model <- factor(integration$model, levels = c("primary_partial", "secondary_group_adjusted"),
  labels = c("Primary model", "Additional adjustment for case status"))
abbreviated <- c(`Amino Acid` = "Amino acid", Carbohydrate = "Carbohydrate", `Cofactors and Vitamins` = "Cofactors / vitamins",
  Energy = "Energy", Lipid = "Lipid", Nucleotide = "Nucleotide", `Partially Characterized Molecules` = "Partially characterized",
  Peptide = "Peptide", Xenobiotics = "Xenobiotics")
integration$plasma <- factor(integration$metabolomics_pathway, levels = names(abbreviated), labels = abbreviated)
# Bound the colour scale symmetrically and include the full observed range.
scale_limit <- max(0.05, ceiling(max(abs(integration$estimate)) / 0.05) * 0.05)
outer_tick <- max(0.05, floor(scale_limit * 10) / 10)
colour_breaks <- seq(-outer_tick, outer_tick, length.out = 5)
integration_plot <- ggplot(integration, aes(plasma, hallmark, fill = estimate)) + geom_tile(colour = "white",
  linewidth = 0.18) + facet_grid(. ~ model) + scale_fill_gradient2(low = "#115b91", mid = "#f8f8f3",
  high = "#aa382c", midpoint = 0, limits = c(-scale_limit, scale_limit), breaks = colour_breaks, name = "Partial Pearson r") +
  scale_x_discrete(position = "top", expand = expansion(mult = 0)) + scale_y_discrete(expand = expansion(mult = 0)) +
  labs(x = NULL, y = NULL) + minimal + theme(axis.ticks = element_blank(), axis.line = element_blank(),
  axis.text.x = element_text(angle = 50, hjust = 0, vjust = 0.1, size = 8.7), axis.text.y = element_text(size = 10),
  strip.text = element_text(face = "bold", size = 12, margin = margin(b = 7)), legend.position = "bottom",
  legend.key.width = grid::unit(11, "mm"), legend.key.height = grid::unit(3.1, "mm"), panel.spacing = grid::unit(4,
    "mm"), plot.margin = margin(12, 30, 6, 9))
save_figure(integration_plot, "integration", 11.7, 12.9)
integration_caption <- sprintf(paste(
  "Each cell shows a partial Pearson correlation between a liver Hallmark expression score and",
  "a fasting plasma superpathway score in %d matched participants (%d cases and %d controls).",
  "Both models adjust for age, sex, baseline BMI, analytical batch and cohort. The second model",
  "also adjusts for case status. Both panels use the same zero-centred colour scale. %s",
  "Pointwise bootstrap confidence intervals are available in the results table."
), diagnostics$n_complete[1], diagnostics$n_cases[1], diagnostics$n_controls[1], pair_text)
writeLines(integration_caption, file.path(out, "integration.txt"))

# Bile-acid forest: retain the original feature-wide q values.
metabolite_results <- read.csv(file.path(root, "metabolomics_differential.csv"))
all_primary <- subset(metabolite_results, model == "primary_adjusted" & cohort_variant == "strict_primary")
groups <- c("Primary Bile Acid Metabolism", "Secondary Bile Acid Metabolism")
bile <- subset(all_primary, SUB_PATHWAY %in% groups)
bile <- bile[order(match(bile$SUB_PATHWAY, groups), bile$display_name), ]
group_counts <- table(factor(bile$SUB_PATHWAY, levels = groups))
plasma_counts <- unique(bile[c("n_model", "n_cases", "n_controls")])
stopifnot(all(group_counts > 0), sum(group_counts) == nrow(bile),
          !anyDuplicated(all_primary$feature_id), nrow(plasma_counts) == 1L,
          plasma_counts$n_model == plasma_counts$n_cases + plasma_counts$n_controls,
          all(bile$ci_low <= bile$estimate & bile$estimate <= bile$ci_high),
          all(is.finite(bile$adj_p_value)))
axis_range <- range(pretty(c(bile$ci_low, bile$ci_high), n = 5))
ticks <- pretty(axis_range, n = 5)
row_units <- ifelse(bile$SUB_PATHWAY == groups[1], seq_len(nrow(bile)) + 2, seq_len(nrow(bile)) + 3)
draw_bile_acids <- function() {
  grid.newpage()
  ink <- "#203842"
  accent <- "#175f7a"
  left <- 0.018
  right <- 0.974
  xmin <- 0.465
  xmax <- 0.84
  row_to_y <- function(u) 1 - u/(max(row_units) + 4.6)
  effect_to_x <- function(v) xmin + (v - axis_range[1])/diff(axis_range) * (xmax - xmin)
  text_at <- function(txt, x, y, just = "left", size = 10, face = "plain", col = ink) grid.text(txt,
    x, y, just = just, gp = gpar(col = col, fontsize = size, fontfamily = "Helvetica", fontface = face))
  text_at("Bile-acid feature", left, row_to_y(0.65), size = 10.6, face = "bold")
  text_at("Adjusted difference (95% CI)", (xmin + xmax)/2, row_to_y(0.65), "centre", 10.6, "bold")
  text_at("BH q", right, row_to_y(0.65), "right", 10.6, "bold")
  grid.lines(x = c(left, right), y = rep(row_to_y(1.17), 2), gp = gpar(col = "#8fa3ac", lwd = 0.8))
  for (group in groups) {
    group_rows <- which(bile$SUB_PATHWAY == group)
    group_label <- paste0(substr(group, 1, 1), tolower(substring(group, 2)))
    heading <- sprintf("%s   ·   %d features", group_label, length(group_rows))
    text_at(heading, left, row_to_y(min(row_units[group_rows]) - 1), size = 10.4,
            face = "bold", col = accent)
  }
  for (group in groups) {
    group_rows <- which(bile$SUB_PATHWAY == group)
    grid.lines(x = rep(effect_to_x(0), 2), y = row_to_y(range(row_units[group_rows]) + c(-0.45, 0.45)), gp = gpar(col = "#99aab0",
      lty = "dashed", lwd = 1))
  }
  for (i in seq_len(nrow(bile))) {
    y <- row_to_y(row_units[i])
    text_at(bile$display_name[i], left, y, size = 9.4)
    grid.lines(x = effect_to_x(c(bile$ci_low[i], bile$ci_high[i])), y = rep(y, 2), gp = gpar(col = accent, lwd = 1.35))
    grid.circle(x = effect_to_x(bile$estimate[i]), y = y, r = unit(1.05, "mm"), gp = gpar(col = "white", lwd = 0.5,
      fill = accent))
    text_at(sprintf("%.3f", bile$adj_p_value[i]), right, y, just = "right", size = 9.4)
  }
  ax <- row_to_y(max(row_units) + 0.8)
  grid.lines(x = c(xmin, xmax), y = rep(ax, 2), gp = gpar(col = "#879ca5", lwd = 0.8))
  for (v in ticks) {
    grid.lines(x = rep(effect_to_x(v), 2), y = c(ax, ax - 0.006), gp = gpar(col = "#879ca5", lwd = 0.7))
    text_at(format(v, trim = TRUE), effect_to_x(v), row_to_y(max(row_units) + 1.75), "centre", 9)
  }
  text_at("Cases minus controls (log₂ abundance)", (xmin + xmax)/2, row_to_y(max(row_units) + 3.15), "centre", 10.1)
}
svglite::svglite(file.path(out, "bile_acids.svg"), width = 9.15, height = 9, bg = "white")
draw_bile_acids()
dev.off()
ragg::agg_png(file.path(out, "bile_acids.png"), width = 9.15, height = 9, units = "in", res = 155, background = "white")
draw_bile_acids()
dev.off()
bile_caption <- sprintf(paste(
  "All %d fasting plasma features annotated by the provider to primary or secondary bile acid",
  "metabolism are shown for %d cases and %d strict controls. Points give adjusted case-minus-control",
  "differences in log₂ abundance with pointwise moderated 95%% confidence intervals. The model adjusted",
  "for age, sex, baseline BMI, cohort and analytical batch. BH q values retain the correction across",
  "all %d tested plasma features. Asterisks are provider annotation markers."
), nrow(bile), plasma_counts$n_cases, plasma_counts$n_controls, nrow(all_primary))
writeLines(bile_caption, file.path(out, "bile_acids.txt"))
