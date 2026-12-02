"""importants-app.com 사이트맵(판 카드 #617, 2026-12-02).
- 넘김 페이지(Redirecting to …)와 noindex 페이지는 사이트맵에서 뺀다. 넘김 페이지는 _redirects 에 301 로 더한다.
- lastmod: 글의 dateModified(없으면 datePublished)를 쓰고, 없으면 페이지 내용이 바뀐 날(기록 파일에 내용 지문을 둔다).
쓰기: python tools/sitemap.py <dist 폴더> <기록 파일>
"""
import datetime, hashlib, json, os, re, sys

BASE = "https://importants-app.com"
SKIP = ("review/", "c/", "g/", "s/", "game/")
dist, store = sys.argv[1], sys.argv[2]
today = datetime.date.today().isoformat()
try:
    seen = json.load(open(store))
except (OSError, ValueError):
    seen = {}

pages, redirects = [], []
for root, _, files in os.walk(dist):
    if "index.html" not in files:
        continue
    rel = os.path.relpath(root, dist).replace(os.sep, "/")
    path = "/" if rel == "." else f"/{rel}/"
    if path[1:].startswith(SKIP):
        continue
    html = open(os.path.join(root, "index.html"), encoding="utf-8", errors="ignore").read()
    m = re.search(r'<meta http-equiv="refresh" content="0;url=([^"]+)"', html)
    if m:
        redirects.append((path, m.group(1)))
        continue
    if re.search(r'<meta name="robots" content="[^"]*noindex', html):
        continue
    d = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})', html) or re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', html)
    # 빌드마다 바뀌는 조각(묶음 파일 이름)은 빼고 지문을 만든다
    body = re.sub(r'/_astro/[\w.-]+|\?v=\w+', "", html)
    h = hashlib.sha1(body.encode()).hexdigest()[:16]
    old = seen.get(path)
    if not old or old["h"] != h:
        seen[path] = {"h": h, "d": today}
    lastmod = d.group(1) if d else seen[path]["d"]
    pages.append((path, lastmod))

pages.sort()
with open(os.path.join(dist, "sitemap.xml"), "w") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    f.writelines(f"<url><loc>{BASE}{p}</loc><lastmod>{d}</lastmod></url>\n" for p, d in pages)
    f.write("</urlset>\n")
if redirects:
    with open(os.path.join(dist, "_redirects"), "a") as f:
        for src, dst in sorted(redirects):
            f.write(f"{src} {dst} 301\n{src.rstrip('/')} {dst} 301\n")
json.dump(seen, open(store, "w"), ensure_ascii=False, indent=0, sort_keys=True)
print(f"pages: {len(pages)}  redirects(301): {len(redirects)}")
