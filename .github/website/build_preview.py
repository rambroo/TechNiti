"""Build the preview folder for one Website Change Request.

Usage: build_preview.py <request> <page_url> <out_dir> <changed file>...

Only the changed files are uploaded, under /preview/<request>/. Each previewed
HTML page gets <base href> pointing at the live site (so unchanged CSS, JS and
images load from there), a noindex tag, and its links to *changed* assets
rewritten to the preview copies. Changed CSS gets the same treatment for url().
Prints the preview URL path of the page to open.
"""

import os
import posixpath
import re
import shutil
import sys
import urllib.parse

SITE = "https://wecanwewillfdn.org/"

request, page_url, out_dir, *changed = sys.argv[1:]
changed = [c for c in changed if os.path.isfile(c)]
prefix = f"/preview/{request}/"

# If no page changed (only CSS or images), preview the page the request is about, or the home page.
pages = [c for c in changed if c.endswith(".html")]
if not pages:
	page = urllib.parse.urlparse(page_url or "").path.lstrip("/") or "index.html"
	page = page if os.path.isfile(page) else "index.html"
	pages = [page]
	changed.append(page)

assets = [c for c in changed if not c.endswith(".html")]
asset_re = re.compile(
	r"""(["'(=]\s*)(?:\./|/)?(""" + "|".join(re.escape(a) for a in sorted(assets, key=len, reverse=True)) + r""")(?=[?#"')\s])"""
) if assets else None
css_url_re = re.compile(r"""url\(\s*(["']?)(?!data:|https?:|//|/)([^"')]+)\1\s*\)""")


def write(path, text):
	dest = os.path.join(out_dir, path)
	os.makedirs(os.path.dirname(dest) or out_dir, exist_ok=True)
	with open(dest, "w", encoding="utf-8") as fh:
		fh.write(text)


for path in changed:
	if path.endswith(".html"):
		html = open(path, encoding="utf-8", errors="replace").read()
		if asset_re:
			html = asset_re.sub(lambda m: m.group(1) + prefix + m.group(2), html)
		head = f'<base href="{SITE}"><meta name="robots" content="noindex, nofollow">'
		html, n = re.subn(r"(<head[^>]*>)", r"\1" + head, html, count=1, flags=re.I)
		if not n:
			html = head + html
		write(path, html)
	elif path.endswith(".css"):
		css = open(path, encoding="utf-8", errors="replace").read()

		def fix(m, base=posixpath.dirname(path)):
			target = posixpath.normpath(posixpath.join(base, m.group(2)))
			# Changed targets sit next to this CSS in the preview; everything else loads from live.
			return m.group(0) if target in changed else f"url({m.group(1)}{SITE}{target}{m.group(1)})"

		write(path, css_url_re.sub(fix, css))
	else:
		dest = os.path.join(out_dir, path)
		os.makedirs(os.path.dirname(dest) or out_dir, exist_ok=True)
		shutil.copyfile(path, dest)

print(prefix + pages[0])
