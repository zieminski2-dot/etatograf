(() => {
  const form = document.querySelector('[data-issue-form]');
  if (!form) return;
  const kind = form.elements.namedItem('kind');
  const company = form.elements.namedItem('company');
  const source = form.elements.namedItem('source');
  const comment = form.elements.namedItem('comment');

  for (const field of [company, source, comment]) {
    field.addEventListener('input', () => field.setCustomValidity(''));
  }

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    company.setCustomValidity(company.value.trim() ? '' : 'Podaj nazwę firmy lub zakładu.');
    comment.setCustomValidity(comment.value.trim() ? '' : 'Opisz zgłoszenie.');
    let protocol = '';
    try {
      protocol = new URL(source.value.trim()).protocol;
    } catch {
      // The message below also covers invalid URL syntax.
    }
    source.setCustomValidity(
      protocol === 'https:' || protocol === 'http:' ? '' : 'Podaj publiczny adres zaczynający się od https:// lub http://.',
    );
    if (!form.reportValidity()) return;

    const draft = new URL(form.action);
    draft.searchParams.set('title', kind.value + ' – ' + company.value.trim());
    draft.searchParams.set('body', [
      '### Rodzaj zgłoszenia', kind.value,
      '### Firma lub zakład', company.value.trim(),
      '### Adres publicznego źródła', source.value.trim(),
      '### Komentarz', comment.value.trim(),
    ].join('\n\n'));
    window.location.assign(draft.href);
  });

  form.hidden = false;
  const fallback = document.querySelector('[data-issue-fallback]');
  if (fallback) fallback.hidden = true;
})();
