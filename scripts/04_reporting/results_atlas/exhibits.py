"""Index manuscript figures, render the issued supplement and add current atlas plots.

Usage: python exhibits.py PROJECT_ROOT BUILD_DIR
The two R plotting scripts must populate BUILD_DIR/rna/ and BUILD_DIR/nonrna/ first.
Only the manifest and PDF-derived PNGs are written. Numerical sources remain read-only.
"""

import argparse
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pypdfium2 as pdfium
from pypdf import PdfReader


MANUSCRIPT_DIR = Path('docs/manuscript/revision_2026-12-08_combined')
MANUSCRIPT = MANUSCRIPT_DIR / 'GALLSTONEY_manuscript_2026-12-09_combined_v3.docx'
SUPPLEMENT = MANUSCRIPT_DIR / 'GALLSTONEY_supplementary_material_2026-12-08.pdf'
GALLERY = Path('publication_2026-12-08_nature_figure_gallery/figures')
RELEASE = Path('analysis_2026-11-30_combined_adjusted')
CANONICAL = RELEASE / 'canonical'
WORD_NS = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
}
MAIN_FIGURES = [
    ('liver', 'fig2_rna'), ('cross', 'fig3_pathways'), ('vat', 'fig5_vat'),
    ('sat', 'fig6_sat'), ('plasma', 'fig4_plasma'), ('faecal', 'fig7_faecal'),
]
SUPPLEMENT_PAGES = [
    ('liver', 'Liver RNA sequencing',
     'Group-blind PCA, a heatmap of the highest-ranked genes and leading-edge genes shared by cholesterol efflux and reverse cholesterol transport sets.'),
    ('vat', 'Visceral adipose RNA sequencing',
     'PCA, expression heatmap, GO and KEGG annotations, and the leading-edge genes from the reverse cholesterol transport set.'),
    ('sat', 'Subcutaneous adipose RNA sequencing',
     'PCA, expression heatmap and GO and KEGG annotations of the differentially expressed features.'),
    ('plasma', 'Fasting plasma metabolomics',
     'PCA by analytical batch and case status. Selected metabolite effects have pointwise moderated 95% confidence intervals.'),
    ('faecal', 'Faecal species profiles',
     'PCA of transformed species abundances and adjusted effects for species selected by nominal P value.'),
    ('sensitivity', 'Ranked enrichment and supplementary CAMERA',
     'Discoveries in liver, visceral fat and subcutaneous fat and adjusted P values from fgsea and matrix CAMERA for the primary liver Hallmarks.'),
    ('sensitivity', 'Liver Hallmark sensitivity to outcome definition',
     'Signed enrichment scores for the primary liver Hallmarks under the strict, ultrasound-confirmed case and final-visit-negative control definitions.'),
    ('sensitivity', 'Supplementary pathway and sensitivity analyses',
     'RNA tissues, plasma pathway method comparisons, procedure sensitivity and valid bootstrap counts for the matched liver–plasma analysis.'),
]


def exhibit(section, title, caption, file, source, kind='Additional'):
    if not file.is_file():
        raise FileNotFoundError(file)
    return dict(section=section, title=title, caption=caption, file=str(file.resolve()),
                source=str(source), kind=kind)


def render_page(source, index, target, width):
    with pdfium.PdfDocument(source) as document:
        page = document[index]
        try:
            bitmap = page.render(scale=width / page.get_width())
            try:
                image = bitmap.to_pil().convert('RGB')
                image.save(target, optimize=True)
            finally:
                bitmap.close()
        finally:
            page.close()


def paragraph_text(paragraph):
    return ''.join(t.text or '' for t in paragraph.findall('.//w:t', WORD_NS)).strip()


def manuscript_figures(root):
    """Use the image relationship directly beneath each numbered manuscript heading."""
    with ZipFile(root / MANUSCRIPT) as archive:
        body = ET.fromstring(archive.read('word/document.xml'))
        relationships = ET.fromstring(archive.read('word/_rels/document.xml.rels'))
        targets = {element.get('Id'): element.get('Target') for element in relationships}
        paragraphs = body.findall('./w:body/w:p', WORD_NS)
        starts = [(i, paragraph_text(p)) for i, p in enumerate(paragraphs)
                  if re.match(r'^Figure \d+\. ', paragraph_text(p))]
        if len(starts) != len(MAIN_FIGURES):
            raise ValueError(f'Unexpected figure count in {MANUSCRIPT}: {len(starts)}')
        for number, ((i, title), (section, stem)) in enumerate(zip(starts, MAIN_FIGURES), 1):
            source = GALLERY / (stem + '.png')
            blip = paragraphs[i + 1].find('.//a:blip', WORD_NS)
            caption = paragraph_text(paragraphs[i + 2])
            if not title.startswith(f'Figure {number}. ') or blip is None or not caption:
                raise ValueError(f'Missing expected figure or caption at {title}')
            rid = blip.attrib['{' + WORD_NS['r'] + '}embed']
            if archive.read('word/' + targets[rid]) != (root / source).read_bytes():
                raise ValueError(f'{source} does not match the image embedded under {title}')
            yield exhibit(section, title, caption, root / source, source, 'Manuscript')


