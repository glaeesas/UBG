#!/usr/bin/env python3
"""One-time fix (run by workflow nx-keep2.yml):
Rebuild study-tools/progress-keeper.js with the Unity /idbfs save rescue and
bump the helper version 20261224keep1 -> 20261224keep2.
"""
import base64
import glob
import json
import os
import re
import time
import urllib.request
import zlib

OLD_SW_URL = ('https://raw.githubusercontent.com/glaeesas/UBG/'
              'dc90da144d28631f7a8513a766df8be827821f82/ad-blocker-service-worker.js')


def fetch(url, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'nullx-site-fix'})
            with urllib.request.urlopen(req, timeout=90) as res:
                return res.read()
        except Exception as err:  # noqa: BLE001
            last = err
            time.sleep(1 + i)
    raise RuntimeError('download failed: %s (%s)' % (url, last))


chunks = sorted(glob.glob('.nx_tmp/k2.z.b64.p*'))
assert chunks, 'template chunks missing'
b64 = ''.join(open(p, encoding='ascii').read().strip() for p in chunks)
tpl = zlib.decompress(base64.b64decode(b64 + '=' * (-len(b64) % 4))).decode('utf-8')
assert '__INFO__' in tpl and 'migrateIdbfs' in tpl and 'md5Hex' in tpl and 'EM_FS_' in tpl

helper = open('study-helper.js', encoding='utf-8').read()
match = re.search(r'var LESSON_DIRS\s*=\s*', helper)
assert match, 'LESSON_DIRS not found'
lesson_dirs, _ = json.JSONDecoder().raw_decode(helper[match.end():])
assert len(lesson_dirs) == 891, len(lesson_dirs)

old_sw = fetch(OLD_SW_URL).decode('utf-8')
match = re.search(r'var GAME_SLUGS\s*=\s*', old_sw)
assert match, 'GAME_SLUGS not found'
game_slugs, _ = json.JSONDecoder().raw_decode(old_sw[match.end():])
assert len(game_slugs) == 891, len(game_slugs)

by_name = {}
for code, name in game_slugs.items():
    assert name not in by_name, 'duplicate old game name: %s' % name
    by_name[name] = code
info = {}
for slug, name in lesson_dirs.items():
    assert name in by_name, 'no old code for game name: %s' % name
    info[slug] = [by_name[name], name]
assert len(info) == 891, len(info)

js_info = json.dumps(info, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
keeper = tpl.replace('__INFO__', js_info)
assert 'progress-keeper.js' in helper
with open('study-tools/progress-keeper.js', 'w', encoding='utf-8', newline='\n') as fh:
    fh.write(keeper)
print('wrote study-tools/progress-keeper.js', len(keeper), 'bytes')

bumped_files = []
bumped_occ = 0
for dirpath, dirnames, filenames in os.walk('.'):
    dirnames[:] = [d for d in dirnames if d not in ('.git', '.nx_tmp')]
    for fname in filenames:
        path = os.path.join(dirpath, fname)
        if os.path.abspath(path) in (
            os.path.abspath('.github/workflows/nx-keep2.yml'),
            os.path.abspath('study-tools/progress-keeper.js'),
        ):
            continue
        try:
            text = open(path, encoding='utf-8').read()
        except (UnicodeDecodeError, OSError):
            continue
        if '20261224keep1' not in text:
            continue
        count = text.count('20261224keep1')
        with open(path, 'w', encoding='utf-8', newline='') as fh:
            fh.write(text.replace('20261224keep1', '20261224keep2'))
        bumped_files.append(path)
        bumped_occ += count
print('bumped version in', bumped_files, '(', bumped_occ, 'places )')
assert len(bumped_files) >= 6 and bumped_occ >= 14, (bumped_files, bumped_occ)
for needed in ('study-helper.js', 'study-tools/site-helper.js', '404.html'):
    text = open(needed, encoding='utf-8').read()
    assert '20261224keep2' in text and '20261224keep1' not in text, needed
assert 'progress-keeper.js?v=20261224keep2' in open('study-helper.js', encoding='utf-8').read()
print('ALL MAIN REPO UPDATES DONE')
