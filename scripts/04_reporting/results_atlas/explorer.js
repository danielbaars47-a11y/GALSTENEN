/* Offline results explorer. The manifest contains metadata; only the selected
   CSV is decompressed. All strings from the tables are inserted as text. */
function mountExplorer(host, section, tables, preferredId) {
  if (host.disposeExplorer) host.disposeExplorer();
  host.replaceChildren();
  const subset = tables.filter(table => table.section === section);
  const el = (tag, cls, value) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (value !== undefined) node.textContent = value;
    return node;
  };
  if (!subset.length) {
    host.append(el('p', 'notes', 'No tables in this section.'));
    return;
  }
  const names = new Map([
    ['feature_name','Gene'], ['feature_id','Feature ID'], ['display_name','Analyte'],
    ['species_name','Species'], ['estimate','Estimate'], ['wald_ci_low','95% CI lower'],
    ['wald_ci_high','95% CI upper'], ['ci_low','CI lower'], ['ci_high','CI upper'],
    ['p_value','P'], ['adj_p_value_revision','Revised q'], ['adj_p_value','Adjusted P'],
    ['q_value','q'], ['set_size','Set size'], ['rna_pathway','Liver pathway'],
    ['metabolomics_pathway','Plasma pathway'], ['n_model','Model N'],
    ['estimate_type','Estimate type'], ['n_cases','Cases'], ['n_controls','Controls']
  ]);
  const label = key => names.get(key) || key.replace(/_/g,' ');
  function field(text, control) {
    const node = el('label','field',text);
    node.append(control);
    return node;
  }
  function options(select, choices) {
    select.replaceChildren(...choices.map(([value, name]) => new Option(name, value)));
  }
  const picker = el('div','picker');
  const groups = el('select'), datasets = el('select');
  picker.append(field('Table group',groups),field('Dataset and model',datasets));
  const tools = el('div','tableTools');
  const filter = el('input'); filter.type = 'search'; filter.placeholder = 'Search this table';
  const columns = el('select');
  options(columns,[['key','Key columns'],['all','All columns']]);
  const download = el('button',null,'Download full CSV');
  tools.append(field('Filter rows',filter),field('Columns',columns),download);
  const source = el('p','notes'), note = el('p','notes');
  const pager = el('div','pager'), status = el('span'), buttons = el('div','toolbar');
  status.setAttribute('aria-live','polite');
  const previous = el('button',null,'Previous'), next = el('button',null,'Next');
  buttons.append(previous,next); pager.append(status,buttons);
  const wrap = el('div','datawrap'); wrap.style.overflow='auto';
  const table = el('table','scientific'); wrap.append(table);
  host.append(picker,tools,source,note,pager,wrap);
  const size = 25, format = n => n.toLocaleString('en-US');
  const groupsList = [...new Set(subset.map(item => item.group))];
  options(groups,groupsList.map(name=>[name,name]));
  let item, heading=[], rows=[], searchIndex=[], indexes=[], keyOrder=[], numericColumns=new Map();
  let selectedSort=-1, ascending=true, page=0, controller, csvBlob, timer;
  const yieldToBrowser = () => new Promise(resolve => setTimeout(resolve,0));
  const abort = () => { if (controller) controller.abort(); clearTimeout(timer); };
  function reset() {
    rows=[]; searchIndex=[]; indexes=[]; heading=[]; keyOrder=[];
    numericColumns=new Map(); selectedSort=-1; ascending=true; page=0;
    csvBlob=null; table.replaceChildren(); wrap.scrollTop=0; wrap.scrollLeft=0;
    previous.disabled=true; next.disabled=true; download.disabled=true; filter.disabled=true;
  }
  // Release decoded rows and pending reads if the surrounding section is replaced.
  const watcher = new MutationObserver(() => {
    if (!host.isConnected || !host.contains(picker)) dispose();
  });
  function dispose() {
    abort(); watcher.disconnect(); reset();
    if (host.disposeExplorer === dispose) delete host.disposeExplorer;
  }
  host.disposeExplorer=dispose;
  watcher.observe(document.body,{childList:true,subtree:true});

  // RFC 4180, including doubled quotes, embedded line breaks, CRLF and trailing empty cells.
  async function parseCSV(text, signal) {
    const result=[];
    let row=[], fragments=[], quoted=false, start=0, i=0;
    if (text.charCodeAt(0)===0xFEFF) start=i=1;
    let checkpoint=i+262144;
    function finishField(end) {
      const tail=text.slice(start,end);
      row.push(fragments.length ? fragments.join('')+tail : tail);
      fragments=[];
    }
    while (i<text.length) {
      if (i>=checkpoint) {
        signal.throwIfAborted(); await yieldToBrowser(); signal.throwIfAborted();
        checkpoint=i+262144;
      }
      const c=text.charCodeAt(i);
      if (c===34) {
        if (quoted && text.charCodeAt(i+1)===34) {
          fragments.push(text.slice(start,i),'"'); i+=2; start=i; continue;
        }
        fragments.push(text.slice(start,i)); quoted=!quoted; start=++i; continue;
      }
      if (!quoted && (c===44 || c===10 || c===13)) {
        finishField(i);
        if (c!==44) { result.push(row); row=[]; }
        if (c===13 && text.charCodeAt(i+1)===10) i++;
        start=++i; continue;
      }
      i++;
    }
    if (quoted) throw new Error('Unclosed quote in CSV.');
    if (row.length || start<i || fragments.length) {
      finishField(i); result.push(row);
    }
    return result;
  }
  function orderKeys() {
    const priority = heading.includes('estimate') || heading.includes('p_value')
      ? ['feature_name','display_name','species_name','species_id','rna_pathway','metabolomics_pathway',
         'pathway','outcome','visit','feature_id','estimate','wald_ci_low','wald_ci_high','ci_low','ci_high',
         'p_value',heading.includes('adj_p_value_revision')?'adj_p_value_revision':'adj_p_value','q_value',
         'n_model','collection','set_size'] : [];
    const keyIndices=priority.map(key=>heading.indexOf(key)).filter(i=>i>=0);
    return [...new Set([...keyIndices,...heading.map((key,i)=>i)])];
  }
  const missing = value => value==='' || /^(NA|NaN|N\/A|null)$/i.test(value);
  function isNumeric(index) {
    if (!numericColumns.has(index)) {
      let seen=false, numeric=true;
      for (const row of rows) {
        const value=row[index];
        if (missing(value)) continue;
        if (!Number.isFinite(Number(value))) { numeric=false; break; }
        seen=true;
      }
      numericColumns.set(index,numeric && seen);
    }
    return numericColumns.get(index);
  }
  function sortRows() {
    if (selectedSort<0) return;
    const k=selectedSort, numeric=isNumeric(k), sign=ascending?1:-1;
    indexes.sort((a,b)=>{
      const x=rows[a][k], y=rows[b][k];
      const xm=missing(x), ym=missing(y);
      if (xm || ym) return Number(xm)-Number(ym) || a-b;
      const diff=numeric?Number(x)-Number(y):x.localeCompare(y);
      return sign*diff || a-b;
    });
  }
  function cellText(value, numeric) {
    if (!numeric || missing(value)) return value;
    const n=Number(value);
    if (value.length < 9 || Number.isInteger(n)) return value;
    if (n!==0 && Math.abs(n)<0.001) return n.toExponential(3);
    return String(Number(n.toPrecision(5)));
  }
  function render() {
    if (!heading.length) return;
    const shown=columns.value==='all'?keyOrder:keyOrder.slice(0,10);
    const head=el('thead'), headRow=el('tr');
    for (const k of shown) {
      const th=el('th', isNumeric(k)?'num':null); th.scope='col';
      const sortIndicator=k===selectedSort?(ascending?' ↑':' ↓'):'';
      const button=el('button',null,label(heading[k])+sortIndicator);
      button.title='Sort by '+heading[k];
      th.setAttribute('aria-sort',k!==selectedSort?'none':ascending?'ascending':'descending');
      button.onclick=() => {
        ascending=k===selectedSort?!ascending:true; selectedSort=k;
        page=0; sortRows(); render(); headFocus(k);
      };
      button.dataset.key=String(k); th.append(button); headRow.append(th);
    }
    head.append(headRow);
    const body=el('tbody'), first=page*size, last=Math.min(first+size,indexes.length);
    for(let i=first;i<last;i++) {
      const tr=el('tr'), row=rows[indexes[i]];
      for (const k of shown) {
        const num=isNumeric(k), td=el('td',num?'num':null), full=row[k];
        const value=el('div','val',cellText(full,num));
        if (num && value.textContent!==full) value.title=full;
        td.append(value); tr.append(td);
      }
      body.append(tr);
    }
    table.replaceChildren(head,body); table.setAttribute('aria-label',item.title);
    status.textContent=indexes.length ? format(first+1)+'–'+format(last)+' of '+format(indexes.length)+' rows' : 'No matching rows';
    if (indexes.length!==rows.length) status.textContent+=' ('+format(rows.length)+' total)';
    previous.disabled=page===0; next.disabled=last>=indexes.length; wrap.scrollTop=0;
  }
  function headFocus(k) {
    const button=table.querySelector('button[data-key="'+k+'"]');
    if (button) button.focus({preventScroll:true});
  }
  function applyFilter() {
    const query=filter.value.trim().toLowerCase();
    if (query && !searchIndex.length) searchIndex=rows.map(row=>row.join('\t').toLowerCase());
    indexes=[];
    for (let i=0;i<rows.length;i++) if (!query || searchIndex[i].includes(query)) indexes.push(i);
    page=0; sortRows(); render();
  }
  previous.onclick=()=>{ if (page>0) {page--;render();} };
  next.onclick=()=>{ if ((page+1)*size<indexes.length) {page++;render();} };
  columns.onchange=render;
  filter.oninput=()=>{clearTimeout(timer); timer=setTimeout(applyFilter,100);};
  download.onclick=()=>{
    if (!csvBlob) return;
    const url=URL.createObjectURL(csvBlob);
    const link=el('a'); link.href=url;
    link.download=(section+'-'+item.title).toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/-$/,'')+'.csv';
    link.click(); setTimeout(()=>URL.revokeObjectURL(url),2000);
  };
  async function load(id) {
    abort(); reset(); filter.value='';
    item=subset.find(dataset=>dataset.id===id);
    if (!item) return;
    const chosen=item; controller=new AbortController(); const signal=controller.signal;
    status.textContent='Loading table…';
    source.textContent='Source: '+chosen.source+' · '+format(chosen.rows)+' rows';
    const revised=chosen.columns.includes('adj_p_value_revision');
    note.textContent=revised?'Revised q uses the archived multiple-testing family. Use this column for RNA discovery calls.':'';
    note.hidden=!revised;
    try {
      const payload=document.getElementById('payload-'+id);
      if (!payload) throw new Error('Embedded data are missing.');
      if (typeof DecompressionStream!=='function') throw new Error('Open the atlas in a current version of Chrome, Edge, Firefox or Safari to read compressed tables.');
      let binary=atob(payload.textContent.trim());
      const bytes=Uint8Array.from(binary,character=>character.charCodeAt(0)); binary='';
      const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'),{signal});
      const blob=await new Response(stream,{headers:{'Content-Type':'text/csv;charset=utf-8'}}).blob();
      signal.throwIfAborted();
      const parsed=await parseCSV(await blob.text(),signal);
      signal.throwIfAborted();
      const keys=parsed.shift();
      if (!keys || keys.length!==chosen.columns.length || keys.some((key,i)=>key!==chosen.columns[i]) ||
          parsed.length!==chosen.rows || parsed.some(row=>row.length!==keys.length)) {
        throw new Error('Embedded CSV dimensions do not match the manifest.');
      }
      csvBlob=blob; rows=parsed; heading=keys; keyOrder=orderKeys();
      download.disabled=false; filter.disabled=false;
      applyFilter();
    } catch (error) {
      if (!signal.aborted) status.textContent='Table unavailable. '+error.message;
    }
  }
  function chooseGroup(group,id) {
    const datasetsHere=subset.filter(t=>t.group===group);
    options(datasets,datasetsHere.map(t=>[t.id,t.title]));
    const chosen=datasetsHere.find(t=>t.id===id) || datasetsHere[0];
    datasets.value=chosen.id; load(chosen.id);
  }
  groups.onchange=()=>chooseGroup(groups.value);
  datasets.onchange=()=>load(datasets.value);
  const first=subset.find(t=>t.id===preferredId)||subset[0];
  groups.value=first.group; chooseGroup(first.group,first.id);
}
