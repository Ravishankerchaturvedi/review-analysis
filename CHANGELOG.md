# Changelog

## 0.1.9 — 2026-12-04

- Ollama notes now keep one cited note per complaint theme and de-duplicate review IDs, even when a local model repeats an item.

## 0.1.8 — 2026-12-04

- The local Ollama example now has a regression test for the evidence prompt,
  keeping review IDs available for citation before the model responds.

## 0.1.7 — 2026-12-04

- HTML output is now a readable, dependency-free document with semantic
  headings and lists for the same cited findings, rather than escaped Markdown
  inside a preformatted block.

## 0.1.6 — 2026-12-03

- Ollama notes now keep only IDs that support the returned complaint theme, so a local model cannot attach a real but unrelated review to a finding.

## 0.1.5 — 2026-12-03

- `analyze` accepts `--out-html` and writes a dependency-free HTML rendering alongside Markdown and JSON, preserving the same cited findings.

## 0.1.4 — 2026-12-03

- Dated reviews now produce `monthly_trends` with per-month sentiment splits and theme counts plus their supporting review IDs; undated reviews keep the existing report shape.

## 0.1.3 — 2026-11-28

Added an optional Ollama adapter that appends local-model notes while validating every cited review ID.

## 0.1.2 — 2026-11-25

- `convert` auto-detects the vendor (`google-maps`, `play-store`, `amazon`) from the CSV headers when
  `--source` is omitted and marks it `(auto-detected)` in its output; headers that match no vendor, only
  generic columns, or two vendors equally exit 1 and ask for `--source`. An explicit `--source` still
  overrides detection. `convert_file` now returns `(count, source)`.

## 0.1.1 — 2026-11-25

- Added `review-analysis convert`: turns Google Maps, Play Store and Amazon review exports (CSV)
  into the canonical `id,rating,text` CSV, tagging every row with its source and mapping vendor
  column names case-insensitively (Amazon text falls back to the headline when a row has no body).

## 0.1.0 — 2026-10-30

Initial release.
