"""Validate the relevant cell meanings in an annual official SPR1 reporting form."""

from io import BytesIO
from pathlib import PurePosixPath
import re


def numbered_row(table, label, normalize):
    """Read the column numbers and data row matching a Polish form label."""
    for index, row in enumerate(table):
        if any(label(normalize(cell)) for cell in row):
            for header in reversed(table[:index]):
                rubrics = {int(cell): col for col, cell in enumerate(header)
                           if cell and re.fullmatch(r"[0-9]{1,2}", cell)}
                if 0 in rubrics and 1 in rubrics and 2 in rubrics:
                    row_ids = [cell for cell in row[:rubrics[1]]
                               if cell and re.fullmatch(r"[0-9]{1,3}", cell)]
                    if len(row_ids) == 1:
                        return int(row_ids[0]), rubrics, table[:table.index(header)]
    return None


def headings_above(headers, column, normalize):
    """For each merged heading line find its effective label left of the cell."""
    return [next((normalize(cell) for cell in reversed(row[:column + 1]) if cell is not None), "")
            for row in headers]


def layoffs_columns(table, normalize, section):
    pending_row = numbered_row(table, lambda text: text in {
        "zgloszenia zwolnien grupowych", "zgloszenia zwolnien z przyczyn dotyczacych zakladu pracy",
    }, normalize)
    actual_row = numbered_row(table, lambda text: text in {
        "zwolnienia grupowe", "zwolnienia z przyczyn dotyczacych zakladu pracy",
    }, normalize)
    if pending_row is None or actual_row is None:
        return None

    row, rubrics, top = pending_row
    actual = actual_row[0]
    groups = {key: {} for key in ("planned_firms", "planned_people", "pending_firms", "pending_people")}
    for rubric, column in rubrics.items():
        if not rubric:
            continue
        header = headings_above(top, column, normalize)
        when = ("planned" if any("w miesiacu sprawozdawczym" in h for h in header)
                else "pending" if any("w koncu miesiaca sprawozdawczego" in h for h in header)
                else None)
        what = ("firms" if "zaklady" in header else "people" if "osoby" in header else None)
        sector = ("public" if any("sektora publicznego" in h for h in header)
                  else "private" if any("sektora prywatnego" in h for h in header)
                  else None)
        if when and what and sector:
            group = groups[f"{when}_{what}"]
            if sector in group:
                return None
            group[sector] = rubric
    if any(set(group) != {"public", "private"} for group in groups.values()):
        return None

    def rubrics_for(semantic, number):
        return tuple(f"D{section}W{number:03d}R{rubric:02d}"
                     for rubric in sorted(groups[semantic].values()))
    return (
        rubrics_for("planned_firms", row), rubrics_for("planned_people", row),
        rubrics_for("planned_firms", actual), rubrics_for("planned_people", actual),
        rubrics_for("pending_firms", row), rubrics_for("pending_people", row),
    )


def context_column(table, metric, normalize, section):
    if metric == "unemployed":
        label = lambda value: value.startswith("ogolem") and "02" in value and "04" in value
    else:
        label = lambda value: value.startswith("ogolem wolne miejsca pracy i miejsca aktyw")
    match = numbered_row(table, label, normalize)
    if match is None:
        return None

    row, rubrics, headers = match
    candidates = []
    for rubric, column in rubrics.items():
        if not rubric:
            continue
        header = headings_above(headers, column, normalize)
        if metric == "unemployed":
            valid = ("bezrobotni zarejestrowani" in header and "ogolem" in header and "razem" in header
                     and any("w koncu mies" in h and "sprawozdawczego" in h for h in header))
        else:
            valid = "razem" in header and any("zgloszone w miesiacu sprawozdawczym" in h for h in header)
        if valid:
            candidates.append(f"D{section}W{row:03d}R{rubric:02d}")
    return tuple(candidates) if len(candidates) == 1 else None


def read_form(container, normalize, fallback=()):
    import pdfplumber

    required = {}
    conflicts = set()
    members = [name for name in container.namelist()
               if name.lower().endswith(".pdf") and "opis" not in normalize(PurePosixPath(name).name)]
    for member in members:
        with pdfplumber.open(BytesIO(container.read(member))) as pdf:
            for page in pdf.pages:
                text = normalize(page.extract_text())
                sections = re.findall(r"dzial\s+(\d+)\.?\s*([^:]+?)(?=dzial\s+\d+|$)", text)
                for section, title in sections:
                    if "zgloszenia zwolnien i zwolnienia" in title:
                        category = "layoffs"
                    elif "struktura bezrobotnych" in title and section == "1":
                        category = "unemployed"
                    elif "wolne miejsca pracy i miejsca aktywizacji zawodowej" in title:
                        category = "vacancies"
                    else:
                        continue
                    for table in page.extract_tables():
                        found = (layoffs_columns(table, normalize, section) if category == "layoffs"
                                 else context_column(table, category, normalize, section))
                        if found:
                            if category in required and required[category] != found:
                                conflicts.add(category)
                            required[category] = found
                page.close()
    if conflicts:
        raise ValueError(f"Conflicting definitions in the official forms: {', '.join(sorted(conflicts))}")
    layoffs = required.get("layoffs", fallback[:6])
    if not layoffs:
        raise ValueError("Could not validate group layoffs against the packaged SPR1 form")
    if fallback and layoffs != fallback[:6]:
        raise ValueError("Group layoff columns differ from the previously verified form")
    return (*layoffs,
            required.get("unemployed", fallback[6] if fallback else ()),
            required.get("vacancies", fallback[7] if fallback else ()))
