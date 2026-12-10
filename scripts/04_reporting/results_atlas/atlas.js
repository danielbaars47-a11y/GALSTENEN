'use strict';

const atlas = JSON.parse(document.getElementById('catalog').textContent);
const byId = id => document.getElementById(id);

const sections = {
 overview: ['Study overview', 'Study', 'Gallstone formation after bariatric surgery', 'Baseline tissue and plasma measurements in BARIA and DIABAR participants with subsequent gallstone follow-up.'],
 cohort: ['Cohort and baseline', 'Study', 'Cohort and baseline', 'Participant selection, baseline characteristics, ultrasound coverage and overlap between assays.'],
 liver: ['Liver RNA', 'Tissue RNA', 'Liver RNA', 'Differential expression and pathway enrichment in baseline liver biopsies. Effects compare subsequent cases with strict controls.'],
 vat: ['Visceral adipose RNA', 'Tissue RNA', 'Visceral adipose RNA', 'Gene-level estimates and pathway enrichment in visceral fat collected during bariatric surgery.'],
 sat: ['Subcutaneous adipose RNA', 'Tissue RNA', 'Subcutaneous adipose RNA', 'Gene-level estimates and pathway enrichment in subcutaneous fat collected during bariatric surgery.'],
 jejunum: ['Jejunal RNA', 'Tissue RNA', 'Jejunal RNA', 'Differential expression and pathway enrichment in jejunal tissue. The three secondary tissues share the published multiple-testing families.'],
 cross: ['Cross-tissue pathways', 'Tissue RNA', 'Cross-tissue pathways', 'Hallmark enrichment in liver, visceral fat and subcutaneous fat, with the hepatic PPAR signalling leading edge. Differences between tissue-specific estimates are descriptive.'],
 plasma: ['Fasting plasma', 'Other analyses', 'Fasting plasma metabolomics', 'Case–control differences in fasting baseline plasma, with detection, imputation and pathway analyses.'],
 faecal: ['Faecal microbiome', 'Other analyses', 'Faecal metagenomics', 'Group-only community diversity and ordination analyses accompany the adjusted species-level estimates.'],
 integration: ['Liver and plasma', 'Other analyses', 'Matched liver and plasma', 'Partial correlations between hepatic Hallmark scores and fasting plasma superpathway scores in participants with both assays.'],
 clinical: ['Clinical follow-up', 'Other analyses', 'Clinical follow-up', 'Adjusted case–control contrasts by scheduled visit. Sample sizes vary by visit, outcome and model.'],
 sensitivity: ['Sensitivity and supplement', 'Other analyses', 'Sensitivity analyses and supplement', 'Alternative endpoint definitions, comparison with the BARIA-only liver analysis, and supplementary pathway methods. Tissue-specific model results are also available under each tissue.']
};

const scope = {
  liver: 'Gene expression, Hallmark, KEGG and GO',
  vat: 'Gene expression and pathway enrichment',
  sat: 'Gene expression and pathway enrichment',
  jejunum: 'Gene expression and pathway enrichment',
  plasma: 'Metabolites, bile acids and pathways',
  faecal: 'Diversity, community composition and species',
  integration: 'Matched liver and plasma pathway correlations',
  clinical: 'Longitudinal clinical contrasts'
};

const formatCount = value => Number(value).toLocaleString('en-US');

function create(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}

function link(text, href, className) {
  const element = create('a', text, className);
  element.href = href;
  return element;
}

function action(text, handler) {
  const button = create('button', text);
  button.type = 'button';
  button.onclick = handler;
  return button;
}

function note(text) {
  return create('p', text, 'notes');
}

function statBlock(entries) {
  const block = create('div', undefined, 'stats');
  for (const [value, label] of entries) {
    const item = create('div', undefined, 'stat');
    item.append(create('strong', value), create('span', label));
    block.append(item);
  }
  return block;
}

