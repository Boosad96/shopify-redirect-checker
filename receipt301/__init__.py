"""Offline Shopify redirect comparison."""
import csv
import re
from collections import Counter, defaultdict
from typing import NamedTuple
from urllib.parse import unquote, urlsplit

RULES = {
  "Missing": [
    "Critical",
    "Restore the approved redirect."
  ],
  "Changed": [
    "High",
    "Restore the approved destination or record fresh approval."
  ],
  "Added": [
    "Medium",
    "Confirm approval or remove this redirect."
  ],
  "Conflict": [
    "High",
    "Choose one approved destination and remove conflicting rows."
  ],
  "Self": [
    "Critical",
    "Remove this redirect or point it to a different page."
  ],
  "Chain": [
    "Medium",
    "Link directly to the intended final page."
  ],
  "Loop": [
    "Critical",
    "Break the cycle by choosing a destination outside it."
  ],
  "Homepage": [
    "High",
    "Confirm the homepage is relevant or choose a closer match."
  ],
  "Reserved": [
    "Medium",
    "Review this reserved path against Shopify’s redirect rules."
  ],
  "Invalid source": [
    "High",
    "Enter a valid source path or HTTP(S) URL."
  ],
  "Invalid destination": [
    "High",
    "Enter a valid destination path or HTTP(S) URL."
  ]
}
HEADERS = ("Severity", "Issue", "Source", "Approved destination",
           "Final destination", "Clicks", "Recommended action")


class Finding(NamedTuple):
    severity: str
    issue: str
    source: str
    approved: str
    final: str
    clicks: int
    action: str


def normalise(value):
    value = value.strip()
    if not value or re.search(r'[\s\\]', value) or re.search(r'%(?![\da-fA-F]{2})', value):
        raise ValueError
    try:
        url = urlsplit(value)
        if url.scheme or value.startswith('//'):
            if (url.scheme not in ('', 'http', 'https') or not url.hostname
                    or url.username is not None or url.port == 0):
                raise ValueError
        elif not url.path or '://' in value.split('?')[0]:
            raise ValueError
        path = unquote(url.path, errors='strict').rstrip('/')
        query = unquote(url.query, errors='strict')
        if re.search(r'[\x00-\x1f]', path + query):
            raise ValueError
        return '/' + path.lstrip('/') + ('?' + query if query else '')
    except UnicodeError as exc:
        raise ValueError from exc


def pairs(stream, traffic=False):
    reader = csv.reader(stream, strict=True)
    names = [s.lstrip('\ufeff').strip().lower() for s in next(reader, [])]
    groups = (('page', 'url', 'top pages'), ('clicks',)) if traffic else (
        ('redirect from', 'source', 'old', 'from', 'url', 'old url'),
        ('redirect to', 'destination', 'new', 'to', 'target', 'new url'))
    indices = []
    for group in groups:
        for alias in group:
            if alias in names:
                indices.append(names.index(alias))
                break
        else:
            raise ValueError(f'Missing column {group[0]}')
    for row in reader:
        if row:
            yield tuple(row[i].strip() if i < len(row) else '' for i in indices)


def traffic_map(stream):
    counts = Counter()
    for page, number in pairs(stream, True):
        try:
            if not re.fullmatch(r'[0-9]+|[0-9]{1,3}(,[0-9]{3})+', number):
                raise ValueError
            counts[normalise(page)] += int(number.replace(',', ''))
        except ValueError as exc:
            raise ValueError(f'Invalid Search Console row for {page!r}') from exc
    return counts


def cycles(graph):
    """Iterative Kosaraju traversal handles long chains and conflicting edges."""
    reverse = defaultdict(list)
    for source, targets in graph.items():
        for target in targets:
            if target in graph and source != target:
                reverse[target].append(source)
    seen, order = set(), []
    for root in graph:
        stack = [(root, False)]
        while stack:
            node, done = stack.pop()
            if done:
                order.append(node)
            elif node in graph and node not in seen:
                seen.add(node)
                stack.append((node, True))
                stack.extend((child, False) for child in graph[node])
    result = set()
    for root in reversed(order):
        if root not in seen:
            continue
        component, stack = set(), [root]
        while stack:
            node = stack.pop()
            if node in seen:
                seen.remove(node)
                component.add(node)
                stack.extend(reverse[node])
        if len(component) > 1:
            result.update(component)
    return result


def check(approved, final, clicks=None):
    clicks = clicks or {}
    findings = []

    def add(issue, source, old, new, valid=True):
        severity, action = RULES[issue]
        findings.append(Finding(severity, issue, source, old, new,
                                clicks.get(source, 0) if valid else 0, action))

    def index(rows, first):
        graph = {}
        for source, target in rows:
            columns = (target, '') if first else ('', target)
            try:
                source = normalise(source)
            except ValueError:
                add('Invalid source', source, *columns, valid=False)
                source = None
            try:
                target = normalise(target)
            except ValueError:
                add('Invalid destination', source or '', *columns)
                continue
            if source:
                graph.setdefault(source, {})[target] = None
        return graph

    before, after = index(approved, True), index(final, False)
    loops = cycles(after)
    for source in dict.fromkeys([*before, *after]):
        old, new = before.get(source, {}), after.get(source, {})
        args = source, ' | '.join(old), ' | '.join(new)
        if not new:
            add('Missing', *args)
        elif not old:
            add('Added', *args)
        elif old.keys() != new.keys():
            add('Changed', *args)
        if max(len(old), len(new)) > 1:
            add('Conflict', *args)
        if source in new:
            add('Self', *args)
        if source in loops:
            add('Loop', *args)
        elif any(t != source and t in after for t in new):
            add('Chain', *args)
        if any(t.split('?')[0] == '/' for t in new):
            add('Homepage', *args)
        if re.match(r'^/(cart|checkout|checkouts|account|search|apps|orders|services|shop)(/|\?|$)', source, re.I):
            add('Reserved', *args)
    return sorted(findings, key=lambda f: -f.clicks)


def risk(findings, clicks):
    total = sum(clicks.values())
    exposed = sum({f.source: f.clicks for f in findings if f.clicks}.values())
    return total, exposed, 100 * exposed / total if total else 0
