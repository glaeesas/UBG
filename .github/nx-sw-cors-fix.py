#!/usr/bin/env python3
"""Keep game and chat fetches on GitHub Pages.

The worker copied If-Range and If-None-Match to the GitHub Pages repo request.
Those two headers are not CORS-safe, so the browser sends an OPTIONS preflight
first. GitHub Pages answers OPTIONS with 405 and no CORS headers, so the fetch
fails and a game request falls back to the R2 bucket (and a chat request falls
back to the missing local copy). Send only Range, which is a safe header and
still lets audio and video seek.
"""
from pathlib import Path

path = Path("ad-blocker-service-worker.js")
text = path.read_text(encoding="utf-8")

old = """  var headers = new Headers();
  var range = request.headers.get('range');
  if (range) headers.set('Range', range);
  var ifRange = request.headers.get('if-range');
  if (ifRange) headers.set('If-Range', ifRange);
  var etag = request.headers.get('if-none-match');
  if (etag) headers.set('If-None-Match', etag);
  var method = request.method === 'HEAD' ? 'HEAD' : 'GET';
  return fetch(base + site + u.search, {"""

new = """  var headers = new Headers();
  /* Send Range (a safe header) so audio and video can seek. Do not send
     If-Range or If-None-Match: they are not safe headers, so the browser
     would first send an OPTIONS preflight, GitHub Pages answers 405, and the
     fetch would fail and drop back to the R2 bucket. */
  var range = request.headers.get('range');
  if (range) headers.set('Range', range);
  var method = request.method === 'HEAD' ? 'HEAD' : 'GET';
  return fetch(base + site + u.search, {"""

count = text.count(old)
assert count == 1, f"expected 1 match, found {count}"
path.write_text(text.replace(old, new, 1), encoding="utf-8")
print("patched ad-blocker-service-worker.js")
