"""Pack only aggregate model output into independently decompressible CSV files."""
from pathlib import Path
from contextlib import ExitStack
import argparse
import io
import csv
import gzip
import json
import re

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('project_root', type=Path, help='GALLSTONEY project containing the December publication and November corrected combined analysis')
parser.add_argument('build_dir', type=Path, help='Working directory for the compressed tables and packaging manifest')
args = parser.parse_args()
ROOT = args.project_root.resolve(strict=True)
OUT = args.build_dir.resolve()
DEST = OUT / 'datasets'
DEST.mkdir(parents=True, exist_ok=True)
CANON = ROOT / 'analysis_2026-11-30_combined_adjusted/canonical'
GALLERY = ROOT / 'publication_2026-12-08_nature_figure_gallery/source_data'
ORA = ROOT / 'publication_2026-11-30_rna_composites_v3/data'
SUP = ROOT / 'publication_2026-12-01_pathway_figures/sources'
EXPECTED_CANONICAL = frozenset({
    'assay_availability.csv',
    'assay_selection_comparison.csv',
    'classified_comparison.csv',
    'clinical_adjudication_summary.csv',
    'clinical_baseline_table.csv',
    'clinical_diagnostics.csv',
    'clinical_results.csv',
    'clinical_source_verification.csv',
    'clinical_status.csv',
    'cohort_flow.csv',
    'corrected_BARIA_vs_combined_liver_hallmarks.csv',
    'influence_coverage.csv',
    'integration_diagnostics.csv',
    'integration_membership.csv',
    'integration_results.csv',
    'integration_status.csv',
    'liver_baseline.csv',
    'metabolomics_diagnostics.csv',
    'metabolomics_differential.csv',
    'metabolomics_feature_influence.csv',
    'metabolomics_feature_missingness.csv',
    'metabolomics_pathways.csv',
    'metabolomics_status.csv',
    'microbiome_diagnostics.csv',
    'microbiome_differential.csv',
    'microbiome_status.csv',
    'rna_diagnostics.csv',
    'rna_differential.csv',
    'rna_gene_set_audit.csv',
    'rna_pathways.csv',
    'robustness_summary.csv',
})
# Only the literal names above can enter this release. A new or missing filename
# is detected from directory entries before any source file is opened.
canonical_names = {item.name for item in CANON.glob('*.csv')}
if canonical_names != EXPECTED_CANONICAL:
    raise ValueError(f'Canonical release inventory differs (missing: {sorted(EXPECTED_CANONICAL-canonical_names)}, '
                     f'unreviewed: {sorted(canonical_names-EXPECTED_CANONICAL)})')

MANIFEST = []
SOURCE_COUNTS = {}
TISSUE = {'Liver':'liver', 'vFat':'vat', 'subFat':'sat', 'Jejunum':'jejunum', 'VAT':'vat', 'SAT':'sat'}
LABELS = {'strict_primary':'Strict cases and controls', 'final_visit_negative_controls':'Final-visit-negative controls',
    'ultrasound_cases_vs_strict_controls':'Ultrasound-confirmed cases', 'primary_adjusted':'Primary adjusted',
    'age_sex_only':'BMI omitted', 'primary_adjusted_clr':'Primary adjusted CLR', 'CAMERA_VST':'CAMERA',
    'fgseaMultilevel':'fgsea', 'camera_estimated_correlation':'CAMERA', 'historical_cameraPR_fixed001_rank':'Historical cameraPR',
    'sensitivity_excluding_sparse_batches':'Sparse batches excluded', 'sensitivity_age_sex_batch':'BMI omitted',
    'comparator_procedure_same_subset':'Procedure-complete comparator', 'sensitivity_minimum_constant_normalization':'Minimum-value substitution',
    'sensitivity_procedure_complete_case':'Procedure adjusted', 'sensitivity_PPI_complete_case':'PPI adjusted',
    'comparator_PPI_same_subset':'PPI-complete comparator','sensitivity_prevalence10':'10% prevalence','sensitivity_prevalence25':'25% prevalence',
    'primary_partial':'Primary partial correlations','secondary_group_adjusted':'Additional adjustment for case status',
    'raw_primary':'Primary raw-scale estimates','log_sensitivity':'Log-scale sensitivity',
    'sensitivity_baseline_weight_denominator':'Baseline weight denominator','sensitivity_surgery_weight_complete_case':'Surgery weight denominator',
}
FORBIDDEN = re.compile(r'^(participant_id|subject_id|subject_key|patient_id|sample_id|specimen_id|native_subject_id|rowname|barcode|name|email|address|date_of_birth)$', re.I)

