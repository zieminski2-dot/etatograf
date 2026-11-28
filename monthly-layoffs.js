(() => {
    const controls = document.querySelector("[data-monthly-controls]");
    if (!controls) return;

    const base = "/eksport/zwolnienia-mrpips/";
    const breakDate = "2010-01";
    const query = document.querySelector("#monthly-county-query");
    const county = document.querySelector("#monthly-county");
    const year = document.querySelector("#monthly-year");
    const status = document.querySelector("#monthly-status");
    const results = document.querySelector("#monthly-results");
    const download = document.querySelector("#monthly-download");
    const labels = new Map([
        ["planned_firms", "Zakłady zgłaszające zamiar zwolnień"],
        ["planned_people", "Osoby w zgłoszeniach zamiaru"],
        ["actual_firms", "Zakłady, które dokonały zwolnień"],
        ["actual_people", "Osoby zwolnione"],
        ["pending_firms", "Zakłady z aktywnymi zgłoszeniami"],
        ["pending_people", "Osoby w aktywnych zgłoszeniach"],
        ["unemployed", "Zarejestrowani bezrobotni"],
        ["vacancies", "Zgłoszone wolne miejsca pracy i miejsca aktywizacji zawodowej"]
    ]);
    const formatter = new Intl.NumberFormat("pl-PL");
    const months = new Intl.DateTimeFormat("pl-PL", {month: "long", year: "numeric", timeZone: "UTC"});
    const collator = new Intl.Collator("pl");
    const monthName = period => months.format(new Date(period + "-01T00:00:00Z"));
    const fold = value => value.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/ł/g, "l");
    const format = value => value == null ? "—" : formatter.format(value);
    const csvCell = value => '"' + String(value ?? "").replace(/"/g, '""') + '"';
    const isArea = code => /^\d{4}$/.test(code);
    const widthForChart = () => Math.min(704, Math.max(262, results.clientWidth - 18));
    let index;
    let data;
    let places;
    let shown = [];
    const params = new URLSearchParams(location.search);
    let selected = params.get("powiat") || params.get("wojewodztwo") || "0000";
    let selectedMetric = "actual_people";
    let drawChart;
    let chartWidth;

    function html(tag, content, attrs = {}) {
        const element = document.createElement(tag);
        for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
        if (content != null) element.textContent = content;
        return element;
    }

    function svgElement(tag, attrs, content) {
        const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
        for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
        if (content != null) element.textContent = content;
        return element;
    }

    function buildChart(rows, field, area) {
        const width = widthForChart();
        chartWidth = width;
        const fieldIndex = index.fields.indexOf(field) + 1;
        const points = [...rows].reverse().map(([period, row]) => [period, row?.[fieldIndex]]);
        const values = points.map(([, value]) => value).filter(value => value != null);
        if (!values.length) return html("p", "Brak wartości tego wskaźnika w wybranym okresie.");
        const figure = html("figure", null, {class: "monthly-chart"});
        const heading = labels.get(field);
        const svg = svgElement("svg", {viewBox: "0 0 " + width + " 182", role: "img", "aria-labelledby": "monthly-chart-title"});
        svg.append(svgElement("title", {id: "monthly-chart-title"}, heading + " · " + area));
        const plot = {left: 66, right: width - 8, top: 14, bottom: 150};
        const monthIndex = period => Number(period.slice(0, 4)) * 12 + Number(period.slice(5));
        const start = monthIndex(points[0][0]);
        const duration = monthIndex(points.at(-1)[0]) - start;
        const ceiling = Math.max(1, Math.ceil(Math.max(...values) / 2) * 2);
        const x = period => duration
            ? plot.left + (monthIndex(period) - start) / duration * (plot.right - plot.left)
            : (plot.left + plot.right) / 2;
        const y = value => plot.bottom - value / ceiling * (plot.bottom - plot.top);

        for (const value of ceiling === 1 ? [0, 1] : [0, ceiling / 2, ceiling]) {
            svg.append(svgElement("line", {x1: plot.left, x2: plot.right, y1: y(value), y2: y(value), class: "monthly-grid"}));
            svg.append(svgElement("text", {x: plot.left - 8, y: y(value) + 4, "text-anchor": "end"}, format(value)));
        }

        const breaksDefinition = (a, b) => !["unemployed", "vacancies"].includes(field)
            && (a < breakDate) !== (b < breakDate);
        const showsBreak = breaksDefinition(points[0][0], points.at(-1)[0]);
        if (showsBreak) {
            const boundary = (x("2009-12") + x(breakDate)) / 2;
            svg.append(svgElement("line", {x1: boundary, x2: boundary, y1: plot.top, y2: plot.bottom, class: "monthly-break"}));
        }
        let path = "";
        let previous;
        for (const [period, value] of points) {
            if (value == null) {
                previous = null;
                continue;
            }
            const continuous = previous != null && monthIndex(period) - monthIndex(previous) === 1
                && !breaksDefinition(period, previous);
            path += (continuous ? " L" : " M") + x(period) + "," + y(value);
            previous = period;
        }
        svg.append(svgElement("path", {d: path, class: "monthly-line"}));
        points.forEach(([period, value], i) => {
            if (value == null) return;
            const connected = direction => {
                const neighbor = points[i + direction];
                return neighbor && neighbor[1] != null && monthIndex(neighbor[0]) - monthIndex(period) === direction
                    && !breaksDefinition(period, neighbor[0]);
            };
            if ((!connected(-1) && !connected(1)) || points.length < 15) {
                svg.append(svgElement("circle", {cx: x(period), cy: y(value), r: 3.2, class: "monthly-dot"}));
            }
        });
        const axisLabels = duration
            ? [[points[0][0], plot.left - 10, "start"], [points.at(-1)[0], plot.right, "end"]]
            : [[points[0][0], x(points[0][0]), "middle"]];
        for (const [period, position, anchor] of axisLabels) {
            svg.append(svgElement("text", {x: position, y: 172, "text-anchor": anchor}, monthName(period)));
        }
        let legend = "Przerwy oznaczają brak opublikowanej wartości.";
        if (showsBreak) legend += " Przerywana pionowa linia oznacza zmianę definicji w styczniu 2010 r.";
        figure.append(svg, html("figcaption", legend + " Dokładne wartości są w tabeli."));
        return figure;
    }

    function render() {
        const name = places.get(selected);
        shown = Object.keys(index.periods).sort().reverse()
            .filter(period => !year.value || period.startsWith(year.value))
            .map(period => [period, data[period]?.[selected]]);
        results.replaceChildren();
        drawChart = null;
        results.append(html("h3", name + (selected === "0000" ? "" : " · TERYT " + selected)));
        const coverage = shown.filter(([, row]) => row).length;
        download.disabled = !coverage;
        if (!coverage) {
            results.append(html("p", "Brak danych dla tego obszaru w wybranym okresie."));
            return;
        }

        const metric = html("select", null, {id: "monthly-metric"});
        const metricLabel = html("label", "Wskaźnik na wykresie ");
        const plot = html("div");
        for (const field of ["actual_people", "planned_people", "pending_people", "unemployed", "vacancies"]) {
            if (index.fields.includes(field)) metric.append(new Option(labels.get(field), field));
        }
        if (metric.options.length) {
            if ([...metric.options].some(option => option.value === selectedMetric)) metric.value = selectedMetric;
            drawChart = () => plot.replaceChildren(buildChart(shown, metric.value, name));
            metricLabel.append(metric);
            metric.addEventListener("change", () => {
                selectedMetric = metric.value;
                drawChart();
            });
            drawChart();
            results.append(metricLabel, plot);
        }
        const detail = html("details", null, {class: "monthly-values"});
        detail.open = Boolean(year.value);
        detail.append(html("summary", "Tabela miesięczna · " + coverage + " z " + shown.length + " miesięcy z danymi"));
        const table = html("table");
        table.append(html("caption", name + " · zgłoszenia, zwolnienia i rynek pracy"));
        const head = table.createTHead().insertRow();
        const fields = index.fields.filter(field => labels.has(field));
        for (const label of ["Miesiąc", ...fields.map(field => labels.get(field)), "Źródło"]) {
            head.append(html("th", label, {scope: "col"}));
        }
        const body = table.createTBody();
        for (const [period, row] of shown) {
            const tr = body.insertRow();
            tr.append(html("th", monthName(period), {scope: "row"}));
            for (const field of fields) tr.insertCell().textContent = format(row?.[index.fields.indexOf(field) + 1]);
            const source = index.periods[period].source;
            const cell = tr.insertCell();
            if (/^https?:\/\//i.test(source)) cell.append(html("a", "MRPiPS", {href: source}));
        }
        const scroll = html("div", null, {class: "table-scroll", tabindex: 0, "aria-label": "Tabela miesięczna"});
        scroll.append(table);
        detail.append(scroll, html("p", "Aktywne zgłoszenia i bezrobocie to stan na koniec miesiąca. Pozostałe wartości dotyczą zdarzeń w miesiącu. Zgłoszone wolne miejsca pracy obejmują również miejsca aktywizacji zawodowej rejestrowane przez urzędy pracy."));
        results.append(detail);
    }

    function options() {
        const filter = fold(query.value.trim());
        const matches = Array.from(places).filter(([code, name]) => fold(code + " " + name).includes(filter));
        const choices = [...matches];
        if (!choices.some(([code]) => code === selected)) choices.unshift([selected, places.get(selected)]);
        county.replaceChildren(...choices.map(([code, name]) => new Option(code === "0000" ? name : name + " · " + code, code)));
        county.value = selected;
        status.textContent = filter ? (matches.length ? "Pasujące obszary: " + matches.length : "Brak obszarów pasujących do wyszukiwania.") : "";
    }

    async function getJson(path) {
        const response = await fetch(base + path);
        if (!response.ok) throw new Error("Dane MRPiPS: " + response.status);
        return response.json();
    }

    async function start() {
        status.textContent = "Wczytywanie danych powiatowych…";
        try {
            index = await getJson("index.json");
            if (index.version !== 1) throw new Error("Format archiwum");
            const years = [...new Set(Object.keys(index.periods).map(period => period.slice(0, 4)))];
            const annual = await Promise.all(years.map(value => getJson(value + ".json")));
            data = Object.assign({}, ...annual);
            const names = new Map([["0000", "Polska"]]);
            for (const period of Object.keys(index.periods).sort().reverse()) {
                for (const [code, row] of Object.entries(data[period] || {})) {
                    if (isArea(code) && !names.has(code)) {
                        names.set(code, code.endsWith("00") ? "Woj. " + row[0].toLocaleLowerCase("pl") : row[0]);
                    }
                }
            }
            places = new Map([...names].sort(([left, a], [right, b]) => {
                if (left === "0000" || right === "0000") return left.localeCompare(right);
                return collator.compare(a, b) || left.localeCompare(right);
            }));
            if (!places.has(selected)) selected = "0000";
            options();
            render();
            controls.hidden = false;
        } catch (error) {
            status.textContent = "Nie udało się wczytać historii powiatów. Odśwież stronę lub skorzystaj z plików do pobrania.";
        }
    }

    query.addEventListener("input", options);
    county.addEventListener("change", () => {
        selected = county.value;
        const url = new URL(location.href);
        url.searchParams.delete("powiat");
        url.searchParams.delete("wojewodztwo");
        if (selected !== "0000") url.searchParams.set(selected.endsWith("00") ? "wojewodztwo" : "powiat", selected);
        history.replaceState(null, "", url);
        render();
    });
    year.addEventListener("change", render);
    if ("ResizeObserver" in window) {
        new ResizeObserver(() => {
            if (drawChart && chartWidth !== widthForChart()) drawChart();
        }).observe(results);
    }
    download.addEventListener("click", () => {
        const headings = ["miesiac", "teryt", "obszar", ...index.fields, "zrodlo"];
        const rows = shown.filter(([, row]) => row).map(([period, row]) => [
            period, selected, row[0], ...index.fields.map((_, i) => row[i + 1]), index.periods[period].source
        ]);
        const blob = new Blob(["\ufeff" + [headings, ...rows].map(row => row.map(csvCell).join(";")).join("\r\n") + "\r\n"],
            {type: "text/csv;charset=utf-8"});
        const url = URL.createObjectURL(blob);
        const anchor = html("a", null, {href: url, download: "zwolnienia-" + selected + (year.value ? "-" + year.value : "") + ".csv"});
        anchor.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
    start();
})();
