def sub(p, old, new):
    t = open(p, encoding="utf-8").read()
    assert t.count(old) == 1, (p, old[:50])
    open(p, "w", encoding="utf-8").write(t.replace(old, new))

sub("study-tools/emoji-replacer.js", r"/JS\/emoji-icon-replacer\.js.*$/", r"/study-tools\/emoji-replacer\.js.*$/")
sub("study-helper.js",
    "    if (folder === '_media') return '/Games/_dl' + tail;\n",
    "    if (folder === '_media') return '/Games/_dl' + tail;\n    if (folder === 'book-covers') return '/Games/_covers' + tail.replace(/^\\/photos(?=\\/|$)/, '/actual');\n")
sub("study-helper.js",
    "SITE_BASE + '/lessons/book-covers' + tail + old.search",
    "SITE_BASE + '/lessons/book-covers' + tail.replace(/^\\/actual(?=\\/|$)/, '/photos') + old.search")
sub("404.html",
    "go(base + '/lessons/book-covers' + tail);",
    "go(base + '/lessons/book-covers' + tail.replace(/^\\/actual(?=\\/|$)/, '/photos'));")
print("patched")