def pack(path, section, label, group, by=(), condition=None):
    """Route rows into context-specific tables, retaining original columns and values."""
    source = str(path.relative_to(ROOT))
    if path.parent == CANON and path.name not in EXPECTED_CANONICAL:
        raise ValueError(f'Canonical file is outside the release allowlist: {path.name}')
    if path.resolve().relative_to(ROOT) != path.relative_to(ROOT):
        raise ValueError(f'Unexpected symlink in aggregate source path: {source}')
    source_count = 0
    expected_count = 0
    streams = {}
    with path.open(encoding='utf-8-sig', newline='') as ih, ExitStack() as stack:
        reader = csv.reader(ih)
        header = next(reader)
        if any(FORBIDDEN.fullmatch(h) for h in header):
            raise ValueError(f'Protected column in {source}')
        fields = {name: i for i, name in enumerate(header)}
        for row in reader:
            source_count += 1
            if len(row) != len(header):
                raise ValueError(f'Malformed row in {source} at {source_count}')
            if condition and not condition(row, fields):
                continue
            expected_count += 1
            sec = TISSUE[row[fields['tissue']]] if section == 'by_tissue' else section
            attrs = tuple(row[fields[col]] for col in by)
            key = (sec, attrs)
            if key not in streams:
                n = len(MANIFEST)
                output = DEST / f'd{n:03}.csv.gz'
                binary = stack.enter_context(output.open('wb'))
                compressed = stack.enter_context(gzip.GzipFile(filename='', fileobj=binary, mode='wb', compresslevel=5, mtime=0))
                gz = stack.enter_context(io.TextIOWrapper(compressed, encoding='utf-8', newline=''))
                writer = csv.writer(gz, lineterminator='\r\n')
                writer.writerow(header)
                suffix = ' · '.join(LABELS.get(v, v) for v in attrs)
                title = f'{label} · {suffix}' if suffix else label
                metadata = dict(section=sec, title=title, source=source, file=str(output), rows=0, columns=header, group=group)
                metadata.update(zip(by,attrs))
                MANIFEST.append(metadata)
                streams[key] = (metadata, writer)
            metadata, writer = streams[key]
            writer.writerow(row)
            metadata['rows'] += 1
    if sum(m['rows'] for m,w in streams.values()) != expected_count:
        raise ValueError(f'Partitioned rows differ from selected source rows: {source}')
    if not expected_count and condition is None:
        raise ValueError(f'Unexpected empty source {source}')
    for m,w in streams.values():
        m['bytes'] = Path(m['file']).stat().st_size
    if condition is None:
        SOURCE_COUNTS[source] = source_count
    return expected_count

# Canonical datasets are pre-reviewed numerical result exports. All columns are aggregate.
# The large RNA tables retain the revised multiplicity columns alongside the legacy columns.
handled = set()
def canon(name, *args, **kwargs):
    if name in handled:
        raise ValueError(f'Duplicate canonical export: {name}')
    handled.add(name)
    return pack(CANON / (name+'.csv'),*args,**kwargs)

