(() => {
  const picker = document.querySelector('[data-wage-picker]');
  if (!picker) return;
  const query = document.getElementById('wage-query');
  const select = document.getElementById('wage-place');
  const status = document.getElementById('wage-count');
  const title = document.getElementById('wage-title');
  const area = document.getElementById('wage-area');
  const body = document.getElementById('wage-values');
  const currency = new Intl.NumberFormat('pl-PL', {style: 'currency', currency: 'PLN'});
  const clean = text => text.toLocaleLowerCase('pl').replace(/ł/g, 'l').normalize('NFD').replace(/[\u0300-\u036f]/g, '');

  fetch('/eksport/place-gminy.json').then(response => {
    if (!response.ok) throw Error('Dane chwilowo niedostępne');
    return response.json();
  }).then(data => {
    const regions = data.voivodeships;
    const rows = [...data.municipalities].sort((a, b) => a[1].localeCompare(b[1], 'pl') || a[0].localeCompare(b[0]));
    const names = new Map(rows.map(row => [row[0], row]));
    const initial = new URL(location.href).searchParams.get('teryt') || '1061011';

    function show(persist) {
      const row = names.get(select.value);
      select.disabled = !row;
      title.hidden = area.hidden = body.closest('.table-scroll').hidden = !row;
      window.EtatografWageHistory.show(row?.[0], row?.[1]);
      if (!row) return;
      title.textContent = row[1];
      area.textContent = 'Województwo ' + regions[row[2]] + ' · TERYT ' + row[0];
      const cells = body.querySelectorAll('td');
      [3, 4, 5, 6].forEach((column, i) => {
        cells[i].textContent = row[column] == null ? 'Brak opublikowanej wartości' : currency.format(row[column]);
      });
      if (persist) {
        const url = new URL(location.href);
        url.searchParams.set('teryt', row[0]);
        history.replaceState(null, '', url);
      }
    }
    function list(preferred, persist) {
      const phrase = clean(query.value).trim();
      const terms = phrase.split(/\s+/).filter(Boolean);
      let results = rows.filter(row => terms.every(term => clean([row[0], row[1], regions[row[2]]].join(' ')).includes(term)));
      function rank(row) {
        const name = clean(row[1]);
        if (row[0] === phrase || name === phrase) return 0;
        if (name.startsWith(phrase) || row[0].startsWith(phrase)) return 1;
        return terms.every(term => name.includes(term)) ? 2 : 3;
      }
      if (phrase) results.sort((a, b) => rank(a) - rank(b));
      if (phrase && results.length && rank(results[0]) === 0) results = results.filter(row => rank(row) === 0);
      const options = document.createDocumentFragment();
      for (const row of results) options.append(new Option(row[1] + ' · ' + regions[row[2]] + ' · ' + row[0], row[0]));
      select.replaceChildren(options);
      const matched = results.find(row => row[0] === preferred);
      if (matched && (!phrase || rank(matched) === rank(results[0]))) select.value = preferred;
      status.textContent = results.length ? 'Liczba pasujących gmin: ' + results.length : 'Brak gmin o tej nazwie lub kodzie.';
      show(persist);
    }
    list(initial, false);
    query.addEventListener('input', () => list(select.value, true));
    select.addEventListener('change', () => show(true));
    picker.hidden = false;
  }).catch(() => {
    status.textContent = 'Wyszukiwarka jest chwilowo niedostępna. Dane można pobrać z odnośnika pod tabelą.';
    picker.hidden = false;
    select.disabled = query.disabled = true;
  });
})();
