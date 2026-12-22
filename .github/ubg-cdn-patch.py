#!/usr/bin/env python3
"""Patch the main UBG site so game and chat files come from the two GLAXYIAS repos."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def replace_once(text, old, new, label):
    count = text.count(old)
    assert count == 1, f"{label}: expected 1 match, found {count}"
    return text.replace(old, new, 1)


sw_path = ROOT / "ad-blocker-service-worker.js"
sw = sw_path.read_text(encoding="utf-8")

old_header = """ * Game files live in the nullx-games R2 bucket under the old Games/ keys. The public game
 * path is now /g/. Requests for /g/ are answered from the bucket (mapped to the old Games/
 * keys) or from the GitHub Pages copy, so a game keeps its saves (localStorage belongs to
 * this site) and the close guard / terms gate below. Old /Games/ links redirect to /g/.
 */"""
new_header = """ * Game files live in the GLAXYIAS/nullx-games repo and chat files live in the GLAXYIAS/nullx-chat
 * repo. Both are served by GitHub Pages, and this worker pulls them from there. The public
 * /g/ and /chat/ paths stay on this site, so games and chat keep their saves and sign-in
 * (localStorage belongs to this site) and the close guard / terms gate below still work.
 * The R2 bucket is only a backup copy for files that are not in the games repo.
 * Old /Games/ links redirect to /g/.
 */"""
sw = replace_once(sw, old_header, new_header, "sw header")

old_consts = """var GAMES_BUCKET = 'https://pub-73e000427ec547d69dd99e78cd74442e.r2.dev';
var GAMES_FROM_BUCKET = true;"""
new_consts = """var GAMES_BUCKET = 'https://pub-73e000427ec547d69dd99e78cd74442e.r2.dev';
var GAMES_FROM_BUCKET = true;
var GAMES_CDN_BASE = 'https://glaxyias.github.io/nullx-games';
var CHAT_CDN_BASE = 'https://glaxyias.github.io/nullx-chat';"""
sw = replace_once(sw, old_consts, new_consts, "sw constants")

old_isgame = """function isGameUrl(url) {
  try {
    var u = new URL(url);
    if (u.origin !== self.location.origin) return false;
    var p = sitePath(u.pathname);
    if (p.indexOf('/g/') !== 0) return false;
    if (p.indexOf('/g/_sync/') === 0) return false;
    return true;
  } catch (e) {
    return false;
  }
}"""
new_isgame = old_isgame + """

function isChatUrl(url) {
  try {
    var u = new URL(url);
    if (u.origin !== self.location.origin) return false;
    var p = sitePath(u.pathname);
    if (p !== '/chat' && p.indexOf('/chat/') !== 0) return false;
    /* These two tiny files stay in this repo. Browsers load a push worker
       script directly, so it must exist on this address. They load the real
       worker from the chat repo. */
    if (p === '/chat/push-notification-worker.js' || p === '/chat/sw.js') return false;
    return true;
  } catch (e) {
    return false;
  }
}"""
sw = replace_once(sw, old_isgame, new_isgame, "sw isGameUrl")

old_local = """function localFirst(request) {
  /* Game pages are 32 KB and change with every deploy. A navigation asks the
   * network for the current page instead of replaying a ten-minute-old copy,
   * so a fix shows up on the first reload; other files keep their cache. */
  var options;
  if (request.mode === 'navigate') options = { cache: 'no-store' };
  return fetch(request, options).then(function (response) {
    if (response.ok || response.status === 304) return response;
    if (response.status >= 300 && response.status < 400) return response;
    /* A missing file or a temporary GitHub Pages error still comes from the bucket. */
    return bucketFetch(request);
  });
}"""
new_local = old_local + """

/* Pull a file from a GitHub Pages repo (a CDN address) for a /UBG/ path.
 * The browser keeps its /UBG/ address, so site sign-in, saves and scripts work. */
