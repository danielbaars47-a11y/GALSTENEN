# GALSTENEN Collaborative Research Outline

## Project title
**Baseline multiomics and postoperative clinical trajectories associated with incident gallstone disease after bariatric surgery in the BARIA cohort**

---

## 1) Study objective framework

### Primary research question
Among BARIA participants without gallstones on baseline ultrasound, which baseline clinical, transcriptomic, metabolomic, and microbiome features distinguish those who develop **incident gallstone disease** within two years after primary bariatric surgery from those who remain gallstone-free?

> **Team decision incorporated:** participants who undergo gallstone-related cholecystectomy within two years are analyzed in the **same case group** as participants with gallstones on follow-up ultrasound.

### Secondary research question
Do postoperative trajectories (weight loss, laboratory changes, medication exposure, and follow-up microbiome where available) differ between incident gallstone disease cases and gallstone-free controls?

### Core hypothesis
Incident gallstone disease after bariatric surgery is preceded by baseline differences in bile acid metabolism, adipose lipid handling, hepatic cholesterol/bile acid pathways, and gut microbial bile acid transformation potential, and is further shaped by postoperative metabolic adaptation.

---

## 2) Design and cohort definition

### Design
Prospective observational cohort study structure using BARIA data (retrospective execution of analyses).

### Eligibility
Include participants with:
1. Baseline gallbladder ultrasound available.
2. No gallstones on baseline ultrasound.
3. Follow-up gallbladder outcome ascertainable within 2 years (ultrasound and/or cholecystectomy event data).
4. Baseline clinical data.
5. Baseline omics data for the corresponding analysis layer.

Exclude participants with:
1. Baseline gallstones.
2. Cholecystectomy prior to primary bariatric surgery.
3. Missing baseline ultrasound.
4. Missing or ambiguous follow-up gallbladder outcome.

---

## 3) Endpoint definitions (locked)

### Primary endpoint (composite; recommended)
**Incident gallstone disease within 2 years post-surgery**, defined as:
- Ultrasound-confirmed gallstones on follow-up, **or**
- Gallstone-related cholecystectomy before/within the 2-year window.

### Controls
Participants without baseline gallstones who have:
- No gallstones on follow-up ultrasound, and
- No gallstone-related cholecystectomy within 2 years.

### Sensitivity endpoint
Imaging-only incident gallstones (ultrasound-confirmed only).

---

## 4) Main analysis groups

1. **Incident gallstone disease cases (composite):**
   follow-up ultrasound gallstones and/or gallstone-related cholecystectomy.
2. **Gallstone-free controls:**
   no follow-up gallstones and no cholecystectomy event.

---

## 5) Analysis hierarchy

### Primary objective
Identify baseline clinical + multiomics features associated with incident gallstone disease (composite endpoint).

### Secondary objective
Compare postoperative clinical/biochemical trajectories between cases and controls.

### Exploratory objective
Integrate baseline omics and postoperative changes into a mechanistic model of post-bariatric gallstone disease.

---

## 6) Statistical analysis plan (collaborative draft)

### 6.0 Statistical implementation environment

- Primary analysis environment: **R (target version 4.4.1)**.
- Two-sided significance threshold: **P < 0.05** for clinical/descriptive analyses.
- Multiple testing in omics analyses: **Benjamini-Hochberg FDR adjustment**.

### 6.1 Baseline clinical analysis
- Continuous: mean ± SD or median (IQR), as appropriate.
- Categorical: n (%).
- Group comparisons: t-test or Wilcoxon rank-sum; chi-square or Fisher exact.
- Emphasize effect sizes and confidence intervals.

### 6.2 Baseline prediction models
Core adjusted model for binary case status (composite endpoint):

`case_status ~ age + sex + baseline_BMI + diabetes + surgery_type + baseline_lipids + key_medication_exposures`

Medication exposures to predefine where possible:
- Statins
- Estrogen/OCPs
- GLP-1 receptor agonists
- UDCA (if recorded)

