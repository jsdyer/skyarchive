const element = id => document.getElementById(id);
const query = element('query'), project = element('project'), table = element('matches');
const download = element('export');

function append(parent, tag, text) {
  const child = document.createElement(tag);
  child.textContent = text;
  parent.append(child);
  return child;
}

function render(row) {
  const tr = document.createElement('tr');
  const name = append(tr, 'th', row.target);
  name.scope = 'row';
  append(name, 'small', row.start_utc.replace('T', ' ').replace('Z', ''));
  const code = append(tr, 'td', row.proposal_id);
  append(code, 'small', row.proposal_title.replaceAll('_', ' '));
  append(tr, 'td', row.exposure_s + ' s');
  const file = append(tr, 'td', '');
  const url = new URL(row.fits_url);
  if (url.origin !== 'https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca') throw new Error('Invalid CADC link');
  append(file, 'a', row.observation_id).href = url.href;
  append(file, 'small', 'FITS · ' + (row.bytes / 1e6).toFixed(2) + ' MB');
  return tr;
}

function exportCsv(rows) {
  const fields = Object.keys(rows[0]);
  const quote = value => '"' + String(value).replaceAll('"', '""') + '"';
  const csv = [fields.join(','), ...rows.map(row => fields.map(key => quote(row[key])).join(','))];
  const file = new Blob([csv.join('\r\n') + '\r\n'], {type:'text/csv;charset=utf-8'});
  const a = document.createElement('a');
  a.download = 'neossat-observations.csv';
  a.href = URL.createObjectURL(file);
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function start({records, checked}) {
  const codes = Array.from(new Set(records.map(row => row.proposal_id)));
  codes.sort((a, b) => a.localeCompare(b, 'en', {numeric:true}));
  for (const code of codes) project.add(new Option(code));
  element('coverage').textContent = records.length + ' science images · ' + codes.length + ' proposals';
  element('checked').textContent = 'FITS headers checked ' + checked;
  let matches;
  function show() {
    const text = query.value.trim().toLowerCase().replaceAll('_', ' ');
    matches = records.filter(row => (!project.value || row.proposal_id === project.value)
      && [row.target, row.proposal_title, row.observation_id].some(value =>
        value.toLowerCase().replaceAll('_', ' ').includes(text)));
    table.querySelector('tbody').replaceChildren(...matches.map(render));
    table.hidden = download.disabled = !matches.length;
    element('summary').textContent = matches.length
      ? matches.length + (matches.length === 1 ? ' record' : ' records') + ' · Newest first'
      : 'No matches in this selection. Try another target or reset the filters.';
  }
  function preset(value) {
    query.value = value;
    project.value = '';
    show();
  }
  query.addEventListener('input', show);
  project.addEventListener('change', show);
  element('search').addEventListener('submit', event => event.preventDefault());
  element('clear').addEventListener('click', () => preset(''));
  element('example').querySelector('button').addEventListener('click', () => preset('Didymos'));
  download.addEventListener('click', () => exportCsv(matches.map(row => ({...row, checked}))));
  element('search').hidden = element('example').hidden = false;
  show();
}

try {
  const response = await fetch('./observations.json');
  if (!response.ok) throw new Error('Unavailable');
  start(await response.json());
} catch {
  element('summary').textContent = 'The selection could not load. Reload or open the CADC archive below.';
}