function siteCdnFetch(request, base) {
  var u = new URL(request.url);
  var site = sitePath(u.pathname);
  var headers = new Headers();
  var range = request.headers.get('range');
  if (range) headers.set('Range', range);
  var ifRange = request.headers.get('if-range');
  if (ifRange) headers.set('If-Range', ifRange);
  var etag = request.headers.get('if-none-match');
  if (etag) headers.set('If-None-Match', etag);
  var method = request.method === 'HEAD' ? 'HEAD' : 'GET';
  return fetch(base + site + u.search, {
    method: method,
    headers: headers,
    mode: 'cors',
    credentials: 'omit',
    redirect: 'follow'
  }).then(function (response) {
    /* GitHub Pages redirects a folder link to add the slash. Keep that slash
       on our own address too, so the page's relative links stay correct. */
    if (response.ok && !looksLikeFile(site) && site.charAt(site.length - 1) !== '/') {
      var finalPath = '';
      try { finalPath = new URL(response.url).pathname; } catch (e) {}
      if (finalPath.charAt(finalPath.length - 1) === '/') {
        return Response.redirect(u.origin + SITE_BASE + site + '/' + u.search, 301);
      }
    }
    return response;
  });
}

function gamesCdnFirst(request) {
  return siteCdnFetch(request, GAMES_CDN_BASE).then(function (response) {
    if (response.ok || response.status === 304) return withSiteCache(response);
    if (response.status >= 300 && response.status < 400) return response;
    return bucketFetch(request);
  }).catch(function () {
    return bucketFetch(request);
  });
}

function chatCdnFirst(request) {
  return siteCdnFetch(request, CHAT_CDN_BASE).then(function (response) {
    if (response.ok || response.status === 304) return withSiteCache(response);
    if (response.status >= 300 && response.status < 400) return response;
    return fetch(request);
  }).catch(function () {
    return fetch(request);
  });
}"""
sw = replace_once(sw, old_local, new_local, "sw localFirst")

old_game_resp = """  if (isBucketAsset(new URL(request.url).pathname)) return bucketFetch(request);
  return localFirst(request);
}"""
new_game_resp = """  if (isBucketAsset(new URL(request.url).pathname)) return bucketFetch(request);
  return gamesCdnFirst(request);
}"""
sw = replace_once(sw, old_game_resp, new_game_resp, "sw gameResponse")

old_fetch = """  if (request.method === 'GET' || request.method === 'HEAD') {
    var legacySync = legacySyncRedirect(request);
    if (legacySync) {
      event.respondWith(Response.redirect(legacySync, 301));
      return;
    }
  }"""
new_fetch = old_fetch + """
  if ((request.method === 'GET' || request.method === 'HEAD') && isChatUrl(request.url)) {
    event.respondWith(chatCdnFirst(request));
    return;
  }"""
sw = replace_once(sw, old_fetch, new_fetch, "sw fetch chat")

sw_path.write_text(sw, encoding="utf-8")

p404 = ROOT / "404.html"
html = p404.read_text(encoding="utf-8")
old_404_end = """      location.replace(base + '/g/' + h + tail + q);
    }).catch(function () { location.replace(base + '/' + q); });
  }
})();
</script>"""
new_404_end = """      location.replace(base + '/g/' + h + tail + q);
    }).catch(function () { location.replace(base + '/' + q); });
  }
  /* Game and chat files come from GitHub Pages repos. A direct link in a fresh
     browser hits this 404 page before the service worker is ready; start the
     worker, then reload so it can pull the file from the repo. */
  if ((p.indexOf('/g/') === 0 || p.indexOf('/chat/') === 0) && 'serviceWorker' in navigator) {
    try {
      if (!sessionStorage.getItem('nx_cdn_reload')) {
        sessionStorage.setItem('nx_cdn_reload', '1');
        navigator.serviceWorker.ready.then(function () {
          if (navigator.serviceWorker.controller) { location.reload(); return; }
          navigator.serviceWorker.addEventListener('controllerchange', function () { location.reload(); }, { once: true });
          setTimeout(function () { location.reload(); }, 1500);
        }).catch(function () {});
        return;
      }
    } catch (e) {}
  }
})();
</script>"""
html = replace_once(html, old_404_end, new_404_end, "404 script")
p404.write_text(html, encoding="utf-8")
print("patched ad-blocker-service-worker.js and 404.html")
