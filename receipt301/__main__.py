import argparse
import csv
from collections import Counter
from html import escape
from pathlib import Path

from . import HEADERS, check, pairs, risk, traffic_map


def sheet(stream, findings):
    writer = csv.writer(stream)
    writer.writerow(HEADERS)
    for finding in findings:
        writer.writerow(["'" + v if isinstance(v, str) and v.startswith(('=', '+', '-', '@'))
                         else v for v in finding])


def report(brand, findings, stats):
    def row(values, tag):
        return '<tr>' + ''.join(f'<{tag}>{escape(str(v))}</{tag}>' for v in values) + '</tr>'

    cards = ''.join(f'<div>{escape(k)}<br><strong>{escape(str(v))}</strong></div>'
                    for k, v in stats.items())
    rows = ''.join(row(f, 'td') for f in findings)
    return f"""<!doctype html><html lang="en-GB"><meta charset="utf-8">
<title>{escape(brand)} | 301 Receipt</title>
<style>
body{{font:15px system-ui;color:#132f2a;margin:4%}}
section{{display:flex;flex-wrap:wrap;gap:10px}}
div{{padding:14px;border:1px solid #849e98;border-radius:8px}}
strong{{font-size:22px}} table{{width:100%;border-collapse:collapse}}
th,td{{text-align:left;padding:8px;border-bottom:1px solid #bbb;overflow-wrap:anywhere}}
tr{{break-inside:avoid}}@page{{size:landscape}}@media print{{body{{font-size:10pt;margin:0}}}}
</style><h1>301 Receipt · {escape(brand)}</h1>
<p>Offline CSV comparison only. Live HTTP status has not been checked.</p>
<section>{cards}</section><h2>Findings by clicks</h2>
<p>Risk counts each affected source once across all severities. Zero clicks may mean no data.</p>
<table><thead>{row(HEADERS, 'th')}</thead><tbody>{rows}</tbody></table></html>"""


def main():
    parser = argparse.ArgumentParser(description='Compare Shopify redirect CSVs offline.')
    for name in ('approved', 'final', '--clicks', '--html', '--csv'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--brand', default='Shopify redirect review')
    parser.add_argument('--fail-on-findings', action='store_true')
    args = parser.parse_args()

    def read(path, reader):
        with path.open(encoding='utf-8-sig', newline='') as stream:
            return reader(stream)

    try:
        def redirects(stream):
            return list(pairs(stream))

        approved = read(args.approved, redirects)
        final = read(args.final, redirects)
        clicks = read(args.clicks, traffic_map) if args.clicks else {}
        findings = check(approved, final, clicks)
        total, exposed, percent = risk(findings, clicks)
        counts = Counter(f.severity for f in findings)
        stats = {'Approved rows': len(approved), 'Final rows': len(final),
                 'Findings': len(findings), 'Critical': counts['Critical'],
                 'High': counts['High'], 'Medium': counts['Medium'],
                 'Total clicks': total, 'Clicks at risk': f'{exposed} ({percent:.1f}%)'}
        print(' · '.join(f'{k} {v}' for k, v in stats.items()))
        if args.html:
            args.html.write_text(report(args.brand, findings, stats), encoding='utf-8')
        if args.csv:
            with args.csv.open('w', encoding='utf-8-sig', newline='') as stream:
                sheet(stream, findings)
        return int(args.fail_on_findings and bool(counts['Critical'] + counts['High']))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    raise SystemExit(main())
