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

  function enableMeasurement() {
    window[disabledFlag] = false;
    if (loaded) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    function gtag() { window.dataLayer.push(arguments); }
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
})();