### 6.3 RNA-seq analyses (per tissue)
Tissues:
- Liver
- Visceral/omental adipose
- Subcutaneous adipose (if available)

Model concept:
`expression ~ case_status (+ covariates if event counts permit)`

- Perform pathway-level analysis (ranked GSEA) focusing on bile acid/cholesterol/lipid/inflammation domains.
- Use FDR correction.

### 6.4 Metabolomics
- Global untargeted layer + focused bile acid panel.
- Prioritize bile acid species and sulfated/conjugated forms based on prior BARIA signals.
- Report effect sizes and adjusted p-values.

### 6.5 Microbiome
- Alpha diversity, beta diversity, and differential abundance.
- Prefer compositional approaches (e.g., ANCOM-BC2 / ALDEx2 sensitivity) over DESeq2-only workflows.
- Add functional focus on bile acid transformation capacity.

### 6.6 Postoperative trajectory analyses
Model A: Follow-up differences by case status.

Model B: Delta analyses:
`delta = follow_up - baseline`

Core postoperative outcomes:
- % total weight loss
- BMI change
- Liver enzymes
- Lipids
- Glucose markers
- Inflammatory markers
- Medication changes

---

## 7) Confounders, mediators, and interpretation rules

- Baseline variables are primary confounders.
- Postoperative weight-loss dynamics likely act as mediators.
- Do not over-adjust baseline causal models with downstream postoperative variables.
- Include postoperative factors in secondary/mechanistic analyses.

---

## 8) Team-ready manuscript structure

### Introduction
- Clinical significance of gallstones after bariatric surgery.
- Why incident phenotype is needed.
- Prior BARIA findings and remaining gap.
- Study aims.

### Methods
1. Cohort and eligibility
2. Endpoint definitions
3. Baseline and follow-up data collection
4. Omics methods
5. Statistical methods
6. Sensitivity analyses

### Results
1. Cohort flow diagram
2. Event incidence and endpoint composition (ultrasound vs cholecystectomy)
3. Baseline clinical comparisons
4. Baseline metabolomics (bile acids first)
5. Baseline microbiome
6. Baseline RNA-seq by tissue
7. Postoperative trajectories
8. Integrated pathway summary

### Discussion
- Main findings
- Mechanistic interpretation
- Increment over prior BARIA analyses
- Strengths and limitations
- Future validation/translation

---

## 9) Figures and tables (initial slate)

- **Figure 1:** Cohort flow and endpoint ascertainment.
- **Table 1:** Baseline characteristics (cases vs controls).
- **Table 2:** Postoperative trajectories and follow-up characteristics.
- **Figure 2:** Conceptual mechanistic model.
- **Figure 3:** Baseline bile acid/metabolomics results.
- **Figure 4:** Tissue-specific RNA-seq pathway results.
- **Figure 5:** Microbiome diversity + functional bile acid-related results.

---

## 10) Immediate alignment decisions for collaborators

1. Final adjudication criteria for “gallstone-related cholecystectomy”.
2. Whether cohort analyses are pooled-sex or stratified.
3. Visceral vs omental adipose nomenclature consistency in BARIA datasets.
4. Follow-up microbiome availability and sample size threshold.
5. Follow-up metabolomics availability.
6. Availability of UDCA, GLP-1 RA, antibiotics, and PPI exposure data.
7. Precision of event timing (exact date vs interval status).
8. Events-per-variable thresholds for adjusted models.

---

## 11) Execution checklist for the GALSTENEN GitHub workflow

- [ ] Confirm endpoint dictionary and event adjudication rules.
- [ ] Freeze inclusion/exclusion logic in codebook.
- [ ] Pre-register primary/secondary/sensitivity analyses.
- [ ] Define minimal adjusted covariate set.
- [ ] Run descriptive and incidence analyses.
- [ ] Execute omics layer analyses with FDR control.
- [ ] Run sensitivity analyses (imaging-only endpoint).
- [ ] Build integrated pathway narrative and figures.

