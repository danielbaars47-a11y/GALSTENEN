# Count paired gallbladder ultrasound assessments for the DIABAR study.
# Usage: Rscript --vanilla ultrasound_counts.R PROJECT_ROOT BUILD_DIRECTORY [WORKBOOK]
# Requires readxl, the DIABAR CASTOR export, and the frozen combined-cohort metadata.
# The only written data are aggregate patient counts.

args <- commandArgs(trailingOnly = TRUE)
if (!length(args) %in% c(2L, 3L)) {
  stop("Usage: ultrasound_counts.R PROJECT_ROOT BUILD_DIRECTORY [WORKBOOK]", call. = FALSE)
}

project <- normalizePath(args[[1]], mustWork = TRUE)
output <- args[[2]]
workbook <- if (length(args) == 3L) args[[3]] else {
  file.path(project, "..", "Data", "raw", "DIABAR CASTOR export 24-03-26.xlsx")
}
freeze <- file.path(project, "analysis_2026-11-02_combined_cohorts", "internal",
                    "frozen_all_metadata.rds")
source_library <- file.path(project, "..", "Data", "curation", "library")
if (dir.exists(source_library)) .libPaths(c(source_library, .libPaths()))

# Preserve source IDs as text. Exclude nonnumeric test rows only after verifying
# that none contains an observed scan or gallstone value.
id_field <- "Participant Id"
visit_fields <- c("v4_usgallbladder", "v5_usgallbladder", "v4_gallstones", "v5_gallstones")
fields <- c(id_field, visit_fields)
headers <- names(readxl::read_excel(workbook, sheet = 1, n_max = 0, .name_repair = "minimal"))
stopifnot(all(vapply(fields, function(name) sum(headers == name) == 1L, logical(1))))
source <- readxl::read_excel(workbook, sheet = 1, .name_repair = "minimal",
                            col_types = ifelse(headers %in% fields, "text", "skip"))
source <- as.data.frame(source[, fields])
source_id <- trimws(source[[id_field]])
stopifnot(!anyNA(source_id), all(nzchar(source_id)))
recorded <- lapply(source[visit_fields], function(values) {
  stopifnot(all(is.na(values) | values %in% c("-95", "-96", "-97", "-98", "-99", "1", "2")))
  values %in% c("1", "2")
})

numeric_id <- grepl("^[0-9]+$", source_id)
if (any(!numeric_id & Reduce(`|`, recorded))) {
  stop("An unexpected participant identifier has an ultrasound or gallstone observation.")
}
source <- source[numeric_id, , drop = FALSE]
key <- sub("^0+(?=[0-9])", "", source_id[numeric_id], perl = TRUE)

# An explicitly performed scan is code 1. The gallstone field is conditional
# on that scan. Either result code (1 or 2) is informative; negative missing
# codes and blank cells are unobserved. Repeated blank records count once.
flags <- data.frame(
  performed_y1 = source$v4_usgallbladder %in% "1",
  performed_y2 = source$v5_usgallbladder %in% "1",
  result_y1 = source$v4_gallstones %in% c("1", "2"),
  result_y2 = source$v5_gallstones %in% c("1", "2")
)
duplicates <- duplicated(key) | duplicated(key, fromLast = TRUE)
if (any(duplicates & Reduce(`|`, lapply(source[visit_fields], function(v) v %in% c("1", "2"))))) {
  stop("Repeated source records have observations and require reconciliation.")
}
stopifnot(all(!flags$result_y1 | flags$performed_y1), all(!flags$result_y2 | flags$performed_y2))
flags <- flags[!duplicated(key), , drop = FALSE]
key <- unique(key)

# Subset the release object immediately to the cohort, key, eligibility and
# observed-result fields needed to verify the tally at the participant level.
freeze_fields <- c("cohort", "participant_id", "analysis_included", "baseline_group",
                   "v4_gallstones_no", "v4_gallstones_yes", "v5_gallstones_no", "v5_gallstones_yes")
clinical <- readRDS(freeze)[, freeze_fields]
clinical <- clinical[clinical$cohort == "DIABAR", , drop = FALSE]
stopifnot(!anyNA(clinical$participant_id), !anyDuplicated(clinical$participant_id))
index <- match(key, clinical$participant_id)
stopifnot(!anyNA(index), setequal(key, clinical$participant_id))
clinical <- clinical[index, , drop = FALSE]
stopifnot(identical(flags$result_y1, clinical$v4_gallstones_no %in% TRUE | clinical$v4_gallstones_yes %in% TRUE),
          identical(flags$result_y2, clinical$v5_gallstones_no %in% TRUE | clinical$v5_gallstones_yes %in% TRUE))
eligible <- clinical$analysis_included %in% TRUE & clinical$baseline_group %in% TRUE

counts <- function(label, selected) {
  data.frame(
    population = label,
    participants = sum(selected),
    year1_scan = sum(selected & flags$performed_y1),
    year2_scan = sum(selected & flags$performed_y2),
    both_scans = sum(selected & flags$performed_y1 & flags$performed_y2),
    both_results = sum(selected & flags$result_y1 & flags$result_y2)
  )
}
result <- rbind(counts("All DIABAR participants in the GALLSTONEY source cohort", rep(TRUE, length(key))),
                counts("GALLSTONEY baseline-eligible DIABAR participants", eligible))
stopifnot(all(result$both_results <= result$both_scans),
          all(result$both_scans <= pmin(result$year1_scan, result$year2_scan)),
          all(pmax(result$year1_scan, result$year2_scan) <= result$participants),
          all(unlist(result[2, -1]) <= unlist(result[1, -1])))

if (!dir.exists(output) && !dir.create(output, recursive = TRUE)) stop("Unable to create build directory.")
write.csv(result, file.path(output, "ultrasound.csv"), row.names = FALSE)
