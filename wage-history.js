(() => {
  "use strict";
  const base = "/eksport/historia-plac/";
  const cache = new Map();
  const currency = new Intl.NumberFormat("pl-PL", {style: "currency", currency: "PLN", useGrouping: "always"});
  const months = new Intl.DateTimeFormat("pl-PL", {month: "long", year: "numeric", timeZone: "UTC"});
  const monthName = period => months.format(new Date(period + "-01T00:00:00Z"));
  const money = cents => Number.isFinite(cents) ? currency.format(cents / 100) : "Brak danych";

  function loadFile(name) {
    if (!cache.has(name)) {
      cache.set(name, fetch(base + name + ".json").then(response => {
        if (!response.ok) throw Error("Nie udało się pobrać archiwum.");
        return response.json();
      }).catch(error => {
        cache.delete(name);
        throw error;
      }));
    }
    return cache.get(name);
  }

  function plot(section, records, periods) {
    const figure = section.querySelector("[data-history-figure]");
    const svg = figure.querySelector("svg");
    const series = records.map(row => row?.[1]);
    const available = series.filter(Number.isFinite);
    figure.hidden = !available.length;
    if (figure.hidden) return;
    svg.replaceChildren();
    function draw(tag, attrs, label) {
      const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
      Object.entries(attrs).forEach(([key, value]) => el.setAttribute(key, value));
      if (label) el.textContent = label;
      svg.append(el);
    }
    const low = Math.floor(Math.min(...available) / 50000) * 50000;
    const high = Math.max(low + 50000, Math.ceil(Math.max(...available) / 50000) * 50000);
    const y = cents => 112 - 92 * (cents - low) / (high - low);
    const x = index => 80 + 547 * index / Math.max(1, series.length - 1);
    for (const tick of [low, high]) {
      draw("line", {x1: 79, x2: 628, y1: y(tick), y2: y(tick), stroke: "#bec7c0"});
      draw("text", {x: 70, y: y(tick) + 4, "text-anchor": "end", fill: "currentColor", "font-size": 14}, (tick / 100).toLocaleString("pl-PL") + " zł");
    }
    let connected = false;
    let path = "";
    series.forEach((value, index) => {
      if (Number.isFinite(value)) {
        path += (connected ? "L" : "M") + x(index) + " " + y(value) + " ";
        draw("circle", {cx: x(index), cy: y(value), r: 2.6, fill: "#146251"});
      }
      connected = Number.isFinite(value);
    });
    draw("path", {d: path, fill: "none", stroke: "#146251", "stroke-width": 2.5});
    [[0, "start"], [periods.length - 1, "end"]].forEach(([i, align]) => {
      draw("text", {x: x(i), y: 141, "text-anchor": align, fill: "currentColor", "font-size": 14}, monthName(periods[i].period));
    });
  }

  const panel = document.querySelector("[data-history-code]");
  let request = 0;
  async function show(code, name) {
    if (!panel) return;
    const current = ++request;
    panel.hidden = !code;
    if (!code) return;
    const content = panel.querySelector("[data-history-content]");
    const status = panel.querySelector("[data-history-status]");
    const previous = panel.dataset.historyCode === code;
    content.hidden = !previous;
    panel.querySelector("[data-history-place]").textContent = name;
    status.textContent = previous ? "" : "Wczytywanie historii…";
    try {
      const [index, region] = await Promise.all([loadFile("index"), loadFile(code.slice(0, 2))]);
      if (current !== request) return;
      const records = region[code];
      const rows = panel.querySelector("[data-history-rows]").rows;
      if (!records || rows.length !== records.length) throw Error("Brak serii.");
      for (let i = 0; i < rows.length; i++) {
        const record = records[records.length - i - 1];
        for (let j = 0; j < 4; j++) rows[i].cells[j + 1].textContent = money(record?.[j]);
      }
      plot(panel, records, index.months);
      const last = records.length - 1;
      const recent = records[last]?.[1];
      const prior = records[last - 12]?.[1];
      status.textContent = "";
      if (Number.isFinite(recent) && prior > 0) {
        const percent = new Intl.NumberFormat("pl-PL", {style: "percent", signDisplay: "exceptZero", maximumFractionDigits: 1});
        status.textContent = "Mediana mieszkańców rok do roku (" + index.months[last - 12].period + " → " + index.months[last].period + "): " + percent.format(recent / prior - 1) + ".";
      }
      panel.querySelector("[data-history-download]").href = base + code.slice(0, 2) + ".json";
      panel.dataset.historyCode = code;
      content.hidden = false;
    } catch {
      if (current === request) status.textContent = previous ? "Dostępne wartości znajdziesz w tabeli poniżej." : "Nie udało się wczytać historii tej gminy. Odśwież stronę, aby ponowić próbę.";
    }
  }
  window.EtatografWageHistory = {show, loadFile, money, monthName};
  if (panel) show(panel.dataset.historyCode, panel.querySelector("[data-history-place]").textContent);
})();
