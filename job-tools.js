(() => {
  const normalize = (value) => value.toLocaleLowerCase('pl')
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ł/g, 'l');

  const index = document.querySelector('[data-exposure-index]');
  if (index) {
    const filters = index.querySelector('[data-exposure-filters]');
    const search = index.querySelector('[data-exposure-search]');
    const level = index.querySelector('[data-exposure-level]');
    const status = index.querySelector('[data-exposure-count]');
    const empty = index.querySelector('[data-exposure-empty]');
    const table = index.querySelector('.table-scroll');
    const records = Array.from(index.querySelectorAll('tbody tr'), (row) => ({
      row,
      text: normalize(row.cells[0].textContent + ' ' + row.cells[1].textContent + ' ' + row.dataset.occupation),
    }));

    function showMatches() {
      const words = normalize(search.value.trim()).split(/\s+/).filter(Boolean);
      let matches = 0;
      for (const { row, text } of records) {
        const matchesLevel = !level.value || row.dataset.exposure === level.value;
        const visible = matchesLevel && words.every((word) => text.includes(word));
        row.hidden = !visible;
        if (visible) matches++;
      }
      status.textContent = `Liczba wyników: ${matches} z ${records.length}`;
      empty.hidden = matches !== 0;
      table.hidden = matches === 0;
    }

    filters.addEventListener('submit', (event) => event.preventDefault());
    search.addEventListener('input', showMatches);
    level.addEventListener('change', showMatches);
    filters.hidden = false;
    showMatches();
  }

  const vacancies = document.querySelector('[data-vacancies]');
  if (vacancies) {
    const rows = Array.from(vacancies.querySelectorAll('[data-vacancy-expiry]'));
    const deadlines = rows.map((row) => Date.parse(row.dataset.vacancyExpiry));
    const table = vacancies.querySelector('[data-vacancy-table]');
    const empty = vacancies.querySelector('[data-vacancy-empty]');
    let timer;

    function hideExpiredVacancies() {
      clearTimeout(timer);
      const now = Date.now();
      let next = Infinity;
      rows.forEach((row, index) => {
        const deadline = deadlines[index];
        row.hidden = !(deadline > now);
        if (!row.hidden) next = Math.min(next, deadline);
      });
      table.hidden = next === Infinity;
      empty.hidden = !table.hidden;
      if (!table.hidden) timer = setTimeout(hideExpiredVacancies, Math.min(next - now, 2147483647));
    }

    window.addEventListener('pageshow', hideExpiredVacancies);
    hideExpiredVacancies();
  }
})();
