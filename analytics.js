(() => {
  const domain = 'etatograf.pl';
  if (location.protocol !== 'https:' || ![domain, 'www.' + domain].includes(location.hostname)) return;

  const measurementId = 'G-C0JMCE337Y';
  const preference = 'etatograf.analytics';
  const panel = document.getElementById('analytics-consent');
  const settings = document.getElementById('analytics-settings');
  const disabledFlag = 'ga-disable-' + measurementId;
  let loaded = false;
  let saved = null;
  try { saved = localStorage.getItem(preference); } catch {}
  function gtag() { window.dataLayer.push(arguments); }

  function enableMeasurement() {
    window[disabledFlag] = false;
    if (loaded) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    gtag('js', new Date());
    gtag('config', measurementId, {
      allow_google_signals: false,
      allow_ad_personalization_signals: false
    });
    const script = document.createElement('script');
    script.async = true;
    script.src = 'https://www.googletagmanager.com/gtag/js?id=' + measurementId;
    document.head.append(script);
  }

  function choose(allowed) {
    try { localStorage.setItem(preference, allowed ? 'yes' : 'no'); } catch {}
    panel.hidden = true;
    window[disabledFlag] = !allowed;
    if (allowed) {
      enableMeasurement();
    } else {
      for (const name of document.cookie.split(';').map(item => item.trim().split('=')[0])) {
        if (name !== '_ga' && !name.startsWith('_ga_')) continue;
        const expiry = name + '=; Max-Age=0; Path=/; Secure';
        document.cookie = expiry;
        document.cookie = expiry + '; Domain=' + domain;
      }
    }
    settings.focus({preventScroll: true});
  }
  settings.hidden = false;
  settings.onclick = () => { panel.hidden = false; document.getElementById('analytics-no').focus(); };
  document.getElementById('analytics-no').onclick = () => choose(false);
  document.getElementById('analytics-yes').onclick = () => choose(true);
  panel.hidden = saved === 'yes' || saved === 'no';
  if (saved === 'yes') enableMeasurement();
  function measure(metric) {
    if (loaded && !window[disabledFlag]) gtag('event', metric, {page_path: location.pathname});
  }
  document.addEventListener('change', event => {
    if (event.target.closest('[data-event-filters], [data-exposure-filters], [data-portal-search]')) measure('filter_use');
    else if (location.pathname === '/porownaj/rynki-pracy/' && event.target.matches('select')) measure('compare_run');
  });
  document.addEventListener('submit', event => {
    if (event.target.matches('[data-pay-tool]')) measure('compare_run');
  });
  document.addEventListener('click', event => {
    if (!loaded || window[disabledFlag]) return;
    const link = event.target.closest('a[href]');
    if (!link || !link.closest('main')) return;
    const dest = new URL(link.href);
    let metric;
    if (location.pathname === '/zglos/' && dest.hostname === 'github.com') metric = 'submission_open';
    else if (dest.origin !== location.origin && /^https?:$/.test(dest.protocol)) metric = 'source_open';
    else if (link.hasAttribute('download') || /\.(csv|svg)$/.test(dest.pathname)) metric = 'report_download';
    else if (dest.pathname.endsWith('.xml') && /rss/.test(dest.pathname)) metric = 'rss_open';
    else if (dest.pathname.startsWith('/porownaj/') || dest.pathname.includes('/porownania/')) metric = 'compare_open';
    else if (location.pathname.startsWith('/zdarzenia/') && dest.pathname.startsWith('/firmy/')) metric = 'company_open';
    if (metric) measure(metric);
  });
})();
