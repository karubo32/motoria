const select = document.querySelector('#variant');
if (select) {
  function showVariant() {
    const id = location.hash.slice(1);
    const valid = Array.from(select.options).map(o => o.value);
    const matches = id.split(',').filter(v => v && valid.includes(v));
    select.querySelector('[data-group]')?.remove();
    if (matches.length > 1) {
      const option = new Option('検索に一致した仕様（' + matches.length + '件）', matches.join(','));
      option.dataset.group = 'true';
      select.add(option);
    }
    select.value = matches.join(',');
    document.querySelectorAll('article').forEach(row => {
      row.hidden = matches.length > 0 && !matches.includes(row.id);
    });
  }
  select.form.hidden = false;
  select.onchange = () => {
    history.replaceState(null, '', location.pathname + (select.value ? '#' + select.value : ''));
    showVariant();
  };
  window.addEventListener('hashchange', showVariant);
  showVariant();
} else {
  const byId = id => document.getElementById(id);
  const q = byId('q'), make = byId('make'), kind = byId('kind');
  const cards = [...document.querySelectorAll('[data-search]')];
  const normalize = s => s.normalize('NFKC').toLowerCase()
    .replace(/[ぁ-ゖ]/g, c => String.fromCharCode(c.charCodeAt(0) + 96))
    .replace(/[・\s‐‑−-]/g, '');

  function filter() {
    const words = q.value.normalize('NFKC').trim().replace(/GB350\s+S\b/i, 'GB350S').split(/\s+/).map(normalize).filter(Boolean);
    let count = 0;
    for (const item of cards) {
      const d = item.dataset;
      const tokens = d.search.split(' ').map(normalize);
      const match = words.every(w => tokens.some(t => t.includes(w)));
      const ids = d.variants.split(' ');
      const specific = words.filter(w => w.length >= 3 && ids.some(id => id.split(':').some(t => normalize(t).includes(w))));
      const fits = ids.filter(id => specific.every(w => id.split(':').some(t => normalize(t).includes(w))));
      item.hidden = !match || !fits.length || (make.value && d.make !== make.value) || !d.search.includes(kind.value);
      const link = item.querySelector('a');
      link.hash = specific.length && fits.length < ids.length ? fits.map(f => f.split(':')[0]).join(',') : '';
      if (!item.hidden) count++;
    }
    byId('count').textContent = count + '件';
    byId('empty').hidden = count !== 0;
  }
  q.form.hidden = byId('filters').hidden = false;
  q.form.onsubmit = e => { e.preventDefault(); q.blur(); filter(); };
  q.oninput = make.onchange = kind.onchange = filter;
  for (const button of document.querySelectorAll('.quick button, #empty button')) {
    button.onclick = () => {
      q.value = button.closest('#empty') ? '' : button.textContent;
      make.value = kind.value = '';
      filter();
    };
  }
  window.addEventListener('pageshow', filter);
  filter();
}