def supplement_pages(root, output):
    source = root / SUPPLEMENT
    reader = PdfReader(source)
    if len(reader.pages) != len(SUPPLEMENT_PAGES):
        raise ValueError(f'Unexpected page count in {SUPPLEMENT}')
    for number, (section, title, caption) in enumerate(SUPPLEMENT_PAGES, 1):
        label = f'Figure S{number}' if number <= 7 else 'Table S1'
        text = reader.pages[number - 1].extract_text()
        if label not in text or title not in text:
            raise ValueError(f'Unexpected heading on supplement page {number}')
        png = output / (label.replace(' ', '_') + '.png')
        render_page(source, number - 1, png, 1750)
        yield exhibit(section, f'{label}. {title}', caption, png,
                      f'{SUPPLEMENT.as_posix()}#page={number}', 'Supplement')


def build_exhibits(root, build):
    root, build = Path(root).resolve(), Path(build).resolve()
    output = build / 'exhibits'
    output.mkdir(parents=True, exist_ok=True)
    figures = list(manuscript_figures(root))
    flow = GALLERY / 'fig1_cohort.png'
    figures.append(exhibit('cohort', 'Participant selection and assay overlap',
        'Source records, baseline eligibility, cases and strict controls, and exact combinations of available assays.',
        root / flow, flow))
    figures.extend(supplement_pages(root, output))
    additional = [
        ('liver', 'Hepatic KEGG, Hallmark and GO biological processes',
         'Ranked pathway enrichment in liver. The GO panel selects positively enriched biological processes by adjusted P value.',
         Path('publication_2026-12-01_harmonized_rna_figures/figures/Liver.png')),
        ('liver', 'Hepatic ABCG transporter expression',
         'DESeq2-normalised counts for ABCG1, ABCG2, ABCG5 and ABCG8. Each panel uses a separate expression scale. The displayed group comparisons use unadjusted Wilcoxon rank-sum tests with BH correction across these four genes.',
         Path('publication_2026-12-01_liver_go_transporters/artwork/Liver_E.pdf')),
        ('liver', 'Effect size by mean liver expression',
         'The lower panel relates each adjusted case-minus-control log₂ fold change to mean normalised expression. The upper panel gives the accompanying Wald test.',
         RELEASE / 'publication/figures/Figure_2_liver_gene_expression.png'),
        ('faecal', 'Sensitivity of species effects to the prevalence threshold',
         'The lower panel compares adjusted effects for species shared by the 20% and 10% screens. The centred log-ratio reference depends on the species retained.',
         Path('publication_2026-12-01_pathway_figures/figures/Metagenomics.png')),
        ('sensitivity', 'Pathway method comparison in liver and plasma',
         'Adjusted P values for liver Hallmarks under fgsea and matrix CAMERA and for plasma sets under rank-only cameraPR and estimated-correlation matrix CAMERA. Dashed lines mark FDR 0.05.',
         RELEASE / 'publication/figures/Figure_S1_CAMERA_comparisons.png'),
    ]
    for section, title, caption, source in additional:
        image = root / source
        if source.suffix == '.pdf':
            image = output / 'Hepatic_ABCG.png'
            render_page(root / source, 0, image, 1660)
        figures.append(exhibit(section, title, caption, image, source))
    new_plots = [
        ('jejunum', 'Jejunal differential expression and KEGG enrichment', 'rna/jejunum',
         'rna/README.txt', 'rna_differential.csv; rna_pathways.csv; rna_diagnostics.csv'),
        ('plasma', 'Fasting plasma bile acids', 'nonrna/bile_acids',
         'nonrna/bile_acids.txt', 'metabolomics_differential.csv'),
        ('integration', 'Matched liver and plasma pathway correlations', 'nonrna/integration',
         'nonrna/integration.txt', 'integration_results.csv'),
        ('clinical', 'Adjusted clinical differences across visits', 'nonrna/clinical',
         'nonrna/clinical.txt', 'clinical_results.csv'),
    ]
    for section, title, stem, caption_path, sources in new_plots:
        paths = [CANONICAL / item for item in sources.split('; ')]
        for path in paths:
            if not (root / path).is_file():
                raise FileNotFoundError(path)
        caption = (build / caption_path).read_text(encoding='utf-8').strip()
        figures.append(exhibit(section, title, caption, build / (stem + '.png'),
                               ', '.join(path.as_posix() for path in paths)))
    manifest = build / 'exhibit_manifest.json'
    manifest.write_text(json.dumps(figures, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return figures


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project_root', type=Path)
    parser.add_argument('build_dir', type=Path)
    args = parser.parse_args()
    print(f'{len(build_exhibits(args.project_root, args.build_dir))} exhibits indexed.')
