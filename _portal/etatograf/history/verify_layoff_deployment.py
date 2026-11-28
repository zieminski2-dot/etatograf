"""Request a branch Pages build if the published report differs, then verify it."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import Request, urlopen

ORIGIN = "https://etatograf.pl"


def main():
    path = Path(sys.argv[1])
    index = json.loads(path.read_bytes())
    latest = max(p for p, m in index["periods"].items() if m["article"])
    article = f"zwolnienia/miesieczne/{latest}/"
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    paths = [path.as_posix(), "sitemap.xml", article + "index.html", "index.html"]
    changed = os.environ.get("PUBLISH_CHANGED") == "true"
    if changed:
        tracked = subprocess.check_output(
            ["git", "diff", "--name-only", "--diff-filter=AM", rev + "^", rev, "--",
             "index.html", "zwolnienia", "eksport/zwolnienia-mrpips", "rss", "rss.xml", "sitemap.xml"],
            text=True,
        ).splitlines()
        paths = list(dict.fromkeys([*paths, *tracked]))
    expected = {p: sha256(Path(p).read_bytes()).digest() for p in paths}

    def matches():
        try:
            for p, digest in expected.items():
                url = ORIGIN + "/" + p.removesuffix("index.html") if p.endswith("index.html") else ORIGIN + "/" + p
                request = Request(f"{url}?version={rev}-{time.time_ns()}", headers={"User-Agent": "Etatograf publication check"})
                with urlopen(request, timeout=20) as response:
                    if sha256(response.read()).digest() != digest:
                        return False
            return True
        except OSError:
            return False

    if changed or not matches():
        subprocess.run(["gh", "api", "--method", "POST", f"repos/{os.environ['GITHUB_REPOSITORY']}/pages/builds"], check=False)
        for _ in range(36):
            time.sleep(15)
            if matches():
                break
        else:
            raise SystemExit("Public files do not match the validated release")
    print(f"Live: {ORIGIN}/{article}")


if __name__ == "__main__":
    main()