function simpleTable(headers, rows, numeric = []) {
  const wrapper = create('div', undefined, 'wrap');
  const table = create('table', undefined, 'static');
  const heading = table.createTHead().insertRow();
  headers.forEach((value, index) => {
    const cell = create('th', value, numeric.includes(index) ? 'num' : '');
    cell.scope = 'col';
    heading.append(cell);
  });
  const body = table.createTBody();
  for (const row of rows) {
    const line = body.insertRow();
    row.forEach((value, index) => {
      const cell = line.insertCell();
      cell.textContent = value;
      if (numeric.includes(index)) cell.className = 'num';
    });
  }
  wrapper.append(table);
  return wrapper;
}

function staticTable(host, item) {
  host.append(create('h3', item.title, 'staticHdr'), simpleTable(item.headers, item.rows, item.numeric));
  for (const paragraph of item.notes || []) host.append(note(paragraph));
}

function downloadPayload(element, mime, filename) {
  const binary = atob(element.textContent.trim());
  const bytes = Uint8Array.from(binary, character => character.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes], {type: mime}));
  const anchor = link(filename, url);
  anchor.download = filename;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}

function buildNavigation() {
  const rail = byId('rail');
  const picker = byId('navSelect');
  let previousGroup;
  for (const [key, [title, group]] of Object.entries(sections)) {
    if (previousGroup !== group) rail.append(create('span', group, 'label'));
    previousGroup = group;
    const anchor = link(title, '#' + key);
    anchor.dataset.s = key;
    rail.append(anchor);
    picker.append(new Option(title, key));
  }
  picker.onchange = event => { location.hash = event.target.value; };
}

function showOverview(host) {
  host.append(statBlock([
    [formatCount(atlas.counts.retained), 'Records assessed for eligibility'],
    [formatCount(atlas.counts.eligible), 'Baseline-eligible participants'],
    [formatCount(atlas.counts.classified), 'Classified cases and controls']
  ]));
  const populationHeading = create('div', undefined, 'sectionhead');
  populationHeading.append(create('h2', 'Analysis populations'));
  host.append(populationHeading);
  const wrapper = simpleTable(['Analysis', 'Cases', 'Controls', 'Total', 'Figures and results'], [], [1, 2, 3]);
  const body = wrapper.querySelector('tbody');
  for (const [key, description] of Object.entries(scope)) {
    const [cases, controls] = atlas.pop[key];
    const row = body.insertRow();
    row.insertCell().append(link(sections[key][0], '#' + key));
    for (const count of [cases, controls, cases + controls]) {
      const cell = row.insertCell();
      cell.className = 'num';
      cell.textContent = formatCount(count);
    }
    row.insertCell().textContent = description;
  }
  host.append(wrapper, note(
    'The same participant can contribute to several assays. Clinical counts describe the classified population before outcome-specific missingness.'
  ));
  const evidenceHeading = create('div', undefined, 'sectionhead');
  evidenceHeading.append(create('h2', 'Evidence across analyses'));
  host.append(evidenceHeading, simpleTable(atlas.t2.headers, atlas.t2.rows, [1, 2, 3]));
  for (const paragraph of atlas.t2.notes) host.append(note(paragraph));
  host.append(link('Open clinical selection and baseline Table 1', '#cohort/tables', 'linkbtn'));
}

let focusBeforeModal;

function openFigure(figure, image) {
  focusBeforeModal = document.activeElement;
  byId('fullimg').src = image.src;
  byId('fullimg').alt = figure.title;
  byId('modalTitle').textContent = figure.title;
  byId('zoomwrap').classList.remove('detail');
  byId('zoom').textContent = 'Zoom in';
  byId('modal').showModal();
}

function showFigures(host, section, figures) {
  for (const figure of figures) {
    const panel = create('figure', undefined, 'plate');
    const heading = create('div', undefined, 'platehdr');
    heading.append(create('span', figure.kind, 'kind'), create('h3', figure.title));
    const image = create('img', undefined, 'art');
    image.loading = 'lazy';
    image.alt = figure.title;
    const payload = byId('image-' + figure.id);
    image.src = 'data:image/png;base64,' + payload.textContent.trim();
    const enlarge = action('', () => openFigure(figure, image));
    enlarge.className = 'artbutton';
    enlarge.setAttribute('aria-label', 'Enlarge ' + figure.title);
    enlarge.append(image);
    const caption = create('figcaption', figure.caption, 'caption');
    const actions = create('div', undefined, 'actionrow');
    actions.append(
      action('Enlarge', () => openFigure(figure, image)),
      action('Download PNG', () => downloadPayload(payload, 'image/png', figure.id + '.png'))
    );
    panel.append(heading, enlarge, caption, actions);
    host.append(panel);
  }
  if (section === 'liver') host.append(link('See Figure 2 and the hepatic PPAR leading edge', '#cross', 'linkbtn'));
  if (section === 'cohort') staticTable(host, atlas.scans);
}