models = ('cohort_variant','model')
canon('rna_differential','by_tissue','Differential expression','Gene estimates',models)
canon('rna_pathways','by_tissue','Pathway enrichment','Pathway estimates',(*models,'method'))
canon('rna_gene_set_audit','by_tissue','Gene-set mapping and eligibility','Pathway mapping',models)
canon('rna_diagnostics','by_tissue','RNA model diagnostics','Diagnostics')
canon('influence_coverage','by_tissue','Influence diagnostics coverage','Diagnostics')
canon('metabolomics_differential','plasma','Metabolite associations','Metabolite estimates',models)
bile_categories = {'Primary Bile Acid Metabolism', 'Secondary Bile Acid Metabolism'}
def is_primary_bile_acid(row, indices):
    return (row[indices['cohort_variant']] == 'strict_primary'
            and row[indices['model']] == 'primary_adjusted'
            and row[indices['SUB_PATHWAY']] in bile_categories)

pack(CANON / 'metabolomics_differential.csv', 'plasma', 'Bile acids · strict primary model',
     'Bile acids', condition=is_primary_bile_acid)

# Confirm feature identity and uniqueness against canonical estimates as well as
# the saved primary figure data. This covers omissions, repeated rows and substitutions.
def bile_ids(rows, include):
    found = set()
    for row in rows:
        if include(row):
            feature = row['feature_id']
            if feature in ('', 'NA') or feature in found:
                raise ValueError('Missing or duplicated bile-acid feature identifier')
            found.add(feature)
    return found

def is_display_bile(row):
    return row['model'] == 'primary_adjusted' and row['SUB_PATHWAY'] in bile_categories

with (CANON / 'metabolomics_differential.csv').open(newline='', encoding='utf-8-sig') as source:
    canonical_bile = bile_ids(csv.DictReader(source), lambda row: row['cohort_variant'] == 'strict_primary' and is_display_bile(row))
with (GALLERY / 'fig4_feature_estimates.csv').open(newline='', encoding='utf-8-sig') as source:
    display_bile = bile_ids(csv.DictReader(source), is_display_bile)
bile_exports = [entry for entry in MANIFEST if entry['group'] == 'Bile acids']
if len(bile_exports) != bool(canonical_bile) or display_bile != canonical_bile:
    raise ValueError('The bile-acid display and canonical feature inventories differ')
if bile_exports:
    with gzip.open(bile_exports[0]['file'], 'rt', newline='', encoding='utf-8') as output:
        if bile_ids(csv.DictReader(output), lambda row: True) != canonical_bile:
            raise ValueError('The bile-acid export differs from the canonical feature inventory')
canon('metabolomics_pathways','plasma','Plasma pathways','Pathway estimates',(*models,'method'))
canon('metabolomics_feature_influence','plasma','Per-metabolite influence diagnostics','Diagnostics')
canon('metabolomics_feature_missingness','plasma','Per-metabolite missingness','Diagnostics')
canon('metabolomics_diagnostics','plasma','Model diagnostics','Diagnostics')
canon('metabolomics_status','plasma','Model availability','Diagnostics')
canon('microbiome_differential','faecal','Species associations','Species estimates',models)
canon('microbiome_diagnostics','faecal','Model diagnostics','Diagnostics')
canon('microbiome_status','faecal','Model availability','Diagnostics')
canon('integration_results','integration','Liver and plasma pathway pairs','Partial correlation estimates',('model',))
canon('integration_diagnostics','integration','Matched-participant model diagnostics','Diagnostics')
canon('integration_membership','integration','Pathway membership and eligibility','Pathway mapping')
canon('integration_status','integration','Model availability','Diagnostics')
canon('cohort_flow','cohort','Participant flow by cohort and endpoint definition','Participant flow')
canon('assay_availability','cohort','Participant counts by assay and outcome','Participant flow')
canon('assay_selection_comparison','cohort','Clinical characteristics by assay availability','Selection and missingness')
canon('classified_comparison','cohort','Classified and unclassified participants','Selection and missingness')
canon('liver_baseline','liver','Baseline characteristics by gallstone status','Cohort characteristics')
canon('clinical_baseline_table','clinical','Clinical baseline characteristics','Cohort characteristics')
canon('clinical_results','clinical','Adjusted visit contrasts','Visit contrasts',('analysis',))
canon('clinical_adjudication_summary','clinical','Adjudication categories and counts','Data quality')
canon('clinical_diagnostics','clinical','Follow-up model diagnostics','Diagnostics')
canon('clinical_source_verification','clinical','Availability of clinical source measurements','Data quality')
canon('clinical_status','clinical','Clinical model availability','Diagnostics')
canon('corrected_BARIA_vs_combined_liver_hallmarks','sensitivity','Liver Hallmarks in BARIA and combined cohorts','Cohort sensitivity')
canon('robustness_summary','sensitivity','Feature-level robustness across assays','Model sensitivity')
if {name + '.csv' for name in handled} != EXPECTED_CANONICAL:
    raise ValueError('One or more reviewed canonical sources was omitted')

