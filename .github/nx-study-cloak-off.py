#!/usr/bin/env python3
"""Hide the study overlay on the home page for now.

The home page shows the full-screen study overlay for two seconds on every
load. Keep it hidden until it is wanted again. To turn it back on, remove the
style block in the head and the hidden class and inline style on
#educational-cloak.
"""
from pathlib import Path

path = Path("index.html")
text = path.read_text(encoding="utf-8")

if "nx-study-cloak-off" in text:
    print("study overlay is already hidden for now")
    raise SystemExit(0)

style_anchor = '  <link rel="stylesheet" href="CSS/membership-benefits.css?v=20261217members1">\n'
style_block = style_anchor + '''
  <!-- Study overlay is hidden for now. Remove this style and the hidden class on #educational-cloak to turn it back on. -->
  <style id="nx-study-cloak-off">
    #educational-cloak { display: none !important; }
  </style>
'''
assert text.count(style_anchor) == 1, f"style anchor count: {text.count(style_anchor)}"
text = text.replace(style_anchor, style_block, 1)

old_div = '  <div id="educational-cloak" role="note" aria-labelledby="academic-title">\n'
new_div = '  <div id="educational-cloak" class="hidden" style="display:none !important" aria-hidden="true" role="note" aria-labelledby="academic-title">\n'
assert text.count(old_div) == 1, f"overlay div count: {text.count(old_div)}"
text = text.replace(old_div, new_div, 1)

path.write_text(text, encoding="utf-8")
print("hid the study overlay for now")
