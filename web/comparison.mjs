import {plotPair} from './bands.mjs';
const idOf = r => r.fields['Observation ID'];
const fieldNames = ['Observation ID', 'Telescope', 'Collection', 'Target label at MAST', 'Instrument',
  'Product type', 'Observation start (UTC)', 'Exposure', 'Wavelength range', 'Right ascension', 'Declination'];

export function comparisonTool(records) {
  const section = document.getElementById('compare');
  const [left, right] = section.querySelectorAll('select');
  const byId = new Map(records.map(r => [idOf(r), r]));
  const initial = ['hst_13926_07_wfc3_uvis_f502n', 'jw02739-o002_t001_miri_f770w'];
  for (const select of [left, right]) {
    const groups = new Map();
    for (const record of records) {
      if (!groups.has(record.title)) {
        const group = document.createElement('optgroup');
        group.label = record.title;
        groups.set(record.title, group);
        select.append(group);
      }
      groups.get(record.title).append(new Option(record.highlight + ' · ' + idOf(record), idOf(record)));
    }
  }
  function render(updateUrl = true) {
    if (left.value === right.value) {
      const alternative = records.find(r => r.title === byId.get(left.value).title && idOf(r) !== left.value)
        || records.find(r => idOf(r) !== left.value);
      right.value = idOf(alternative);
    }
    const pair = [byId.get(left.value), byId.get(right.value)];
    plotPair(section, pair);
    const rows = fieldNames.map(key => {
      const tr = document.createElement('tr');
      const head = document.createElement('th');
      head.scope = 'row';
      head.textContent = key;
      tr.append(head);
      for (const r of pair) tr.insertCell().textContent = r.fields[key] || 'Unreported';
      return tr;
    });
    const sources = document.createElement('tr');
    const heading = document.createElement('th');
    heading.scope = 'row'; heading.textContent = 'MAST products'; sources.append(heading);
    for (const r of pair) {
      const cell = sources.insertCell();
      for (const item of r.links.filter(l => l.url === r.preview || l.label.includes('FITS'))) {
        const link = document.createElement('a');
        link.href = item.url; link.textContent = item.url === r.preview ? 'Archive preview' : 'FITS product';
        cell.append(link, document.createElement('br'));
      }
    }
    section.querySelector('tbody').replaceChildren(...rows, sources);
    const url = new URL(location.href);
    url.hash = new URLSearchParams({compare:left.value, with:right.value});
    document.getElementById('pair-link').href = url.href;
    if (updateUrl) history.replaceState(null, '', url);
    document.getElementById('compare-status').textContent = pair[0].title === pair[1].title
      ? 'Both observations are indexed under ' + pair[0].title + '.'
      : pair[0].title + ' compared with ' + pair[1].title + '.';
    for (const option of right.options) option.disabled = option.value === left.value;
  }
  function restore() {
    const params = new URLSearchParams(location.hash.slice(1));
    left.value = byId.has(params.get('compare')) ? params.get('compare') : (byId.has(initial[0]) ? initial[0] : idOf(records[0]));
    right.value = byId.has(params.get('with')) ? params.get('with') : (byId.has(initial[1]) ? initial[1] : idOf(records[1]));
    render(false);
    if (params.has('compare') || location.hash === '#compare') section.scrollIntoView();
  }
  if (records.length < 2) return () => {};
  section.hidden = false;
  left.addEventListener('change', () => render());
  right.addEventListener('change', () => render());
  window.addEventListener('hashchange', restore);
  restore();
  return (record, second) => {
    left.value = idOf(record);
    if (second) right.value = idOf(second);
    render();
    section.scrollIntoView();
    right.focus({preventScroll:true});
  };
}
