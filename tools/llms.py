"""importants-app.com /llms.txt (판 카드 #617 13번, 2026-12-03).
AI 답변 도구가 사이트를 한 장으로 읽게 앱·도구·날짜·글 목록을 제목과 검색 설명으로 적는다.
사이트맵에 든 페이지만 쓴다(넘김·noindex 제외). 문장은 각 페이지의 <title>·description 그대로.
쓰기: python tools/llms.py <dist 폴더>   (sitemap.py 다음에)
"""
import html, os, re, sys

BASE = "https://importants-app.com"
dist = sys.argv[1]
urls = re.findall(r"<loc>([^<]+)</loc>", open(os.path.join(dist, "sitemap.xml"), encoding="utf-8").read())


def meta(url):
    p = url[len(BASE):].strip("/")
    f = os.path.join(dist, p, "index.html") if p else os.path.join(dist, "index.html")
    h = open(f, encoding="utf-8", errors="ignore").read()
    t = re.search(r"<title>([^<]*)</title>", h)
    d = re.search(r'<meta name="description" content="([^"]*)"', h)
    t = html.unescape(t.group(1)) if t else p
    t = re.sub(r"\s*\|\s*Importants Studio$", "", t)
    return t, html.unescape(d.group(1)) if d else ""


SVC = [k for k, v in __import__("json").load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "services.json"))).items() if not k.startswith("_") and v.get("live")]  # 웹 서비스(판 카드 #711)
groups = {"앱": [], "웹 서비스": [], "무료 웹 도구": [], "날짜·공휴일": [], "생활 정보 글": []}
for u in urls:
    p = u[len(BASE):]
    if p == "/" or re.match(r"^/(en|ja|zh-hans|zh-hant)/", p):
        continue  # 첫 화면은 맨 위 요약으로, 다른 언어 페이지는 한국어 페이지의 hreflang 으로 이어진다
    g = "웹 서비스" if p.strip("/") in SVC else "무료 웹 도구" if p.startswith("/tools/") else "날짜·공휴일" if p.startswith("/days/") else "생활 정보 글" if p.startswith("/blog/") else "앱"
    groups[g].append((p, *meta(u)))

home_t, home_d = meta(BASE + "/")
out = [f"# Importants Studio", "", f"> {home_d}", "",
       "아이폰 앱 소개, 웹 서비스 소개, 설치 없이 쓰는 무료 웹 도구, 공휴일·명절·손없는날 날짜 페이지, 생활 정보 글이 있다. 모든 페이지는 한국어다.", ""]
for g, rows in groups.items():
    if not rows:
        continue
    out += [f"## {g}", ""]
    for p, t, d in sorted(rows, key=lambda r: (r[0].count("/"), r[0])):
        out.append(f"- [{t}]({BASE}{p})" + (f": {d}" if d else ""))
    out.append("")
open(os.path.join(dist, "llms.txt"), "w", encoding="utf-8").write("\n".join(out))
print("llms.txt", sum(len(r) for r in groups.values()), "pages")
