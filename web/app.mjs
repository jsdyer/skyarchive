import {comparisonTool} from './comparison.mjs?v=3';
import {bandOf, wavelength, contains} from './bands.mjs';
let compareRecord;
const ids = id => document.getElementById(id);
const form = ids('filters');
const facets = ['a', 'b', 'c'];
const pageSize = 18;
let catalog;
let page = 1;
let visible = [];
let lookup = new Map();
const query = ids('query');
const dialog = ids('detail');
const um = ids('um');

function node(tag, value, className) {
  const el = document.createElement(tag);
  if (value !== undefined) el.textContent = value;
  if (className) el.className = className;
  return el;
}
function link(label, destination) {
  if (!destination) return null;
  try {
    const url = new URL(destination);
    if (url.protocol !== 'https:') return null;
    const a = node('a', label);
    Object.assign(a, {href: url.href, target: '_blank', rel: 'noopener noreferrer'});
    return a;
  } catch { return null; }
}
function normalize(value) {
  return String(value ?? '').normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}
function labelDate(value) {
  if (!value) return 'Date unavailable';
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return value;
  return new Intl.DateTimeFormat('en-CA', {dateStyle: 'medium', timeZone: 'UTC'}).format(new Date(value + 'T00:00:00Z'));
}
function details(record) {
  ids('detail-kicker').textContent = record.kicker;
  ids('detail-title').textContent = record.title;
  ids('detail-summary').textContent = record.summary || '';
  const image = ids('detail-image');
  ids('preview-error').hidden = true;
  image.hidden = true;
  image.removeAttribute('src');
  if (record.preview) {
    const verified = link('Preview', record.preview);
    if (verified) { image.src = verified.href; image.hidden = false; }
  }
  ids('detail-fields').replaceChildren(...Object.entries(record.fields || {}).flatMap(([name, value]) => value === '' || value == null ? [] : [node('dt', name), node('dd', value)]));
  ids('detail-links').replaceChildren(...record.links.map(item => link(item.label, item.url)).filter(Boolean));
  dialog.showModal();
}
function card(record) {
  const result = node('article', undefined, 'record');
  if (record.a === 'Webb (JWST)') result.dataset.webb = '';
  result.append(node('p', record.kicker, 'kicker'), node('h3', record.title));
  if (record.summary) result.append(node('p', record.summary, 'para'));
  const facts = node('div', undefined, 'facts');
  if (record.fields.Exposure) facts.append(node('strong', record.fields.Exposure + ' exposure', 'highlight'));
  facts.append(node('time', labelDate(record.date)));
  result.append(facts, node('p', record.fields['Observation ID'], 'observation-id'));
  const actions = node('div', undefined, 'actions');
  const detail = node('button', 'Details');
  detail.type = 'button';
  detail.setAttribute('aria-label', `Details for ${record.title}`);
  detail.addEventListener('click', () => details(record));
  const compare = node('button', 'Compare');
  compare.type = 'button';
  compare.setAttribute('aria-label', 'Compare observation ' + record.fields['Observation ID']);
  compare.addEventListener('click', () => compareRecord(record));
  actions.append(detail, compare);
  const source = link('Source ↗', record.links[0]?.url);
  if (source) actions.append(source);
  result.append(actions);
  return result;
}
function refresh(resetPage = true) {
  if (!catalog) return;
  if (resetPage) page = 1;
  const term = normalize(query.value);
  const words = term.split(' ').filter(Boolean);
  // Treat a complete catalogue designation as a field, so M1 does not include M104.
  const designation = value => normalize(value.split(' · ')[0]).replaceAll(' ', '');
  const exact = /^((messier|m|ngc|ic|abell|smacs) *[0-9]+|sn *[0-9]+[a-z])$/.test(term)
    ? term.replace('messier', 'm').replaceAll(' ', '') : '';
  const exactField = exact && catalog.records.some(r => designation(r.title) === exact);
  const selections = facets.map(key => ids(`facet-${key}`).value);
  const sort = ids('sort').value;
  const active = selections.some(Boolean) ? '' : normalize(query.value);
  for (const button of ids('quick').children) {
    button.setAttribute('aria-pressed', String(active === normalize(button.textContent)));
  }
  const wave = wavelength(um.value);
  const valid = wave !== undefined;
  um.setAttribute('aria-invalid', String(!valid));
  ids('all-bands').hidden = wave === null;
  for (const choice of ids('samples').children) {
    choice.setAttribute('aria-pressed', String(wave === Number(choice.dataset.um)));
  }
  const url = new URL(location.href);
  for (const [key, value] of [['q', query.value.trim()], ['um', wave != null ? String(wave) : ''], ['scope', selections[0]],
      ['type', selections[1]], ['target', selections[2]], ['sort', sort === 'recent' ? '' : sort]]) {
    if (value) url.searchParams.set(key, value);
    else url.searchParams.delete(key);
  }
  if (url.href !== location.href) history.replaceState(null, '', url);
  const candidates = catalog.records.filter(record =>
    (exactField ? designation(record.title) === exact : words.every(word => lookup.get(record).includes(word))) &&
    selections.every((value, index) => !value || value === record[facets[index]]));
  const missing = wave != null ? candidates.filter(r => !bandOf(r)).length : 0;
  ids('band-note').textContent = !valid ? 'Enter a positive number such as 1.4.' : wave === null
    ? 'Find ranges that include this value in micrometres.'
    : 'Includes the listed endpoints.' + (missing ? ' No range listed for '+missing+' of '+candidates.length+' records.' : '');
  visible = wave === null ? candidates : candidates.filter(record => valid && contains(bandOf(record), wave));
  ids('pair-matches').hidden = wave == null || visible.length < 2;
  visible.sort((a,b) => sort === 'title' ? a.title.localeCompare(b.title) :
    sort === 'old' ? (a.date || '9999').localeCompare(b.date || '9999') : (b.date || '').localeCompare(a.date || ''));
  const pages = Math.max(1, Math.ceil(visible.length / pageSize));
  page = Math.min(page, pages);
  const start = (page - 1) * pageSize;
  const end = Math.min(start + pageSize, visible.length);
  ids('records').replaceChildren(...visible.slice(start, end).map(card));
  const subject = [...selections, query.value.trim(), wave != null ? wave + ' µm' : ''].filter(Boolean).join(' · ');
  const matches = visible.length === 1 ? '1 match' : visible.length.toLocaleString() + ' matches';
  ids('status').textContent = !valid ? 'Enter a positive wavelength in micrometres or clear the wavelength.' : visible.length ? `${subject ? subject + ' · ' : ''}${matches} · showing ${start + 1}–${end}` : 'No matches. Try another search or reset the filters.';
  ids('export').disabled = visible.length === 0;
  ids('show-matches').disabled = visible.length === 0;
  ids('show-matches').textContent = visible.length ? 'See ' + matches + ' ↓' : 'No matches';
  ids('pagination').hidden = pages < 2;
  ids('page-label').textContent = `Page ${page} of ${pages}`;
  ids('previous').disabled = page === 1;
  ids('next').disabled = page >= pages;
}
function exportCsv() {
  const fields = ['Observation ID','Collection','Telescope','Instrument','Product type','Observation start (UTC)',
    'Right ascension','Declination','Wavelength range','Exposure','Target label at MAST','Sample checked (UTC)'];
  const rows = [['Target', ...fields, 'Archive preview', 'FITS product'],
    ...visible.map(r => [r.title, ...fields.map(key => r.fields[key]), r.preview, r.links.find(l => l.label.includes('FITS'))?.url])];
  const escape = value => {
    const text = String(value ?? '');
    const safe = /^[\s]*[=+\-@]/.test(text) ? "'" + text : text;
    return '"' + safe.replace(/"/g, '""') + '"';
  };
  const raw = rows.map(row => row.map(escape).join(',')).join('\r\n') + '\r\n';
  const url = URL.createObjectURL(new Blob([raw], {type: 'text/csv;charset=utf-8'}));
  const a = document.createElement('a');
  a.href = url;
  a.download = `${catalog.slug}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
function setup(data) {
  if (!Array.isArray(data.records) || data.records.length === 0) throw new Error('Missing index records');
  catalog = data;
  lookup = new Map(data.records.map(r => [r, normalize([
    r.title, r.summary, r.kicker, r.a, r.b, r.c, r.highlight, r.date, r.keywords, ...Object.values(r.fields || {})
  ].join(' '))]));
  ids('coverage').textContent = data.coverage;
  const range = data.checkedThrough && data.checkedThrough !== data.updated
    ? labelDate(data.updated) + ' – ' + labelDate(data.checkedThrough) : labelDate(data.updated);
  ids('updated').textContent = 'Samples checked ' + range +
    (data.retained?.length ? ` · ${data.retained.length} saved fields` : '');
  ids('method').textContent = data.method;
  ids('sources').replaceChildren(...data.sources.map(source => {
    const li = node('li');
    const a = link(source.label + ' ↗', source.url);
    if (a) li.append(a);
    return li;
  }));
  facets.forEach((key, index) => {
    const field = ids(`facet-${key}`);
    const label = data.facets[index];
    field.parentNode.hidden = !label;
    if (!label) return;
    field.setAttribute('aria-label', label);
    field.parentNode.querySelector('span').textContent = label;
    field.append(new Option('All', ''), ...[...new Set(data.records.map(r => r[key]).filter(Boolean))].sort().map(v => new Option(v, v)));
  });
  const chips = (data.examples || []).filter(example =>
    [...lookup.values()].some(value => value.includes(normalize(example))));
  ids('quick').hidden = !chips.length;
  chips.forEach(example => {
    const button = node('button', example);
    button.type = 'button';
    button.setAttribute('aria-controls', 'records');
    button.addEventListener('click', () => {
      form.reset();
      query.value = example;
      refresh();
      jumpToResults();
    });
    ids('quick').append(button);
  });
  const params = new URLSearchParams(location.search);
  query.value = params.get('q') || '';
  um.value = params.get('um') || '';
  for (const [key, id] of [['scope','facet-a'], ['type','facet-b'], ['target','facet-c'], ['sort','sort']]) {
    const field = ids(id);
    if ([...field.options].some(option => option.value === params.get(key))) field.value = params.get(key);
  }
  form.hidden = false;
  refresh();
  compareRecord = comparisonTool(data.records);
}
form.addEventListener('input', () => refresh());
function jumpToResults() {
  const status = ids('status');
  status.focus({preventScroll:true});
  status.scrollIntoView({block:'center'});
}
form.addEventListener('submit', event => {
  event.preventDefault();
  refresh();
  jumpToResults();
});
ids('clear-filters').addEventListener('click', () => { form.reset(); refresh(); query.focus(); });
ids('samples').addEventListener('click', e => {
  if (!e.target.dataset.um) return;
  um.value = e.target.dataset.um;
  refresh();
});
ids('all-bands').addEventListener('click', () => {
  um.value = '';
  refresh();
  um.focus();
});
ids('pair-matches').addEventListener('click', () => {
  if (visible.length >= 2) compareRecord(visible[0], visible[1]);
});
for (const button of document.querySelectorAll('.to-search')) {
  button.addEventListener('click', () => {
    query.focus({preventScroll:true});
    ids('search-heading').scrollIntoView();
  });
}
ids('export').addEventListener('click', exportCsv);
ids('previous').addEventListener('click', () => { page--; refresh(false); ids('search-heading').scrollIntoView(); });
ids('next').addEventListener('click', () => { page++; refresh(false); ids('search-heading').scrollIntoView(); });
ids('detail-image').addEventListener('error', () => { ids('detail-image').hidden = true; ids('preview-error').hidden = false; });
fetch(new URL('catalog.json?v=2', import.meta.url)).then(r => {
  if (!r.ok) throw new Error('Index unavailable');
  return r.json();
}).then(setup).catch(() => {
  ids('coverage').textContent = 'Index unavailable';
  ids('status').textContent = 'The source snapshot could not be loaded. Reload the page or open the official source above.';
});
