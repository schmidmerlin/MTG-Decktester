"""Stage and verify the GitHub Pages report site. No simulation is performed."""
import argparse
import hashlib
import json
import shutil
import sys
import csv
import time
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit, urljoin
from urllib.request import Request, urlopen


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src") and value:
                parts = urlsplit(value)
                if not parts.scheme and not parts.netloc and parts.path:
                    self.paths.append(unquote(parts.path))


def missing_links(report, root):
    parser = Links()
    parser.feed(report.read_text(encoding="utf8"))
    root = root.resolve()
    missing = []
    for link in parser.paths:
        target = (root / link.lstrip("/") if link.startswith("/")
                  else report.parent / link).resolve()
        if not target.is_relative_to(root) or not target.exists():
            missing.append(link)
    return sorted(set(missing))


def stage(src, dest, files):
    """Copy only named public files into a new report directory."""
    if dest.exists():
        raise ValueError("Destination already exists: " + str(dest))
    src = src.resolve()
    paths = [Path(f) for f in files]
    for p in paths:
        if p.is_absolute() or ".." in p.parts or not (src / p).resolve().is_relative_to(src):
            raise ValueError("Invalid public file: " + str(p))
        if p.suffix.lower() not in (".html", ".csv", ".json", ".md", ".css", ".js",
                                     ".svg", ".png", ".webp") or not (src / p).is_file():
            raise ValueError("Unsupported or missing public file: " + str(p))
    if Path("report.html") not in paths:
        raise ValueError("Include report.html")
    import tempfile
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        site = Path(tmp) / "report"
        site.mkdir()
        for p in paths:
            (site / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / p, site / p)
        for report in site.rglob("*.html"):
            missing = missing_links(report, site)
            if missing:
                raise ValueError(f"Missing links in {report.name}: {missing}")
        # Every newly staged report must contain a standard card table.
        tables = list(site.rglob("cards.csv"))
        paired_reports = list(site.rglob("swap_validation.json"))
        diagnostics = list(site.rglob("diagnostic_validation.json"))
        if not tables and not paired_reports and not diagnostics:
            raise ValueError("No standard card or paired-swap report to validate")
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
        from report_validation import validate_report
        from paired_swap_validation import validate_paired_report
        for marker in paired_reports:
            validate_paired_report(marker.parent)
        if diagnostics:
            from sideboard_diagnostic_validation import validate_diagnostic
            for marker in diagnostics:
                validate_diagnostic(marker.parent)
        for table in tables:
            with table.open(encoding="utf8", newline="") as f:
                rows = list(csv.DictReader(f))
            if not rows:
                raise ValueError("Empty card table")
            for bracket in sorted({r["bracket"] for r in rows}):
                validate_report(table.parent, [r["card"] for r in rows if r["bracket"] == bracket],
                                bracket=bracket)
        shutil.move(str(site), dest)


def build(source, site):
    site.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, site / "reports", dirs_exist_ok=True)
    reports = sorted((site / "reports").glob("*/*/report.html"), reverse=True)
    links = [quote(r.relative_to(site).as_posix()) for r in reports]
    for report in reports:
        missing = missing_links(report, site)
        if missing:
            # Historical reports may contain stale links. Surface them in Actions.
            print(f"::warning::{report.relative_to(site)} missing links: {missing}")
    digest = hashlib.sha256()
    for file in sorted(p for p in (site / "reports").rglob("*") if p.is_file()):
        digest.update(file.relative_to(site).as_posix().encode("utf8") + b"\0")
        digest.update(hashlib.sha256(file.read_bytes()).digest())
    (site / "report-site.sha256").write_text(digest.hexdigest() + "\n")
    (site / "report-index.json").write_text(json.dumps(links, indent=2) + "\n")
    items = "".join(f'<li><a href="{escape(link, quote=True)}">{escape(link)}</a></li>'
                    for link in links)
    (site / "index.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<title>MTG Decktester Reports</title><h1>MTG Decktester Reports</h1>'
        f'<ul>{items}</ul></html>', encoding="utf8")
    print(f"Built {len(links)} report links")


def verify(base, expected=None):
    base = base.rstrip("/") + "/"
    def request(path, method="GET"):
        with urlopen(Request(urljoin(base, path), method=method,
                             headers={"User-Agent": "MTG-Decktester-Pages-check"}), timeout=30) as r:
            return r.read() if method == "GET" else r.status
    # Pages CDN can lag behind the deployment action.
    for attempt in range(12):
        try:
            if expected and request("report-site.sha256").decode().strip() != expected:
                raise ValueError("Deployed site does not match the current build")
            links = json.loads(request("report-index.json"))
            request("index.html", "HEAD")
            for link in links:
                request(link, "HEAD")
            print(f"Verified {len(links)} deployed reports at {base}")
            return
        except Exception:
            if attempt == 11:
                raise
            time.sleep(10)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("stage")
    s.add_argument("--source", type=Path, required=True)
    s.add_argument("--dest", type=Path, required=True)
    s.add_argument("--files", nargs="+", required=True, help="Explicit public files relative to source")
    b = sub.add_parser("build")
    b.add_argument("--source", type=Path, default=Path("docs/reports"))
    b.add_argument("--site", type=Path, required=True)
    v = sub.add_parser("verify")
    v.add_argument("--url", required=True)
    v.add_argument("--expected-sha")
    a = p.parse_args()
    if a.mode == "stage":
        stage(a.source, a.dest, a.files)
    elif a.mode == "build":
        build(a.source, a.site)
    else:
        verify(a.url, a.expected_sha)


if __name__ == "__main__":
    main()
