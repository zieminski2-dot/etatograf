(() => {
  const input = document.querySelector('[data-portal-search]');
  if (!input) return;
  const normalize = value => value.toLocaleLowerCase('pl').replace(/ł/g, 'l')
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const groups = [...document.querySelectorAll('.directory-group')];
  const empty = document.querySelector('[data-portal-search-empty]');
  input.closest('label').hidden = false;
  input.addEventListener('input', () => {
    const terms = normalize(input.value.trim()).split(/\s+/).filter(Boolean);
    let count = 0;
    for (const group of groups) {
      const links = [...group.querySelectorAll('.directory-list a')];
      const title = group.querySelector('h2').textContent;
      let visible = 0;
      for (const link of links) {
        const text = normalize(title + ' ' + link.textContent);
        link.hidden = !terms.every(term => text.includes(term));
        if (!link.hidden) visible++;
      }
      group.hidden = !visible;
      count += visible;
    }
    empty.hidden = count > 0;
  });
})();
