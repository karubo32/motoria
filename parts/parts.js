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

  // JA65 が Ninja650 の途中に一致するなど、型式の誤検出を防ぐ。
  const codes = new Set(cards.flatMap(card => card.dataset.variants.split(' ').map(id =>
    normalize(id.split(':')[0].split('-').at(-2)))));
  function filter() {
    const words = q.value.normalize('NFKC').trim()
      .replace(/GB350\s+([SC])\b/i, 'GB350$1')
      .replace(/スパークプラグ/g, 'プラグ').replace(/フィルタ(?!ー)/g,'フィルター')
      .split(/\s+/).map(normalize).filter(Boolean);
    let count = 0;
    for (const item of cards) {
      const d = item.dataset;
      const names = d.search.split(' ').map(normalize);
      const ids = d.variants.split(' ');
      // 型式、年、品番とカテゴリを必ず同じ仕様内で照合する。
      const fits = ids.filter(id => {
        const tokens = id.split(':').map(normalize);
        return (!kind.value || tokens.includes(kind.value)) &&
          words.every(w => {
            const parts = id.split(':')[0].split('-');
            if (codes.has(w)) return normalize(parts.at(-2)) === w;
            if (/^20[0-9]{2}$/.test(w)) return parts.at(-1) === w;
            return names.some(n => n.includes(w)) || tokens.some(t => t.includes(w));
          });
      });
      item.hidden = !fits.length || (make.value && d.make !== make.value);
      const link = item.querySelector('a');
      link.hash = fits.length && fits.length < ids.length ? fits.map(f => f.split(':')[0]).join(',') : '';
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
