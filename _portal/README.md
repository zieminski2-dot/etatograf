# Etatograf · funkcje portalu

Portal publikuje strony HTML pod stałymi adresami oraz pliki RSS i dane do pobrania. Każdy wpis redakcyjny wskazuje źródło, a zestawienia podają okres i zasięg danych.

## Rozwój i publikacja

W katalogu głównym publicznego repozytorium uruchom polecenia z Pythonem 3.9 lub nowszym. Generator korzysta z biblioteki standardowej.

```sh
python3 _portal/build_portal.py --public .
ETATOGRAF_PUBLIC=. python3 _portal/tests/test_portal.py
```

Źródła generatora są w `_portal/etatograf/features/`, a dane wejściowe w `_portal/data/`. Po aktualizacji danych przebuduj strony i dodaj do tego samego commita wygenerowane pliki oraz manifest. GitHub Pages publikuje z gałęzi `main`. Strona główna i samodzielne skrypty są edytowane osobno.

## Zakres według arkusza

### Firmy, zakłady i zdarzenia

| Nr w arkuszu | Pytanie czytelnika | Adres lub wzór |
|---|---|---|
| 1 | Co nowego w Polsce? | `/zwolnienia/` |
| 2 | Co dokładnie ogłoszono? | `/zdarzenia/{firma}-{rok}-{slug}/` |
| 3 | Co wcześniej robiła ta firma? | `/firmy/{firma}/` |
| 8 | Kto tworzy miejsca pracy? | `/nowe-miejsca-pracy/` |
| 10 | Które zdarzenia czekają na rozstrzygnięcie? | `/zwolnienia/aktualizacje/` |
| 11 | Czy redukcja dotyczy mojego oddziału? | `/zaklady/{firma}-{miasto}/` |
| 14 | Co się dzieje w mojej branży? | `/branze/{branza}/` |

### Lokalny rynek pracy

| Nr w arkuszu | Pytanie czytelnika | Adres lub wzór |
|---|---|---|
| 4 | Co dzieje się na moim rynku pracy? | `/rynek-pracy/powiat/{powiat}/` |
| 5 | Ile zarabiają mieszkańcy mojej gminy? | `/zarobki/gmina/{gmina}/` |
| 12 | Jak moja okolica wypada na tle kraju? | `/rynek-pracy/wojewodztwo/{woj}/` |
| 13 | Dokąd realnie jeżdżą stąd do pracy? | `/rynek-pracy/gmina/{gmina}/dojazdy/` |
| 35 | Czy warto szukać pracy w drugim powiecie? | `/porownaj/rynki-pracy/` |

### Wynagrodzenia

| Nr w arkuszu | Pytanie czytelnika | Adres lub wzór |
|---|---|---|
| 15 | Czy Lidl płaci więcej niż Biedronka? | `/zarobki/porownania/lidl-biedronka/` |
| 16 | Ile konkretny pracodawca oferuje na start? | `/firmy/{firma}/zarobki/` |
| 20 | Ile może zarobić pielęgniarka lub lekarz? | `/budzetowka/ochrona-zdrowia/{zawod}/` |
| 29 | Ile zarabia żołnierz lub policjant? | `/budzetowka/{formacja}/` |
| 30 | Jak rośnie pensja sędziego? | `/budzetowka/sedziowie/` |
| 31 | Jak zmieniają się płace w różnych grupach? | `/budzetowka/podwyzki/` |
| 32 | Jak porównać płacę w IT lub korporacji? | `/zarobki/{rola}/` |

### Zawody, rekrutacja i AI

| Nr w arkuszu | Pytanie czytelnika | Adres lub wzór |
|---|---|---|
| 17 | Czy jest praca w moim zawodzie blisko domu? | `/zawody/{zawod}/{powiat}/` |
| 18 | Jak wygląda praca i popyt w Polsce? | `/zawody/{zawod}/` |
| 19 | Gdzie brakuje osób w tym zawodzie? | `/zawody-deficytowe/{powiat}/` |
| 26 | Które zawody mają niską ekspozycję na GenAI? | `/ai/zawody/` |
| 27 | Które zadania w mojej pracy mogą się zmienić? | `/zawody/{zawod}/ai/` |
| 28 | Do jakiej pracy pasują moje umiejętności? | `/przebranzowienie/{zawod}/` |
| 36 | Kto teraz rekrutuje w okolicy? | `/praca/{powiat}/` |

### Źródła, statystyki i właściciele

| Nr w arkuszu | Pytanie czytelnika | Adres lub wzór |
|---|---|---|
| 6 | Które regiony obejmują dane? | `/zrodla/` |
| 7 | Jak liczone są redukcje? | `/metodologia/` |
| 9 | Ile zwolnień zgłoszono i ile wykonano? | `/raporty-urzedow/{urzad}/` |
| 25 | Czy Polska odbiega od Niemiec? | `/europa/polska-niemcy/` |
| 33 | Do kogo należy firma? | `/firmy/{firma}/wlasciciel/` |
| 34 | Jakie firmy w regionie mają udokumentowaną kontrolę? | `/kapital/` |

### Alerty, raporty i zgłoszenia

| Nr w arkuszu | Pytanie czytelnika | Adres lub wzór |
|---|---|---|
| 21 | Chcę dostać kolejny potwierdzony komunikat | `/alerty/` |
| 22 | Co wydarzyło się w zakończonym tygodniu? | `/raporty/tydzien/{rok}-w{nr}/` |
| 23 | Chcę zgłosić komunikat lub błąd | `/zglos/` |
| 24 | Jak pobrać i zacytować dane? | `/dla-mediow/` |

## Dziesięć pierwszych adresów

Każdy z poniższych adresów ma test na obecność w mapie witryny i sprawne odnośniki.

1. <https://etatograf.pl/zwolnienia/>
2. <https://etatograf.pl/zdarzenia/kruk-2026-zwolnienia-grupowe/>
3. <https://etatograf.pl/firmy/kruk/>
4. <https://etatograf.pl/raporty-urzedow/wup-krakow/>
5. <https://etatograf.pl/rynek-pracy/powiat/poznan/>
6. <https://etatograf.pl/zarobki/gmina/lodz/>
7. <https://etatograf.pl/nowe-miejsca-pracy/>
8. <https://etatograf.pl/zarobki/porownania/lidl-biedronka/>
9. <https://etatograf.pl/zawody/pielegniarka/powiat-piaseczynski/>
10. <https://etatograf.pl/zrodla/>
