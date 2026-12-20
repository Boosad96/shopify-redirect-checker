# 301 Receipt — Shopify Redirect Checker

[![Tests](https://github.com/Boosad96/shopify-redirect-checker/actions/workflows/tests.yml/badge.svg)](https://github.com/Boosad96/shopify-redirect-checker/actions/workflows/tests.yml)
[![Licence MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-green)

[Live demo — free Shopify Redirect Checker](https://boosad96.github.io/shopify-redirect-checker/)

A migration can look complete while a final Shopify URL redirects CSV quietly drops approved rows or changes destinations. Compare the approved mapping with the final export and decide which fixes should come before launch.

## Features

- Paste or upload files in the browser, or open `docs/index.html` offline. Files stay on your device.
- Rank findings by historical Google Search Console clicks and download a CSV decision sheet with recommended actions.
- Generate a printable branded HTML report or fail a launch check from the command line.

## Quick start

Use Python 3.10+ from the repository root. No installation or dependencies are required.

```sh
python -m receipt301 examples/approved.csv examples/final.csv \
  --clicks examples/search-console.csv --brand "Store name" \
  --html report.html --csv decisions.csv
```

The example flags 2,177 of 3,077 clicks (70.8%). Replace the example paths with your files. All flags are optional. Add `--fail-on-findings` for exit code 1 on Critical or High findings after writing reports. Successful checks otherwise return 0. Input or argument errors return 2.

## CSV formats

Use UTF-8 comma-separated files with headers. Export the current URL redirects from Shopify admin under Content → Menus → URL redirects. Keep your approved mapping separately.

Approved CSV

```csv
Redirect from,Redirect to
/product/linen-shirt,/products/linen-shirt
```

Final CSV

```csv
Redirect from,Redirect to
/product/linen-shirt,/collections/shirts
```

Both files also accept source/destination, old/new, old URL/new URL, from/to or URL/target, ignoring header case. Use a header-only file for an empty list.

### Add Search Console clicks

In Google Search Console, open Performance → Search results for the old property. Choose a representative pre-migration date range, select Pages and export CSV. Extract the Pages file and use it with `--clicks`. Page, Top pages or URL works with Clicks. Quote thousands separators.

```csv
Page,Clicks
https://store.example/product/linen-shirt,"1,200"
```

Repeated pages are summed. Clicks at risk count each flagged source once across all severities, divided by all clicks supplied. Missing click data counts as zero. Historical exposure cannot predict traffic loss.

## Checks

| Issue | Severity | What to review |
|---|---|---|
| Missing | Critical | Restore an approved source absent from the final file |
| Changed | High | Compare the sets of destinations |
| Added | Medium | Confirm approval for a new source |
| Conflict | High | Resolve multiple different targets in either file |
| Self | Critical | Remove a redirect back to itself |
| Chain | Medium | Point directly to the intended destination |
| Loop | Critical | Break a multi-page cycle |
| Homepage | High | Check whether a more relevant page exists |
| Invalid source or destination | High | Correct blank or malformed paths in either file |
| Reserved | Medium | Review Shopify paths such as /cart, /checkout, /account, /search and /apps |

Routing checks use the final file. Cycle members receive Loop instead of Chain. Invalid pairs are excluded from mapping comparisons. Identical duplicate mappings are collapsed.

## Limitations

This offline checker never crawls a site or calls Shopify. It cannot verify live HTTP status, page availability or whether Shopify will apply a redirect. Test live behaviour separately. Matching strips schemes, hosts, fragments and trailing slashes except at root, adds a leading slash, URL-decodes text and retains query strings. Check cross-domain destinations separately because different hosts can share a path. Encode spaces as %20. Review reserved paths against current Shopify guidance.

## FAQ

### Is this a free Shopify redirect checker?

Yes. Use the browser sample first or run the CLI locally.

### Can I run a WooCommerce to Shopify redirect check?

Yes. Put the old WooCommerce URLs and their approved Shopify destinations into the first CSV. Use Shopify’s final export as the second.

### Can I use this as a Shopify URL redirects CSV validator?

Yes, to review mapping differences and common row problems. Shopify import acceptance still needs checking in Shopify.

### Does this 301 redirect checker for Shopify migration verify live redirects?

No. It compares mapping files before launch. A clean result means the covered checks found no issues in those files.

## Paid redirect reviews

The free tool stays free. Prices shown in USD (~$6 / ~$18 / ~$60) are approximate equivalents of ₹499 / ₹1,499 / ₹4,999; Razorpay checkout is billed in INR (₹), international cards accepted, your issuer converts at its exchange rate.

- [~$6 Quick Check (₹499)](https://rzp.io/rzp/ADsQP1K) — A quick check of one CSV pair.
- [~$18 One-Store Review (₹1,499)](https://rzp.io/rzp/AIyC6cwD) — A full one-store review with a prioritised fix list.
- [~$60 Agency Review (₹4,999)](https://rzp.io/rzp/VB8Gs5r9) — A review for agencies or multiple stores.

### After payment — how delivery works

1. Email your CSV files (approved redirect map + final Shopify redirect CSV, plus a Search Console clicks export if you have one) to **boosad.96.abhi@gmail.com**.
2. Include your **Razorpay payment ID** (from the payment confirmation) and the store name in the email subject or body so the payment can be matched to your files.
3. You will receive your prioritised report by email within **2 hours** of your files arriving (during working hours, IST; otherwise first thing next morning).

## Contributing

Run `python -m unittest discover -v` from the repository root. Include a regression test for changes and check the browser sample for consistency. Use fictional data in issues and pull requests.

## Licence

[MIT](LICENSE)
