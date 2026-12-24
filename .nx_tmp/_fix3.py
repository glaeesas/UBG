import re, json, zlib, base64
s = "".join(open(".nx_tmp/x.b64", encoding="utf-8").read().split())
raw = zlib.decompress(base64.b64decode(s + "=" * (-len(s) % 4)))
data = json.loads(raw.decode())
t = open("404.html", encoding="utf-8").read()
m = re.search(r"var PAGES = (\{.*?\});", t)
pages = json.loads(m.group(1))
before = len(pages)
pages.update(data)
line = "var PAGES = " + json.dumps(pages, separators=(",", ":"), ensure_ascii=False, sort_keys=True) + ";"
t = t[:m.start()] + line + t[m.end():]
open("404.html", "w", encoding="utf-8").write(t)
s2 = open("study-helper.js", encoding="utf-8").read()
m2 = re.search(r"var LEGACY_SCRIPT_PATHS = \{(.*?)\n\};", s2, re.S)
body = m2.group(1)
have = set(re.findall(r"'([^']+)':", body))
add = "".join(",\n  '%s': '%s'" % (k, v) for k, v in sorted(data.items()) if k not in have)
m2new = "var LEGACY_SCRIPT_PATHS = {" + body + add + "\n};"
s2 = s2[:m2.start()] + m2new + s2[m2.end():]
open("study-helper.js", "w", encoding="utf-8").write(s2)
print("pages", before, "->", len(pages), "sw entries", len(have) + len(data) - len(have & set(data)))
