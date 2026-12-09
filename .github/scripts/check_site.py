"""Weekly site check: the CNAME domain serves the site over HTTPS, and every link and image in index.html loads.
Writes report.md and exits 1 when something is broken."""
import re, sys, urllib.request, urllib.error, concurrent.futures as cf

UA = {'User-Agent': 'Mozilla/5.0 (site-health-check)'}
# These sites refuse or rate-limit robots, so a failure there says nothing about the link.
SKIP = ('facebook.com', 'instagram.com', 'wa.me', 'fonts.googleapis.com', 'fonts.gstatic.com')

def status(url):
    for method in ('HEAD', 'GET'):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA, method=method), timeout=30) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if method == 'GET' or e.code not in (403, 405, 501): return e.code
        except Exception as e:
            if method == 'GET': return type(e).__name__
    return 'error'

domain = open('CNAME').read().strip()
site = f'https://{domain}/'
page = open('index.html', encoding='utf8').read()
urls = sorted({u for u in re.findall(r'''["'](img/[^"'$]+|https?://[^"'$\s]+)["']''', page)
               if not any(s in u for s in SKIP)})
urls = [site] + [u if u.startswith('http') else site + u for u in urls]

with cf.ThreadPoolExecutor(8) as ex:
    results = list(zip(urls, ex.map(status, urls)))
broken = [(u, s) for u, s in results if s != 200]

lines = [f'Checked {len(results)} URLs for {site}', '']
lines += [f'- BROKEN {s}: {u}' for u, s in broken] or ['All good.']
open('report.md', 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
sys.exit(1 if broken else 0)
