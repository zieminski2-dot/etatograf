"use strict";

const payCurrency = new Intl.NumberFormat("pl-PL", {
    style: "currency",
    currency: "PLN",
});

function formatPay(cents) {
    return payCurrency.format(cents / 100);
}

function readPayHundredths(form, name) {
    return Math.round(Number(form.elements.namedItem(name).value) * 100);
}

function compareRetailOffers(form) {
    const lidlBase = readPayHundredths(form, "lidl-base");
    const biedronkaBase = readPayHundredths(form, "biedronka-base");
    const lidlTotal = lidlBase + readPayHundredths(form, "lidl-extras") + readPayHundredths(form, "lidl-bonus");
    const biedronkaTotal = biedronkaBase + readPayHundredths(form, "biedronka-extras") + readPayHundredths(form, "biedronka-bonus");
    const difference = lidlTotal - biedronkaTotal;
    const baseSummary = "Podstawa brutto miesięcznie: Lidl " + formatPay(lidlBase) +
        ", Biedronka " + formatPay(biedronkaBase) + ".";
    const totalSummary = " Z wpisanymi dodatkami i premią: Lidl " + formatPay(lidlTotal) +
        ", Biedronka " + formatPay(biedronkaTotal) + " brutto miesięcznie.";

    if (difference === 0) {
        return baseSummary + totalSummary + " Łączne kwoty są równe.";
    }

    const betterOffer = difference > 0 ? "Lidl" : "Biedronka";
    const advantage = Math.abs(difference);
    return baseSummary + totalSummary + " Wyższa kwota: " + betterOffer + " o " +
        formatPay(advantage) + " miesięcznie, czyli " + formatPay(advantage * 12) +
        " w ciągu 12 miesięcy.";
}

function calculateMinimum(form) {
    const basis = readPayHundredths(form, "basis");
    const fte = readPayHundredths(form, "fte");
    const factor = form.dataset.payTool === "health" ? readPayHundredths(form, "group") : 100;
    const minimum = Math.round(basis * factor * fte / 1000000);
    const minimumLabel = form.dataset.payTool === "health" ? "Minimum zasadnicze" : "Płaca minimalna";
    return minimumLabel + " na wskazanym etacie wynosi " + formatPay(minimum) + " brutto miesięcznie.";
}

document.querySelectorAll("form[data-pay-tool]").forEach(form => {
    const result = form.elements.namedItem("result");
    const calculate = form.dataset.payTool === "retail" ? compareRetailOffers : calculateMinimum;

    form.addEventListener("submit", event => {
        event.preventDefault();
        result.textContent = calculate(form);
    });
    form.addEventListener("input", () => {
        result.textContent = "";
    });
    form.hidden = false;
});
