"""Build the offline GALLSTONEY figure and table atlas from the reviewed local release."""

import argparse
import base64
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from exhibits import MANUSCRIPT, RELEASE, SUPPLEMENT, WORD_NS, build_exhibits

HERE = Path(__file__).resolve().parent
ASSAYS = {'Liver': 'liver', 'vFat': 'vat', 'subFat': 'sat', 'Jejunum': 'jejunum',
          'metabolomics': 'plasma', 'microbiome': 'faecal'}


def records(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def sample_counts(root):
    canonical = root / RELEASE / 'canonical'
    flow = [r for r in records(canonical / 'cohort_flow.csv') if r['cohort_variant'] == 'strict_primary']

    def count(groups):
        return sum(int(r['n']) for r in flow if r['group'] in groups)

    classified = count({'Case', 'Control'})
    counts = dict(retained=sum(int(r['n']) for r in flow), eligible=classified + count({'Unclassified'}),
                  classified=classified)
    pop = {key: [0, 0] for key in ASSAYS.values()}
    for r in records(canonical / 'assay_availability.csv'):
        pop[ASSAYS[r['assay']]][['Case', 'Control'].index(r['group'])] = int(r['n'])
    matched = records(root / 'publication_2026-12-08_nature_figure_gallery/source_data/fig1_matched_liver_plasma.csv')
    by_group = {r['group']: int(r['n']) for r in matched}
    pop['integration'] = [by_group['Case'], by_group['Control']]
    pop['clinical'] = [count({'Case'}), count({'Control'})]
    return counts, pop


def extract_manuscript_tables(root):
    with ZipFile(root / MANUSCRIPT) as archive:
        body = ET.fromstring(archive.read('word/document.xml')).find('w:body', WORD_NS)

    def text(node):
        return ''.join(t.text or '' for t in node.findall('.//w:t', WORD_NS))

    children = list(body)
    tables = []
    for pos, element in enumerate(children):
        if element.tag != '{' + WORD_NS['w'] + '}tbl':
            continue
        rows = [[text(c) for c in r.findall('w:tc', WORD_NS)] for r in element.findall('w:tr', WORD_NS)]
        notes = []
        for item in children[pos+1:]:
            para = text(item)
            if not para.strip() or para.startswith(('Table ', 'Figure ', 'References')):
                break
            notes.append(para)
        tables.append(dict(title=text(children[pos-1]), headers=rows[0], rows=rows[1:],
                           numeric=[1, 2, 3], notes=notes))
    if len(tables) != 2 or not all(t['title'].startswith(f'Table {i}.') for i, t in enumerate(tables, 1)):
        raise ValueError('The two expected numbered manuscript tables could not be verified.')
    return tables


def add_table(build, tables, item, source):
    path = build / f'extra{len(tables)}.csv.gz'
    with gzip.open(path, 'wt', encoding='utf-8', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(item['headers'])
        writer.writerows(item['rows'])
    tables.append(dict(section='cohort', title=item['title'], group='Manuscript and cohort tables',
                       rows=len(item['rows']), columns=item['headers'], source=str(source), file=str(path)))


def catalog(root, build):
    t1, t2 = extract_manuscript_tables(root)
    tables = json.loads((build / 'table_manifest.json').read_text(encoding='utf-8'))
    figures = build_exhibits(root, build)
    scans = dict(title='DIABAR gallbladder ultrasound follow-up',
                 headers=['Population', 'Participants', 'Year 1 scan', 'Year 2 scan', 'Both scans', 'Both results'],
                 rows=[list(r.values()) for r in records(build / 'ultrasound.csv')], numeric=[1, 2, 3, 4, 5],
                 notes=['V4 and V5 are the nominal one- and two-year visits. “Both scans” requires the ultrasound-performed field at each visit. “Both results” additionally requires a recorded gallstone finding at both visits. Source: DIABAR CASTOR export, 24 March 2026.'])
    for item, source in [(t1, MANUSCRIPT), (t2, MANUSCRIPT), (scans, 'DIABAR CASTOR export, 24 March 2026')]:
        add_table(build, tables, item, source)
    counts, pop = sample_counts(root)
    documents = []
    for prefix, entries in [('table', tables), ('figure', figures)]:
        for i, obj in enumerate(entries):
            obj['id'] = prefix + str(i+1)
            key = ('payload-' if prefix == 'table' else 'image-') + obj['id']
            documents.append((key, Path(obj.pop('file'))))
    documents.append(('supplement', root / SUPPLEMENT))
    return dict(t1=t1, t2=t2, scans=scans, counts=counts, pop=pop, figures=figures, tables=tables), documents


def write_html(destination, meta, documents):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent, suffix='.partial', delete=False) as out:
        temp = Path(out.name)
        try:
            out.write((HERE / 'layout.html').read_bytes())
            out.write(b'<script type="application/json" id="catalog">')
            meta_json = json.dumps(meta, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
            out.write(meta_json.encode() + b'</script>\n')
            for key, path in documents:
                out.write(f'<script type="application/octet-stream" id="{key}">'.encode())
                out.write(base64.b64encode(path.read_bytes()))
                out.write(b'</script>\n')
            for code in ('explorer.js', 'atlas.js'):
                out.write(b'<script>\n' + (HERE / code).read_bytes() + b'\n</script>\n')
            out.write(b'</body></html>\n')
            out.close()
            temp.replace(destination)
        finally:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-root', required=True, type=Path, help='Local GALLSTONEY results archive')
    parser.add_argument('--output', type=Path, required=True, help='Destination HTML file')
    parser.add_argument('--diabar-workbook', type=Path, help='Override the private CASTOR workbook location')
    args = parser.parse_args()
    root = args.project_root.resolve(strict=True)
    destination = args.output.resolve()
    if destination.suffix.lower() != '.html':
        parser.error('Output must be an HTML filename.')
    with tempfile.TemporaryDirectory(prefix='gallstoney-atlas-') as temp:
        build = Path(temp)
        for script in ('ultrasound_counts.R', 'plot_jejunum.R', 'plot_clinical_plasma.R'):
            command = ['Rscript', '--vanilla', str(HERE / script), str(root), str(build)]
            if script == 'ultrasound_counts.R' and args.diabar_workbook:
                command.append(str(args.diabar_workbook.resolve(strict=True)))
            subprocess.run(command, check=True)
        subprocess.run([sys.executable, str(HERE / 'tables.py'), str(root), str(build)], check=True)
        meta, documents = catalog(root, build)
        write_html(destination, meta, documents)
    print(f'Created {destination.name} with {len(meta["figures"])} visual exhibits and {len(meta["tables"])} browsable tables.')


if __name__ == '__main__':
    main()
