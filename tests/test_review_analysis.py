import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
SAMPLE = ROOT / "examples" / "sample_reviews.csv"


def run(*args, cwd=ROOT):
    return subprocess.run([PY, "-m", "review_analysis", *args], cwd=str(cwd),
                         capture_output=True, text=True)


def test_sample_report_themes():
    out_md = ROOT / "tests" / "_report.md"
    out_json = ROOT / "tests" / "_report.json"
    for p in (out_md, out_json):
        if p.exists():
            p.unlink()
    r = run("analyze", str(SAMPLE), "--out-md", str(out_md), "--out-json", str(out_json))
    assert r.returncode == 0, (r.returncode, r.stdout, r.stderr)
    data = json.loads(out_json.read_text())
    theme_names = {t["theme"] for t in data["themes"]}
    assert "delivery" in theme_names
    assert "product_quality" in theme_names
    assert "price" in theme_names
    # cleanup
    for p in (out_md, out_json):
        if p.exists():
            p.unlink()


def test_findings_cite_real_ids():
    import csv
    with open(SAMPLE, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    valid_ids = {r["id"] for r in rows}
    out_json = ROOT / "tests" / "_report2.json"
    if out_json.exists():
        out_json.unlink()
    run("analyze", str(SAMPLE), "--out-json", str(out_json))
    data = json.loads(out_json.read_text())
    for section in ("themes", "top_complaints", "top_praise"):
        for item in data[section]:
            for rid in item["review_ids"]:
                assert rid in valid_ids
    out_json.unlink()


def test_drafts_marked():
    out_md = ROOT / "tests" / "_report3.md"
    if out_md.exists():
        out_md.unlink()
    run("analyze", str(SAMPLE), "--out-md", str(out_md))
    text = out_md.read_text()
    assert "DRAFT" in text
    assert "human approval" in text
    out_md.unlink()


def test_empty_input_fails(tmp_path):
    p = tmp_path / "empty.csv"
    p.write_text("", encoding="utf-8")
    r = run("analyze", str(p))
    assert r.returncode == 1


def test_malformed_input_fails(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("id,rating,text\n1,5,\"unterminated\n", encoding="utf-8")
    r = run("analyze", str(p))
    assert r.returncode == 1


def test_empty_reviews_json_fails(tmp_path):
    p = tmp_path / "empty.json"
    p.write_text("[]", encoding="utf-8")
    r = run("analyze", str(p))
    assert r.returncode == 1


def test_json_input_works(tmp_path):
    p = tmp_path / "in.json"
    p.write_text(json.dumps([
        {"id": "a", "rating": 5, "text": "great value and quality"},
        {"id": "b", "rating": 1, "text": "shipping was slow"},
    ]), encoding="utf-8")
    out_json = tmp_path / "out.json"
    r = run("analyze", str(p), "--out-json", str(out_json))
    assert r.returncode == 0
    data = json.loads(out_json.read_text())
    assert data["total_reviews"] == 2


def test_ollama_adapter_keeps_only_real_review_ids(monkeypatch):
    from review_analysis import ollama

    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps({"response": json.dumps({"ai_notes": [
                {"theme": "delivery", "note": "Check dispatch tracking.",
                "review_ids": ["r002", "r002", "made-up-id"]},
            ]})}).encode("utf-8")

    monkeypatch.setattr(ollama, "urlopen", lambda *args, **kwargs: Response())
    report = {"top_complaints": [{"theme": "delivery", "review_ids": ["r002"]}]}
    enriched = ollama.enhance(report, [{"id": "r002", "text": "late delivery"}])
    assert enriched["ai_notes"] == [{"theme": "delivery", "note": "Check dispatch tracking.",
                                      "review_ids": ["r002"]}]


def test_ollama_adapter_keeps_one_note_per_complaint_theme(monkeypatch):
    from review_analysis import ollama

    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps({"response": {"ai_notes": [
                {"theme": "delivery", "note": "First note.", "review_ids": ["r002"]},
                {"theme": "delivery", "note": "Duplicate note.", "review_ids": ["r002"]},
                {"theme": "price", "note": "Wrong complaint theme.", "review_ids": ["r002"]},
            ]}}).encode("utf-8")

    monkeypatch.setattr(ollama, "urlopen", lambda *args, **kwargs: Response())
    report = {"top_complaints": [{"theme": "delivery", "review_ids": ["r002"]}]}
    enriched = ollama.enhance(report, [{"id": "r002", "text": "late delivery"}])
    assert enriched["ai_notes"] == [{"theme": "delivery", "note": "First note.",
                                      "review_ids": ["r002"]}]


def test_monthly_trends_group_dates_and_themes():
    from review_analysis.core import analyze

    report = analyze([
        {"id": "a", "rating": 5, "text": "fast delivery", "date": "2026-01-04"},
        {"id": "b", "rating": 1, "text": "late delivery", "date": "2026-01-04T10:00:00Z"},
        {"id": "c", "rating": 3, "text": "fair price", "date": "2026-02-01"},
    ])
    assert [month["month"] for month in report["monthly_trends"]] == ["2026-01", "2026-02"]
    assert report["monthly_trends"][0]["sentiment_split"] == {
        "positive": 1, "neutral": 0, "negative": 1
    }
    assert report["monthly_trends"][0]["themes"][0]["review_ids"] == ["a", "b"]


def test_html_output_contains_escaped_cited_report(tmp_path):
    out = tmp_path / "report.html"
    r = run("analyze", str(SAMPLE), "--out-html", str(out))
    assert r.returncode == 0, (r.returncode, r.stdout, r.stderr)
    html = out.read_text()
    assert "<!doctype html>" in html
    assert "Review Analysis Report" in html
    assert "<h2>Top complaints</h2>" in html
    assert "<ul>" in html
    assert "r002" in html


def test_ollama_prompt_includes_citable_evidence():
    from review_analysis import ollama

    prompt = ollama._prompt(
        {"top_complaints": [{"theme": "delivery", "review_ids": ["r002"]}]},
        [{"id": "r002", "text": "late delivery"}],
    )
    assert '"id": "r002"' in prompt
    assert "never invent IDs" in prompt
