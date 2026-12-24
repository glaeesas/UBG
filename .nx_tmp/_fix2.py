import os
n = 0
for root, dirs, files in os.walk("."):
    if ".git" in root:
        continue
    for fn in files:
        if not fn.endswith((".html", ".js", ".json", ".css")):
            continue
        p = os.path.join(root, fn)
        t = open(p, encoding="utf-8", errors="ignore").read()
        if "lessons/_sync/" in t:
            n += t.count("lessons/_sync/")
            open(p, "w", encoding="utf-8").write(t.replace("lessons/_sync/", "lessons/_records/"))
print("fixed", n)