for fname,(sec,title) in {
    'fig1_assay_counts':('cohort','Cases and controls by assay'),
    'fig1_cohort_flow':('cohort','Strict cohort flow by study'),
    'fig1_exact_combinations':('cohort','Exact assay overlap'),
    'fig1_matched_liver_plasma':('integration','Matched group sizes'),
    'fig1_roster':('cohort','Participant totals by selection stage'),
    'fig2_genes':('liver','Liver volcano and gene effects'),
    'fig2_pca_group_summary':('liver','Liver PCA by group'),
    'fig3_hallmarks':('cross','Hallmark enrichment across liver, VAT and SAT'),
    'fig3_liver_leading_edge_expression':('liver','Liver PPAR leading-edge expression by group'),
    'fig3_liver_ppar_rank':('liver','Liver PPAR running enrichment ranks'),
    'fig3_liver_ppar_summary':('liver','Liver PPAR enrichment summary'),
    'fig4_feature_estimates':('plasma','Plasma figure estimates by imputation method'),
    'fig4_provider_coverage':('plasma','Provider annotation coverage'),
    'fig4_selected_detection':('plasma','Detection for selected plasma features'),
    'fig5_vat_genes':('vat','VAT volcano and gene effects'),
    'fig5_vat_kegg':('vat','VAT KEGG pathway display'),
    'fig5_vat_pca_group_summary':('vat','VAT PCA by group'),
    'fig6_sat_genes':('sat','SAT volcano and gene effects'),
    'fig6_sat_kegg':('sat','SAT KEGG pathway display'),
    'fig6_sat_pca_group_summary':('sat','SAT PCA by group'),
    'fig7_ecology_summary':('faecal','Diversity and ordination tests'),
    'fig7_group_summaries':('faecal','Diversity and ordination by group'),
    'fig7_prevalence':('faecal','Species prevalence thresholds'),
    'fig7_species_effects':('faecal','Species associations across prevalence thresholds'),
}.items():
    pack(GALLERY / (fname+'.csv'),sec,title,'Figure data')

for fname,title in [('ora_results','Exploratory over-representation results'),('ora_summary','Over-representation mapping summary'),
        ('ora_deg_term_membership','Differentially expressed genes in annotated terms'),
        ('ora_deg_mapping_audit','Differentially expressed gene mapping'),('leading_membership','Leading-edge membership'),
        ('leading_candidate_audit','Prespecified pathway candidate coverage')]:
    pack(ORA/(fname+'.csv'),'by_tissue',title,'Pathway annotation')
