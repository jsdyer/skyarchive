// Use the same rounded micrometre endpoints as the cards and CSV.
export function bandOf(record) {
  const value = record.fields['Wavelength range'] || '';
  const match = value.match(/^(\d+(?:\.\d+)?)–(\d+(?:\.\d+)?) µm$/);
  if (!match) return null;
  const [low, high] = match.slice(1).map(Number);
  return low > 0 && low <= high && Number.isFinite(high) ? {low, high} : null;
}

// Empty input removes the filter. Malformed input must not export an unfiltered CSV.
export function wavelength(text) {
  const raw = text.trim().replace(',', '.');
  if (!raw) return null;
  const value = Number(raw);
  return /^(?:\d+\.?\d*|\.\d+)$/.test(raw) && Number.isFinite(value) && value > 0 ? value : undefined;
}

export const contains = (band, value) => !!band && band.low <= value && band.high >= value;

export function plotPair(section, pair) {
  const bands = pair.map(bandOf);
  const chart = section.querySelector('#band-chart');
  const note = section.querySelector('#overlap');
  chart.parentNode.hidden = false;
  chart.replaceChildren();
  if (bands.includes(null)) {
    note.textContent = 'Both observations need a listed wavelength range to compare coverage.';
    return;
  }
  const start = Math.min(...bands.map(b => b.low));
  const end = Math.max(...bands.map(b => b.high));
  const low = Math.max(...bands.map(b => b.low));
  const high = Math.min(...bands.map(b => b.high));
  const summary = low > high ? 'The listed ranges are separate.'
    : low === high ? 'The listed ranges meet at ' + low.toFixed(3) + ' µm.'
    : 'The listed ranges overlap from ' + low.toFixed(3) + ' to ' + high.toFixed(3) + ' µm.';
  for (const [i, {low, high}] of bands.entries()) {
    const row = document.createElement('div');
    const label = document.createElement('strong');
    label.textContent = (i === 0 ? 'First' : 'Second') + ' · ' + pair[i].fields.Instrument;
    const value = document.createElement('span');
    value.textContent = pair[i].fields['Wavelength range'];
    const track = document.createElement('div');
    track.setAttribute('aria-hidden','true');
    const bar = document.createElement('i');
    bar.style.left = end === start ? '50%' : ((low - start) / (end - start)) * 100 + '%';
    bar.style.width = end === start ? '0%' : ((high - low) / (end - start)) * 100 + '%';
    track.append(bar);
    row.append(label, value, track);
    chart.append(row);
  }
  note.textContent = summary + (end === start ? '' :
    ' Shared linear scale from ' + start.toFixed(3) + ' to ' + end.toFixed(3) + ' µm. Narrow ranges appear as ticks.');
}