function showTables(host, section, preferredId) {
  if (section === 'cohort') {
    staticTable(host, atlas.t1);
    staticTable(host, atlas.scans);
    host.append(create('h2', 'Cohort tables', 'staticHdr'));
  }
  if (section === 'sensitivity') {
    host.append(note('The issued supplementary Table S1 is displayed in full under Figures. The evidence tables below include its supporting analyses.'));
  }
  const explorer = create('div', undefined, 'viewerbox');
  host.append(explorer);
  mountExplorer(explorer, section, atlas.tables, preferredId);
}

function showSection(host, section, tab, preferredId) {
  const population = atlas.pop[section];
  if (population) {
    const [cases, controls] = population;
    host.append(statBlock([
      [formatCount(cases + controls), 'Participants'],
      [formatCount(cases), 'Cases'],
      [formatCount(controls), 'Strict controls']
    ]));
  }
  const figures = atlas.figures.filter(item => item.section === section);
  const tableCount = atlas.tables.filter(item => item.section === section).length;
  const view = tab === 'tables' || !figures.length ? 'tables' : 'figures';
  const tabs = create('div', undefined, 'tabs');
  for (const [key, label, count] of [['figures', 'Figures', figures.length], ['tables', 'Tables', tableCount]]) {
    if (!count) continue;
    const button = action(label + ' (' + count + ')', () => { location.hash = section + '/' + key; });
    if (key === view) button.classList.add('chosen');
    button.setAttribute('aria-pressed', String(key === view));
    tabs.append(button);
  }
  host.append(tabs);
  if (section === 'sensitivity') {
    host.append(action('Download complete supplementary PDF', () =>
      downloadPayload(byId('supplement'), 'application/pdf', 'GALLSTONEY_supplement.pdf')));
  }
  if (view === 'tables') showTables(host, section, preferredId);
  else showFigures(host, section, figures);
}

function route() {
  const [requested, tab, preferredId] = location.hash.slice(1).split('/');
  const section = Object.hasOwn(sections, requested) ? requested : 'overview';
  const host = byId('content');
  host.querySelector('.viewerbox')?.disposeExplorer?.();
  host.replaceChildren();
  const [navLabel, group, title, intro] = sections[section];
  host.append(
    create('span', group === 'Study' ? 'BARIA and DIABAR' : group, 'kicker'),
    create('h1', title),
    create('p', intro, 'lead')
  );
  for (const anchor of document.querySelectorAll('#rail a')) {
    if (anchor.dataset.s === section) anchor.setAttribute('aria-current', 'page');
    else anchor.removeAttribute('aria-current');
  }
  byId('navSelect').value = section;
  if (section === 'overview') showOverview(host);
  else showSection(host, section, tab, preferredId);
  host.append(create('footer',
    'GALLSTONEY  ·  Combined BARIA and DIABAR analysis, 30 November 2026  ·  Manuscript version 3, 9 December 2026', 'foot'
  ));
  document.title = navLabel + ' | GALLSTONEY';
  window.scrollTo(0, 0);
}

byId('close').onclick = () => byId('modal').close();
byId('modal').onclose = () => {
  byId('fullimg').removeAttribute('src');
  focusBeforeModal?.focus();
};
byId('zoom').onclick = () => {
  const enlarged = byId('zoomwrap').classList.toggle('detail');
  byId('zoom').textContent = enlarged ? 'Fit figure' : 'Zoom in';
};
buildNavigation();
window.addEventListener('hashchange', route);
route();