pack(ORA/'leading_prespecified_candidates.csv','cross','Prespecified candidate pathways','Pathway annotation')
pack(ORA/'tissue_results.csv','cross','RNA gene and KEGG discovery counts','Tissue summaries')
pack(SUP/'Liver_hallmark_endpoint_sensitivity.csv','sensitivity','Liver Hallmark endpoint sensitivity','Endpoint sensitivity')
supplementary_gene_tables = {
    'S1_Liver': ('liver', 'Liver', ['heatmap_genes', 'leading_edge']),
    'S2_VAT': ('vat', 'VAT', ['heatmap_genes', 'leading_edge', 'annotation']),
    'S3_SAT': ('sat', 'SAT', ['heatmap_genes', 'annotation']),
}
supplementary_gene_labels = {
    'heatmap_genes': 'Heatmap gene selection',
    'leading_edge': 'Selected leading-edge genes',
    'annotation': 'Selected gene annotations',
}
for prefix, (section, tissue_label, datasets) in supplementary_gene_tables.items():
    for dataset in datasets:
        path = SUP / f'{prefix}_{dataset}.csv'
        label = supplementary_gene_labels[dataset]
        pack(path, section, f'{tissue_label} · {label}', 'Supplementary figure data')

transporter_dir = ROOT / 'publication_2026-12-01_liver_go_transporters/sources'
for fname,label in {
    'liver_GO_display':'Highlighted GO biological processes',
    'liver_transporter_adjusted_deseq2':'ABCG transporter adjusted estimates',
    'liver_transporter_wilcoxon':'ABCG transporter Wilcoxon comparisons',
    'liver_transporter_group_summary':'ABCG transporter expression by group',
}.items():
    pack(transporter_dir / (fname+'.csv'),'liver',label,'Transporter figure data')
for sec,name,short in [('liver','S1_Liver','Liver'),('vat','S2_VAT','VAT'),('sat','S3_SAT','SAT')]:
    pack(SUP / (name+'_PCA_summary.csv'),sec,short+' PCA sample sizes by study and group','Supplementary figure data')

# Every identifier-type column in these aggregate exports identifies a feature,
# pathway member or species. The sample and patient fields that are retained
# are counts. Check stratum domains to guard against accidental sample exports.
ALLOWED_ID_FIELDS = {
    'feature_id','ensembl_id','entrez_id','candidate_entrez_ids','species_id','overlap_entrez_ids'
}
EXPECTED_STRATA = {'Case','Control','2023','Batch1','Batch2','Batch4'}
for entry in MANIFEST:
    names = entry['columns']
    unknown_ids = [name for name in names if re.search(r'(?:^|_)(?:id|ids)$',name,re.I) and name not in ALLOWED_ID_FIELDS]
    if unknown_ids:
        raise ValueError(f'Unexpected identifier columns in {entry["source"]}: {unknown_ids}')
    with gzip.open(entry['file'],'rt',encoding='utf-8',newline='') as source:
        reader = csv.reader(source)
        if next(reader) != names:
            raise ValueError(f'Header round-trip mismatch in {entry["source"]}')
        stratum = names.index('stratum') if 'stratum' in names else None
        n = 0
        for row in reader:
            n += 1
            if len(row) != len(names):
                raise ValueError(f'Column count mismatch in {entry["source"]}')
            if stratum is not None and row[stratum] not in EXPECTED_STRATA:
                raise ValueError(f'Unexpected stratum in {entry["source"]}')
        if n != entry['rows']:
            raise ValueError(f'Row count mismatch in {entry["source"]}')
for source, n_source in SOURCE_COUNTS.items():
    n_exported = sum(x['rows'] for x in MANIFEST if x['source'] == source and x['group'] != 'Bile acids')
    if n_exported != n_source:
        raise ValueError(f'Split tables for {source} contain {n_exported}/{n_source} rows')
path = OUT / 'table_manifest.json'
path.write_text(json.dumps(MANIFEST,ensure_ascii=False),encoding='utf-8')
print(f'{len(MANIFEST)} tables, {sum(m["rows"] for m in MANIFEST):,} rows, {sum(m["bytes"] for m in MANIFEST)/1024**2:.1f} MiB compressed; {path}')
