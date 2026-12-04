import argparse
import json
import sys
from pathlib import Path
from html import escape

from . import converters, core


def render_html(report):
    """Render a structured, dependency-free HTML report with cited IDs."""
    def li(item):
        return "<li><strong>%s</strong> (%d): %s</li>" % (
            escape(item["theme"]), item["count"],
            escape(", ".join(item["review_ids"])))

    def finding_list(items):
        return "<ul>%s</ul>" % "".join(li(item) for item in items)

    ss = report["sentiment_split"]
    sections = [
        "<h1>Review Analysis Report</h1>",
        "<h2>Summary</h2><ul><li>Total reviews: %d</li><li>Positive: %d</li>"
        "<li>Neutral: %d</li><li>Negative: %d</li></ul>" % (
            report["total_reviews"], ss["positive"], ss["neutral"], ss["negative"]),
        "<h2>Themes</h2>%s" % finding_list(report["themes"]),
        "<h2>Top complaints</h2>%s" % finding_list(report["top_complaints"]),
        "<h2>Top praise</h2>%s" % finding_list(report["top_praise"]),
    ]
    if report.get("monthly_trends"):
        trend_items = []
        for month in report["monthly_trends"]:
            split = month["sentiment_split"]
            trend_items.append(
                "<li><strong>%s</strong> (%d reviews): positive %d, neutral %d, negative %d<ul>%s</ul></li>"
                % (escape(month["month"]), month["total_reviews"], split["positive"],
                   split["neutral"], split["negative"], finding_list(month["themes"])))
        sections.append("<h2>Monthly trend</h2><ul>%s</ul>" % "".join(trend_items))
    drafts = "".join("<li>%s: %s</li>" % (escape(item["theme"]), escape(item["draft"]))
                     for item in report["draft_replies"])
    sections.append("<h2>Draft replies (for human approval)</h2><ul>%s</ul>" % drafts)
    if report.get("ai_notes"):
        notes = "".join("<li><strong>%s</strong> (%s): %s</li>" % (
            escape(item["theme"]), escape(", ".join(item["review_ids"])),
            escape(item["note"])) for item in report["ai_notes"])
        sections.append("<h2>Local-model notes (cited, for human review)</h2><ul>%s</ul>" % notes)
    style = "body{font:16px system-ui,sans-serif;line-height:1.5;max-width:70rem;margin:2rem auto;padding:0 1rem}h1{color:#17324d}h2{margin-top:2rem}li{margin:.35rem 0}"
    return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Review Analysis Report</title><style>%s</style></head><body>%s"
            "</body></html>\n" % (style, "".join(sections)))


def main(argv=None):
    # Allow an optional leading subcommand ("analyze" is the default).
    args_list = list(argv) if argv is not None else list(sys.argv[1:])
    cmd = "analyze"
    if args_list and args_list[0] in ("analyze", "convert"):
        cmd = args_list.pop(0)

    if cmd == "convert":
        parser = argparse.ArgumentParser(prog="review-analysis convert")
        parser.add_argument("input")
        parser.add_argument("--source", default=None,
                            help="export format: one of %s; omit to auto-detect "
                                 "it from the CSV headers"
                                 % ", ".join(sorted(converters.FIELD_ALIASES)))
        parser.add_argument("--out", required=True)
        args = parser.parse_args(args_list)
        try:
            n, source = converters.convert_file(args.input, args.source, args.out)
        except ValueError as e:
            print(str(e), file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print("error: %s" % e, file=sys.stderr)
            sys.exit(1)
        how = "" if args.source not in (None, "auto") else " (auto-detected)"
        print("converted %d reviews from %s export%s to %s"
              % (n, source, how, args.out))
        sys.exit(0)

    parser = argparse.ArgumentParser(prog="review-analysis")
    parser.add_argument("input")
    parser.add_argument("--out-md", default=None)
    parser.add_argument("--out-json", default=None)
    parser.add_argument("--out-html", default=None)
    args = parser.parse_args(args_list)

    try:
        reviews = core.load_reviews(args.input)
        report = core.analyze(reviews)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print("error: %s" % e, file=sys.stderr)
        sys.exit(1)

    md = core.render_markdown(report)
    js = json.dumps(report, indent=2)

    if args.out_md:
        Path(args.out_md).write_text(md, encoding="utf-8")
    else:
        print(md)
    if args.out_json:
        Path(args.out_json).write_text(js, encoding="utf-8")
    if args.out_html:
        Path(args.out_html).write_text(render_html(report), encoding="utf-8")
    sys.exit(0)


if __name__ == "__main__":
    main()
