import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from receipt301 import HEADERS, check, normalise, pairs, risk, traffic_map
from receipt301.__main__ import report, sheet


class ReceiptTests(unittest.TestCase):
    def issues(self, rows, approved=None):
        return [f.issue for f in check(rows if approved is None else approved, rows)]

    def test_headers(self):
        for header in ['Redirect from,Redirect to', 'SOURCE,destination', 'old,new',
                       'From,To', 'url,target']:
            self.assertEqual(list(pairs(io.StringIO('\ufeff' + header + '\n"/a,b",/c'))),
                             [('/a,b', '/c')])

    def test_bad_header(self):
        with self.assertRaises(ValueError):
            list(pairs(io.StringIO('Page,Clicks')))

    def test_paths(self):
        self.assertEqual(normalise('https://old.example/a%20b/#x'), '/a b')
        self.assertEqual(normalise('old/'), '/old')
        self.assertEqual(normalise('https://old.example'), '/')

    def test_query(self):
        self.assertEqual(normalise('/a/?x=1'), '/a?x=1')
        self.assertNotEqual(normalise('/a?x=1'), normalise('/a?x=2'))

    def test_clicks(self):
        data = 'URL,Clicks\nhttps://a.example/x,"1,234"\n/x/,6'
        self.assertEqual(traffic_map(io.StringIO(data)), {'/x': 1240})

    def test_missing(self):
        self.assertEqual(self.issues([], [('a', 'b')]), ['Missing'])

    def test_added(self):
        self.assertEqual(self.issues([('a', 'b')], []), ['Added'])

    def test_changed(self):
        self.assertEqual(self.issues([('a', 'c')], [('a', 'b')]), ['Changed'])

    def test_conflict(self):
        self.assertEqual(self.issues([('a', 'b'), ('/a/', 'c')]), ['Conflict'])
        self.assertFalse(self.issues([('a', 'b')] * 2))

    def test_self(self):
        self.assertEqual(self.issues([('a', '/a')]), ['Self'])

    def test_chain(self):
        self.assertEqual(self.issues([('a', 'b'), ('b', 'c')]), ['Chain'])

    def test_loop(self):
        rows = [('a', 'b'), ('b', 'c'), ('c', 'b'), ('b', 'd')]
        self.assertEqual([f.source for f in check(rows, rows) if f.issue == 'Loop'],
                         ['/b', '/c'])

    def test_homepage(self):
        self.assertEqual(self.issues([('a', 'https://example.org/')]), ['Homepage'])

    def test_invalid(self):
        for value in ['', 'bad path', 'ftp://example.org', 'https://', '%xx']:
            self.assertIn('Invalid source', self.issues([(value, '/a')], []))
            self.assertIn('Invalid destination', self.issues([('/a', value)], []))

    def test_reserved(self):
        for prefix in ['cart', 'checkout', 'account', 'search', 'apps']:
            self.assertEqual(self.issues([(prefix + '/x', 'b')]), ['Reserved'])
        self.assertFalse(self.issues([('cartoon', 'b')]))

    def test_order_and_risk(self):
        clicks = {'/a': 2, '/b': 8, '/c': 10}
        rows = check([], [('a', 'z'), ('b', '/')], clicks)
        self.assertEqual([f.clicks for f in rows], [8, 8, 2])
        self.assertEqual(risk(rows, clicks), (20, 10, 50))

    def test_html(self):
        html = report('<img>', check([], [('<script>', 'z')]), {})
        self.assertIn('&lt;img&gt;', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertNotIn('<script>', html)

    def test_csv(self):
        buf = io.StringIO()
        sheet(buf, check([], [('a,b', 'x')]))
        header, row = list(csv.reader(io.StringIO(buf.getvalue())))
        self.assertEqual(header, list(HEADERS))
        self.assertEqual(row[2], '/a,b')

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            cmd = [sys.executable, '-m', 'receipt301', 'examples/approved.csv',
                   'examples/final.csv', '--clicks', 'examples/search-console.csv',
                   '--html', path / 'report.html', '--csv', path / 'sheet.csv']
            result = subprocess.run(cmd + ['--fail-on-findings'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn('Clicks at risk 2177', result.stdout)
            self.assertTrue((path / 'report.html').exists())
            self.assertTrue((path / 'sheet.csv').exists())
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
