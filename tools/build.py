#!/usr/bin/env python3
"""apps.importants-studio.com — 앱마다 성격에 맞춘 다른 레이아웃.
- 뽑기 한입: 놀이형(직접 돌리는 돌림판, 게임 이름 띠, 벤토 카드)
- 퀴즈 한입: 여정형(직접 푸는 문제, 스크롤 따라 그려지는 지도 길)
- 오피스킷: 도구형(줄어드는 용량 숫자·막대, 도구 12가지 벤토)
- 맺음: 에디토리얼형(명조, 여백, 시기별 타임라인, 움직임 최소)
문구: tools/marketing.json·site_copy.json(로컬 LLM 생성), 데모 데이터는 각 앱 원본(quiz_demo·lucky_games·office_tools).
실행: python3 tools/build.py → docs/"""
import json, time, os, html, shutil, urllib.request, datetime
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
# 2026-11-19 importants-app.com 으로 이사. TARGET=new(기본) → dist-app/(Cloudflare Pages importants-app),
# TARGET=old → docs/(GitHub Pages apps.importants-studio.com, 검색 제외 noindex — 로아리 앱이 /loary/config.json 을 읽으므로 계속 띄움)
TARGET = os.environ.get("TARGET", "new")
OLD = TARGET == "old"
BASE = "https://apps.importants-studio.com" if OLD else "https://importants-app.com"; MAIL = "contact@importants-studio.com"
L = lambda f: json.load(open(f"tools/{f}"))
C, M, APPS = L("site_copy.json"), L("marketing.json"), L("apps.json")
SEO, VERIFY = L("seo.json"), L("verify.json")  # 검색 노출: 앱스토어 이름·키워드·설명(로컬 LLM), 검색엔진 소유 확인 코드
QUIZ, GAMES, TOOLS = L("quiz_demo.json"), L("lucky_games.json"), L("office_tools.json")
OUT = "docs" if OLD else "dist-app"; shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
e = lambda s: html.escape(str(s or ""), quote=True)
br = lambda s: "<br>".join(e(x.strip()) for x in (s or "").split("/"))
YEAR = datetime.date.today().year

# 저장소 위 폴더(new-auto-planning). 브랜치마다 따로 만든 작업 폴더(git worktree)에서 돌려도 main-site 를 찾게 git 공용 폴더 기준(2026-11-23, 판 카드 #153)
try:
    import subprocess as _sp
    ROOT = os.path.dirname(os.path.dirname(_sp.check_output(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True).strip()))
except Exception:
    ROOT = ".."

def save(src, dst, width, fmt="WEBP"):
    im = Image.open(src); im = im.convert("RGBA" if fmt == "PNG" else "RGB")
    if im.width > width: im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    (im.save(dst, fmt, quality=88, method=6) if fmt == "WEBP" else im.save(dst, fmt)); return os.path.basename(dst)

# Google Play(판 카드 #740): 판 apps.json 의 '<앱>-android' 항목 play 패키지. Play 공개 페이지가 열릴 때(=프로덕션 출시)만 버튼을 보인다.
# 미리보기: PLAY_FORCE=all 또는 PLAY_FORCE=floorlog,reckoner
def _play_map():
    try: B = json.load(open(os.path.expanduser("~/blog-automation/scripts/apps.json")))
    except Exception: return {}
    B = B if isinstance(B, list) else B.get("apps", B)
    B = B if isinstance(B, list) else list(B.values())
    return {b.get("of"): b["play"] for b in B if b.get("play") and b.get("of")}
PLAY_PKG, PLAY_FORCE = _play_map(), set(filter(None, os.environ.get("PLAY_FORCE", "").split(",")))
def play_url(slug):
    pkg = PLAY_PKG.get(slug) or PLAY_PKG.get({"fairlypaid": "fairly-paid"}.get(slug, ""))
    if not pkg: return ""
    u = f"https://play.google.com/store/apps/details?id={pkg}"
    if "all" in PLAY_FORCE or slug in PLAY_FORCE: return u
    try:
        urllib.request.urlopen(urllib.request.Request(u + "&hl=ko", headers={"User-Agent": "Mozilla/5.0"}), timeout=20); return u
    except Exception: return ""

STORE_LK = {}   # 스토어 버전·고친 날·개발자 페이지(판 카드 #617 11번) — 아래 아이콘 받는 조회에서 같이 적는다. 별점은 화면에 안 보여서 넣지 않는다(#100)

apps = []
for a in APPS:
    d = os.path.join(OUT, a["slug"]); os.makedirs(d)
    if a["released"]:
        for _t in range(8):  # 출시 직후엔 조회가 들쭉날쭉해서 다시 시도
            _res = json.load(urllib.request.urlopen(f"https://itunes.apple.com/lookup?id={a['id']}&country=kr&_={_t}"))["results"]
            if _res: break
            time.sleep(3)
        r = _res[0]
        tmp = os.path.join(d, "_i")
        with urllib.request.urlopen(r["artworkUrl512"].replace("512x512bb", "1024x1024bb"), timeout=60) as f: open(tmp, "wb").write(f.read())
        save(tmp, f"{d}/icon.png", 512, "PNG"); os.remove(tmp); store = r["trackViewUrl"].split("?")[0]; STORE_LK[str(a["id"])] = {"version": r.get("version"), "date": (r.get("currentVersionReleaseDate") or "")[:10], "dev": (r.get("artistViewUrl") or "").split("?")[0]}; rating = (r.get("averageUserRating"), r.get("userRatingCount", 0))
    else:
        save(a["icon"], f"{d}/icon.png", 512, "PNG"); store = f"https://apps.apple.com/kr/app/id{a['id']}"; rating = (None, 0)
    m = M[a["slug"]]
    need = set(x["screen"] for x in m["scenes"]) | set(a["hero"]) | set(a.get("extra_shots", []))
    shots = {s: save(os.path.join(a["raw_dir"], s + ".png"), f"{d}/{s}.webp", 1600 if Image.open(os.path.join(a["raw_dir"], s + ".png")).width > Image.open(os.path.join(a["raw_dir"], s + ".png")).height else 900) for s in need}
    mood = save(f"raw/ai/{a['slug']}.png", f"{d}/mood.webp", 1600) if os.path.exists(f"raw/ai/{a['slug']}.png") else ""  # AI 분위기 이미지(tools/gen_images.py)
    apps.append({**a, "play": play_url(a["slug"]) if a["released"] else "", "m": m, "store": store, "shots": shots, "mood": mood, "rating": rating, "seo": SEO[a["slug"]]})
A = {a["slug"]: a for a in apps}
SAME_AS = [x for x in (next((v["dev"] for v in STORE_LK.values() if v["dev"]), ""), "https://x.com/importants_kr") if x]
# 다국어(2026-11-28, 판 카드 #495): 다른 언어 페이지는 /<언어>/<앱>/, 문구는 tools/marketing_<언어>.json(세션이 번역, 사장님 확인).
# 앱이 지원하는 언어를 모두 낸다. 번역이 있는 앱만 위쪽 메뉴 오른쪽·맨 아래에 언어 고르기를 둔다(떠 있는 버튼은 두지 않음 — 레퍼런스 21곳 중 0곳).
LANG_ORDER = ["ko", "en", "ja", "zh-hans", "zh-hant"]
MT = {l: L(f"marketing_{l}.json") for l in LANG_ORDER[1:]}; MJ = MT["ja"]
UI = {"ko": C, **{l: MT[l]["_ui"] for l in MT}}
LANGS = {"ko": "한국어", **{l: MT[l]["_ui"]["LANG"] for l in MT}}
LHL = {"ko": "ko", "en": "en", "ja": "ja", "zh-hans": "zh-Hans", "zh-hant": "zh-Hant"}            # hreflang·html lang
CC = {"ko": "kr", "en": "us", "ja": "jp", "zh-hans": "sg", "zh-hant": "tw"}   # 간체: 중국 본토 스토어엔 안 냄(ICP) → 싱가포르                   # 앱스토어 나라
LOCALE = {"ko": "ko_KR", "en": "en_US", "ja": "ja_JP", "zh-hans": "zh_CN", "zh-hant": "zh_TW"}
CUR = {"ko": "KRW", "en": "USD", "ja": "JPY", "zh-hans": "SGD", "zh-hant": "TWD"}
ALTS = {} if OLD else {s: {l: (f"/{s}/" if l == "ko" else f"/{l}/{s}/") for l in LANG_ORDER if l == "ko" or s in MT[l]} for s in A if any(s in MT[l] for l in MT)}

from PIL import ImageDraw, ImageFont
FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
FONT_JA = ("/System/Library/Fonts/ヒラギノ角ゴシック W7.ttc", "/System/Library/Fonts/ヒラギノ角ゴシック W5.ttc")   # 일본어 공유 그림(맥 기본 글꼴)
OG_FONT = {"ja": FONT_JA, "zh-hans": (("/System/Library/Fonts/STHeiti Medium.ttc", 1), ("/System/Library/Fonts/STHeiti Light.ttc", 1)), "zh-hant": ("/System/Library/Fonts/STHeiti Medium.ttc", "/System/Library/Fonts/STHeiti Light.ttc"), "en": None}   # 번체는 Heiti TC(0번)
def _font(spec, size):   # 글꼴 파일 또는 (파일, 그 안 번호) — 헤이티는 0번 번체·1번 간체
    path, idx = spec if isinstance(spec, tuple) else (spec, 0); return ImageFont.truetype(path, size, index=idx)
def og_image(dst, bg, fg, ac, icons, name, sub, shot=None, font=None):
    """공유·검색 미리보기 1200x630: 아이콘·앱 이름·앱스토어 부제 + 화면 한 장"""
    W, H = 1200, 630; im = Image.new("RGB", (W, H), bg); dr = ImageDraw.Draw(im)
    x = 80
    for k, ic in enumerate(icons):
        i = Image.open(ic).convert("RGBA").resize((132, 132) if len(icons) == 1 else (96, 96)); mk = Image.new("L", i.size, 0)
        ImageDraw.Draw(mk).rounded_rectangle((0, 0, *i.size), radius=int(i.size[0] * .23), fill=255); im.paste(i, (x + k * 112, 120), mk)
    f1 = ImageFont.truetype(FONT, 74 if len(name) < 10 else 60, index=6) if not font else _font(font[0], 74 if len(name) < 10 else 60); f2 = ImageFont.truetype(FONT, 34, index=4) if not font else _font(font[1], 34)
    dr.text((80, 300), name, font=f1, fill=fg)
    y = 400
    lines, cur, maxw = [], "", (560 if shot else 1040)
    for w in sub.split():
        t = (cur + " " + w).strip()
        if dr.textlength(t, font=f2) > maxw and cur: lines.append(cur); cur = w
        else: cur = t
    lines.append(cur)
    for line in lines[:2]: dr.text((80, y), line, font=f2, fill=ac); y += 48
    if shot:
        ph = Image.open(shot).convert("RGB"); pw = 300; phh = int(ph.height * pw / ph.width); ph = ph.resize((pw, phh))
        fr = Image.new("RGB", (pw + 24, phh + 24), "#0b0b0d"); mk = Image.new("L", fr.size, 0); ImageDraw.Draw(mk).rounded_rectangle((0, 0, *fr.size), radius=54, fill=255)
        im2 = Image.new("L", ph.size, 0); ImageDraw.Draw(im2).rounded_rectangle((0, 0, *ph.size), radius=44, fill=255); fr.paste(ph, (12, 12), im2)
        im.paste(fr, (W - pw - 120, 70), mk)
    im.save(dst, "PNG", optimize=True)

def phone(src, alt="", cls="", style=""): return f'<div class="phone {cls}" style="{style}"><img src="{src}" alt="{e(alt)}" loading="lazy"></div>'
def land(src, alt="", cls=""): return f'<div class="phone land {cls}"><img src="{src}" alt="{e(alt)}" loading="lazy"></div>'
def store_btn(a, cls="main", lang="ko"):
    cc = CC[lang]; href = a["store"] if lang == "ko" else f"https://apps.apple.com/{cc}/app/id{a['id']}"
    # 받기 버튼: 우리 버튼(앱 색·글꼴) + 스토어 로고 한 개(판 카드 #740, 대표님: 공식 배지는 폰트·디자인이 깨짐 → 우리 디자인에 맞게). Play 는 Play 에 공개된 앱만
    ap = f'<a class="btn {cls} storebtn" data-id="{a["id"]}" data-slug="{a["slug"]}" data-cc="{cc}" href="{e(href)}"><i class="si ap"></i>{e(UI[lang]["BTN_STORE"])}</a>'
    gp = f'<a class="btn {cls} storebtn sbg" data-slug="{a["slug"]}" data-st="google" data-play="{e(a["play"])}" href="{e(a["play"])}"><i class="si gp"></i>{e(UI[lang]["BTN_PLAY"])}</a>' if a.get("play") else ""
    return f'<span class="stores">{ap}{gp}</span>' if a["released"] else f'<span class="btn soon">{e(UI[lang]["SOON"])}</span>'

BASE_CSS = """*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;-webkit-font-smoothing:antialiased;word-break:keep-all;overflow-x:hidden}
a{color:inherit;text-decoration:none}img{display:block;max-width:100%}.in{max-width:1200px;margin:0 auto;padding:0 clamp(20px,5vw,56px)}
nav{position:sticky;top:0;z-index:30;backdrop-filter:saturate(180%) blur(18px);-webkit-backdrop-filter:saturate(180%) blur(18px)}
.brand{display:inline-flex;align-items:center;gap:9px}.brand img{width:24px;height:24px;border-radius:6px}nav .in{display:flex;align-items:center;justify-content:space-between;height:62px}nav b{font-size:17px;letter-spacing:-.02em}nav .links{display:flex;gap:24px;font-size:15px;opacity:.75}
.phone{position:relative;width:var(--w,280px);height:auto!important;align-self:flex-start;justify-self:center;aspect-ratio:1320/2868;border-radius:calc(var(--w,280px)*.16);background:#0b0b0d;padding:calc(var(--w,280px)*.034);box-shadow:0 30px 80px rgba(17,24,39,.22),0 8px 20px rgba(17,24,39,.10);flex:none}
.phone img{width:100%;height:100%;object-fit:cover;border-radius:calc(var(--w,280px)*.13)}.phone.land{aspect-ratio:2868/1320;border-radius:calc(var(--w,280px)*.075);padding:calc(var(--w,280px)*.016)}.phone.land img{border-radius:calc(var(--w,280px)*.06)}.phone:before{content:"";position:absolute;inset:0;border-radius:inherit;box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.14);pointer-events:none}.photo{max-width:1088px;width:calc(100% - 2*clamp(20px,5vw,56px));margin:0 auto clamp(64px,8vw,110px);border-radius:clamp(24px,3vw,40px);overflow:hidden;aspect-ratio:21/9}.photo img{width:100%;height:100%;object-fit:cover}@media(max-width:700px){.photo{aspect-ratio:4/3}}.kw{display:flex;flex-wrap:wrap;gap:8px;padding-top:28px;padding-bottom:8px}.kw span{font-size:13px;padding:6px 12px;border-radius:999px;border:1px solid currentColor;opacity:.45}.fx{position:absolute;z-index:3;font-weight:800;font-size:15px;line-height:1;padding:10px 15px;border-radius:999px;background:#fff;color:#1b1b1b;box-shadow:0 8px 22px rgba(0,0,0,.12);white-space:nowrap;animation:fxbob 4.6s ease-in-out infinite}@keyframes fxbob{0%,100%{transform:translateY(0) rotate(-2deg)}50%{transform:translateY(-12px) rotate(2deg)}}@keyframes fxpop{0%{opacity:0;transform:scale(.4)}70%{transform:scale(1.08)}100%{opacity:1;transform:none}}@media(max-width:640px){.fx{font-size:12px;padding:8px 11px}.hstats{display:grid!important;grid-template-columns:repeat(3,1fr);gap:12px!important}.hstats b{font-size:16px!important}.hstats span{font-size:12px!important}}.fade{-webkit-mask-image:linear-gradient(#000 70%,transparent);mask-image:linear-gradient(#000 70%,transparent)}
.stores{display:inline-flex;flex-wrap:wrap;gap:10px;align-items:center;vertical-align:middle}.stores [hidden]{display:none!important}.stores .btn.sec{box-shadow:none!important;background:var(--sb)!important;color:var(--sf)!important}.stores .btn.sec.edge{box-shadow:inset 0 0 0 1px rgba(255,255,255,.28)!important}.si{display:inline-block;width:18px;height:18px;margin-right:9px;flex:none;background:currentColor;margin-top:-2px}.si.ap{-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701'/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701'/%3E%3C/svg%3E") center/contain no-repeat}.si.gp{width:16px;height:16px;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M22.018 13.298l-3.919 2.218-3.515-3.493 3.543-3.521 3.891 2.202a1.49 1.49 0 0 1 0 2.594zM1.337.924a1.486 1.486 0 0 0-.112.568v21.017c0 .217.045.419.124.6l11.155-11.087L1.337.924zm12.207 10.065l3.258-3.238L3.45.195a1.466 1.466 0 0 0-.946-.179l11.04 10.973zm0 2.067l-11 10.933c.298.036.612-.016.906-.183l13.324-7.54-3.23-3.21z'/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M22.018 13.298l-3.919 2.218-3.515-3.493 3.543-3.521 3.891 2.202a1.49 1.49 0 0 1 0 2.594zM1.337.924a1.486 1.486 0 0 0-.112.568v21.017c0 .217.045.419.124.6l11.155-11.087L1.337.924zm12.207 10.065l3.258-3.238L3.45.195a1.466 1.466 0 0 0-.946-.179l11.04 10.973zm0 2.067l-11 10.933c.298.036.612-.016.906-.183l13.324-7.54-3.23-3.21z'/%3E%3C/svg%3E") center/contain no-repeat}.btn{display:inline-flex;align-items:center;justify-content:center;height:56px;padding:0 26px;border-radius:16px;font-weight:700;font-size:17px;transition:transform .15s;cursor:pointer;border:0;font-family:inherit}.btn:active{transform:scale(.96)}
.btn.soon{background:rgba(0,0,0,.07);color:#6b7684;cursor:default}
footer{padding:44px 0 60px;font-size:14px}footer .in{display:flex;gap:20px;flex-wrap:wrap;justify-content:space-between;align-items:center}footer .in>span,footer .links{opacity:.6}footer .links{display:flex;gap:18px}.fam{position:relative;align-self:flex-start}.fam summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;gap:10px;padding:9px 14px;border:1px solid rgba(127,127,127,.28);border-radius:12px;font-size:14px;font-weight:700;color:inherit;user-select:none}.fam summary::-webkit-details-marker{display:none}.fam summary::after{content:"";width:7px;height:7px;border-right:1.6px solid currentColor;border-bottom:1.6px solid currentColor;transform:translateY(-2px) rotate(45deg);transition:transform .2s}.fam[open] summary::after{transform:translateY(2px) rotate(-135deg)}.fam ul{position:absolute;left:0;bottom:calc(100% + 8px);margin:0;padding:6px;list-style:none;min-width:168px;background:#fff;color:#16181D;border-radius:14px;box-shadow:0 12px 36px -8px rgba(0,0,0,.25),0 0 0 1px rgba(0,0,0,.05);z-index:40}.fam li a{display:flex;justify-content:space-between;gap:16px;padding:10px 12px;border-radius:9px;font-size:14px;font-weight:600;opacity:1}.fam li a:hover{background:#F2F3F5}.fam li.sep{height:1px;margin:6px 8px;background:#ECEBE7}.fam ul{max-height:min(70vh,560px);overflow:auto}.fam li a[aria-current]{font-weight:800}.fam li a[aria-current]::after{content:"";width:6px;height:6px;border-radius:50%;background:currentColor;align-self:center}
.r{opacity:0;transform:translateY(36px);transition:opacity .9s cubic-bezier(.2,.7,.2,1),transform .9s cubic-bezier(.2,.7,.2,1)}.r.on{opacity:1;transform:none}.d1{transition-delay:.12s}.d2{transition-delay:.24s}.d3{transition-delay:.36s}
@media(prefers-reduced-motion:reduce){.r{opacity:1;transform:none;transition:none}*{animation:none!important}}
@media(min-width:641px){footer .fam ul{left:auto;right:0}}@media(max-width:640px){nav .links{display:none}}@media(min-width:1700px){body{zoom:1.15}}@media(min-width:1950px){body{zoom:1.3}}@media(min-width:2250px){body{zoom:1.5}}@media(min-width:2800px){body{zoom:1.75}}"""
REVEAL_JS = "const cu=new IntersectionObserver(es=>es.forEach(x=>{if(!x.isIntersecting)return;cu.unobserve(x.target);const el=x.target,to=+el.dataset.to,t0=performance.now(),f=t=>{const p=Math.min(1,(t-t0)/1300),v=Math.round(to*(1-Math.pow(1-p,3)));el.textContent=v.toLocaleString()+(el.dataset.sf||'');if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)}),{threshold:.5});if(!matchMedia('(prefers-reduced-motion: reduce)').matches)document.querySelectorAll('.hstats b,.stats b').forEach(b=>{const t=b.textContent.trim(),mm=t.match(/^([0-9][0-9,]*)(.*)$/);if(mm){b.dataset.to=mm[1].replace(/,/g,'');b.dataset.sf=mm[2];b.textContent='0'+mm[2];cu.observe(b)}});const o=new IntersectionObserver(es=>es.forEach(x=>{if(x.isIntersecting){x.target.classList.add('on');o.unobserve(x.target)}}),{threshold:.12});document.querySelectorAll('.r').forEach(n=>o.observe(n));"
PRETENDARD = "@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css');"

AN = json.load(open("tools/analytics.json"))
GA_HEAD = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={AN["ga"]}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{AN["ga"]}");</script>' if AN.get("ga") else "")
# 스토어 버튼: 어디서 왔는지(?from=tool-ladder 등, 없으면 apps-site)를 App Store 캠페인 ct로, pt가 있을 때만
STORE_JS = "(()=>{const q=new URLSearchParams(location.search).get('from');if(q)try{sessionStorage.setItem('from',q)}catch(e){};let f=q;try{f=f||sessionStorage.getItem('from')}catch(e){};f=(f||'apps-site').replace(/[^a-z0-9-]/gi,'').slice(0,40);const PT=" + json.dumps(AN.get("pt","")) + ";document.querySelectorAll('.storebtn').forEach(b=>{if(PT&&!b.classList.contains('sbg'))b.href=`https://apps.apple.com/${b.dataset.cc||'kr'}/app/apple-store/id${b.dataset.id}?pt=${PT}&ct=${f}&mt=8`;b.addEventListener('click',()=>{try{window.gtag&&gtag('event','store_click',{app:b.dataset.slug,from:f,store:b.dataset.st||'apple'})}catch(e){}})});const ua=navigator.userAgent,AND=/Android/i.test(ua),IOS=/iPhone|iPad|iPod/i.test(ua)||(/Macintosh/.test(ua)&&navigator.maxTouchPoints>1);document.querySelectorAll('.storebtn[data-play]').forEach(b=>{const pu=b.dataset.play+'&referrer='+encodeURIComponent('utm_source=importants-app&utm_campaign='+f);if(b.classList.contains('sbg')){b.href=pu;const ap=b.parentNode.querySelector('.storebtn:not(.sbg)');if(IOS)b.hidden=true;else if(AND){if(ap)ap.hidden=true}else if(ap){const rgb=c=>{const m=(c||'').match(/[\\d.]+/g);return(!m||(m.length>3&&+m[3]===0))?null:m.slice(0,3).map(Number)},lum=v=>(.2126*v[0]+.7152*v[1]+.0722*v[2])/255,dist=(x,y)=>Math.hypot(x[0]-y[0],x[1]-y[1],x[2]-y[2]);const sec=b.closest('section,header,footer')||b.parentNode,h=sec.querySelector('h1,h2,p')||sec,tc=rgb(getComputedStyle(h).color)||[0,0,0],bg=lum(tc)>.55?[20,20,24]:[250,250,250];const a=rgb(getComputedStyle(ap).backgroundColor)||[0,0,0],dk=lum(bg)<.5,pick=dk&&lum(a)<.85?[255,255,255]:[23,24,28];if(dk&&lum(a)>=.85)b.classList.add('edge');b.classList.add('sec');b.style.setProperty('--sb','rgb('+pick.join(',')+')');b.style.setProperty('--sf',lum(pick)>.6?'#17181C':'#fff')}}else if(AND){b.href=pu;b.dataset.st='google'}})})();"
VERIFY_META = (f'\n<meta name="google-site-verification" content="{e(VERIFY["google"])}">' if VERIFY.get("google") else "") + (f'\n<meta name="naver-site-verification" content="{e(VERIFY["naver"])}">' if VERIFY.get("naver") else "")
if not OLD: VERIFY_META += '\n<meta name="google-adsense-account" content="ca-pub-8673949681156413">'  # 애드센스 사이트 소유 확인(광고 코드는 도구·글에만)
if not OLD and VERIFY.get("naver_new"): VERIFY_META += f'\n<meta name="naver-site-verification" content="{e(VERIFY["naver_new"])}">'  # importants-app.com 네이버 소유 확인
# 바닥글: 새 주소는 도구·블로그 페이지(main-site Base.astro)와 같은 내용·모양(2026-11-19)
FOOT_OLD = ('<footer><div class="in"><span>© ' + str(YEAR) + ' <a href="https://importants-studio.com/">Importants Studio</a></span><div class="links"><a href="/">' + e(C['LINK_ALL']) + '</a><a href="https://importants-studio.com/contact/">' + e(C['LINK_CONTACT']) + '</a></div>'
            '<details class="fam"><summary>패밀리 사이트</summary><ul><li><a href="https://importants-studio.com/">홈페이지</a></li><li><a href="https://importants-app.com/" aria-current="page">앱 소개</a></li><li><a href="https://importants-studio.com/tools/">웹 도구</a></li><li><a href="https://importants-studio.com/blog/">블로그</a></li><li><a href="https://importants-studio.com/blogs/">정보 아카이브</a></li></ul></details></div></footer>')
FOOT_NEW = ('<footer class="foot"><div class="in"><div class="ft-links"><a href="https://importants-studio.com/about/">소개</a><a href="https://importants-studio.com/contact/">문의</a><a href="/tools/">도구</a><a href="/days/">날짜·공휴일</a><a href="https://importants-studio.com/privacy/">개인정보 처리방침</a></div>'
            '<div class="ft-line">임폴턴트 스튜디오(Importants Studio) · 대표 이재훈 · 사업자등록번호 789-07-03491 · contact@importants-studio.com</div><div class="ft-line">© 2026 Importants Studio</div>'
            '<details class="fam"><summary>패밀리 사이트</summary><ul><li><a href="https://importants-studio.com/">홈페이지</a></li><li><a href="https://importants-app.com/" aria-current="page">앱 소개</a></li><li><a href="/tools/">웹 도구</a></li><li><a href="/blog/">블로그</a></li><li><a href="https://importants-studio.com/blogs/">정보 아카이브</a></li></ul></details>'
            '</div></footer><style>footer.foot .in{display:flex;flex-direction:column;align-items:flex-start;justify-content:flex-start;gap:8px;font-size:14px}footer.foot .ft-links{display:flex;gap:18px;flex-wrap:wrap;opacity:.6}footer.foot .ft-line{opacity:.6;overflow-wrap:anywhere}footer.foot .fam{margin-top:8px}footer.foot .fam ul{left:0;right:auto}</style>')

def foot_for(lang): return ('<footer class="foot"><div class="in"><div class="ft-links"><a href="https://importants-studio.com/contact/">' + e(UI[lang]["LINK_CONTACT"]) + '</a><a href="https://importants-studio.com/privacy/">' + e(UI[lang]["LINK_PRIVACY"]) + '</a></div>'
           '<div class="ft-line">Importants Studio · contact@importants-studio.com</div><div class="ft-line">© ' + str(YEAR) + ' Importants Studio</div>'
           '</div></footer><style>footer.foot .in{display:flex;flex-direction:column;align-items:flex-start;justify-content:flex-start;gap:8px;font-size:14px}footer.foot .ft-links{display:flex;gap:18px;flex-wrap:wrap;opacity:.6}footer.foot .ft-line{opacity:.6;overflow-wrap:anywhere}footer.foot .fam{margin-top:8px}footer.foot .fam ul{left:0;right:auto}</style>')
LANG_CSS = "nav .fam{flex:none;margin-left:16px;align-self:center}nav .fam summary{padding:6px 11px;border-radius:10px;font-size:13px;font-weight:600;gap:8px;white-space:nowrap}nav .fam ul{top:calc(100% + 8px);bottom:auto;left:auto;right:0;min-width:150px}@media(max-width:640px){nav .fam{display:none}}"

def page(path, title, desc, css, body, js="", extra="", navcls="", icon="/favicon.png", og="/og.png", lang="ko", alts=None, cta=""):
    navlinks = "".join(f'<a href="/{a["slug"]}/">{e(a["ko_name"])}</a>' for a in apps)
    if not OLD:
        # 새 주소(2026-11-19): 홈은 도구·블로그 페이지와 같은 메뉴, 앱 상세는 앱 목록(지금 앱 표시).
        # 페이지가 바뀔 때 메뉴가 자연스럽게 바뀌도록 view transition + 하나씩 떠오르는 애니메이션
        if path == "/":
            items = [("/", "Work"), ("/tools/", "Tools"), ("/blog/", "Blog"), ("https://importants-studio.com/about/", "About"), ("https://importants-studio.com/contact/", "Contact")]
            navlinks = "".join(f'<a href="{h}" style="--i:{k}"{" aria-current=page" if h == "/" else ""}>{t}</a>' for k, (h, t) in enumerate(items))
            mob = "nav .links a:nth-child(n+4){display:none}"
        else:
            navlinks = "".join(f'<a href="/{a["slug"]}/" style="--i:{k}"{" aria-current=page" if path == "/" + a["slug"] + "/" else ""}>{e(a["ko_name"])}</a>' for k, a in enumerate(apps)) if lang == "ko" else "".join(f'<a href="{(ALTS.get(a["slug"]) or {}).get(lang) or "/" + a["slug"] + "/"}"{"" if lang in (ALTS.get(a["slug"]) or {}) else ' hreflang="ko"'} style="--i:{k}"{" aria-current=page" if path == "/" + lang + "/" + a["slug"] + "/" else ""}>{e(a["en_name"])}</a>' for k, a in enumerate(apps))  # 다른 언어 페이지도 앱 탭(대표님 12-02: 2번) — 그 언어 페이지가 없는 앱은 영어 이름으로 한국어 페이지에
            mob = "nav .brand{flex:none;white-space:nowrap}nav .links{flex:1;min-width:0;margin-left:18px;overflow-x:auto;scrollbar-width:none}nav .links.fr{-webkit-mask:linear-gradient(90deg,#000 calc(100% - 36px),transparent);mask:linear-gradient(90deg,#000 calc(100% - 36px),transparent)}nav .links.fl{-webkit-mask:linear-gradient(90deg,transparent,#000 28px);mask:linear-gradient(90deg,transparent,#000 28px)}nav .links.fl.fr{-webkit-mask:linear-gradient(90deg,transparent,#000 28px,#000 calc(100% - 36px),transparent);mask:linear-gradient(90deg,transparent,#000 28px,#000 calc(100% - 36px),transparent)}nav .links::-webkit-scrollbar{display:none}nav .links a{white-space:nowrap}"
            if lang == "ko":  # 맨 앞 '홈'(홍보 메인 importants-app.com/), 앱 뒤에 웹 서비스(판 카드 #719, 대표님: 여기에 웹도 들어가 있으면 좋을거 같고 홍보 메인 페이지로도 가는 버튼)
                _ws = [(k, v["name"]) for k, v in json.load(open("tools/services.json")).items() if not k.startswith("_") and v.get("live")]
                navlinks = '<a href="/" style="--i:0">홈</a>' + navlinks + "".join(f'<a href="/{k}/" class="{"ws" if j == 0 else ""}" style="--i:{len(apps) + j}"{" aria-current=page" if path == "/" + k + "/" else ""}>{e(nm)}</a>' for j, (k, nm) in enumerate(_ws))
                mob += "@media(min-width:641px){nav .links{gap:17px!important;font-size:14.5px!important}}nav .links a.ws{position:relative;margin-left:10px}nav .links a.ws:before{content:\"\";position:absolute;left:-14px;top:50%;width:1px;height:13px;transform:translateY(-50%);background:currentColor;opacity:.3}"
        navlinks += ('<style>@view-transition{navigation:auto}nav .links{view-transition-name:navlinks}'
                     '::view-transition-old(navlinks){animation:navOut .18s ease both}::view-transition-new(navlinks){animation:navIn .32s cubic-bezier(.2,.7,.2,1) both}'
                     'nav b{font-weight:700;font-size:17px}nav .links{opacity:1;gap:24px;font-size:15px}nav .links a{opacity:.7;animation:navIn .42s cubic-bezier(.2,.7,.2,1) both;animation-delay:calc(var(--i)*35ms)}nav .links a[aria-current=page]{opacity:1;font-weight:700}'
                     '@keyframes navIn{from{opacity:0;transform:translateY(-6px)}}@keyframes navOut{to{opacity:0;transform:translateY(4px)}}'
                     + ("" if path == "/" else mob + "nav .links a:first-child{margin-left:auto}nav .links a:last-of-type{margin-right:auto}") + f'@media(max-width:640px){{nav b{{font-size:15px}}nav .links{{display:flex!important;gap:16px;font-size:14px}}nav .links a:first-child,nav .links a:last-of-type{{margin:0}}{mob}}}</style>' + ('' if path == '/' else '<script>(()=>{const c=document.querySelector("nav .links [aria-current]");const l=c&&c.parentElement;if(l&&l.scrollWidth>l.clientWidth)l.scrollLeft+=c.getBoundingClientRect().left-l.getBoundingClientRect().left-l.clientWidth/2+c.offsetWidth/2;const lk=document.querySelector("nav .links");if(lk){const f=()=>{const m=lk.scrollWidth-lk.clientWidth;lk.classList.toggle("fl",lk.scrollLeft>2);lk.classList.toggle("fr",lk.scrollLeft<m-2)};f();lk.addEventListener("scroll",f,{passive:true});addEventListener("resize",f)}})()</script>'))
    alt_links = "".join(f'<link rel="alternate" hreflang="{LHL[l]}" href="{BASE}{p}">' for l, p in (alts or {}).items()) + (f'<link rel="alternate" hreflang="x-default" href="{BASE}{alts["ko"]}">' if alts else "")
    foot = FOOT_NEW if lang == "ko" else foot_for(lang)
    sw = ('<details class="fam"><summary>' + LANGS[lang] + '</summary><ul>' + "".join(f'<li><a href="{p}" hreflang="{LHL[l]}" lang="{LHL[l]}"{" aria-current=page" if l == lang else ""}>{LANGS[l]}</a></li>' for l, p in alts.items()) + '</ul></details>') if alts else ""
    lng = sw   # 위쪽 메뉴 오른쪽에도 같은 언어 고르기(언어가 셋 이상이라 링크 하나 대신 목록)
    if alts: foot = foot.replace("</div></footer>", sw + "</div></footer>", 1)
    return f"""<!doctype html><html lang="{LHL[lang]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{BASE}{path}"><meta name="robots" content="{"noindex,follow" if OLD else "index,follow,max-image-preview:large"}">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"><link rel="icon" href="/favicon.png" sizes="192x192"><link rel="icon" href="/favicon.ico" sizes="any"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="alternate" type="application/rss+xml" title="Importants Studio" href="{BASE}/rss.xml">{VERIFY_META}
<meta property="og:type" content="website"><meta property="og:locale" content="{LOCALE[lang]}">{alt_links}<meta property="og:site_name" content="Importants Studio"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{BASE}{path}">
<meta property="og:image" content="{BASE}{og}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{BASE}{og}">{extra}
{GA_HEAD}<style>{BASE_CSS}{LANG_CSS if alts else ""}{css}</style></head><body>
<nav class="{navcls}"><div class="in"><a class="brand" href="https://importants-studio.com/"><img src="/mark.png" alt="" width="24" height="24"><b>Importants Studio</b></a><div class="links">{navlinks}</div>{cta}{lng}</div></nav>
{body}
{foot if not OLD else FOOT_OLD}
<script>document.addEventListener('DOMContentLoaded',()=>{{{REVEAL_JS}{js}}});{STORE_JS}</script></body></html>"""

def app_meta(a, lang="ko"):
    cat = {"fairlypaid": "FinanceApplication", "lucky-bite": "EntertainmentApplication", "brain-sixpack": "GameApplication", "officekit": "UtilitiesApplication", "maejeum": "LifestyleApplication", "reckoner": "SportsApplication", "floorlog": "UtilitiesApplication", "chaekkan": "BookApplication", "loary": "HealthApplication", "afterimage": "PhotographyApplication"}[a["slug"]]
    ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": a["seo"]["store_name"], "alternateName": a["ko_name"], "operatingSystem": "iOS", "applicationCategory": cat,
          "description": a["seo"]["description"], "keywords": ", ".join(a["seo"]["keywords"]), "image": f"{BASE}/{a['slug']}/icon.png", "screenshot": [f"{BASE}/{a['slug']}/{a['shots'][h]}" for h in a["hero"]],
          "url": f"{BASE}/{a['slug']}/", "installUrl": a["store"], "publisher": {"@type": "Organization", "name": "Importants Studio", "url": BASE, "sameAs": SAME_AS},
          "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}}
    lk = STORE_LK.get(str(a["id"])) or {}
    if lk.get("version"): ld["softwareVersion"] = lk["version"]
    if lk.get("date"): ld["dateModified"] = lk["date"]
    if lang != "ko":
        J = MT[lang][a["slug"]]; sj = J["seo"]
        ld.update({"name": f'{J["name"]} - {sj["og_sub"]}', "alternateName": J["name"], "description": sj["description"], "keywords": ", ".join(sj["keywords"]),
                   "url": f"{BASE}/{lang}/{a['slug']}/", "installUrl": f"https://apps.apple.com/{CC[lang]}/app/id{a['id']}", "inLanguage": LHL[lang], "screenshot": [f"{BASE}/{lang}/{a['slug']}/{x}" for x in J.get("_hero_shots", [])]})
        ld["offers"] = {"@type": "Offer", "price": "0", "priceCurrency": CUR[lang]}
    # 별점(aggregateRating)은 넣지 않는다(2026-11-23, 판 카드 #100): 화면에 안 보이는 별점은 구글이 정책 위반으로 본다. 화면에 별점을 보여 줄 때 같이 다시 넣는다.
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Importants Studio", "item": f"{BASE}/"}, {"@type": "ListItem", "position": 2, "name": a["ko_name"] if lang == "ko" else MT[lang][a["slug"]]["name"], "item": f"{BASE}{'' if lang == 'ko' else '/' + lang}/{a['slug']}/"}]}
    kws = a["seo"]["keywords"] if lang == "ko" else MT[lang][a["slug"]]["seo"]["keywords"]
    x = f'\n<meta name="keywords" content="{e(", ".join(kws))}"><script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script><script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>'
    if a["released"]: x += f'\n<meta name="apple-itunes-app" content="app-id={a["id"]}">'
    return x
NAVGET_CSS = ("nav .navget{display:inline-block;flex:none;margin-left:16px;padding:7px 15px;border-radius:99px;background:var(--nb);color:var(--nf);font-size:14px;font-weight:700;line-height:1.2;white-space:nowrap;box-shadow:none;transition:opacity .2s}nav .navget:hover{opacity:.85}nav .links:not(:has(a))+.navget{margin-left:auto}"  # 다른 언어 페이지는 앱 탭이 없어 받기가 가운데 떠 보였다(대표님 12-02) → 언어 고르기 옆 오른쪽으로
              "@media(max-width:640px){nav .in{position:relative}nav .navget{position:absolute;right:clamp(20px,5vw,56px);top:50%;margin:0;padding:6px 12px;font-size:13px;opacity:0;visibility:hidden;pointer-events:none;transform:translateY(-50%) scale(.9);transition:opacity .2s ease,transform .25s ease,visibility 0s .25s}nav.got .navget{opacity:1;visibility:visible;pointer-events:auto;transform:translateY(-50%);transition:opacity .25s ease .1s,transform .35s cubic-bezier(.2,.8,.2,1.15) .1s,visibility 0s}nav .links{transition:opacity .25s ease .1s,transform .3s cubic-bezier(.2,.7,.2,1) .1s}nav.got .links{opacity:0!important;transform:translateY(-6px);pointer-events:none;transition:opacity .18s ease,transform .2s ease}}@media(prefers-reduced-motion:reduce){nav .navget,nav .links{transition:none!important}}"  # 휴대폰: 앱 목록 탭과 받기 버튼을 같이 두면 탭이 가려진다(대표님 11-29) → 첫 화면 스토어 버튼이 보이는 동안은 탭만, 그 버튼을 지나 내리면 탭 대신 받기
              ".promo{padding:clamp(8px,2vw,24px) 0 clamp(40px,6vw,80px)}.promo video{display:block;width:100%;max-width:1000px;height:auto;aspect-ratio:3/2;margin:0 auto;border-radius:clamp(16px,2vw,28px);background:#0001;object-fit:cover}")
# 보일 때만 재생, 줄인 움직임 설정이면 재생하지 않고 첫 장면만(재생 버튼 보이게)
PROMO_JS = "const pv=document.querySelector('.promo video');if(pv){if(matchMedia('(prefers-reduced-motion: reduce)').matches){pv.controls=true}else{new IntersectionObserver(es=>es.forEach(x=>{if(x.isIntersecting){pv.play().catch(()=>{pv.controls=true})}else pv.pause()}),{threshold:.35}).observe(pv)}}"
# 앱 소개 아래쪽 '어떤 때 쓰나요·쓰는 순서·무엇이 남나요' 본문과 자주 묻는 질문(판 카드 #617 9·10번). 문구는 tools/guide.json(세션이 쓰고 대표님 확인). 책칸은 자기 질문 칸이 있어 빼고, 한국어 페이지만
GUIDE = L("guide.json") if os.path.exists("tools/guide.json") else {}
GUIDE_CSS = (".guide{padding:clamp(56px,7vw,100px) 0;border-top:1px solid color-mix(in srgb,currentColor 10%,transparent)}.guide .in{max-width:780px}.guide .gq{margin:0 0 clamp(40px,5vw,60px)}"
             ".guide h2{font-size:clamp(22px,2.6vw,30px);line-height:1.35;letter-spacing:-.03em;font-weight:800;margin:0 0 14px}.guide .gq p{font-size:17px;line-height:1.85;opacity:.8;margin:0 0 12px}"
             ".guide details{border-bottom:1px solid color-mix(in srgb,currentColor 14%,transparent);padding:18px 0}.guide summary{cursor:pointer;font-weight:700;font-size:17px;line-height:1.5;list-style:none;display:flex;justify-content:space-between;gap:16px}"
             ".guide summary::-webkit-details-marker{display:none}.guide summary::after{content:'+';opacity:.45;font-weight:400}.guide details[open] summary::after{content:'−'}.guide details p{margin:12px 0 0;font-size:16px;line-height:1.8;opacity:.78}")
def guide(sl):
    g = GUIDE.get(sl)
    if not g: return "", ""
    secs = "".join(f'<div class="gq r"><h2>{e(x["q"])}</h2>{"".join(f"<p>{e(pp)}</p>" for pp in x["a"])}</div>' for x in g["body"])
    faq = "".join(f"<details><summary>{e(q['q'])}</summary><p>{e(q['a'])}</p></details>" for q in g["faq"])
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in g["faq"]]}
    return (f'<section class="guide"><div class="in">{secs}<div class="gfaq r"><h2>{e(C.get("FAQ_T") or "자주 묻는 질문")}</h2>{faq}</div></div></section>',
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')
def write(a, css, body, js="", navcls="", lang="ko"):
    sl = a["slug"]; bg, fg, ac = TONE[sl]; alts = ALTS.get(sl)
    # 2026-11-29 판 #524(대표님: 다하고 pro도 빼줘) — 위쪽 메뉴에 늘 보이는 받기 버튼(레퍼런스 8곳 중 5곳). 글자·바탕은 그 페이지 글자색·바탕색을 뒤집어 어느 바탕에서도 보이게
    cta = (f'<a class="navget storebtn" style="--nb:{fg};--nf:{bg}" data-id="{a["id"]}" data-slug="{sl}" data-cc="{CC[lang]}"{(' data-play="' + e(a["play"]) + '"') if a.get("play") else ''} href="{e(a["store"] if lang == "ko" else "https://apps.apple.com/" + CC[lang] + "/app/id" + str(a["id"]))}">{e(UI[lang].get("NAV_GET") or UI[lang]["BTN_STORE"])}</a>') if a["released"] else ""
    css += NAVGET_CSS
    if cta: js = "{const hb=document.querySelector('.storebtn:not(.navget)'),nb=document.querySelector('nav');if(hb&&nb)new IntersectionObserver(([x])=>nb.classList.toggle('got',!x.isIntersecting&&x.boundingClientRect.top<0)).observe(hb)}" + js   # 맨 앞에: 페이지마다 붙는 다른 스크립트가 멈춰도 돌게
    # 같은 카드 — 스토어 검색 영상 한 편을 첫 화면 바로 아래에(레퍼런스 8곳 중 6곳). 영상 글자가 한국어라 한국어 페이지만. raw/<앱>/promo.mp4 가 있는 앱만
    if lang == "ko" and os.path.exists(f"raw/{sl}/promo.mp4") and "</header>" in body:
        for f in ("promo.mp4", "promo.jpg"): shutil.copy(f"raw/{sl}/{f}", f"{OUT}/{sl}/{f}")
        body = body.replace("</header>", f'</header><section class="promo"><div class="in"><video muted loop playsinline preload="none" poster="promo.jpg" aria-label="{e(a["ko_name"])} 소개 영상" width="1200" height="800"><source src="promo.mp4" type="video/mp4"></video></div></section>', 1)
        js += PROMO_JS
    if lang == "ko":
        og_image(f"{OUT}/{sl}/og.png", bg, fg, ac, [f"{OUT}/{sl}/icon.png"], a["ko_name"], a["seo"]["store_name"].split(" - ")[-1].split(": ")[-1], os.path.join(a["raw_dir"], a["hero"][0] + ".png"))
        kw = f'<div class="in kw">{"".join(f"<span>{e(k)}</span>" for k in a["seo"]["keywords"])}</div>'
        gh, gld = guide(sl)
        if gh:
            k = body.rfind('<section class="end'); body = body[:k] + gh + body[k:] if k >= 0 else body + gh; css += GUIDE_CSS
        open(f"{OUT}/{sl}/index.html", "w").write(page(f"/{sl}/", a["seo"]["title"], a["seo"]["description"], css, body + kw, js, app_meta(a) + gld, navcls, icon=f"/{sl}/icon.png", og=f"/{sl}/og.png", alts=alts, cta=cta))
        return
    J = MT[lang][sl]; sj = J["seo"]; d = f"{OUT}/{lang}/{sl}"
    og_image(f"{d}/og.png", bg, fg, ac, [f"{OUT}/{sl}/icon.png"], J["name"], sj["og_sub"], os.path.join(J["_raw"], a["hero"][0] + ".png"), font=OG_FONT[lang])
    kw = f'<div class="in kw">{"".join(f"<span>{e(k)}</span>" for k in sj["keywords"])}</div>'
    open(f"{d}/index.html", "w").write(page(f"/{lang}/{sl}/", sj["title"], sj["description"], css, body + kw, js, app_meta(a, lang), navcls, icon=f"/{sl}/icon.png", og=f"/{lang}/{sl}/og.png", lang=lang, alts=alts, cta=cta))

TONE = {"fairlypaid": ("#ECF5CC", "#101114", "#3F5A0A"), "chaekkan": ("#0E1220", "#E9ECF5", "#F5B544"), "reckoner": ("#F1EEE7", "#141414", "#FF5B14"), "floorlog": ("#E3EDEB", "#1D2B2B", "#2C6A68"), "lucky-bite": ("#FFF1E6", "#2A1A10", "#FF7A3D"), "brain-sixpack": ("#EEF1F5", "#16213A", "#0436C9"), "officekit": ("#0F1424", "#FFFFFF", "#7EA0FF"), "maejeum": ("#EFECE5", "#2B2B2D", "#4A5C52"), "loary": ("#040B22", "#EEF0FF", "#B9B0FF"), "afterimage": ("#1C273A", "#EEF2F8", "#8CB4E6")}

# ───────────────────────── 뽑기 한입: 1.8.0 개편(판 카드 #767) ─────────────────────────
# 대표님 방향(12-06, 뽑기 한입 세션 전달): '게임 모음' 나열 → '모임에서 정할 일을 폰 하나로 게임처럼'. 화면은 전부 실제 1.8.0 캡처(raw/lucky-bite/v18, 뽑기 한입 세션 촬영).
# 구성: 첫 화면(메인 폰 녹화 + 확대 조각 2) → 앱이라 편한 점 3칸 → 상황별 탭 4개(녹화+캡처) + 전체 게임 → Pro(방장 모드·공정 모드·칸 크기) → 벌칙은 정하지 않는 앱 + 누가 쓰나 → 끝.
# 빼는 것: 가입·로그인 없이 문장, 가격·광고, 확인 안 된 숫자·리뷰, 어두운 반전 구간·그라데이션·이모지. 문구는 site_copy.json LB18_*(문구 세션 검토).
a = A["lucky-bite"]; m = a["m"]; LB = {k[5:]: v for k, v in C.items() if k.startswith("LB18_")}
V18 = "raw/lucky-bite/v18"; D18 = f"{OUT}/lucky-bite"
def lb_shot(name, w=900):
    return save(f"{V18}/{name}.png", f"{D18}/{name}.webp", w)
def lb_crop(name, box, w=760):
    im = Image.open(f"{V18}/{name}.png").convert("RGB"); W, H = im.size
    c = im.crop((int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H)))
    if c.width > w: c = c.resize((w, round(c.height * w / c.width)), Image.LANCZOS)
    c.save(f"{D18}/c-{name}.webp", "WEBP", quality=86); return f"c-{name}.webp"
def lb_rec(name):
    shutil.copy(f"{V18}/rec/{name}.mp4", f"{D18}/{name}.mp4"); save(f"{V18}/rec/{name}.png", f"{D18}/{name}.webp", 700)
    return f'<div class="phone"><video src="{name}.mp4" poster="{name}.webp" muted loop playsinline preload="none" aria-hidden="true"></video></div>'
def lb_old(name): return save(os.path.join(a["raw_dir"], name + ".png"), f"{D18}/{name}.webp", 900)
# 2차(12-07, 대표님: 너무 못생겼잖아 … 레이아웃과 UI UX를 분석하던가 / 모든 스크린샷에 애니메이션): 레퍼런스 Flighty·Gentler Streak·Partiful 결 —
# 캡처 조각 덧대기 없이 폰을 통째로, 상황마다 단색 타일 하나+녹화 폰 하나(타일 아래로 잘림), 게임 가짓수는 흘러가는 폰 띠, 큰 제목·짧은 설명·넓은 여백.
QR = save(f"{V18}/qr.png", f"{D18}/qr.png", 240, "PNG")
# QR 은 한 주소(/lucky-bite/get/)만 담고, 찍은 폰에 따라 보낸다: 아이폰 → App Store, 안드로이드 → Play(공개되면, 그 전엔 웹 돌림판), 그 밖 → 소개 페이지. 스토어가 늘어도 QR 은 그대로(대표님 12-07: 구글 스토어 배포하면 어떻게 대응할거임)
os.makedirs(f"{D18}/get", exist_ok=True)
_and = a.get("play") or "/tools/roulette/?from=lucky-bite-qr"
open(f"{D18}/get/index.html", "w").write(f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>{e(a["ko_name"])} 받기</title>
<script>var u=navigator.userAgent,i=/iPhone|iPad|iPod/.test(u)||(/Macintosh/.test(u)&&navigator.maxTouchPoints>1),d=/Android/.test(u);location.replace(i?{json.dumps(a["store"])}:d?{json.dumps(_and)}:"/lucky-bite/");</script></head>
<body style="font-family:sans-serif;padding:40px 20px;text-align:center"><p><a href="{e(a["store"])}">App Store</a>{f' · <a href="{e(a["play"])}">Google Play</a>' if a.get("play") else ""}</p></body></html>''')
NEW = {"핀볼 대결", "가위바위보", "해적 통", "복불복 컵", "포춘쿠키", "슬롯머신"}
GCOLS = [("당첨 뽑기", ["돌림판", "사다리타기", "제비뽑기", "동전 던지기", "스크래치 복권", "인형뽑기", "번호 찜 추첨", "이름 배틀로얄", "이름 서바이벌", "야바위 컵", "다트", "복불복 컵", "포춘쿠키", "슬롯머신"]),
         ("모여 뽑기", ["운명의 손가락", "악어 룰렛", "폭탄 돌리기", "풍선 터뜨리기", "번개 반응", "비밀 베팅", "라이어 게임", "해적 통", "가위바위보", "핀볼 대결"]),
         ("순위 정하기", ["경마 레이스", "주사위", "10초 멈추기", "구슬 룰렛", "반응속도 측정"]), ("AI와 카메라", ["AI 밸런스 게임", "AI 마음대로", "AI 법정", "얼굴 룰렛", "웃으면 탈락", "눈싸움"]),
         ("모임 도구", ["번호 추첨", "순서 정하기", "팀 나누기", "마니또 뽑기", "역할 뽑기", "경품 추첨", "연속 게임", "자리 배치"])]
SEASON = datetime.date.today() <= datetime.date(2027, 1, 31)   # 연말 꼬리표는 1월까지만(대표님 방향)
TILES = [("T1", "ladder-to-result", "#FF7A3D", "#fff"), ("T2", "new-barrel", "#4F7CFF", "#fff"), ("T3", "tab3-rank-race", "#22B07D", "#fff"), ("T4", "tab4-tools-seats", "#8B5CF6", "#fff")]
TRES = {}   # 녹화가 결과 화면까지 들어가서 옆 캡처는 뺌
def lb_tv(v): return phone(lb_old(v[1:]), "사다리타기") if v.startswith("@") else lb_rec(v)   # 사다리타기 녹화가 오기 전까지 실제 캡처   # 결과 화면을 옆에 같이(대표님 12-07: 결과화면까지 보여줘야지)
tiles = "".join(f'<div class="tile r{" d1" if i % 2 else ""}{" two" if t in TRES else ""}" style="background:{bg};color:{fg}"><h3>{e(LB[t + "_TAB"])}</h3><p>{e(LB[t + "_B"])}</p><div class="tp">{lb_tv(v)}{phone(lb_shot(TRES[t]), "결과 화면") if t in TRES else ""}</div></div>' for i, (t, v, bg, fg) in enumerate(TILES))
STRIP = [("battle-royale-fight", "이름 배틀로얄"), ("new-slot", "슬롯머신"), ("new-luckcup", "복불복 컵"), ("new-fortune", "포춘쿠키"), ("new-barrel", "해적 통"), ("new-rps", "가위바위보"), ("new-pinball", "핀볼 대결"), ("numbers-mixing", "번호 추첨"), ("team-split", "팀 나누기"), ("prize-draw", "경품 추첨")]
strip1 = "".join(f'<figure>{lb_rec(v)}<figcaption>{e(n)}{"<i>NEW</i>" if n in NEW else ""}</figcaption></figure>' for v, n in STRIP)
WHYS = [("WHY1", "02-presets-list"), ("WHY2", "04-lobby-absent-guest"), ("WHY3", "06-records-stats")]
whys = "".join(f'<div class="wt r d{i}"><h3>{e(LB[k])}</h3><p>{e(LB[k + "_B"])}</p>{phone(lb_shot(s), LB[k])}</div>' for i, (k, s) in enumerate(WHYS))
WHO = "".join(f'<div class="w r d{i}"><b>{e(LB[f"WHO{i+1}"])}</b><span>{e(LB[f"WHO{i+1}_B"])}</span></div>' for i in range(4))
css = PRETENDARD + """body{font-family:"Pretendard Variable",Pretendard,sans-serif;background:#FFF8F1;color:#2A1A10}nav{background:rgba(255,248,241,.88)}
.btn.main{background:#FF7A3D;color:#fff;box-shadow:0 10px 24px rgba(255,122,61,.28)}
.sh{text-align:center;max-width:760px;margin:0 auto clamp(40px,5vw,64px)}.sh h2{font-size:clamp(34px,4.6vw,60px);line-height:1.12;letter-spacing:-.05em;font-weight:900;margin:0 0 16px}.sh p{font-size:clamp(16px,1.3vw,19px);line-height:1.6;opacity:.7;margin:0}
.phone video{width:100%;height:100%;object-fit:cover;border-radius:calc(var(--w,280px)*.13);display:block;background:#FFF1E6}
.hero{padding:clamp(48px,8vh,96px) 0 clamp(48px,6vw,80px);text-align:center;overflow:hidden}.chip{display:inline-flex;align-items:center;gap:10px;font-weight:800;font-size:16px;line-height:1;background:#fff;padding:6px 16px 6px 6px;border-radius:16px;box-shadow:0 6px 18px rgba(255,122,61,.12)}.chip img{width:36px;height:36px;border-radius:10px}
.season{display:block;margin-top:14px;font-size:15px;font-weight:700;color:#C8501A}
.hero h1{font-size:clamp(46px,7vw,104px);line-height:1.04;letter-spacing:-.055em;font-weight:900;margin:22px 0 22px}.hero .lead{font-size:clamp(17px,1.5vw,21px);line-height:1.6;opacity:.72;margin:0 auto 32px;max-width:520px}
.get{display:flex;justify-content:center;align-items:center;gap:22px;flex-wrap:wrap}.qr{display:flex;align-items:center;gap:12px;font-size:13px;line-height:1.5;opacity:.75;text-align:left}.qr img{width:72px;height:72px;border-radius:10px;background:#fff;padding:5px}
.aw{display:none;margin-top:16px;font-size:15px}.aw a{color:#C8501A;font-weight:700;text-decoration:underline}.is-and .aw{display:block}
.stage{position:relative;margin-top:clamp(56px,7vw,88px);height:clamp(440px,44vw,600px);overflow:hidden;display:flex;justify-content:center}.stage .plate{position:absolute;left:0;right:0;bottom:0;height:62%;background:#FF7A3D;border-radius:40px 40px 0 0}.stage .phone{position:relative;--w:clamp(250px,24vw,330px);box-shadow:0 40px 80px rgba(42,26,16,.28)}.stage .phone.sd{position:absolute;--w:clamp(200px,19vw,262px);top:clamp(70px,7vw,110px);box-shadow:0 30px 60px rgba(42,26,16,.22)}.stage .phone.l{right:calc(50% + clamp(250px,24vw,330px)/2 + clamp(20px,3vw,44px))}.stage .phone.r{left:calc(50% + clamp(250px,24vw,330px)/2 + clamp(20px,3vw,44px))}.hero h1{font-size:clamp(28px,7.2vw,96px)}
.sit{padding:clamp(80px,10vw,140px) 0 clamp(40px,5vw,60px)}.tiles{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.tile{position:relative;border-radius:36px;padding:clamp(32px,4vw,48px) clamp(28px,3.6vw,44px) 0;height:clamp(560px,52vw,640px);overflow:hidden;display:flex;flex-direction:column}
.tile h3{font-size:clamp(28px,2.8vw,38px);letter-spacing:-.045em;line-height:1.15;font-weight:900;margin:0 0 12px}.tile p{font-size:16px;line-height:1.6;opacity:.88;margin:0;max-width:420px}
.tile .tp{margin-top:auto;display:flex;justify-content:center;align-items:flex-end;gap:16px}.tile .phone{--w:clamp(230px,22vw,290px);margin:0 0 -90px;box-shadow:0 30px 60px rgba(0,0,0,.22)}.tile.two .phone{--w:clamp(180px,17vw,230px)}.tile.two .phone+.phone{margin-bottom:-30px}
.games{padding:clamp(60px,8vw,110px) 0 clamp(80px,10vw,130px);overflow:hidden}.games .sh{margin-bottom:clamp(32px,4vw,48px)}
.belt{display:flex;gap:28px;width:max-content;animation:belt 60s linear infinite}.belt:hover{animation-play-state:paused}@keyframes belt{to{transform:translateX(-50%)}}
.belt figure{margin:0;display:flex;flex-direction:column;align-items:center;gap:14px}.belt .phone{--w:200px}.belt figcaption{font-weight:800;font-size:16px}.belt i{font-style:normal;font-size:11px;font-weight:900;margin-left:6px;color:#fff;background:#FF7A3D;padding:2px 6px;border-radius:6px;vertical-align:2px}
.gcols{display:grid;grid-template-columns:repeat(5,1fr);gap:clamp(20px,3vw,40px);margin-top:clamp(56px,6vw,80px);padding-top:clamp(32px,4vw,44px);border-top:1px solid rgba(42,26,16,.12)}.gcols h3{font-size:14px;font-weight:800;color:#C8501A;margin:0 0 16px;letter-spacing:-.01em}.gcols ul{list-style:none;margin:0;padding:0;display:grid;gap:11px}.gcols li{font-size:16px;font-weight:600;letter-spacing:-.02em}.gcols li i{font-style:normal;font-size:10.5px;font-weight:900;margin-left:6px;color:#fff;background:#FF7A3D;padding:2px 5px;border-radius:5px;vertical-align:2px}@media(max-width:900px){.gcols{grid-template-columns:1fr 1fr;gap:32px 20px}}
.why{padding:clamp(80px,10vw,130px) 0;background:#FFF1E6}.wts{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.wt{background:#fff;border-radius:32px;padding:34px 30px 0;height:clamp(520px,44vw,580px);overflow:hidden;display:flex;flex-direction:column}.wt h3{font-size:24px;letter-spacing:-.04em;margin:0 0 10px;font-weight:900}.wt p{margin:0;font-size:15.5px;line-height:1.6;opacity:.7}
.wt .phone{--w:clamp(210px,19vw,250px);margin:auto auto -120px;box-shadow:0 24px 50px rgba(42,26,16,.14)}
@keyframes lbf{0%,100%{translate:0 0}50%{translate:0 -12px}}@media(prefers-reduced-motion:no-preference){.wt .phone{animation:lbf 5s ease-in-out infinite}.wt.d1 .phone{animation-delay:1.2s}.wt.d2 .phone{animation-delay:2.4s}}
@media(prefers-reduced-motion:reduce){.belt{animation:none;flex-wrap:wrap;width:auto;justify-content:center}}
.pro{padding:clamp(80px,10vw,140px) 0}.pbox{display:grid;grid-template-columns:1.1fr .9fr;gap:clamp(30px,5vw,70px);align-items:center;background:#fff;border-radius:40px;padding:clamp(40px,5vw,72px) clamp(30px,5vw,72px) 0;overflow:hidden}
.pro .k{display:inline-block;font-weight:900;font-size:14px;color:#fff;background:#FF7A3D;padding:6px 12px;border-radius:999px}.pro h2{font-size:clamp(30px,3.5vw,48px);word-break:keep-all;line-height:1.12;letter-spacing:-.05em;font-weight:900;margin:18px 0 16px}.pro .sub{font-size:17px;line-height:1.65;opacity:.72;margin:0 0 30px;max-width:480px}
.pl{display:grid;gap:18px;padding-bottom:clamp(40px,5vw,72px)}.pl div{border-top:1px solid rgba(42,26,16,.12);padding-top:16px}.pl b{display:block;font-size:19px;letter-spacing:-.03em}.pl span{display:block;font-size:15px;opacity:.7;margin-top:4px}
.pp{display:flex;justify-content:center;gap:clamp(12px,1.6vw,20px);align-self:end}.pbox .phone{--w:clamp(240px,23vw,300px);margin:0 0 -110px;box-shadow:0 30px 60px rgba(42,26,16,.18)}.pp .phone:first-child{margin-bottom:-60px}
.rule{padding:clamp(40px,6vw,80px) 0 clamp(80px,10vw,130px);text-align:center}.rule .sh{margin-bottom:clamp(40px,5vw,60px)}
.who{display:grid;grid-template-columns:repeat(4,1fr);gap:0;max-width:1000px;margin:0 auto}.w{padding:0 24px;border-left:1px solid rgba(42,26,16,.12)}.w:first-child{border-left:0}.w b{display:block;font-size:22px;letter-spacing:-.03em;margin-bottom:8px}.w span{font-size:15px;line-height:1.55;opacity:.7}
.end{background:#FF7A3D;color:#fff;text-align:center;padding:clamp(64px,8vw,110px) 24px;border-radius:clamp(32px,4vw,48px);margin:0 auto 30px;max-width:1088px;width:calc(100% - 2*clamp(20px,5vw,56px))}.end img{width:96px;height:96px;border-radius:24px;margin:0 auto 24px;box-shadow:0 14px 30px rgba(0,0,0,.18)}
.end h2{font-size:clamp(30px,4.4vw,54px);letter-spacing:-.05em;font-weight:900;margin:0 0 30px}.end .btn.main{background:#fff;color:#FF7A3D;box-shadow:none}.end small{display:block;margin-top:20px;opacity:.85}.end small a{text-decoration:underline}
.mbar{display:none}
@media(max-width:900px){.qr{display:none}.stage{height:min(500px,120vw)}.stage .phone{--w:min(250px,64vw)}.stage{width:100vw;margin-left:calc(50% - 50vw);margin-right:calc(50% - 50vw)}.stage .plate{left:16px;right:16px}.stage .phone.sd{--w:min(190px,48vw);top:56px}.stage .phone.l{right:calc(50% + min(250px,64vw)/2 + 12px)}.stage .phone.r{left:calc(50% + min(250px,64vw)/2 + 12px)}.stage .plate{border-radius:28px 28px 0 0}
.tiles,.wts{grid-template-columns:minmax(0,1fr)}.tile{height:auto;min-height:560px}.tile .tp{margin-top:32px}.tile .phone{--w:min(240px,62vw)}.tile.two .phone{--w:min(160px,40vw)}.wt{height:auto}.wt .phone{margin-top:28px;--w:min(220px,58vw)}.belt .phone{--w:150px}
.pbox{grid-template-columns:minmax(0,1fr);padding-top:36px}.pl{padding-bottom:10px}.pbox .phone{--w:min(240px,62vw)}.who{grid-template-columns:1fr 1fr;gap:28px 0}.w:nth-child(3){border-left:0}
.mbar{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:40;padding:10px 16px calc(10px + env(safe-area-inset-bottom));background:rgba(255,248,241,.94);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);box-shadow:0 -6px 20px rgba(42,26,16,.08);transform:translateY(110%);transition:transform .3s}.mbar.on{transform:none}.mbar .stores{width:100%}.mbar .btn{width:100%;height:52px}}"""
body = f"""<header class="hero"><div class="in"><span class="chip r"><img src="icon.png" alt="">{e(a['ko_name'])}</span>{f'<span class="season r">{e(LB["SEASON"])}</span>' if SEASON else ''}<h1 class="r">{br(LB['H1'])}</h1><p class="lead r">{e(LB['LEAD'])}</p>
<div class="get r">{store_btn(a)}<div class="qr"><img src="{QR}" alt="">{br(LB['QR_ALL'] if a.get('play') else LB['QR'])}</div></div>{'' if a.get('play') else f'<p class="aw">{e(LB["AND"])} <a href="/tools/roulette/?from=lucky-bite">{e(LB["AND_R"])}</a> · <a href="/tools/ladder/?from=lucky-bite">{e(LB["AND_L"])}</a></p>'}
<div class="stage r d1"><div class="plate"></div>{phone(lb_shot('hero-ladder', 700), '사다리타기', 'sd l')}{lb_rec('hero-roulette-spin')}{phone(lb_shot('01-home-random-game', 700), '모임 명단과 게임 목록', 'sd r')}</div></div></header>
<section class="sit"><div class="in"><div class="sh r"><h2>{e(LB['SIT_T'])}</h2><p>{e(LB['SIT_B'])}</p></div><div class="tiles">{tiles}</div></div></section>
<section class="games"><div class="sh r"><h2>{e(C['LB_GAMES_T'])}</h2></div><div class="belt">{strip1}{strip1.replace('<figure>', '<figure aria-hidden="true">')}</div><div class="in"><div class="gcols r">{"".join(f'<div><h3>{e(t)}</h3><ul>{"".join(f"<li>{e(g)}{chr(60)}i>NEW{chr(60)}/i></li>" if g in NEW else f"<li>{e(g)}</li>" for g in gs)}</ul></div>' for t, gs in GCOLS)}</div></div></section>
<section class="why"><div class="in"><div class="sh r"><h2>{e(LB['WHY_T'])}</h2></div><div class="wts">{whys}</div></div></section>
<section class="pro"><div class="in"><div class="pbox r"><div><span class="k">{e(LB['PRO_K'])}</span><h2>{br(LB['PRO_T'])}</h2><p class="sub">{e(LB['PRO_B'])}</p>
<div class="pl"><div><b>{e(LB['FAIR'])}</b><span>{e(LB['FAIR_B'])}</span></div><div><b>{e(LB['SIZE'])}</b><span>{e(LB['SIZE_B'])}</span></div></div></div><div class="pp">{lb_rec('rig-full-flow')}</div></div></div></section>
<section class="rule"><div class="in"><div class="sh r"><h2>{br(LB['RULE_T'])}</h2><p>{e(LB['RULE_B'])}</p></div><div class="who">{WHO}</div></div></section>
<section class="end r"><img src="icon.png" alt=""><h2>{e(LB['CTA'])}</h2>{store_btn(a)}<small><a href="{e(a['privacy'])}">{e(C['LINK_PRIVACY'])}</a></small></section>
<div class="mbar">{store_btn(a)}</div>"""
js = """const RM=matchMedia('(prefers-reduced-motion: reduce)').matches;if(!RM){const io=new IntersectionObserver(es=>es.forEach(x=>{const v=x.target;if(x.isIntersecting)v.play().catch(()=>{});else v.pause()}),{threshold:.2});document.querySelectorAll('video').forEach(v=>io.observe(v))}
if(/Android/i.test(navigator.userAgent)&&!document.querySelector('.storebtn[data-play]'))document.body.classList.add('is-and');
const mb=document.querySelector('.mbar'),hb=document.querySelector('.hero .stores'),eb=document.querySelector('.end');if(mb&&hb){let a=false,b=false;const u=()=>mb.classList.toggle('on',a&&!b);new IntersectionObserver(([x])=>{a=!x.isIntersecting&&x.boundingClientRect.top<0;u()}).observe(hb);new IntersectionObserver(([x])=>{b=x.isIntersecting;u()}).observe(eb)}"""
write(a, css, body, js)

# ───────────────────────── 브레인 식스팩: 검사지형 ─────────────────────────
# 2.0.0(2026-11-29, 판 카드 #371, 대표님: brain-sixpack ㄱㄱ) — 퀴즈 한입이 브레인 식스팩으로 바뀌어 주소도 /brain-sixpack/(옛 /quiz-bite/ 는 static/_redirects 로 넘김).
# 틀은 FloorLog(첫 화면 → 장면 줄 번갈아 → 안내 카드 → 마무리). 문장은 스토어 2.0.0 스크린샷 8장(대표님 11-27 확정) 그대로, 화면은 같은 캡처(raw/brain-sixpack).
# 색·글꼴은 앱 Theme(바탕 EEF1F5·글자 16213A·강조 파랑 0436C9(스크린샷 1장)·빨강 D7263D)·제목 나눔명조. 움직임 숫자는 시연 데이터(--store-demo) 화면 값 그대로.
a = A["brain-sixpack"]; m = a["m"]; S = a["shots"]
css = "@import url('https://fonts.googleapis.com/css2?family=Nanum+Myeongjo:wght@700;800&display=swap');" + PRETENDARD + """body{font-family:"Pretendard Variable",Pretendard,sans-serif;background:#EEF1F5;color:#16213A}nav{background:rgba(238,241,245,.88)}
.sf{font-family:"Nanum Myeongjo",serif}
.hero{background:#0436C9;color:#fff;padding:clamp(48px,7vh,88px) 0 clamp(64px,8vw,110px);overflow:hidden}.hero .in{display:grid;grid-template-columns:1.05fr .95fr;gap:40px;align-items:center}
.chip{display:inline-flex;align-items:center;gap:10px;font-weight:800;font-size:16px;line-height:1;background:#fff;color:#16213A;padding:6px 16px 6px 6px;border-radius:16px}.chip img{width:36px;height:36px;border-radius:10px}
.hero h1{font-family:"Nanum Myeongjo",serif;font-weight:800;font-size:clamp(46px,6vw,84px);line-height:1.12;letter-spacing:-.03em;margin:26px 0 22px}.hero h1 small{display:block;font-family:"Pretendard Variable",Pretendard,sans-serif;font-size:clamp(18px,1.6vw,24px);font-weight:600;letter-spacing:-.02em;color:#E1E8FF;margin-bottom:14px}
.hero p{font-size:clamp(17px,1.4vw,20px);line-height:1.65;color:#D5DEFB;margin:0 0 34px;max-width:470px}.hero .btn.main{background:#fff;color:#0436C9}
.hstats{display:flex;gap:clamp(20px,3vw,44px);margin-top:clamp(32px,5vh,52px);padding-top:24px;border-top:1px solid rgba(255,255,255,.25)}.hstats b{display:block;font-size:clamp(20px,1.8vw,26px);font-weight:800;line-height:1.1}.hstats span{display:block;margin-top:6px;font-size:14px;color:#C9D4F8}
.stage{position:relative;display:flex;justify-content:center;padding:20px 0}.stage .phone{--w:clamp(240px,min(23vw,38vh),300px);z-index:1;box-shadow:0 30px 70px rgba(2,16,70,.45)}
.lv{position:absolute;z-index:2;display:flex;align-items:center;gap:10px;background:#fff;color:#16213A;border-radius:16px;padding:11px 15px;font-size:15px;font-weight:700;box-shadow:0 18px 40px rgba(2,16,70,.3);white-space:nowrap;animation:lvp .7s cubic-bezier(.3,1.4,.5,1) var(--d) backwards,lvb 5s ease-in-out calc(var(--d) + .7s) infinite}.lv em{font-style:normal;color:#D7263D}
@keyframes lvp{from{opacity:0;transform:translateY(14px) scale(.85)}}@keyframes lvb{50%{transform:translateY(-8px)}}
.scn{padding:clamp(64px,8vw,110px) 0;background:#fff}
.row{display:grid;grid-template-columns:1fr 1fr;gap:clamp(24px,5vw,80px);align-items:center;padding:clamp(28px,4vw,48px) 0}.row.rev .tx{order:2}.row .tx{max-width:460px;justify-self:end}.row.rev .tx{justify-self:start}
.row .k{font-size:clamp(16px,1.3vw,19px);color:#6B7486;font-weight:600;margin:0 0 14px}.row h3{font-family:"Nanum Myeongjo",serif;font-size:clamp(32px,3.6vw,50px);line-height:1.22;letter-spacing:-.03em;font-weight:800;margin:0}.row h3 em{font-style:normal;color:#0436C9}
.row .vis{position:relative;display:flex;justify-content:center;background:#EEF1F5;border-radius:36px;padding:clamp(32px,4vw,56px) 0 0;overflow:hidden;height:clamp(420px,46vw,620px)}.row .phone{--w:clamp(230px,22vw,300px);box-shadow:0 24px 50px rgba(22,33,58,.16)}
.ov{position:absolute;z-index:3;pointer-events:none}.cardx{background:#fff;border-radius:20px;box-shadow:0 18px 40px rgba(22,33,58,.18);padding:16px 18px;color:#16213A}
.cardx>b{display:block;font-size:15px;margin:0 0 10px}
.cnt{right:6%;top:20%;text-align:right;min-width:150px;white-space:nowrap}.cnt small{display:block;font-size:13px;color:#6B7486;font-weight:600}.cnt b{display:inline!important;font-family:"Nanum Myeongjo",serif;font-size:clamp(40px,4vw,54px);font-weight:800;color:#0436C9;font-variant-numeric:tabular-nums;line-height:1.1}.cnt span{font-size:15px;color:#6B7486;margin-left:4px}
.bot{left:50%;bottom:26px;transform:translateX(-50%);width:min(86%,360px)}
.ty{display:flex;gap:8px;flex-wrap:wrap}.ty i{font-style:normal;font-size:14px;font-weight:700;border-radius:99px;padding:8px 13px;background:#EEF1F5;color:#6B7486}
.on .ty i{animation:tyh 6s infinite;animation-delay:calc(var(--i)*2s)}@keyframes tyh{0%,4%{background:#EEF1F5;color:#6B7486}8%,30%{background:#0436C9;color:#fff}34%,100%{background:#EEF1F5;color:#6B7486}}
.dx p{display:grid;grid-template-columns:38px 1fr;gap:6px;margin:0;padding:7px 0;font-size:14px;line-height:1.45;border-top:1px solid #E6EAF0}.dx p:first-of-type{border-top:0}.dx p strong{font-weight:700}.dx p strong.w{color:#D7263D}
.on .dx p{animation:dxi 7s cubic-bezier(.2,.8,.2,1) infinite;animation-delay:calc(var(--i)*.45s)}@keyframes dxi{0%,4%{opacity:0;transform:translateY(10px)}12%,86%{opacity:1;transform:none}94%,100%{opacity:0}}
.lvl p{display:grid;grid-template-columns:40px 1fr;align-items:center;margin:0;padding:5px 0;font-size:14px;font-weight:600}.lvl .sg{display:grid;grid-template-columns:repeat(5,1fr);gap:4px}.lvl .sg i{height:9px;border-radius:3px;background:#D9DEE7}.lvl .sg i.f{background:#16213A;transform-origin:left}
.on .lvl .sg i.f{animation:lvf 6.5s infinite;animation-delay:calc(var(--i)*70ms)}@keyframes lvf{0%,3%{background:#D9DEE7}9%,86%{background:#16213A}94%,100%{background:#D9DEE7}}
.up p{display:flex;justify-content:space-between;align-items:center;margin:0;padding:7px 0;font-size:15px;font-weight:700;border-top:1px solid #E6EAF0}.up p:first-of-type{border-top:0}.up .n{position:relative;display:inline-block;color:#D7263D;font-variant-numeric:tabular-nums}
.up .n s,.up .n u{text-decoration:none}.up .n u{position:absolute;right:0;top:0;opacity:0;white-space:nowrap}.on .up .n s{animation:ups 6.5s infinite;animation-delay:calc(var(--i)*.4s)}.on .up .n u{animation:upu 6.5s infinite;animation-delay:calc(var(--i)*.4s)}
@keyframes ups{0%,18%{opacity:1}24%,100%{opacity:0}}@keyframes upu{0%,18%{opacity:0;transform:translateY(8px)}26%,88%{opacity:1;transform:none}96%,100%{opacity:0}}
.up .ix{display:flex;justify-content:space-between;align-items:baseline;margin-top:8px;padding-top:10px;border-top:1px solid #E6EAF0;font-size:14px;color:#6B7486}.up .ix b{font-family:"Nanum Myeongjo",serif;font-size:26px;color:#16213A}.up .ix em{font-style:normal;color:#D7263D;font-weight:700;margin-right:6px;opacity:0}.on .up .ix em{animation:upu 6.5s 1.4s infinite}
.rk p{display:grid;grid-template-columns:22px 1fr auto;margin:0;padding:7px 0;font-size:15px;border-top:1px solid #E6EAF0}.rk p:first-of-type{border-top:0}.rk p.me{color:#D7263D;font-weight:700}.rk p span:last-child{font-family:"Nanum Myeongjo",serif;font-weight:800;font-size:18px}
.on .rk p{animation:dxi 7s cubic-bezier(.3,1.3,.5,1) infinite;animation-delay:calc(var(--i)*.35s)}
.note{padding:clamp(72px,9vw,110px) 0}.note .card{max-width:760px;margin:0 auto;background:#fff;border-radius:28px;padding:clamp(28px,4vw,44px);display:grid;grid-template-columns:auto 1fr;gap:20px;align-items:start}
.note svg{width:30px;height:30px;stroke:#0436C9;fill:none;stroke-width:1.8;stroke-linecap:round}.note h3{margin:0 0 8px;font-size:20px;font-weight:800}.note p{margin:0;line-height:1.7;color:#4A5468}
.end{text-align:center;padding:clamp(80px,10vw,120px) 24px;background:#16213A;color:#fff}.end img{width:92px;height:92px;border-radius:24px;margin:0 auto 24px}.end h2{font-family:"Nanum Myeongjo",serif;font-size:clamp(30px,4.2vw,50px);font-weight:800;letter-spacing:-.03em;margin:0 0 30px}.end .btn.main{background:#fff;color:#16213A}.end small{display:block;margin-top:24px;opacity:.6}
@media (prefers-reduced-motion:reduce){.lv,.on .ov *{animation:none!important}.up .n s{opacity:0}.up .n u,.up .ix em{opacity:1}}
@media(max-width:900px){.hero .in{grid-template-columns:minmax(0,1fr)}.hero .in>*,.row>*{min-width:0}.stage{max-width:380px;width:100%;margin:8px auto 0}.hstats{gap:18px}.hstats b{font-size:19px}.hstats span{font-size:13px}.stage{margin-top:8px}.lv{font-size:13px;padding:9px 12px}
.row{grid-template-columns:minmax(0,1fr)}.row.rev .tx{order:0}.row .tx,.row.rev .tx{justify-self:start}.row .vis{height:460px}.row .phone{--w:240px}.cnt{right:5%;top:14%;min-width:0}.cnt b{font-size:38px}}"""
# 장면마다 움직임 하나(캡처 속 시연 값 그대로)
LV = [("논리", 4), ("언어", 4), ("발상", 4), ("수리", 3), ("기억", 3), ("공간", 2)]   # 처방 화면 '근육별 단계'
OVER = {
 "criteria": '<div class="ov cnt cardx"><small>두뇌 지수</small><b data-to="67">0</b><span>/ 100</span></div>',   # 결과지 제2회 두뇌 지수 67
 "drill-matrix": '<div class="ov bot cardx"><b>그림으로 푸는 문제</b><div class="ty">' + "".join(f'<i style="--i:{i}">{e(t)}</i>' for i, t in enumerate(["도형 행렬", "자리 배치", "성냥개비"])) + '</div></div>',
 "analysis": '<div class="ov bot cardx dx"><b>근육별 진단</b>' + "".join(f'<p style="--i:{i}"><strong class="{"w" if i == 0 else ""}">{e(k)}</strong><span>{e(t)}</span></p>' for i, (k, t) in enumerate([("공간", "도형 돌리기 문제를 많이 놓쳤어요."), ("수리", "정답률 67%예요."), ("기억", "정답률 67%예요.")])) + '</div>',
 "home": '<div class="ov bot cardx lvl"><b>근육별 단계</b>' + "".join(f'<p><span>{e(k)}</span><span class="sg">' + "".join(f'<i class="{"f" if j < v else ""}" style="--i:{i * 5 + j}"></i>' for j in range(5)) + '</span></p>' for i, (k, v) in enumerate(LV)) + '</div>',
 "result": '<div class="ov bot cardx up">' + "".join(f'<p style="--i:{i}"><span>{e(k)}</span><span class="n"><s>{a_}단계</s><u>{a_} → {b_}단계</u></span></p>' for i, (k, a_, b_) in enumerate([("발상", 3, 4), ("기억", 2, 3), ("공간", 1, 2)])) + '<div class="ix"><span>두뇌 지수</span><span><em>+10</em><b>67</b> / 100</span></div></div>',
 "friends": '<div class="ov bot cardx rk"><b>두뇌 지수 순위</b>' + "".join(f'<p class="{"me" if me else ""}" style="--i:{i}"><span>{i + 1}</span><span>{e(n)}</span><span>{v}</span></p>' for i, (n, v, me) in enumerate([("민지", 80, 0), ("도윤", 70, 0), ("서연 (나)", 67, 1), ("준호", 63, 0)])) + '</div>',
 "log": '<div class="ov cnt cardx"><small>연속</small><b data-to="7">0</b><span>일</span></div>',
}
BS_JS = """const bso=new IntersectionObserver(es=>es.forEach(x=>{x.target.classList.toggle('on',x.isIntersecting);const c=x.target.querySelector('.cnt b');if(!c||!x.isIntersecting||c.dataset.run)return;c.dataset.run=1;const to=+c.dataset.to;if(matchMedia('(prefers-reduced-motion: reduce)').matches){c.textContent=to;return}const t0=performance.now(),f=t=>{const p=Math.min(1,(t-t0)/1400);c.textContent=Math.round(to*(1-Math.pow(1-p,3)));if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)}),{threshold:.35});document.querySelectorAll('.vis').forEach(v=>bso.observe(v));"""
def bs_hl(t, w): return br(t).replace(e(w), f"<em>{e(w)}</em>", 1) if w else br(t)
rows = "".join(f'<div class="row r{" rev" if i % 2 else ""}"><div class="tx"><p class="k">{e(sc["kicker"])}</p><h3>{bs_hl(sc["title"], sc.get("hl"))}</h3></div><div class="vis">{phone(S[sc["screen"]], sc["kicker"])}{OVER.get(sc["screen"], "")}</div></div>' for i, sc in enumerate(m["scenes"]))
_ht = [x.strip() for x in m["hero_title"].split("/")]
body = f"""<header class="hero"><div class="in"><div class="r"><span class="chip"><img src="icon.png" alt="">{e(a['ko_name'])}</span><h1><small>{e(_ht[0])}</small>{e(_ht[1])}</h1><p>{e(m['hero_sub'])}</p>{store_btn(a)}
<div class="hstats">{''.join(f'<div><b>{e(n)}</b><span>{e(l)}</span></div>' for n, l in m['stats'])}</div></div>
<div class="stage r d1"><span class="lv" style="left:0;top:34%;--d:.6s">발상 <em>3 → 4단계</em></span><span class="lv" style="right:0;top:52%;--d:1.3s">기억 <em>2 → 3단계</em></span><span class="lv" style="left:2%;top:72%;--d:2s">공간 <em>1 → 2단계</em></span>{phone(S['sheet'], '두뇌 검사 결과지 내 식스팩')}</div></div></header>
<section class="scn"><div class="in">{rows}</div></section>
<section class="note"><div class="in"><div class="card r"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16.5v.01"/></svg><div><h3>{e(m['note_t'])}</h3><p>{e(m['note'])}</p></div></div></div></section>
<section class="end r"><img src="icon.png" alt=""><h2>{e(m['cta'])}</h2>{store_btn(a)}<small><a href="{e(a['privacy'])}">{e(C['LINK_PRIVACY'])}</a></small></section>"""
write(a, css, body, BS_JS)

# ───────────────────────── 오피스킷: 도구형 ─────────────────────────
a = A["officekit"]; m = a["m"]; S = a["shots"]; sc = {x["screen"]: x for x in m["scenes"]}
ICON = {"scan": '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3M4 12h16"/>',
        "pdfCompress": '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M12 11v7m-3-3 3 3 3-3"/>', "imageCompress": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 16 5-5 4 4 3-3 6 6M12 3v6m-2-2 2 2 2-2"/>',
        "imageConvert": '<path d="M4 7h13l-3-3M20 17H7l3 3"/>', "photoToPDF": '<rect x="3" y="4" width="10" height="10" rx="2"/><path d="M11 10h10v10H11zM15 14h2"/>',
        "pdfMerge": '<path d="M6 3h6v8H6zM12 13h6v8h-6zM9 11v3a2 2 0 0 0 2 2h1"/>', "pdfPages": '<rect x="4" y="3" width="7" height="9" rx="1"/><rect x="13" y="12" width="7" height="9" rx="1"/><path d="M14 6h5m-2-2 2 2-2 2M10 18H5m2 2-2-2 2-2"/>',
        "pdfToImage": '<path d="M7 3h7l5 5v13H7z"/><path d="m9 18 3-3 2 2 2-2 1 1"/>',
        "stamp": '<circle cx="12" cy="9" r="5"/><path d="M5 20h14M7 16h10"/>', "pdfLock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
        "qrMake": '<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><path d="M14 14h2v2h-2zM18 18h2v2h-2zM14 20h2M20 14v2"/>',
        "cutout": '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><circle cx="12" cy="10" r="3"/><path d="M7 18a5 5 0 0 1 10 0"/>',
        "forms": '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 12h6M10 15h6M10 18h3"/>',
        "videoCompress": '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="m16 10 5-3v10l-5-3M9.5 9v6m-2-2 2 2 2-2"/>',
        "videoAudio": '<path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 11v2"/>',
        "watermark": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="m7 11 4-4M7 17l10-10M13 17l4-4"/>'}
tiles = "".join(f"""<div class="tool r d{i%3}"><svg viewBox="0 0 24 24">{ICON[k]}</svg><b>{e(t)}</b><span>{e(s)}</span></div>""" for i, (k, t, s) in enumerate(TOOLS))
css = PRETENDARD + """body{font-family:"Pretendard Variable",Pretendard,sans-serif;background:#fff;color:#0F1424}nav{background:rgba(255,255,255,.85);border-bottom:1px solid #EEF0F4}
.hero{padding:clamp(40px,7vh,88px) 0 0;text-align:center;overflow:hidden}.hero .chip{display:inline-flex;align-items:center;gap:10px;font-weight:700;color:#315DFE}.hero .chip img{width:40px;height:40px;border-radius:10px}
.hero h1{font-size:clamp(40px,5.4vw,76px);line-height:1.1;letter-spacing:-.05em;font-weight:800;margin:22px 0 18px}.hero p{font-size:clamp(17px,1.4vw,20px);line-height:1.6;color:#5B6478;margin:0 auto 30px;max-width:560px}
.btn.main{background:#315DFE;color:#fff}.hero .stage{display:flex;justify-content:center;gap:clamp(16px,2.4vw,32px);margin-top:clamp(0px,2vh,24px);padding-top:48px;height:clamp(408px,calc(46vh + 48px),518px);overflow:hidden}.hero .stage .phone{--w:clamp(230px,22vw,290px)}.hero .stage .phone:first-child{--w:clamp(200px,19vw,250px);margin-top:70px}
.hero .stage{position:relative}.fx .ft{display:inline-block;font-size:11px;font-weight:900;color:#fff;background:#E5484D;border-radius:6px;padding:4px 6px;margin-right:8px;vertical-align:1px}.fx .ft.j{background:#315DFE}.fx .ft.h{background:#2BA37A}.scan{position:absolute;left:6%;right:6%;height:3px;top:6%;border-radius:2px;background:linear-gradient(90deg,transparent,#7EA0FF,transparent);box-shadow:0 0 22px 6px rgba(49,93,254,.45);animation:scan 3.4s ease-in-out infinite}@keyframes scan{0%{top:6%;opacity:0}12%,88%{opacity:1}100%{top:94%;opacity:0}}@media(max-width:700px){.hero .stage .fx:nth-of-type(3){display:none}.hero .stage .fx:nth-of-type(1){left:2%!important;top:0!important}.hero .stage .fx:nth-of-type(2){right:2%!important;top:auto!important;bottom:8px}}.tool:hover svg{animation:tb .5s}@keyframes tb{40%{transform:translateY(-6px) rotate(-6deg)}}.size{padding:clamp(80px,11vw,140px) 0;background:#0F1424;color:#fff}.size .in{display:grid;grid-template-columns:1fr 1fr;gap:60px;align-items:center}.size h2{font-size:clamp(32px,4.6vw,54px);letter-spacing:-.05em;line-height:1.15;margin:0 0 40px;font-weight:800}
.num{font-size:clamp(64px,10vw,124px);font-weight:800;letter-spacing:-.06em;font-variant-numeric:tabular-nums;color:#7EA0FF;line-height:1}.num .u{font-size:.3em;margin-left:10px;letter-spacing:0}.num small{font-size:.4em;color:#9AA4BA;margin-left:6px}
.bars{margin-top:34px;display:grid;gap:14px}.bar{display:grid;grid-template-columns:70px 1fr;gap:14px;align-items:center;font-size:15px;color:#9AA4BA}.bar i{display:block;height:16px;border-radius:8px;background:#2A3350;position:relative;overflow:hidden}
.bar i:after{content:"";position:absolute;inset:0;width:var(--p);background:var(--c);border-radius:8px;transition:width 1.6s cubic-bezier(.2,.7,.2,1)}.size:not(.go) .bar.after i:after{width:100%}
.size .vis{display:flex;gap:24px;justify-content:center;align-items:flex-start}.size .phone{--w:clamp(200px,min(19vw,34vh),250px)}.size .phone:last-child{margin-top:64px}
.tools{padding:clamp(80px,11vw,140px) 0}.tools h2{text-align:center;font-size:clamp(32px,4.6vw,54px);letter-spacing:-.05em;margin:0 0 50px;font-weight:800}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.tool{background:#F5F7FB;border-radius:26px;padding:28px 24px;min-height:190px;display:flex;flex-direction:column;transition:transform .2s,background .2s}.tool:hover{transform:translateY(-4px);background:#EDF1FF}
.tool svg{width:34px;height:34px;fill:none;stroke:#315DFE;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;margin-bottom:auto}.tool b{font-size:19px;letter-spacing:-.02em;margin-top:30px}.tool span{font-size:14px;color:#5B6478;margin-top:6px}
.tool:first-child{grid-column:span 2;grid-row:span 2;background:#315DFE;color:#fff}.tool:last-child{grid-column:span 2}.tool:first-child svg{stroke:#fff;width:52px;height:52px}.tool:first-child b{font-size:30px}.tool:first-child span{color:#C9D5FF;font-size:17px}
.feat{padding:clamp(72px,10vw,120px) 0;border-top:1px solid #EEF0F4}.feat .in{display:grid;grid-template-columns:1fr 1fr;gap:70px;align-items:center}.feat.rev .tx{order:2}.feat .vis{display:flex;justify-content:center}.feat .phone{--w:clamp(220px,min(22vw,38vh),280px)}.feat .vis.two{gap:24px;align-items:flex-start}.feat .vis.two .phone{--w:clamp(190px,min(18vw,33vh),240px)}.feat .vis.two .phone:last-child{margin-top:64px}
.feat .k{color:#315DFE;font-weight:700}.feat h3{font-size:clamp(30px,4vw,48px);letter-spacing:-.05em;line-height:1.18;margin:14px 0 18px;font-weight:800}.feat p{font-size:18px;color:#5B6478;line-height:1.7;margin:0;max-width:430px}
.end{padding:120px 24px;text-align:center;background:#F5F7FB}.end img{width:96px;height:96px;border-radius:24px;margin:0 auto 24px}.end h2{font-size:clamp(30px,4.6vw,52px);letter-spacing:-.05em;margin:0 0 30px;font-weight:800}.end small{display:block;margin-top:20px;color:#8A93A6}.end small a{text-decoration:underline}
@media(max-width:900px){.size .in,.feat .in{grid-template-columns:1fr}.feat.rev .tx{order:0}.size .in,.feat .in{grid-template-columns:minmax(0,1fr)}.grid{grid-template-columns:1fr 1fr;gap:10px}.tool{min-height:160px;padding:22px 18px}.tool:first-child,.tool:last-child{grid-column:span 2;grid-row:auto}.tool:first-child{min-height:200px}.hero .stage{height:340px;gap:14px;margin-top:50px}.hero .stage .phone{--w:175px}.hero .stage .phone:first-child{--w:150px;margin-top:60px}.size .vis{gap:14px}.size .phone{--w:150px}.size .phone:last-child{margin-top:40px}.feat .vis.two{gap:14px}.feat .vis.two .phone{--w:min(150px,41vw)}.feat .vis.two .phone:last-child{margin-top:40px}.bar{grid-template-columns:60px minmax(0,1fr)}}"""
OK2 = {"forms": ("resume", "이력서 미리보기"), "video": ("audio", "소리 뽑기 결과")}  # 구간에 두 번째 폰
feats = "".join(f"""<section class="feat{' rev' if i % 2 else ''}"><div class="in"><div class="tx r"><span class="k">{e(sc[k]['kicker'])}</span><h3>{br(sc[k]['title'])}</h3><p>{e(sc[k]['body'])}</p></div><div class="vis{' two' if k in OK2 else ''} r d1">{phone(S[k], sc[k]['kicker'])}{phone(S[OK2[k][0]], OK2[k][1]) if k in OK2 else ''}</div></div></section>""" for i, k in enumerate(["stamp", "forms", "fill", "video", "watermark", "lock", "scan", "redact"]))
body = f"""<header class="hero"><div class="in r"><span class="chip"><img src="icon.png" alt="">{e(a['ko_name'])}</span><h1>{br(m['hero_title'])}</h1><p>{e(m['hero_sub'])}</p>{store_btn(a)}</div>
<div class="stage fade r d1"><span class="fx" style="left:12%;top:22%"><b class="ft">PDF</b>1.1MB → 279KB</span><span class="fx" style="right:11%;top:14%;animation-delay:-1.6s"><b class="ft j">JPG</b>4.1MB</span><span class="fx" style="right:16%;top:52%;animation-delay:-3s"><b class="ft h">HEIC</b>→ JPG</span>{phone(S['library'],'보관함')}<div class="phone"><img src="{S['home']}" alt="홈" loading="lazy"><i class="scan"></i></div></div></header>
<section class="size" id="size"><div class="in"><div class="r"><h2>{e(C['OK_COMPARE_T'])}</h2><div class="num"><span id="kb">1,100</span><small class="u">KB</small></div>
<div class="bars"><div class="bar"><span>{e(C['OK_BEFORE'])}</span><i style="--p:100%;--c:#5B6478"></i></div><div class="bar after"><span>{e(C['OK_AFTER'])}</span><i style="--p:25%;--c:#7EA0FF"></i></div></div></div>
<div class="vis r d1">{phone(S['compress'],'용량 줄이기 결과')}{phone(S['compare'],'화질 비교')}</div></div></section>
<section class="tools"><div class="in"><h2 class="r">{e(C['OK_TOOLS_T'])}</h2><div class="grid">{tiles}</div></div></section>
{feats}
<section class="end r" style="background:linear-gradient(rgba(245,247,251,.8),rgba(245,247,251,.9)),url({a['mood']}) center/cover"><img src="icon.png" alt=""><h2>{e(m['cta'])}</h2>{store_btn(a)}<small><a href="{e(a['privacy'])}">{e(C['LINK_PRIVACY'])}</a></small></section>"""
js = """const sz=document.getElementById('size'),kb=document.getElementById('kb');new IntersectionObserver((es,ob)=>{if(!es[0].isIntersecting)return;ob.disconnect();sz.classList.add('go');const t0=performance.now();
const f=t=>{const p=Math.min(1,(t-t0)/1600),v=Math.round(1100-(1100-279)*(1-Math.pow(1-p,3)));kb.textContent=v.toLocaleString();if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)},{threshold:.4}).observe(sz);"""
write(a, css, body, js)

# ───────────────────────── 맺음: 에디토리얼형 ─────────────────────────
a = A["maejeum"]; m = a["m"]; S = a["shots"]
steps = [("MJ_S1", "web"), ("MJ_S2", "money"), ("MJ_S3", "settle"), ("MJ_S4", None), ("MJ_S5", "tasks"), ("MJ_S6", None)]
tl = "".join(f"""<li class="r"><div class="when">{e(C[k])}</div><div class="what"><p>{e(C[k + '_B'])}</p>{phone(S[s], C[k], "wb" if s == "web" else "") if s else ''}</div></li>""" for k, s in steps)
css = """@import url('https://fonts.googleapis.com/css2?family=Nanum+Myeongjo:wght@400;700;800&display=swap');""" + PRETENDARD + """
body{font-family:"Pretendard Variable",Pretendard,sans-serif;background:#F7F5F0;color:#2B2B2D}nav{background:rgba(247,245,240,.88)}.serif{font-family:"Nanum Myeongjo",serif}
.r{transform:translateY(14px);transition-duration:1.3s}
.hero{padding:clamp(40px,7vh,96px) 0 0;text-align:center;overflow:hidden}.hero img.knot{width:72px;height:72px;border-radius:18px;margin:0 auto 26px}.hero .eyebrow{letter-spacing:.3em;font-size:13px;color:#4A5C52}
.hero h1{font-family:"Nanum Myeongjo",serif;font-weight:800;font-size:clamp(36px,4.8vw,64px);line-height:1.32;letter-spacing:-.02em;margin:20px 0 20px}.hero p{font-size:clamp(16px,1.3vw,19px);line-height:1.7;color:#6E6A63;margin:0 auto 32px;max-width:520px}
.btn.main{background:#4A5C52;color:#fff}.smoke{width:60px;height:90px;margin:0 auto -6px}.smoke svg{width:100%;height:100%;overflow:visible}.smoke path{fill:none;stroke:#A9A396;stroke-width:1.2;stroke-linecap:round;opacity:0;stroke-dasharray:120;stroke-dashoffset:120;animation:smk 7s ease-in-out infinite}.smoke path+path{animation-delay:3.5s}@keyframes smk{0%{stroke-dashoffset:120;opacity:0;transform:translateY(8px)}30%{opacity:.7}70%{opacity:.35}100%{stroke-dashoffset:0;opacity:0;transform:translateY(-14px)}}.tl ol:after{content:"";position:absolute;left:170px;top:8px;width:1px;height:calc((100% - 16px)*var(--p,0));background:#4A5C52}.tl li:before{transition:background .8s,box-shadow .8s}.tl li:not(.on):before{background:#CFC8BA}.hero .rule{width:1px;height:48px;background:#BDB6A8;margin:44px auto 0}
.hero .stage{display:flex;justify-content:center;gap:clamp(16px,2.6vw,36px);margin-top:0;padding-top:40px;height:clamp(380px,calc(44vh + 40px),500px);overflow:hidden}.hero .stage .phone{--w:clamp(210px,20vw,262px);box-shadow:0 24px 60px rgba(60,55,45,.18)}.hero .stage .phone:first-child{margin-top:56px}
.stats{display:grid;grid-template-columns:repeat(3,1fr);margin-top:0;border-top:1px solid #DDD7CB;border-bottom:1px solid #DDD7CB}.stats div{padding:clamp(36px,4vw,52px) 20px;text-align:center}.stats div+div{border-left:1px solid #DDD7CB}
.stats b{display:block;font-family:"Nanum Myeongjo",serif;font-weight:800;font-size:clamp(22px,2.3vw,30px);color:#4A5C52;margin-bottom:6px}.stats span{font-size:15px;color:#6E6A63}
.tl{padding:clamp(88px,11vw,140px) 0 clamp(56px,7vw,90px)}.tl h2{font-family:"Nanum Myeongjo",serif;font-weight:800;text-align:center;font-size:clamp(30px,4.4vw,48px);margin:0 0 90px}
.tl ol{list-style:none;margin:0 auto;padding:0;max-width:860px;position:relative}.tl ol:before{content:"";position:absolute;left:170px;top:8px;bottom:8px;width:1px;background:#CFC8BA}
.tl li{display:grid;grid-template-columns:170px 1fr;gap:56px;margin-bottom:clamp(56px,7vw,96px);position:relative}.tl li:before{content:"";position:absolute;left:165px;top:10px;width:11px;height:11px;border-radius:6px;background:#4A5C52;box-shadow:0 0 0 7px #F7F5F0}
.tl .when{font-family:"Nanum Myeongjo",serif;font-weight:800;font-size:22px;text-align:right;padding-right:10px;color:#4A5C52;padding-top:2px}.tl .what{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:clamp(32px,5vw,64px);align-items:start}.tl .what p{font-size:clamp(17px,1.4vw,19px);line-height:1.85;margin:0;color:#3C3B3A;max-width:380px}.tl .phone{--w:clamp(200px,17vw,230px);box-shadow:0 20px 50px rgba(60,55,45,.16)}.tl .phone.wb img{object-fit:contain;object-position:top;background:#fff}
.why{padding:100px 0;background:#EFECE5}.why .grid{display:grid;grid-template-columns:repeat(3,1fr);gap:50px}.why h4{font-family:"Nanum Myeongjo",serif;font-size:22px;font-weight:800;margin:0 0 14px;color:#4A5C52}.why p{margin:0;line-height:1.8;color:#5D5A55}
.end{padding:130px 24px;text-align:center}.end img{width:80px;height:80px;border-radius:20px;margin:0 auto 30px}.end h2{font-family:"Nanum Myeongjo",serif;font-weight:800;font-size:clamp(28px,4vw,44px);margin:0 0 34px}.end small{display:block;margin-top:20px;color:#8E887D}.end small a{text-decoration:underline}
@media(max-width:820px){.tl .what{grid-template-columns:1fr}.tl .what p{margin-bottom:24px}.tl ol:before,.tl ol:after{left:8px}.tl li{grid-template-columns:1fr;gap:12px;padding-left:36px}.tl li:before{left:3px}.tl .when{text-align:left}.why .grid,.stats{grid-template-columns:1fr}.stats div+div{border-left:0;border-top:1px solid #DDD7CB}.stats div{padding:34px 20px}.hero .stage{gap:14px;height:400px}.hero .stage .phone{--w:165px}.hero .stage .phone:first-child{margin-top:44px}.tl .phone{--w:210px}}"""
body = f"""<header class="hero"><div class="in r"><div class="smoke"><svg viewBox="0 0 60 90"><path d="M30 88 C 22 70, 38 58, 30 44 S 24 18, 32 2"/><path d="M30 88 C 38 72, 22 60, 30 46 S 36 20, 28 4"/></svg></div><img class="knot" src="icon.png" alt="{e(a['ko_name'])}"><div class="eyebrow">{e(a['ko_name'])}</div><h1>{br(m['hero_title'])}</h1><p>{e(m['hero_sub'])}</p>{store_btn(a)}<div class="rule"></div></div>
<div class="stage fade r d1">{phone(S['funeral'],'장례 정보')}{phone(S['obit_app'],'부고 보내기')}</div></header>
<div class="in"><div class="stats">{''.join(f'<div class="r d{i}"><b>{e(n)}</b><span>{e(l)}</span></div>' for i,(n,l) in enumerate(m['stats']))}</div></div>
<section class="tl"><div class="in"><h2 class="r">{e(C['MJ_TL_T'])}</h2><ol>{tl}</ol></div></section>
<section class="why"><div class="in grid">{''.join(f'<div class="r d{i}"><h4>{e(w["title"])}</h4><p>{e(w["body"])}</p></div>' for i,w in enumerate(m['why']))}</div></section>
<section class="end r" style="background:linear-gradient(rgba(247,245,240,.82),rgba(247,245,240,.9)),url({a['mood']}) center/cover"><img src="icon.png" alt=""><h2>{e(m['cta'])}</h2>{store_btn(a)}<small><a href="{e(a['privacy'])}">{e(C['LINK_PRIVACY'])}</a></small></section>"""
write(a, css, body, "const tl=document.querySelector('.tl ol');const tf=()=>{const r=tl.getBoundingClientRect();tl.style.setProperty('--p',Math.min(1,Math.max(0,(innerHeight*.6-r.top)/r.height)))};addEventListener('scroll',tf,{passive:true});tf();")

# ───────────────────────── Reckoner: 전광판형 ─────────────────────────
a = A["reckoner"]; m = a["m"]; S = a["shots"]; sc = {x["screen"]: x for x in m["scenes"]}
SPORTS = [("탁구", "11", "RK_TT"), ("배드민턴", "21", "RK_BD"), ("피클볼", "11", "RK_PB"), ("라켓볼", "15", "RK_RB")]
tabs = "".join(f'<button class="tab{" on" if i == 0 else ""}" data-i="{i}">{e(n)}</button>' for i, (n, _, _) in enumerate(SPORTS))
css = PRETENDARD + """body{font-family:"Pretendard Variable",Pretendard,sans-serif;background:#F1EEE7;color:#141414}nav{background:rgba(241,238,231,.86)}
.chip{display:inline-flex;align-items:center;gap:10px;font-weight:800;font-size:16px;line-height:1;color:#fff;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.18);backdrop-filter:blur(8px);padding:6px 16px 6px 6px;border-radius:16px;box-shadow:0 6px 18px rgba(20,20,20,.06)}.chip img{width:36px;height:36px;border-radius:10px}
.btn.main{background:#FF5B14;color:#fff}
.hero{padding:clamp(56px,9vh,110px) 0 clamp(64px,9vh,120px);overflow:hidden;color:#fff;background:linear-gradient(90deg,rgba(12,12,12,.86) 0%,rgba(12,12,12,.62) 48%,rgba(12,12,12,.25) 100%),var(--bg) center/cover;margin-top:-62px;padding-top:calc(62px + clamp(56px,9vh,110px))}nav{background:transparent;color:#fff}nav.solid{background:rgba(241,238,231,.9);color:#141414}.hero .in{display:grid;grid-template-columns:1fr 1.05fr;gap:40px;align-items:center}
.hero h1{font-size:clamp(42px,5.4vw,76px);line-height:1.1;letter-spacing:-.05em;font-weight:900;margin:24px 0 20px}.hero p{font-size:clamp(17px,1.4vw,20px);line-height:1.6;color:rgba(255,255,255,.78);margin:0 0 34px;max-width:440px}
.hstats{display:flex;gap:clamp(20px,3vw,40px);margin-top:clamp(32px,5vh,52px);padding-top:24px;border-top:1px solid rgba(255,255,255,.2)}.hstats b{display:block;font-size:clamp(19px,1.7vw,24px);font-weight:900;letter-spacing:-.04em;color:#fff;line-height:1.1}.hstats span{display:block;margin-top:4px;font-size:14px;color:rgba(255,255,255,.65)}
.stage{position:relative;height:clamp(300px,34vw,420px)}.fx.dk{background:#141414;color:#fff}.fx.or{background:#FF5B14;color:#fff}.hero{position:relative}.ballx{position:absolute;left:0;bottom:16%;z-index:2;animation:bx 7s linear infinite;pointer-events:none}.bally{display:block;width:20px;height:20px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#fff,#e9e4da);box-shadow:0 6px 10px rgba(0,0,0,.35);animation:by .7s infinite}@keyframes bx{from{transform:translateX(-40px)}to{transform:translateX(calc(100vw + 40px))}}@keyframes by{0%,100%{transform:translateY(0);animation-timing-function:cubic-bezier(.3,.6,.6,1)}50%{transform:translateY(-130px);animation-timing-function:cubic-bezier(.4,0,.7,.4)}}.stage .land{--w:clamp(440px,48vw,700px);position:absolute;left:0;top:50%;transform:translateY(-50%) rotate(-4deg)}
.rules{background:#141414;color:#fff;padding:clamp(80px,10vw,130px) 0}.rules h2{font-size:clamp(32px,4vw,52px);font-weight:900;letter-spacing:-.045em;margin:0 0 36px;text-align:center}
.tabs{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin-bottom:clamp(36px,5vw,56px)}.tab{font-family:inherit;font-size:16px;font-weight:800;padding:12px 22px;border-radius:999px;border:1px solid #3a3a3a;background:transparent;color:#bdbdbd;cursor:pointer;transition:all .2s}.tab.on{background:#FF5B14;border-color:#FF5B14;color:#fff}
.board{display:grid;grid-template-columns:auto 1fr;gap:clamp(32px,5vw,72px);align-items:center;max-width:940px;margin:0 auto}
.flip{display:flex;gap:10px}.flip span{width:clamp(96px,10vw,140px);height:clamp(132px,13.6vw,190px);background:#232323;border-radius:18px;display:flex;align-items:center;justify-content:center;font-size:clamp(84px,9vw,128px);font-weight:900;letter-spacing:-.04em;position:relative;font-variant-numeric:tabular-nums;box-shadow:inset 0 -2px 0 rgba(255,255,255,.04)}
.flip span:after{content:"";position:absolute;left:0;right:0;top:50%;height:2px;background:#141414}.flip span.go{animation:flip .45s cubic-bezier(.3,.7,.3,1)}@keyframes flip{0%{transform:rotateX(70deg);opacity:.2}100%{transform:none;opacity:1}}
.board .lbl{font-size:14px;font-weight:800;color:#FF5B14;letter-spacing:.04em;margin-bottom:12px}.board p{font-size:clamp(19px,1.8vw,24px);line-height:1.6;margin:0;color:#e9e9e9}
.modes{padding:clamp(80px,10vw,130px) 0}.modes h2{font-size:clamp(32px,4vw,52px);font-weight:900;letter-spacing:-.045em;margin:0 0 clamp(40px,5vw,64px);text-align:center}
.mgrid{display:grid;grid-template-columns:minmax(0,.75fr) minmax(0,1.6fr);gap:clamp(16px,2.4vw,28px)}.mstack{display:grid;gap:clamp(16px,2.4vw,28px)}.mode{background:#fff;border-radius:32px;padding:clamp(24px,3vw,36px);display:flex;flex-direction:column}.mode .vis{flex:1;display:flex;align-items:center;justify-content:center}.mode .vis .phone{align-self:center}.mode.wide{display:grid;grid-template-columns:auto minmax(0,1fr);gap:clamp(28px,3.6vw,48px);align-items:center;padding:clamp(32px,3.6vw,44px)}.mode.wide .vis{padding:0}.mode.wide h3{margin-top:0}
.mode .phone{--w:clamp(170px,15vw,220px)}.mode .land{--w:clamp(250px,25vw,380px)}.mode h3{font-size:22px;font-weight:900;letter-spacing:-.03em;margin:26px 0 6px}.mode p{margin:0;color:#6c6862;line-height:1.6}
.feat{padding:clamp(40px,6vw,80px) 0 clamp(80px,10vw,120px)}.feat .in{display:grid;grid-template-columns:1fr 1fr;gap:clamp(40px,6vw,80px);align-items:center}.feat .vis{display:flex;justify-content:center}.feat .phone{--w:clamp(220px,min(22vw,38vh),280px)}
.feat .k{color:#FF5B14;font-weight:800}.feat h3{font-size:clamp(30px,3.8vw,46px);letter-spacing:-.05em;line-height:1.18;margin:14px 0 18px;font-weight:900}.feat p{font-size:18px;color:#5d5a55;line-height:1.7;margin:0;max-width:430px}
.remote{margin:0 auto clamp(80px,10vw,120px);max-width:1088px;width:calc(100% - 2*clamp(20px,5vw,56px));background:#fff;color:#141414;border-radius:clamp(28px,3.4vw,40px);padding:clamp(40px,5vw,64px);text-align:center}.remote h3{font-size:clamp(28px,3.4vw,42px);font-weight:900;letter-spacing:-.04em;margin:0 0 10px}.remote p{margin:0 0 clamp(36px,5vw,56px);font-size:18px;color:#6c6862}.rv{display:flex;align-items:center;justify-content:center;gap:clamp(12px,2.4vw,32px)}.rv figure{margin:0;display:flex;flex-direction:column;align-items:center;gap:14px}.rv figcaption{font-size:14px;font-weight:800;color:#6c6862}.rv .phone{--w:clamp(160px,15vw,210px)}.watch{--w:clamp(130px,12vw,170px);width:var(--w);aspect-ratio:422/514;background:#111;border-radius:calc(var(--w)*.3);padding:calc(var(--w)*.075);box-shadow:0 30px 60px rgba(0,0,0,.28),inset 0 0 0 2px #333}.watch img{width:100%;height:100%;object-fit:cover;border-radius:calc(var(--w)*.2)}.link{display:flex;align-items:center;gap:10px}.link i{width:clamp(16px,3vw,48px);border-top:2px dashed #cfcac2}.code{display:flex;gap:6px}.code b{width:clamp(34px,3.6vw,46px);height:clamp(44px,4.6vw,58px);border-radius:12px;background:#141414;color:#fff;display:flex;align-items:center;justify-content:center;font-size:clamp(22px,2.4vw,30px);font-weight:900}.code b:last-child{background:#FF5B14}.why{padding:0 0 clamp(80px,10vw,120px)}.why .grid{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}.why .grid div{border-top:3px solid #141414;padding-top:22px}.why h4{font-size:21px;font-weight:900;margin:0 0 10px;letter-spacing:-.03em}.why p{margin:0;color:#5d5a55;line-height:1.7}
.end{text-align:center;padding:clamp(80px,10vw,120px) 24px;background:#141414;color:#fff}.end img{width:92px;height:92px;border-radius:24px;margin:0 auto 24px}.end h2{font-size:clamp(30px,4.4vw,52px);font-weight:900;letter-spacing:-.045em;margin:0 0 30px}.end small{display:block;margin-top:20px;opacity:.6}.end small a{text-decoration:underline}
@media(max-width:900px){.hero .in,.board,.feat .in,.mgrid,.why .grid,.remote{grid-template-columns:1fr}.stage{height:240px}.stage .land{--w:min(96%,420px);left:50%;transform:translate(-50%,-50%) rotate(-4deg)}.rv{flex-direction:column}.link{flex-direction:column}.link i{width:0;height:24px;border-top:0;border-left:2px dashed #cfcac2}.board{justify-items:center;text-align:center}.mode .vis{min-height:0;padding:12px 0}.mode.wide{grid-template-columns:1fr}.mode .land{--w:min(100%,420px)}.feat.rev .tx{order:0}}"""
# v1.5(2026-11-24, 카드 #84) — 대진 짜기(Pro): 스토어 2~4장과 같은 작은 줄·큰 줄·화면, 좌우 번갈아.
css += """.draws{padding:clamp(80px,10vw,130px) 0}.draws h2{font-size:clamp(32px,4vw,52px);font-weight:900;letter-spacing:-.045em;margin:0 0 clamp(32px,5vw,56px);text-align:center}
.drow{display:grid;grid-template-columns:1fr 1fr;gap:clamp(24px,5vw,80px);align-items:center;padding:clamp(20px,3vw,40px) 0}.drow.rev .tx{order:2}.drow .tx{max-width:460px;justify-self:end}.drow.rev .tx{justify-self:start}
.drow .k{font-size:clamp(16px,1.3vw,19px);color:#6c6862;font-weight:700;margin:0 0 12px}.drow h3{font-size:clamp(32px,3.6vw,48px);line-height:1.18;letter-spacing:-.05em;font-weight:900;margin:0}.drow h3 em{font-style:normal;color:#FF5B14}
.drow .vis{display:flex;justify-content:center;background:#fff;border-radius:36px;padding:clamp(32px,4vw,56px) 0 0;overflow:hidden;height:clamp(420px,46vw,600px)}.drow .phone{--w:clamp(230px,22vw,290px)}
.pro{display:inline-block;font-size:13px;font-weight:800;color:#fff;background:#141414;border-radius:8px;padding:3px 9px;margin-bottom:14px}
@media(max-width:900px){.drow{grid-template-columns:1fr}.drow.rev .tx{order:0}.drow .tx,.drow.rev .tx{justify-self:start}.drow .vis{height:440px}.drow .phone{--w:240px}}"""
def hl_br(t, hl): return br(t).replace(e(hl), f"<em>{e(hl)}</em>", 1) if hl else br(t)
draws = "".join(f'''<div class="drow{" rev" if i % 2 else ""}"><div class="tx r"><p class="k">{e(x["small"])}</p><h3>{hl_br(x["big"], x["hl"])}</h3></div><div class="vis r d1">{phone(S[x["screen"]], x["big"].replace(" / ", " "))}</div></div>''' for i, x in enumerate(m["draws"]))
modes = f"""<div class="mgrid"><div class="mode tall r"><div class="vis">{phone(S['live'], C['RK_M1'])}</div><h3>{e(C['RK_M1'])}</h3><p>{e(C['RK_M1_B'])}</p></div>
<div class="mstack"><div class="mode wide r d1"><div class="vis">{land(S['farview'], C['RK_M2'])}</div><div class="t"><h3>{e(C['RK_M2'])}</h3><p>{e(C['RK_M2_B'])}</p></div></div>
<div class="mode wide r d2"><div class="vis">{land(S['facing'], C['RK_M3'])}</div><div class="t"><h3>{e(C['RK_M3'])}</h3><p>{e(C['RK_M3_B'])}</p></div></div></div></div>"""
rec = sc['record']
body = f"""<header class="hero" style="--bg:url({a['mood']})"><div class="in"><div class="r"><span class="chip"><img src="icon.png" alt="">{e(a['ko_name'])}</span><h1>{br(m['hero_title'])}</h1><p>{e(m['hero_sub'])}</p>{store_btn(a)}
<div class="hstats">{''.join(f'<div><b>{e(n)}</b><span>{e(l)}</span></div>' for n,l in m['stats'])}</div></div>
<div class="stage r d1">{land(S['farview'], '가로 멀리 보기')}<span class="fx dk" style="left:2%;top:4%">세트 1 : 1</span><span class="fx or" style="right:6%;top:0;animation-delay:-1.5s">듀스</span><span class="fx dk" style="right:2%;bottom:6%;animation-delay:-3s">매치 포인트</span></div></div></header>
<section class="rules"><div class="in"><h2 class="r">{e(C['RK_RULE_T'])}</h2><div class="tabs r">{tabs}</div>
<div class="board r"><div class="flip" id="flip"><span>1</span><span>1</span></div><div><div class="lbl" id="rl">{e(SPORTS[0][0])} · {SPORTS[0][1]}점</div><p id="rt">{e(C[SPORTS[0][2]])}</p></div></div></div></section>
<section class="draws"><div class="in"><h2 class="r">{e(m['draws_title'])}</h2>{draws}</div></section>
<section class="modes"><div class="in"><h2 class="r">{e(C['RK_MODE_T'])}</h2>{modes}</div></section>
<section class="feat"><div class="in"><div class="tx r"><span class="k">{e(rec['kicker'])}</span><h3>{br(rec['title'])}</h3><p>{e(rec['body'])}</p></div><div class="vis r d1">{phone(S['record'], rec['kicker'])}</div></div></section>
<section class="remote r"><div class="rt"><h3>{e(C['RK_REMOTE_T'])}</h3><p>{e(C['RK_REMOTE_B'])}</p></div>
<div class="rv"><figure>{phone(S['remote'], '다른 폰')}<figcaption>iPhone</figcaption></figure><div class="link"><i></i><div class="code"><b>4</b><b>2</b><b>7</b><b>1</b></div><i></i></div><figure><div class="watch"><img src="{S['watch']}" alt="Apple Watch" loading="lazy"></div><figcaption>Apple Watch</figcaption></figure></div></section>
<section class="why"><div class="in grid">{''.join(f'<div class="r d{i}"><h4>{e(w["title"])}</h4><p>{e(w["body"])}</p></div>' for i,w in enumerate(m['why']))}</div></section>
<section class="end r"><img src="icon.png" alt=""><h2>{e(m['cta'])}</h2>{store_btn(a)}<small><a href="{e(a['privacy'])}">{e(C['LINK_PRIVACY'])}</a></small></section>"""
js = f"""const SP={json.dumps([[n, p, C[k]] for n, p, k in SPORTS], ensure_ascii=False)};const fl=document.getElementById('flip');
function show(i){{const [n,p,t]=SP[i];const d=p.padStart(2,' ').split('');fl.innerHTML=d.map(c=>'<span class="go">'+c+'</span>').join('');document.getElementById('rl').textContent=n+' · '+p+'점';document.getElementById('rt').textContent=t;
document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('on',+b.dataset.i===i))}}
let cur=0,auto=setInterval(()=>{{const r=document.querySelector('.rules').getBoundingClientRect();if(r.top<innerHeight&&r.bottom>0){{cur=(cur+1)%SP.length;show(cur)}}}},3200);document.querySelectorAll('.tab').forEach(b=>b.onclick=()=>{{clearInterval(auto);cur=+b.dataset.i;show(cur)}});const nv=document.querySelector('nav'),hd=document.querySelector('.hero');const nf=()=>nv.classList.toggle('solid',scrollY>hd.offsetHeight-70);addEventListener('scroll',nf,{{passive:true}});nf();"""
write(a, css, body, js)

# ───────────────────────── FloorLog: 기록장형 ─────────────────────────
a = A["floorlog"]; m = a["m"]; S = a["shots"]
css = PRETENDARD + """body{font-family:"Pretendard Variable",Pretendard,sans-serif;background:#F3F6F5;color:#1D2B2B}nav{background:rgba(243,246,245,.86)}
.chip{display:inline-flex;align-items:center;gap:10px;font-weight:800;font-size:16px;line-height:1;background:#fff;padding:6px 16px 6px 6px;border-radius:16px;box-shadow:0 6px 18px rgba(29,43,43,.06)}.chip img{width:36px;height:36px;border-radius:10px}
.btn.main{background:#2C6A68;color:#fff}
.hero{padding:clamp(40px,6vh,80px) 0 clamp(64px,8vw,110px);overflow:hidden}.hero .in{display:grid;grid-template-columns:1.05fr .95fr;gap:40px;align-items:center}
.hero h1{font-size:clamp(40px,5.2vw,72px);line-height:1.14;letter-spacing:-.045em;font-weight:800;margin:24px 0 20px}.hero p{font-size:clamp(17px,1.4vw,20px);line-height:1.65;color:#566463;margin:0 0 34px;max-width:440px}
.hstats{display:flex;gap:clamp(20px,3vw,40px);margin-top:clamp(32px,5vh,52px);padding-top:24px;border-top:1px solid rgba(29,43,43,.12)}.hstats b{display:block;font-size:clamp(19px,1.7vw,24px);font-weight:800;color:#2C6A68;line-height:1.1}.hstats span{display:block;margin-top:4px;font-size:14px;color:#6b7877}
.stage{position:relative;display:flex;justify-content:center;padding:30px 0}.stage .phone{--w:clamp(240px,min(23vw,38vh),300px);z-index:1}
.ring{position:absolute;left:50%;top:42%;width:clamp(240px,24vw,320px);aspect-ratio:1;border-radius:50%;border:1.5px solid rgba(44,106,104,.35);transform:translate(-50%,-50%) scale(.6);opacity:0;animation:wave 4.5s cubic-bezier(.2,.6,.3,1) infinite}.ring.b{animation-delay:1.5s}.ring.c{animation-delay:3s}
@keyframes wave{0%{transform:translate(-50%,-50%) scale(.6);opacity:0}15%{opacity:1}100%{transform:translate(-50%,-50%) scale(2.1);opacity:0}}
.fx.log{font-weight:700;font-size:14px;color:#1D2B2B;animation:fxpop .7s cubic-bezier(.3,1.4,.5,1) var(--d) backwards,fxbob 5s ease-in-out calc(var(--d) + .7s) infinite}.fx .dt{display:inline-block;width:8px;height:8px;border-radius:4px;background:#C9A227;margin-right:8px;vertical-align:1px}.fl:after{content:"";position:absolute;left:12.5%;top:13px;height:2px;width:calc(75%*var(--p,0));background:#2C6A68;z-index:0}.fl:before{z-index:0}.fs{z-index:1}.fs .dot{position:relative;z-index:2}.fs .dot{transition:transform .5s cubic-bezier(.3,1.6,.5,1)}.fs:not(.on) .dot{transform:scale(.4)}.flow{padding:clamp(80px,10vw,130px) 0;background:#fff}.flow h2{font-size:clamp(30px,3.8vw,48px);font-weight:800;letter-spacing:-.045em;margin:0 0 clamp(48px,6vw,80px);text-align:center}
.fl{display:grid;grid-template-columns:repeat(4,1fr);gap:clamp(16px,2.4vw,32px);position:relative}.fl:before{content:"";position:absolute;left:12.5%;right:12.5%;top:13px;height:2px;background:#D5E2E0}
.fs{display:flex;flex-direction:column;align-items:center;text-align:center;position:relative}.fs .dot{width:28px;height:28px;border-radius:14px;background:#2C6A68;color:#fff;font-weight:800;font-size:14px;display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 7px #fff}
.fs h3{font-size:20px;font-weight:800;letter-spacing:-.03em;margin:18px 0 6px}.fs p{margin:0 0 28px;font-size:15px;line-height:1.6;color:#566463;max-width:220px}.fs .phone{--w:clamp(170px,15vw,220px);box-shadow:0 24px 50px rgba(29,43,43,.14);align-self:center}
.note{padding:clamp(72px,9vw,110px) 0}.note .card{max-width:760px;margin:0 auto;background:#E3EDEB;border-radius:28px;padding:clamp(28px,4vw,44px);display:grid;grid-template-columns:auto 1fr;gap:20px;align-items:start}
.note svg{width:30px;height:30px;stroke:#2C6A68;fill:none;stroke-width:1.8;stroke-linecap:round}.note h3{margin:0 0 8px;font-size:20px;font-weight:800}.note p{margin:0;line-height:1.7;color:#3e4f4e}
.why{padding:clamp(72px,9vw,110px) 0}.why .grid{display:grid;grid-template-columns:repeat(3,1fr);gap:clamp(20px,3vw,40px)}.why h4{font-size:20px;font-weight:800;margin:0 0 10px;color:#2C6A68}.why p{margin:0;color:#566463;line-height:1.7}
.end{text-align:center;padding:clamp(80px,10vw,120px) 24px;background:#1D2B2B;color:#fff}.end img{width:92px;height:92px;border-radius:24px;margin:0 auto 24px}.end h2{font-size:clamp(30px,4.2vw,50px);font-weight:800;letter-spacing:-.045em;margin:0 0 30px}.end .btn.main{background:#fff;color:#1D2B2B}.end small{display:block;margin-top:20px;opacity:.6}.end small a{text-decoration:underline}
@media(max-width:900px){.hero .in,.why .grid{grid-template-columns:1fr}.why .grid{gap:28px}.fl{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:14px;margin:0 calc(-1*clamp(20px,5vw,56px));padding:0 clamp(20px,5vw,56px) 8px;scrollbar-width:none}.fl::-webkit-scrollbar{display:none}.fl:before,.fl:after{display:none}.fs{flex:0 0 76%;scroll-snap-align:center;background:#F3F6F5;border-radius:28px;padding:28px 20px 0;overflow:hidden;height:560px}.fs .dot{box-shadow:none;flex:none;width:28px;min-width:28px}.fs p{margin-bottom:22px}.fs .phone{--w:220px}.hstats span{display:block;margin-top:4px;font-size:14px}.hstats{gap:18px}.hstats div{flex:1}.stage .phone{--w:240px}.ring{width:260px}}"""
# v1.5(2026-11-25, 판 카드 #345) — 측정 패널은 1.5 앱과 같은 '기록 중 · 누르면 멈춰요'·흐른 시간(최대 10분), 카메라 dB 영상 장면(Pro)을 측정 다음에.
# v1.4(2026-11-23, 판 카드 #151) — 스토어 1.4.0 스크린샷 7장과 같은 문구·순서·화면(말소리·PDF 장 빠지고 해결 5단계·서류 장).
# v1.3(2026-11-13) — 스토어 스크린샷과 같은 문구·화면: 장면마다 작은 줄(상황)+큰 줄(결과)+실제 화면, 좌우 번갈아. 측정값 안내 카드.
css += """.scn{padding:clamp(64px,8vw,110px) 0;background:#fff}.scn+.scn{padding-top:0}.scn h2{font-size:clamp(30px,3.8vw,48px);font-weight:800;letter-spacing:-.045em;margin:0 0 clamp(40px,6vw,72px);text-align:center}
.row{display:grid;grid-template-columns:1fr 1fr;gap:clamp(24px,5vw,80px);align-items:center;padding:clamp(28px,4vw,48px) 0}.row.rev .tx{order:2}.row .tx{max-width:460px;justify-self:end}.row.rev .tx{justify-self:start}
.row .k{font-size:clamp(16px,1.3vw,19px);color:#566463;font-weight:600;margin:0 0 12px}.row h3{font-size:clamp(30px,3.4vw,46px);line-height:1.2;letter-spacing:-.045em;font-weight:800;margin:0}.row h3 em{font-style:normal;color:#2C6A68}
.row .vis{display:flex;justify-content:center;background:#F3F6F5;border-radius:36px;padding:clamp(32px,4vw,56px) 0 0;overflow:hidden;height:clamp(420px,46vw,620px)}.row .phone{--w:clamp(230px,22vw,300px);box-shadow:0 24px 50px rgba(29,43,43,.14)}
.pro{display:inline-block;font-size:13px;font-weight:800;color:#fff;background:#2C6A68;border-radius:8px;padding:3px 9px;margin-bottom:14px}
@media(max-width:900px){.row{grid-template-columns:1fr}.row.rev .tx{order:0}.row .tx,.row.rev .tx{justify-self:start}.row .vis{height:440px}.row .phone{--w:240px}}"""
# 측정 장면: 스크린샷 속 측정 패널 위에 똑같은 모양의 HTML 패널을 겹쳐 실제로 재는 것처럼 움직임(파형·dB·단계·남은 초·진행 막대).
# 위치 = 캡처 frames(36,222,368×214pt / 화면 440×956pt)를 .phone 안쪽(베젤 .034 제외, object-fit:cover 가로 잘림 보정)에 맞춘 값.
css += """.phone .mp{position:absolute;left:calc(var(--w,280px)*.034 + (var(--w,280px)*.932)*.0653);top:calc(var(--w,280px)*.034 + (var(--w,280px)*2.1047)*.2322);width:calc(var(--w,280px)*.932*.8694);aspect-ratio:368/214;container-type:inline-size;z-index:2}
.mpi{--u:calc(100cqw/368);position:absolute;inset:0;background:#2E6B6F;border-radius:calc(var(--u)*18);color:#fff;display:flex;flex-direction:column;justify-content:center;gap:calc(var(--u)*12);padding:0 calc(var(--u)*18);font-family:"Pretendard Variable",Pretendard,sans-serif}
.mpi .top{display:flex;justify-content:space-between;align-items:center;font-size:calc(var(--u)*14);font-weight:600;opacity:.9;line-height:1}.mpi .top i{display:inline-block;width:calc(var(--u)*8);height:calc(var(--u)*8);border-radius:50%;background:#fff;margin-right:calc(var(--u)*6);animation:mpb 1s steps(2,jump-none) infinite}
@keyframes mpb{50%{opacity:.35}}.mpi .wv{height:calc(var(--u)*64);display:flex;align-items:center;justify-content:space-between}.mpi .wv b{display:block;width:calc(var(--u)*6.25);border-radius:calc(var(--u)*4);background:#fff;transition:height .1s ease-out}
.mpi .num{display:flex;align-items:baseline;gap:calc(var(--u)*4);line-height:1}.mpi .num small{font-size:calc(var(--u)*16);font-weight:700;opacity:.85}.mpi .num strong{font-size:calc(var(--u)*44);font-weight:700;font-variant-numeric:tabular-nums;letter-spacing:-.02em}.mpi .num em{font-style:normal;font-size:calc(var(--u)*18);font-weight:700;opacity:.85}
.mpi .num span{margin-left:auto;font-size:calc(var(--u)*13);font-weight:700;color:#2E6B6F;background:#fff;border-radius:99px;padding:calc(var(--u)*4) calc(var(--u)*10)}.mpi .pg{height:calc(var(--u)*4);border-radius:99px;background:rgba(255,255,255,.25);overflow:hidden}.mpi .pg b{display:block;height:100%;width:0;background:#fff;border-radius:99px}"""
MEASURE = '<div class="mp" aria-hidden="true"><div class="mpi"><div class="top"><span><i></i>기록 중 · 누르면 멈춰요</span><span class="sec">0:00</span></div><div class="wv"></div><div class="num"><small>약</small><strong>—</strong><em>dB</em><span>보통</span></div><div class="pg"><b></b></div></div></div>'
MEASURE_JS = """document.querySelectorAll('.mp').forEach(mp=>{const wv=mp.querySelector('.wv'),num=mp.querySelector('strong'),lv=mp.querySelector('.num span'),sec=mp.querySelector('.sec'),pg=mp.querySelector('.pg b');const N=40,bars=[];for(let i=0;i<N;i++){const b=document.createElement('b');wv.appendChild(b);bars.push(b)}
let hist=[],t=0,lvl=44,run=false;const H=wv.clientHeight||64;const norm=v=>Math.min(1,Math.max(.04,(v-35)/50));
const draw=()=>{const h=wv.getBoundingClientRect().height,pad=N-hist.length;bars.forEach((b,i)=>{const v=i<pad?null:hist[i-pad];b.style.height=(v==null?Math.max(h*.06,2):Math.max(h*norm(v),3))+'px';b.style.opacity=v==null?.25:(i==N-1?1:.55+.45*i/N)});const cur=hist[hist.length-1];num.textContent=cur?Math.round(cur):'—';lv.textContent=cur<45?'낮음':cur<60?'보통':'높음';sec.textContent='0:'+String(Math.min(59,Math.floor(t))).padStart(2,'0');pg.style.width=Math.min(100,t/6)+'%'};
const step=()=>{if(t>=11.2){hist=[];t=0}if(t<10){if(Math.random()<.07)lvl=60+Math.random()*16;else lvl+=(44+Math.random()*8-lvl)*.25+(Math.random()-.5)*4;hist.push(lvl);if(hist.length>N)hist.shift()}t+=.1;draw()};
if(matchMedia('(prefers-reduced-motion: reduce)').matches){[41,44,52,66,71,63,55,49,46,58,69,74,67,59,53,48,45,51,64,70,66,60,54,50,57,63,68,65,61,62].forEach(v=>hist.push(v));t=3;draw();return}
let id=null;new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting&&!id)id=setInterval(step,100);else if(!e.isIntersecting&&id){clearInterval(id);id=null}})).observe(mp);draw()});"""
def phone_live(src, alt): return f'<div class="phone"><img src="{src}" alt="{e(alt)}" loading="lazy">{MEASURE}</div>'
def phone_cam(src, alt): return f'<div class="phone"><img src="{src}" alt="{e(alt)}" loading="lazy">{CAMERA}</div>'
# 장면별 움직임(앱 실제 문구·시연 데이터 숫자만). .vis 안에 겹쳐 두고, 화면에 들어오면(.on) 반복. 모션 줄이기면 정지.
PAPER = save("raw/floorlog/paper.png", f"{OUT}/floorlog/paper.webp", 700)   # 1.4: 앱이 만든 관리사무소 알림 서류 첫 쪽(시연 데이터 23건, 스토어 4장과 같은 종이)
css += """.vis{position:relative}.ov{position:absolute;z-index:3;pointer-events:none;font-family:"Pretendard Variable",Pretendard,sans-serif}
.cardx{background:#fff;border-radius:20px;box-shadow:0 18px 40px rgba(29,43,43,.16);padding:14px 16px;color:#1D2B2B}
.nt{left:50%;top:18px;width:min(86%,360px);transform:translate(-50%,-24px);opacity:0;display:grid;grid-template-columns:40px 1fr;gap:10px;align-items:center;background:rgba(250,251,251,.97);border-radius:22px;padding:12px 14px;box-shadow:0 16px 40px rgba(29,43,43,.2)}
.nt img{width:40px;height:40px;border-radius:10px}.nt small{display:flex;justify-content:space-between;font-size:12px;color:#5B6470}.nt b{display:block;font-size:14px;margin:2px 0}.nt p{margin:0;font-size:13px;line-height:1.35}
.on .nt{animation:ntd 6s cubic-bezier(.2,.8,.2,1) infinite}@keyframes ntd{0%,8%{transform:translate(-50%,-24px);opacity:0}18%,78%{transform:translate(-50%,0);opacity:1}90%,100%{transform:translate(-50%,-24px);opacity:0}}
.sp{left:50%;bottom:28px;transform:translateX(-50%);width:min(86%,340px);display:flex;flex-direction:column;gap:8px}.sp .ch{display:flex;align-items:center;gap:8px;font-size:14px;font-weight:700;border-radius:14px;padding:10px 12px;background:#fff;box-shadow:0 10px 26px rgba(29,43,43,.14)}
.sp .ch svg{width:18px;height:18px;stroke:#2C6A68;fill:none;stroke-width:2;stroke-linecap:round}.sp .tag{align-self:flex-start;font-size:12px;font-weight:800;color:#fff;background:#C0673E;border-radius:99px;padding:4px 10px;opacity:0}
.sp .file{position:relative}.sp .file:after{content:"";position:absolute;left:12px;right:12px;top:50%;height:2px;background:#C0673E;transform:scaleX(0);transform-origin:left}.sp .kept{opacity:0;color:#2C6A68}
.on .sp .tag{animation:sp1 7s infinite}.on .sp .file{animation:sp2 7s infinite}.on .sp .file:after{animation:sp3 7s infinite}.on .sp .kept{animation:sp4 7s infinite}
@keyframes sp1{0%,15%{opacity:0;transform:translateY(6px)}22%,85%{opacity:1;transform:none}95%,100%{opacity:0}}@keyframes sp2{0%,38%{opacity:1;transform:none}52%,88%{opacity:.25;transform:scale(.96)}96%,100%{opacity:1;transform:none}}
@keyframes sp3{0%,30%{transform:scaleX(0)}40%,88%{transform:scaleX(1)}96%,100%{transform:scaleX(0)}}@keyframes sp4{0%,50%{opacity:0;transform:translateY(8px)}60%,88%{opacity:1;transform:none}96%,100%{opacity:0}}
.cnt{right:7%;top:22%;text-align:right}.cnt small{display:block;font-size:13px;color:#5B6470;font-weight:600}.cnt b{font-size:clamp(34px,3.6vw,48px);font-weight:800;color:#2C6A68;font-variant-numeric:tabular-nums;letter-spacing:-.03em}
.hb{left:50%;bottom:26px;transform:translateX(-50%);width:min(88%,360px)}.hb b{display:block;font-size:15px;margin:0 0 10px}.hb .bars{display:flex;align-items:flex-end;gap:3px;height:72px}.hb .bars i{flex:1;background:#2C6A68;opacity:.85;border-radius:3px 3px 1px 1px;transform:scaleY(0);transform-origin:bottom}
.hb .bars i.pk{background:#C0673E;opacity:1}.hb .ax{display:flex;justify-content:space-between;font-size:11px;color:#5B6470;margin-top:6px}.on .hb .bars i{animation:hbr 6s cubic-bezier(.3,1.3,.5,1) infinite;animation-delay:calc(var(--i)*40ms)}
@keyframes hbr{0%{transform:scaleY(0)}18%,85%{transform:scaleY(1)}96%,100%{transform:scaleY(0)}}
.pp{left:44%;bottom:-60%;width:min(50%,250px);border-radius:8px;box-shadow:0 24px 50px rgba(29,43,43,.25);transform:rotate(-4deg)}.on .pp{animation:ppu 6.5s cubic-bezier(.2,.8,.2,1) infinite}@keyframes ppu{0%,10%{bottom:-60%}30%,82%{bottom:6%}96%,100%{bottom:-60%}}
.ck{left:50%;bottom:24px;transform:translateX(-50%);width:min(88%,350px);display:flex;flex-direction:column;gap:10px}.ck .st{display:flex;align-items:center;gap:10px;font-size:14px;font-weight:700}.ck .st i{flex:none;width:22px;height:22px;border-radius:50%;border:2px solid #9AA6A5;position:relative}
.ck .st.done i,.on .ck .st.go i{background:#2C6A68;border-color:#2C6A68}.ck .st.done i:after,.ck .st.go i:after{content:"";position:absolute;left:6px;top:2px;width:5px;height:10px;border:solid #fff;border-width:0 2.5px 2.5px 0;transform:rotate(45deg)}
.ck .st.go i{background:#fff;border-color:#9AA6A5}.ck .st.go i:after{opacity:0}.on .ck .st.go i{animation:ckg 6s infinite}.on .ck .st.go i:after{animation:cka 6s infinite}.ck .st.nx{color:#9AA6A5}.on .ck .st.nx{animation:ckn 6s infinite}
.ck .st.lt{color:#9AA6A5}
@keyframes ckg{0%,25%{background:#fff;border-color:#9AA6A5}32%,88%{background:#2C6A68;border-color:#2C6A68}96%,100%{background:#fff;border-color:#9AA6A5}}@keyframes cka{0%,28%{opacity:0}34%,88%{opacity:1}96%,100%{opacity:0}}@keyframes ckn{0%,40%{color:#9AA6A5}50%,88%{color:#2C6A68}96%,100%{color:#9AA6A5}}
@media (prefers-reduced-motion:reduce){.on .nt,.on .sp *,.on .sp .file:after,.on .hb .bars i,.on .pp,.on .ck *{animation:none!important}.nt{transform:translate(-50%,0);opacity:1}.sp .tag,.sp .kept{opacity:1}.sp .file{opacity:.25}.sp .file:after,.hb .bars i{transform:none}.hb .bars i{transform:scaleY(1)}.pp{bottom:6%}}
@media(max-width:900px){.cnt{right:auto;left:52%;top:18%}.pp{left:34%;width:56%}.stage{padding:56px 0 64px}.stage .fx.log:nth-of-type(1){left:0!important;top:0!important}.stage .fx.log:nth-of-type(2){right:0!important;top:auto!important;bottom:6px}.stage .fx.log:nth-of-type(3){display:none}}"""
HOURS = [2, 2, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 1, 1, 2, 1, 1, 3, 6]   # 시연 데이터 시간대별 건수(StoreDemo)
WAVE = '<svg viewBox="0 0 24 24"><path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 11v2"/></svg>'
OVER = {
 "auto": f'<div class="ov nt"><img src="icon.png" alt=""><div><small><span>FloorLog</span><span>오전 7:00</span></small><b>밤사이 기록</b><p>밤사이 기준을 넘는 소리를 6건 기록했어요.</p></div></div>',
 "calendar": '<div class="ov cnt cardx"><small>이번 달</small><b data-to="23">0건</b></div>',
 "pattern": '<div class="ov hb cardx"><b>주로 밤 11시대에 몰려 있어요</b><div class="bars">' + "".join(f'<i class="{"pk" if h == 23 else ""}" style="--i:{h};height:{max(v, .3) / 6 * 100:.0f}%"></i>' for h, v in enumerate(HOURS)) + '</div><div class="ax"><span>0시</span><span>6시</span><span>12시</span><span>18시</span><span>23시</span></div></div>',
 "doc": f'<img class="ov pp" src="{PAPER}" alt="">',
 "steps": '<div class="ov ck cardx"><span class="st go"><i></i>관리사무소에 알리기</span><span class="st nx"><i></i>층간소음관리위원회에 조정 신청</span><span class="st lt"><i></i>이웃사이센터 상담</span><span class="st lt"><i></i>분쟁조정위원회에 조정 신청</span><span class="st lt"><i></i>민사소송</span></div>',   # 1.4 해결 탭 5단계(DisputeSteps 이름 그대로) — 1단계 체크 → 2단계 차례
}
# v1.5.1(2026-11-27, 판 카드 #430, 사장님: 각 장면에 모두 움직임) — 1.5에서 더한 카메라·구간 자르기·1시간 묶음 장면에도 움직임.
# 카메라: 캡처 속 dB 판(16,689,236×133pt)·녹화 시간(321,81,103×30pt / 화면 440×956pt)에 같은 모양 판을 겹쳐 시각·파형·dB·녹화 시간이 흐름(앱 DbWaveSpec 30칸·StoreDemo.levelSequence).
# 위치 = .phone 안쪽(베젤 .034, 높이 2.1047w, object-fit:cover 가로 잘림 .0184w) 기준 pt×(2.1047w/956).
css += """.phone .cs{position:absolute;left:calc(var(--w,280px)*.0508);top:calc(var(--w,280px)*1.5509);width:calc(var(--w,280px)*.5196);height:calc(var(--w,280px)*.2928);container-type:inline-size;z-index:2}
.csi{--u:calc(100cqw/236);position:absolute;inset:0;background:#34312F;border-radius:calc(var(--u)*14);color:#fff;display:flex;flex-direction:column;justify-content:center;padding:0 calc(var(--u)*12);font-family:"Pretendard Variable",Pretendard,sans-serif;line-height:1.1;overflow:hidden}
.csi .tm{font-size:calc(var(--u)*13);font-weight:600;font-variant-numeric:tabular-nums}.csi .wv{height:calc(var(--u)*34);width:calc(var(--u)*212);margin:calc(var(--u)*5) 0;display:flex;align-items:center;justify-content:space-between}.csi .wv b{display:block;width:calc(var(--u)*4.4);border-radius:99px;background:#fff}
.csi .db{font-size:calc(var(--u)*33);font-weight:700;font-variant-numeric:tabular-nums;letter-spacing:-.01em}.csi small{font-size:calc(var(--u)*11);opacity:.75;margin-top:calc(var(--u)*2)}
.phone .cp{position:absolute;left:calc(var(--w,280px)*.7223);top:calc(var(--w,280px)*.2123);width:calc(var(--w,280px)*.2268);height:calc(var(--w,280px)*.066);container-type:inline-size;z-index:2}
.cpi{position:absolute;inset:0;border-radius:99px;background:#C0673E;color:#fff;display:flex;align-items:center;justify-content:center;font:600 calc(100cqw*15/103)/1 "Pretendard Variable",Pretendard,sans-serif;font-variant-numeric:tabular-nums}
.trm{left:50%;bottom:26px;transform:translateX(-50%);width:min(88%,360px)}.trm>b{display:block;font-size:15px;margin:0 0 10px}.trm .tw{position:relative;height:64px}.trm .bars{position:absolute;inset:0;display:flex;align-items:center;gap:2px}.trm .bars i{flex:1;border-radius:99px;background:#C9D0CF}.trm .bars.cut i{background:#2C6A68}
.trm .bars.cut{clip-path:inset(0 0 0 0)}.trm .sel{position:absolute;top:0;bottom:0;left:0;right:0;border:2px solid #2C6A68;border-radius:8px}.trm .sel:before,.trm .sel:after{content:"";position:absolute;top:50%;width:6px;height:28px;margin-top:-14px;border-radius:3px;background:#2C6A68}.trm .sel:before{left:-4px}.trm .sel:after{right:-4px}
.trm .rg{position:relative;height:20px;margin-top:10px;font-size:14px}.trm .rg span{position:absolute;inset:0;display:flex;justify-content:space-between}.trm .rg span em{font-style:normal;color:#5B6470;font-weight:400}.trm .rg span{font-weight:700;font-variant-numeric:tabular-nums}.trm .rg .b{opacity:0}
.trm .go{margin-top:12px;text-align:center;font-size:14px;font-weight:700;color:#fff;background:#2C6A68;border-radius:12px;padding:10px;opacity:.35}
.on .trm .sel{animation:trs 7s cubic-bezier(.4,0,.2,1) infinite}.on .trm .bars.cut{animation:trc 7s cubic-bezier(.4,0,.2,1) infinite}.on .trm .rg .a{animation:tra 7s infinite}.on .trm .rg .b{animation:trb 7s infinite}.on .trm .go{animation:trg 7s infinite}
@keyframes trs{0%,12%{left:0;right:0}40%,88%{left:28%;right:48%}98%,100%{left:0;right:0}}@keyframes trc{0%,12%{clip-path:inset(0 0 0 0)}40%,88%{clip-path:inset(0 48% 0 28%)}98%,100%{clip-path:inset(0 0 0 0)}}
@keyframes tra{0%,24%{opacity:1}30%,90%{opacity:0}97%,100%{opacity:1}}@keyframes trb{0%,26%{opacity:0}34%,88%{opacity:1}95%,100%{opacity:0}}@keyframes trg{0%,44%{opacity:.35;transform:none}52%{opacity:1;transform:scale(1.04)}58%,88%{opacity:1;transform:none}96%,100%{opacity:.35}}
@media(max-width:900px){.row .vis:has(.cs){height:auto;padding-bottom:28px}}   /* 휴대폰 폭: 화면 아래쪽 dB 판이 보이게 올림 */
.hr{left:50%;bottom:24px;transform:translateX(-50%);width:min(88%,360px)}.hr .hd{display:flex;justify-content:space-between;align-items:baseline;font-size:15px;font-weight:700;margin:0 0 10px}.hr .hd small{font-size:12px;color:#5B6470;font-weight:600}
.hr .ch{position:relative;height:70px;display:flex;align-items:flex-end;gap:1px;border-bottom:1px solid #D5DBDA}.hr .ch i{flex:1;background:#2C6A68;opacity:.8;border-radius:2px 2px 0 0;transform:scaleY(0);transform-origin:bottom}.hr .ch i.up{background:#C0673E;opacity:1}
.hr .ch .ln{position:absolute;left:0;right:0;border-top:1.5px dashed #C0673E}.hr .ch .ln em{position:absolute;right:0;top:-16px;font-style:normal;font-size:11px;font-weight:700;color:#C0673E}
.hr .ch .pk{position:absolute;top:-2px;width:7px;height:7px;margin-left:-3px;border-radius:50%;background:#C0673E;opacity:0}
.hr .ft{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px;font-size:12px;color:#5B6470}.hr .ft b{display:block;font-size:20px;color:#C0673E;font-weight:700;font-variant-numeric:tabular-nums}
.on .hr .ch i{animation:hrb 7s cubic-bezier(.3,1.2,.5,1) infinite;animation-delay:calc(var(--i)*45ms)}.on .hr .ch .pk{animation:hrp 7s infinite;animation-delay:calc(var(--i)*45ms)}
@keyframes hrb{0%{transform:scaleY(0)}6%,86%{transform:scaleY(1)}96%,100%{transform:scaleY(0)}}@keyframes hrp{0%,4%{opacity:0;transform:scale(.3)}8%,86%{opacity:1;transform:none}96%,100%{opacity:0}}
@media (prefers-reduced-motion:reduce){.on .trm *,.on .hr *{animation:none!important}.trm .sel{left:28%;right:48%}.trm .bars.cut{clip-path:inset(0 48% 0 28%)}.trm .rg .a{opacity:0}.trm .rg .b,.trm .go{opacity:1}.hr .ch i{transform:none}.hr .ch .pk{opacity:1}}"""
CAMERA = '<div class="cs" aria-hidden="true"><div class="csi"><span class="tm">2026.11.26 (목) 09:41:12</span><div class="wv"></div><span class="db">약 62 dB</span><small>' + e("층간소음 기록 · 휴대폰 참고 측정") + '</small></div></div><div class="cp" aria-hidden="true"><div class="cpi">0:12 / 3:00</div></div>'   # V15Copy.cameraStamp
CAMERA_JS = """document.querySelectorAll('.cs').forEach(cs=>{const ph=cs.parentNode,wv=cs.querySelector('.wv'),db=cs.querySelector('.db'),tm=cs.querySelector('.tm'),cp=ph.querySelector('.cpi');const N=30,SEQ=[41,44,52,66,71,63,55,49,46,58,69,74,67,59,53,48,45,51,64,70,66,60,54,50,57,63,68,65,61,62],bars=[];for(let i=0;i<N;i++){const b=document.createElement('b');wv.appendChild(b);bars.push(b)}
let hist=[],k=0;const norm=v=>Math.min(1,Math.max(.06,(v-35)/50));
const draw=()=>{const h=wv.getBoundingClientRect().height,pad=N-hist.length;bars.forEach((b,i)=>{const v=i<pad?null:hist[i-pad];b.style.height=(v==null?3:Math.max(h*norm(v),3))+'px';b.style.opacity=v==null?.25:(i==N-1?1:.5+.5*i/N)});const cur=hist[hist.length-1];db.textContent=cur?'약 '+Math.round(cur)+' dB':'— dB';const s=12+Math.floor(k/10);tm.textContent='2026.11.26 (목) 09:41:'+String(s).padStart(2,'0');if(cp)cp.textContent='0:'+String(s).padStart(2,'0')+' / 3:00'};
const step=()=>{if(k>=180){hist=[];k=0}const v=k<SEQ.length?SEQ[k]:(Math.random()<.08?60+Math.random()*14:46+Math.random()*12);hist.push(v);if(hist.length>N)hist.shift();k++;draw()};
if(matchMedia('(prefers-reduced-motion: reduce)').matches){SEQ.forEach(v=>hist.push(v));k=30;draw();return}
let id=null;new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting&&!id)id=setInterval(step,100);else if(!e.isIntersecting&&id){clearInterval(id);id=null}})).observe(cs);draw()});"""
TRIM = [.35,.5,.42,.6,.3,.45,.55,.38,.7,.52,.4,.33,.62,.85,.95,.72,.9,.8,.66,.92,.78,.58,.44,.36,.5,.41,.3,.46,.39,.28,.42,.35,.3,.38,.26,.33]   # 보기용 막대 높이(1분 15초 발걸음 기록, 가운데 쿵 소리)
OVER["sound"] = ('<div class="ov trm cardx"><b>' + e("보낼 구간 고르기") + '</b><div class="tw"><div class="bars">' + "".join(f'<i style="height:{v*100:.0f}%"></i>' for v in TRIM) + '</div><div class="bars cut">' + "".join(f'<i style="height:{v*100:.0f}%"></i>' for v in TRIM) + '</div><div class="sel"></div></div>'
                 '<div class="rg"><span class="a">0:00 ~ 1:15<em>1분 15초</em></span><span class="b">0:21 ~ 0:39<em>18초</em></span></div><div class="go">' + e("이 구간 보내기") + '</div></div>')   # ClipTrimView·V15Copy 문구 그대로
HOUR = [31,30,29,30,32,31,30,29,28,29,30,33,35,36,34,32,31,30,29,30,31,32,30,29,28,29,30,31,33,35,37,36,34,31,30,29,28,29,30,31,30,29,30,32,34,35,33,31,30,29,28,29,30,31,30,29,28,29,30,29]   # 1분 평균 60칸(시연: 11월 25일 오후 11:00부터 60분, 최고 37dB·기준 34dB)
PEAKS = [12, 29, 31, 45]   # 최고 기준(52dB) 넘은 분 — 시연 '최고 기준 넘음 4회'
def _y(v): return (v - 24) / (38 - 24) * 100
OVER["hour"] = ('<div class="ov hr cardx"><div class="hd">11월 25일 오후 11:00부터 60분<small>밤 기준</small></div><div class="ch">'
                + "".join(f'<i class="{"up" if v > 34 else ""}" style="--i:{i};height:{_y(v):.0f}%"></i>' for i, v in enumerate(HOUR))
                + f'<span class="ln" style="bottom:{_y(34):.0f}%"><em>기준 34dB</em></span>'
                + "".join(f'<span class="pk" style="--i:{i};left:{(i + .5) / 60 * 100:.1f}%"></span>' for i in PEAKS)
                + '</div><div class="ft"><div>1분 평균 최고<b>37dB</b></div><div>최고 기준 넘음<b class="hc">0회</b></div></div></div>')
HOUR_JS = """document.querySelectorAll('.hr').forEach(h=>{const c=h.querySelector('.hc'),P=[%s],v=h.closest('.vis');if(matchMedia('(prefers-reduced-motion: reduce)').matches){c.textContent=P.length+'회';return}let ts=[];new MutationObserver(()=>{ts.forEach(clearTimeout);ts=[];if(!v.classList.contains('on'))return;const run=()=>{c.textContent='0회';P.forEach((i,n)=>ts.push(setTimeout(()=>c.textContent=(n+1)+'회',i*45+300)));ts.push(setTimeout(run,7000))};run()}).observe(v,{attributes:true,attributeFilter:['class']})});""" % ",".join(map(str, PEAKS))

SCENE_JS = """const cobs=new IntersectionObserver(es=>es.forEach(e=>{e.target.classList.toggle('on',e.isIntersecting);const c=e.target.querySelector('.cnt b');if(c&&e.isIntersecting&&!c.dataset.run){c.dataset.run=1;const to=+c.dataset.to;if(matchMedia('(prefers-reduced-motion: reduce)').matches){c.textContent=to+'건';return}let n=0;const id=setInterval(()=>{n++;c.textContent=n+'건';if(n>=to)clearInterval(id)},45)}}),{threshold:.35});document.querySelectorAll('.vis').forEach(v=>cobs.observe(v));"""
# 층간소음 신고 순서 안내로 가는 링크(판 카드 #1076, 대표님 12-19: 연결점 — 소개 페이지에서 안내 페이지로). 문장은 안내 페이지 제목·첫 문장 그대로
_nr = json.load(open("tools/noise_report.json")) if os.path.exists("tools/noise_report.json") else None
NR_LINK = (f'<section class="nrl"><div class="in"><a class="card r" href="/floorlog/noise-report/"><div><small>FloorLog 안내</small><h3>{e(_nr["h1"])}</h3><p>{e(_nr["lead"])}</p></div><span>신고 순서 보기 →</span></a></div></section>') if _nr else ""
css += ".nrl{padding:0 0 clamp(72px,9vw,110px)}.nrl .card{max-width:760px;margin:0 auto;display:flex;align-items:center;justify-content:space-between;gap:24px;background:#fff;border:1px solid rgba(29,43,43,.1);border-radius:28px;padding:clamp(26px,4vw,40px);transition:transform .3s cubic-bezier(.2,.7,.2,1),box-shadow .3s}.nrl .card:hover{transform:translateY(-3px);box-shadow:0 18px 40px rgba(29,43,43,.1)}.nrl small{font-size:14px;font-weight:700;color:#2C6A68}.nrl h3{margin:6px 0 8px;font-size:clamp(20px,2.2vw,24px);font-weight:800;letter-spacing:-.03em}.nrl p{margin:0;line-height:1.7;color:#566463}.nrl span{flex:none;font-weight:800;color:#2C6A68;white-space:nowrap}@media(max-width:640px){.nrl .card{flex-direction:column;align-items:flex-start}}"
HL = {"camera": "영상으로", "sound": "잘라", "hour": "1시간씩", "measure": "데시벨(dB)", "steps": "체크리스트", "doc": "간단하게 입력해", "auto": "자동", "calendar": "날짜별로", "pattern": "자세하게 분석"}   # 스토어 1.4.0 스크린샷 강조와 같게
def hl(t, w): return br(t).replace(e(w), f"<em>{e(w)}</em>", 1) if w else br(t)
rows = "".join(f'<div class="row r{" rev" if i % 2 else ""}"><div class="tx"><p class="k">{e(sc["kicker"])}</p><h3>{hl(sc["title"], HL.get(sc["screen"]))}</h3></div><div class="vis">{phone_live(S[sc["screen"]], sc["kicker"]) if sc["screen"] == "measure" else phone_cam(S[sc["screen"]], sc["kicker"]) if sc["screen"] == "camera" else phone(S[sc["screen"]], sc["kicker"])}{OVER.get(sc["screen"], "")}</div></div>' for i, sc in enumerate(m["scenes"]))
body = f"""<header class="hero"><div class="in"><div class="r"><span class="chip"><img src="icon.png" alt="">{e(a['ko_name'])}</span><h1>{br(m['hero_title'])}</h1><p>{e(m['hero_sub'])}</p>{store_btn(a)}
<div class="hstats">{''.join(f'<div><b>{e(n)}</b><span>{e(l)}</span></div>' for n,l in m['stats'])}</div></div>
<div class="stage r d1"><i class="ring"></i><i class="ring b"></i><i class="ring c"></i><span class="fx log" style="left:0;top:16%;--d:.6s"><i class="dt"></i>오전 2:20 · 약 60dB</span><span class="fx log" style="right:0;top:34%;--d:1.4s"><i class="dt"></i>오전 1:05 · 약 54dB</span><span class="fx log" style="left:2%;top:62%;--d:2.2s"><i class="dt"></i>오전 12:30 · 발걸음/쿵쿵</span>{phone(S['record'], '소음 기록')}</div></div></header>
<section class="scn"><div class="in">{rows}</div></section>
<section class="note"><div class="in"><div class="card r"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16.5v.01"/></svg><div><h3>{e(C['FL_NOTE_T'])}</h3><p>{e(C['FL_NOTE'])}</p></div></div></div></section>
{NR_LINK}
<section class="end r" style="background:linear-gradient(rgba(14,24,24,.62),rgba(14,24,24,.8)),url({a['mood']}) center/cover"><img src="icon.png" alt=""><h2>{e(m['cta'])}</h2>{store_btn(a)}<small><a href="{e(a['privacy'])}">{e(C['LINK_PRIVACY'])}</a></small></section>"""
write(a, css, body, MEASURE_JS + SCENE_JS + CAMERA_JS + HOUR_JS)

# ───────────────────────── 책칸: 밤의 서재형 ─────────────────────────
# 2026-11-28(판 카드 #495): 한국어 /chaekkan/ 과 일본어 /ja/chaekkan/ 을 같은 틀로. 일본어는 앱 일본어 화면 캡처(raw/chaekkan/ja)·세션 번역(marketing_ja.json)
SAMPLE_KO = ["낯익은 목소리에 은하는 뒤돌아봤다. 학생회장인 현우였다.", "현우는 회랑 반대편에 서 있었다. 그의 손에는 책 한 권이 들려 있었다.", "“그냥, 생각 좀 하려고.”", "현우는 다가오며 창문 곁에 섰다. 두 사람 사이로 조용한 밤공기가 스며들었다.", "이 학교에서 가장 조용한 곳, 아무도 찾지 않는 별빛 회랑.", "이곳에서만큼은 고민도, 두려움도 모두 사라지는 것 같았다."]  # 가상 견본 작품 '별빛 회랑'(앱 스크린샷용)
SAMPLE_JA = ["聞き慣れた声に、星乃は振り返った。生徒会長の悠真だった。", "悠真は回廊の向こう側に立っていた。手には一冊の本を持っている。", "「ちょっと、考えごと」", "悠真は歩み寄り、窓辺に立った。ふたりのあいだに、静かな夜気がしみ込んでくる。", "この学校でいちばん静かな場所、誰も訪れない星明かりの回廊。", "ここにいるあいだだけは、悩みも怖さも、すべて消えてしまう気がした。"]  # 앱 일본어 견본(content/store/v2/sample_ja '星明かりの回廊 1巻')과 같은 문장
SAMPLE_EN = ["Maya turned at the familiar voice. It was Ethan, the student council president.", "He stood at the opposite end of the corridor with a book in one hand.", "“Nothing. Just thinking.”", "Ethan walked over and stopped beside the window. The still night air seemed to slip in between them.", "This was the quietest place in the school, the Starlight Corridor no one ever visited.", "Here, at least, worries and fears felt as if they could simply disappear."]  # 앱 영어 견본 'Starlight Corridor Vol. 1'
SAMPLE_ZH = ["聽見熟悉的聲音，星河回過頭。是學生會會長陳彥宇。", "彥宇站在迴廊的另一端，手裡拿著一本書。", "「沒什麼，只是想安靜想點事情。」", "彥宇走近，停在窗邊。靜謐的夜風從兩人之間緩緩滲入。", "這裡是學校裡最安靜的地方，幾乎沒有人會來的星光迴廊。", "只有在這裡，煩惱也好，害怕也好，好像都會暫時消失。"]  # 앱 번체 견본 '星光迴廊 第1卷'
SAMPLE_ZHS = ["听见熟悉的声音，星河回过头。是学生会会长陈彦宇。", "彦宇站在回廊的另一端，手里拿着一本书。", "「没什么，只是想安静想点事情。」", "彦宇走近，停在窗边。静谧的夜风从两人之间缓缓渗入。", "这里是学校里最安静的地方，几乎没有人会来的星光回廊。", "只有在这里，烦恼也好，害怕也好，好像都会暂时消失。"]  # 앱 간체 견본 '星光回廊 第1卷'(판 #497)
SAMPLES = {"ja": SAMPLE_JA, "en": SAMPLE_EN, "zh-hans": SAMPLE_ZHS, "zh-hant": SAMPLE_ZH}
CK_UI_KO = {"sample_book": "별빛 회랑 1권", "para": "문단", "font": "글자 크기", "font_glyph": "가", "FAQ": "자주 묻는 질문",
            "alt": {"library": "책장", "reader": "텍스트 리더", "free": "고전 목록", "free_card": "한국 근대 문학 인기 목록에서 받기", "resume": "책장의 이어서 카드", "original": "중국어 원문", "translate": "한국어 번역과 원문", "webtoon": "세로 스크롤 만화", "mark": "형광펜 칠한 문단", "mark_card": "형광펜 모아 보기", "pdf": "PDF 리더", "toc": "PDF 목차", "wifi": "PC에서 책 넣기", "wifi_card": "PC 브라우저 주소와 숫자 4자리"}}
def ck_page(lang):
  global a, m, S, sc
  a = A["chaekkan"]
  if lang == "ko":
    m = a["m"]; S = a["shots"]; D = f"{OUT}/chaekkan"; RAW = a["raw_dir"]; T = CK_UI_KO; SAMPLE = SAMPLE_KO; name = a["ko_name"]
  else:
    m = MT[lang]["chaekkan"]; D = f"{OUT}/{lang}/chaekkan"; RAW = f"raw/chaekkan/{lang}"; T = {**m["ui"], "FAQ": UI[lang]["FAQ"]}; SAMPLE = SAMPLES[lang]; name = m["name"]; m["_raw"] = RAW
    os.makedirs(D, exist_ok=True); shutil.copy(f"{OUT}/chaekkan/icon.png", f"{D}/icon.png")
    S = {k: save(os.path.join(RAW, k + ".png"), f"{D}/{k}.webp", 900) for k in ["s1_library", "s2_reader", "s3_translate", "s4_tts", "s5_webtoon", "s6_mark", "s7_pdf", "s9_free", "s10_wifi"]}
    m["_hero_shots"] = [S["s1_library"], S["s2_reader"]]
  sc = {x["screen"]: x for x in m["scenes"]}
  WT = save("raw/chaekkan/webtoon.jpg", f"{D}/webtoon.webp", 640)  # 견본 만화 '기억의 연금술사' 2~4쪽 세로 이어 붙임(가상 작품, 글자 없는 그림이라 일본어판과 같음)
  css = PRETENDARD + """@import url('https://fonts.googleapis.com/css2?family=Nanum+Myeongjo:wght@400;700;800&display=swap');
body{font-family:"Pretendard Variable",Pretendard,sans-serif;background:#0E1220;color:#E9ECF5}nav{background:rgba(14,18,32,.86);color:#E9ECF5}footer{color:#8A93AD}
.chip{display:inline-flex;align-items:center;gap:10px;font-weight:800;font-size:16px;line-height:1;background:#171C2E;padding:6px 16px 6px 6px;border-radius:16px;border:1px solid #232A42}.chip img{width:36px;height:36px;border-radius:10px}
.btn.main{background:#F5B544;color:#0E1220}.btn.soon{background:#171C2E;color:#8A93AD}
.hero{position:relative;padding:clamp(48px,7vh,90px) 0 clamp(64px,8vw,110px);overflow:hidden}.hero .in{display:grid;grid-template-columns:1.05fr .95fr;gap:40px;align-items:center}
.hero h1{font-family:"Nanum Myeongjo",serif;font-size:clamp(40px,5.2vw,70px);line-height:1.22;letter-spacing:-.03em;font-weight:800;margin:24px 0 20px}.hero p{font-size:clamp(17px,1.4vw,20px);line-height:1.65;color:#8A93AD;margin:0 0 34px;max-width:440px}
.hstats{display:flex;gap:clamp(20px,3vw,40px);margin-top:clamp(32px,5vh,52px);padding-top:24px;border-top:1px solid #232A42}.hstats b{display:block;font-size:clamp(19px,1.7vw,24px);font-weight:800;color:#F5B544;line-height:1.2}.hstats span{display:block;margin-top:4px;font-size:14px;color:#8A93AD}
.stage{position:relative;display:flex;justify-content:center;gap:22px;height:clamp(460px,62vh,600px)}.stage .phone{--w:clamp(220px,min(21vw,34vh),280px);box-shadow:0 40px 80px rgba(0,0,0,.55)}.stage .phone:last-child{margin-top:70px}
.glow{position:absolute;left:50%;top:40%;width:520px;height:520px;transform:translate(-50%,-50%);background:radial-gradient(closest-side,rgba(245,181,68,.16),transparent);pointer-events:none;animation:gl 6s ease-in-out infinite}@keyframes gl{50%{opacity:.55;transform:translate(-50%,-50%) scale(1.08)}}
.star{position:absolute;width:3px;height:3px;border-radius:50%;background:#fff;opacity:.0;animation:tw 4s ease-in-out infinite}@keyframes tw{50%{opacity:.8}}
.page{padding:clamp(80px,10vw,130px) 0;background:#0A0D18}.page .in{display:grid;grid-template-columns:1fr 1fr;gap:clamp(40px,6vw,90px);align-items:center}
.page .k,.feat .k,.tts .k{font-weight:800;color:#F5B544}.page h2,.tts h2{font-family:"Nanum Myeongjo",serif;font-size:clamp(30px,3.8vw,48px);line-height:1.3;font-weight:800;margin:14px 0 18px}.page p.d,.tts p.d{font-size:clamp(16px,1.3vw,18px);line-height:1.75;color:#8A93AD;margin:0 0 28px;max-width:430px}
.ctl{display:flex;align-items:center;gap:14px;font-size:14px;color:#8A93AD}.ctl input{flex:1;max-width:240px;accent-color:#F5B544}.ctl b{color:#E9ECF5;width:38px}
.paper{background:#F4EEDF;color:#2B261C;border-radius:22px;padding:34px 30px 18px;height:440px;display:flex;flex-direction:column;box-shadow:0 40px 80px rgba(0,0,0,.5);position:relative;overflow:hidden}
.paper .txt{flex:1;overflow:hidden;position:relative;font-family:"Nanum Myeongjo",serif;line-height:1.85}.paper .txt p{margin:0 0 .9em}.paper .ft{display:flex;justify-content:space-between;font-size:12px;color:#8C8170;padding-top:10px;border-top:1px solid #E3DAC6}
.paper.flip{animation:pf .5s cubic-bezier(.4,.1,.3,1)}@keyframes pf{0%{transform:perspective(1200px) rotateY(0)}45%{transform:perspective(1200px) rotateY(-14deg) translateX(-10px);box-shadow:30px 40px 80px rgba(0,0,0,.6)}100%{transform:none}}
.tts{padding:clamp(80px,10vw,130px) 0}.tts .in{display:grid;grid-template-columns:1fr 1fr;gap:clamp(40px,6vw,90px);align-items:center}
.read{background:#171C2E;border:1px solid #232A42;border-radius:24px;padding:30px;font-family:"Nanum Myeongjo",serif;font-size:clamp(16px,1.4vw,19px);line-height:1.9}.read span{transition:background .4s,color .4s;border-radius:4px;padding:1px 2px}.read span.on{background:rgba(245,181,68,.28);color:#fff}
.bar{display:flex;align-items:center;gap:14px;margin-top:22px;background:#0E1220;border-radius:18px;padding:12px 16px}.bar .pl{width:42px;height:42px;border-radius:50%;background:#F5B544;display:flex;align-items:center;justify-content:center}.bar .pl i{width:4px;height:14px;background:#0E1220;margin:0 2px;border-radius:2px}
.bar .wv{display:flex;align-items:center;gap:3px;height:24px}.bar .wv i{width:3px;background:#8C7BFF;border-radius:2px;animation:wv 1s ease-in-out infinite}.bar .wv i:nth-child(2n){animation-delay:.2s}.bar .wv i:nth-child(3n){animation-delay:.4s}@keyframes wv{0%,100%{height:6px}50%{height:22px}}.bar small{color:#8A93AD;font-family:"Pretendard Variable",sans-serif;font-size:13px}
.feat{padding:clamp(40px,6vw,80px) 0}.feat .in{display:grid;grid-template-columns:1fr 1fr;gap:clamp(40px,6vw,80px);align-items:center}.feat.rev .tx{order:2}.feat .vis{display:flex;justify-content:center}.feat .phone{--w:clamp(220px,min(22vw,38vh),280px);box-shadow:0 40px 80px rgba(0,0,0,.5)}
.feat h3{font-family:"Nanum Myeongjo",serif;font-size:clamp(28px,3.4vw,42px);line-height:1.3;margin:14px 0 16px;font-weight:800}.feat p{font-size:18px;color:#8A93AD;line-height:1.7;margin:0;max-width:430px}
.why{padding:clamp(72px,9vw,110px) 0;border-top:1px solid #1B2135}.why .grid{display:grid;grid-template-columns:repeat(4,1fr);gap:clamp(20px,3vw,40px)}.why h4{font-size:20px;font-weight:800;margin:0 0 10px;color:#F5B544}.why p{margin:0;color:#8A93AD;line-height:1.7}
.end{text-align:center;padding:clamp(80px,10vw,120px) 24px;background:#171C2E}.end img{width:92px;height:92px;border-radius:24px;margin:0 auto 24px;box-shadow:0 0 60px rgba(245,181,68,.25)}.end h2{font-family:"Nanum Myeongjo",serif;font-size:clamp(28px,4vw,46px);font-weight:800;margin:0 0 30px}.end small{display:block;margin-top:20px;color:#8A93AD}.end small a{text-decoration:underline}
.kw span{border-color:#8A93AD}.wt .scr{position:absolute;inset:calc(var(--w)*.034);border-radius:calc(var(--w)*.13);overflow:hidden;background:#000}.wt .scr img{width:100%;height:auto;object-fit:initial;border-radius:0;will-change:transform}
.feat .vis{position:relative;--w:clamp(220px,min(22vw,38vh),280px)}.pro{display:inline-block;margin-left:10px;padding:3px 11px;border-radius:99px;background:#F5B544;color:#0E1220;font-size:13px;font-weight:800;vertical-align:1px}
.phone.tr img.b{position:absolute;left:calc(var(--w)*.034);top:calc(var(--w)*.034);width:calc(100% - var(--w)*.068);height:calc(100% - var(--w)*.068);animation:trx 7s ease-in-out infinite}@keyframes trx{0%,22%{opacity:0}34%,88%{opacity:1}100%{opacity:0}}
.cardup{position:absolute;left:50%;width:calc(var(--w)*1.16);border-radius:calc(var(--w)*.05);border:1px solid rgba(255,255,255,.18);box-shadow:0 26px 60px rgba(0,0,0,.65);transform:translate(-50%,0);animation:cup 6.5s cubic-bezier(.2,.8,.2,1) infinite}@keyframes cup{0%{opacity:0;transform:translate(-50%,46px)}14%,82%{opacity:1;transform:translate(-50%,0)}94%,100%{opacity:0;transform:translate(-50%,46px)}}
.cardup.pulse{animation:cpl 6s ease-in-out infinite}@keyframes cpl{0%,100%{transform:translate(-50%,0) scale(1)}12%{transform:translate(-50%,0) scale(1.06)}24%{transform:translate(-50%,0) scale(1)}}
.tab{position:relative;width:min(100%,460px);aspect-ratio:2064/2752;border-radius:28px;background:#0b0b0d;padding:14px;box-shadow:0 40px 80px rgba(0,0,0,.5)}.tab:before{content:"";position:absolute;inset:0;border-radius:inherit;box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.14)}.tab img{width:100%;height:100%;object-fit:cover;border-radius:16px}
.ipad .vis{justify-content:flex-start;padding-bottom:40px}.ipad .vis .phone{position:absolute;right:0;bottom:0;--w:clamp(130px,min(13vw,22vh),170px);animation:ipf 6s ease-in-out infinite}@keyframes ipf{0%,100%{transform:translateY(0) rotate(2deg)}50%{transform:translateY(-16px) rotate(-1deg)}}
.get{display:flex;align-items:center;gap:22px;flex-wrap:wrap}.qr{display:flex;align-items:center;gap:12px;font-size:13px;line-height:1.5;color:#8A93AD;text-align:left}.qr img{width:72px;height:72px;border-radius:10px;background:#fff;padding:5px}@media(max-width:900px){.qr{display:none}}
.faq{padding:clamp(56px,7vw,90px) 0;border-top:1px solid #1B2135}.faq .in{max-width:820px}.faq h2{font-family:"Nanum Myeongjo",serif;font-size:clamp(24px,3vw,34px);font-weight:800;margin:0 0 22px}.faq details{border-bottom:1px solid #232A42;padding:18px 0}.faq summary{cursor:pointer;font-weight:700;font-size:18px}.faq p{margin:12px 0 0;color:#8A93AD;line-height:1.75}
@media(max-width:900px){.hero .in,.page .in,.tts .in,.feat .in,.why .grid{grid-template-columns:minmax(0,1fr)}.feat.rev .tx{order:0}.stage{height:420px;gap:12px}.stage .phone{--w:min(42vw,170px)}.stage .phone:last-child{margin-top:50px}.hstats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}.paper{height:400px}}"""
  stars = "".join(f'<i class="star" style="left:{x}%;top:{y}%;animation-delay:-{d}s"></i>' for x, y, d in [(8,12,0),(22,30,1.2),(46,8,2.4),(64,22,.6),(84,10,3.1),(92,40,1.8),(30,70,2.7),(74,66,.3),(56,86,3.6),(12,54,1.1)])
  sents = ("" if lang in ("ja", "zh-hans", "zh-hant") else " ").join(f"<span>{e(t)}</span>" for t in SAMPLE) + " "   # 일본어는 문장 사이를 띄우지 않음
  paras = "".join(f"<p>{e(t)}</p>" for t in SAMPLE)
  # 1.1: 스토어 스크린샷(app/Chaekkan/content/store/v2)과 같은 문장·같은 화면. 구간마다 움직임 하나(번역 전환·만화 스크롤·카드 올라옴)
  def ck_crop(name, box, dst, w=900):
      im = Image.open(os.path.join(RAW, name + ".png")).convert("RGB").crop(box); im = im.resize((w, int(im.height * w / im.width)))
      im.save(f"{D}/{dst}.webp", "WEBP", quality=86); return f"{dst}.webp"
  CK_MARK = ck_crop("s6_mark_tab", (40, 1380, 1280, 1990), "card-mark"); CK_TOC = ck_crop("s7_pdf_toc", (40, 1385, 1280, 1985), "card-toc"); CK_FREE = ck_crop("s9_free", (8, 905, 1312, 1500), "card-free"); CK_WIFI = ck_crop("s10_wifi", (16, 496, 1304, 1190), "card-wifi")   # 1.5: 고전 받기·PC에서 넣기(스토어 스크린샷과 같은 조각)
  def ck_tx(x): return f"""<div class="tx r"><span class="k">{e(x['kicker'])}</span><h3>{br(x['title'])}</h3>{'<p>' + e(x['body']) + '</p>' if x.get('body') else ''}</div>"""
  def ck_feat(k, vis, rev, cls=""): return f"""<section class="feat{' rev' if rev else ''} {cls}"><div class="in">{ck_tx(SCN[k])}<div class="vis r d1">{vis}</div></div></section>"""
  SCN = {x["kicker"]: x for x in m["scenes"]}; SCN.update(sc)          # 책장 화면은 첫 화면과 이어 읽기 구간에서 같이 써서 구간은 따로 찾음
  RES = sc["s1_library"]
  feats_a = ""   # 무료 고전 받기는 아래 '파일이 아직 없을 때' 자리로(대표님 12-07 개편: 받아 둔 파일을 읽는 사람이 먼저)
  # 1.7.0(판 카드 #813, 책칸 세션 요청): 이어 읽기 알림 — 책장 맨 위 제안 카드가 보이는 실제 캡처(한·일만 있음, 다른 언어는 옛 책장 화면)
  if os.path.exists(os.path.join(RAW, "s11_resume.png")):
      RSM = save(os.path.join(RAW, "s11_resume.png"), f"{D}/s11_resume.webp", 900); CK_RSM = ck_crop("s11_resume", (61, 402, 1259, 828), "card-resume")
      res_vis = phone(RSM, T["alt"]["resume"]) + f'<img class="cardup pulse" style="top:14%" src="{CK_RSM}" alt="{e(T["alt"]["resume"])}" loading="lazy">'
  else:
      res_vis = phone(S["s1_library"], T["alt"]["resume"])
  feats_a += f"""<section class="feat rev"><div class="in">{ck_tx(RES)}<div class="vis r d1">{res_vis}</div></div></section>"""
  feats_a += ck_feat("s10_wifi", phone(S["s10_wifi"], T["alt"]["wifi"]) + f'<img class="cardup pulse" style="top:18%" src="{CK_WIFI}" alt="{e(T["alt"]["wifi_card"])}" loading="lazy">', False)   # 1.5: 음량 버튼 구간 대신(음량 버튼은 아래 작은 카드에 있음)   # 12-07: 여러 권 한 번에 넣기를 앞으로
  # 12-07(대표님: 아이패드로도 볼 수 있다는 걸 알 수 있어야): 실제 아이패드 캡처(스토어 스크린샷 원본)에 아이폰을 겹쳐서. 아이패드 사용은 무료, 기기 사이 이어 읽기는 Pro(설명에만)
  IP = os.path.join(RAW, "ipad", "s1_library.png")
  if m.get("ipad") and os.path.exists(IP):
      IPD = save(IP, f"{D}/ipad_library.webp", 1100)
      feats_a += f"""<section class="feat rev ipad"><div class="in">{ck_tx(m['ipad'])}<div class="vis r d1"><div class="tab"><img src="{IPD}" alt="{e(m['ipad']['alt'])}" loading="lazy"></div>{phone(S['s2_reader'], T['alt']['reader'])}</div></div></section>"""
  # 다른 언어는 원문만 있는 그 언어 화면 캡처가 없어 번역 화면 한 장(한국어 원문 화면은 아래 메뉴가 한국어라 쓰지 않음)
  feats_a += ck_feat("s3_translate", (f"""<div class="phone tr"><img src="{S['s3_original']}" alt="{e(T['alt']['original'])}" loading="lazy"><img class="b" src="{S['s3_translate']}" alt="{e(T['alt']['translate'])}" loading="lazy"></div>""" if lang == "ko" else phone(S["s3_translate"], T["alt"]["translate"])), False)
  feats = ck_feat("s5_webtoon", f"""<div class="phone"><div class="scr"><img src="{WT}" alt="{e(T['alt']['webtoon'])}" id="wti"></div></div>""", True, "wt")
  feats += ck_feat("s6_mark", phone(S["s6_mark"], T["alt"]["mark"]) + f'<img class="cardup" style="top:56%" src="{CK_MARK}" alt="{e(T["alt"]["mark_card"])}" loading="lazy">', False)
  feats += ck_feat("s7_pdf", phone(S["s7_pdf"], T["alt"]["pdf"]) + f'<img class="cardup" style="top:50%" src="{CK_TOC}" alt="{e(T["alt"]["toc"])}" loading="lazy">', True)
  feats += ck_feat("s9_free", phone(S["s9_free"], T["alt"]["free"]) + f'<img class="cardup" style="top:30%" src="{CK_FREE}" alt="{e(T["alt"]["free_card"])}" loading="lazy">', False)   # 1.5 → 12-07 아래로
  # 12-07(대표님: QR 넣어도 되는 거 아님?): PC로 보는 사람이 폰 카메라로 찍으면 /chaekkan/get/ → 아이폰·아이패드는 App Store, 그 밖은 이 페이지(뽑기 한입과 같은 방식)
  qr_html = ""
  if m.get("qr"):
      qn = "qr" if lang == "ko" else f"qr_{lang}"
      if os.path.exists(f"raw/chaekkan/qr/{qn}.png"):
          QRF = save(f"raw/chaekkan/qr/{qn}.png", f"{D}/qr.png", 240, "PNG")
          st = a["store"] if lang == "ko" else f"https://apps.apple.com/{CC[lang]}/app/id{a['id']}"
          back = "/chaekkan/" if lang == "ko" else f"/{lang}/chaekkan/"
          os.makedirs(f"{D}/get", exist_ok=True)
          open(f"{D}/get/index.html", "w").write(f'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>{e(name)}</title>
<script>var u=navigator.userAgent,i=/iPhone|iPad|iPod/.test(u)||(/Macintosh/.test(u)&&navigator.maxTouchPoints>1);location.replace(i?{json.dumps(st)}:{json.dumps(back)});</script></head><body style="font-family:sans-serif;padding:40px 20px;text-align:center"><p><a href="{e(st)}">App Store</a></p></body></html>''')
          qr_html = f'<div class="qr"><img src="{QRF}" alt="">{br(m["qr"])}</div>'
  faq = "".join(f"<details><summary>{e(q['q'])}</summary><p>{e(q['a'])}</p></details>" for q in m["faq"])
  rd, ts = sc["s2_reader"], sc["s4_tts"]
  body = f"""<header class="hero">{stars}<div class="in"><div class="r"><span class="chip"><img src="icon.png" alt="">{e(name)}</span><h1>{br(m['hero_title'])}</h1><p>{e(m['hero_sub'])}</p><div class="get">{store_btn(a, lang=lang)}{qr_html}</div>
<div class="hstats">{''.join(f'<div><b>{e(n)}</b><span>{e(l)}</span></div>' for n,l in m['stats'])}</div></div>
<div class="stage r d1"><i class="glow"></i>{phone(S['s1_library'], T['alt']['library'])}{phone(S['s2_reader'], T['alt']['reader'])}</div></div></header>
<section class="page"><div class="in"><div class="r"><span class="k">{e(rd['kicker'])}</span><h2>{br(rd['title'])}</h2><p class="d">{e(rd['body'])}</p>
<div class="ctl">{T['font_glyph']}<input type="range" id="fs" min="15" max="24" value="18" aria-label="{e(T['font'])}"><b id="fv">18</b>{T['font_glyph']}</div></div>
<div class="paper r d1" id="pp"><div class="txt" id="tx">{paras}</div><div class="ft"><span>{e(T['sample_book'])}</span><span id="pg">34%</span></div></div></div></section>
{feats_a}
<section class="tts"><div class="in"><div class="read r" id="rd">{sents}<div class="bar"><span class="pl"><i></i><i></i></span><span class="wv">{'<i></i>' * 14}</span></div></div>
<div class="r d1"><span class="k">{e(ts['kicker'])}</span><h2>{br(ts['title'])}</h2><p class="d">{e(ts['body'])}</p></div></div></section>
{feats}
<section class="why"><div class="in grid">{''.join(f'<div class="r d{i % 4}"><h4>{e(w["title"])}</h4><p>{e(w["body"])}</p></div>' for i,w in enumerate(m['why']))}</div></section>
<section class="faq"><div class="in"><h2>{e(T['FAQ'])}</h2>{faq}</div></section>
<section class="end r"><img src="icon.png" alt=""><h2>{e(m['cta'])}</h2>{store_btn(a, lang=lang)}<small><a href="{e(a['privacy'])}">{e(UI[lang]['LINK_PRIVACY'])}</a></small></section>"""
  js = "const PARA=" + json.dumps(T["para"], ensure_ascii=False) + ";" + """const fs=document.getElementById('fs'),tx=document.getElementById('tx'),pp=document.getElementById('pp'),fv=document.getElementById('fv');
const ps=[...tx.children];const fit=()=>{ps.forEach(x=>x.style.display='');const H=tx.clientHeight;let n=0;ps.forEach(x=>{if(x.offsetTop+x.offsetHeight>H)x.style.display='none';else n++});document.getElementById('pg').textContent=n+' / '+ps.length+' '+PARA;};const setF=v=>{tx.style.fontSize=v+'px';fv.textContent=v;fit();pp.classList.remove('flip');void pp.offsetWidth;pp.classList.add('flip')};addEventListener('resize',fit);fs.oninput=()=>setF(fs.value);setF(18);
const sp=[...document.querySelectorAll('#rd span')];let si=0;const rd=document.getElementById('rd');
const tick=()=>{const r=rd.getBoundingClientRect();if(r.top<innerHeight&&r.bottom>0){sp.forEach(x=>x.classList.remove('on'));sp[si].classList.add('on');si=(si+1)%sp.length}};
if(!matchMedia('(prefers-reduced-motion: reduce)').matches)setInterval(tick,2200);tick();
const wt=document.getElementById('wti'),ws=wt.closest('.wt');const wf=()=>{const r=ws.getBoundingClientRect(),p=Math.min(1,Math.max(0,(innerHeight-r.top)/(innerHeight+r.height)));const sc=wt.parentElement;wt.style.transform='translateY('+(-(wt.offsetHeight-sc.clientHeight)*p)+'px)'};addEventListener('scroll',wf,{passive:true});addEventListener('resize',wf);wt.complete?wf():wt.onload=wf;"""
  if lang != "ko":   # 그 언어 글꼴(나눔명조·Pretendard 에 가나·번체 한자가 없음). 영어는 Noto Serif + Pretendard
    sf, sa = {"ja": ("Noto Serif JP", "Noto Sans JP"), "zh-hans": ("Noto Serif SC", "Noto Sans SC"), "zh-hant": ("Noto Serif TC", "Noto Sans TC"), "en": ("Noto Serif", "Pretendard Variable")}[lang]
    fams = "&".join(f"family={f.replace(' ', '+')}:wght@400;500;700;800" for f in ([sf, sa] if lang != "en" else [sf]))
    css = css.replace("@import url('https://fonts.googleapis.com/css2?family=Nanum+Myeongjo:wght@400;700;800&display=swap');", f"@import url('https://fonts.googleapis.com/css2?{fams}&display=swap');")
    if lang in ("ja", "zh-hans", "zh-hant"):   # 띄어쓰기가 없어 keep-all 이면 한 줄로 넘침. 제목은 구절 단위(크롬, 일본어), 그 밖은 글자 단위
        css += "body{word-break:normal;line-break:strict;overflow-wrap:anywhere}h1,h2,h3,h4,.k,.hstats b{word-break:auto-phrase}.hero h1{font-size:clamp(32px,3.5vw,50px)}.hstats b{font-size:clamp(15px,1.25vw,18px)}"
    else:
        css += "body{word-break:normal;overflow-wrap:break-word}.hero h1{font-size:clamp(34px,3.2vw,46px);letter-spacing:-.02em}.hstats b{font-size:clamp(15px,1.3vw,19px)}"   # 일본어 글자가 넓어 한국어 크기로는 제목이 4줄로 꺾임   # 일본어는 띄어쓰기가 없어 keep-all 이면 한 줄로 넘침. 제목은 구절 단위(크롬), 사파리는 글자 단위
    css = css.replace('"Nanum Myeongjo",serif', f'"{sf}",serif').replace('font-family:"Pretendard Variable",Pretendard,sans-serif', f'font-family:"{sa}","Pretendard Variable",sans-serif').replace('font-family:"Pretendard Variable",sans-serif', f'font-family:"{sa}",sans-serif')
  write(a, css, body, js, lang=lang)
ck_page("ko")
if not OLD:
    for l in MT:
        if "chaekkan" in MT[l]: ck_page(l)

# ───────────────────────── 일한만큼 받자: 장부형 ─────────────────────────
a = A["fairlypaid"]; m = a["m"]; S = a["shots"]; sc = {x["screen"]: x for x in m["scenes"]}
LEDGER = [("일한 돈", "105시간 30분", 1096050), ("주휴수당", "4주", 123840), ("추가 및 공제 내역", "", -70000), ("뗀 돈", "", -27200)]   # 앱 견본(11월)과 같은 숫자
ledger = "".join(f'<li style="--i:{i}"><span>{e(n)}<small>{e(s_)}</small></span><b class="{"mn" if v < 0 else ""}">{"+" if v > 0 else "-"}{abs(v):,}</b></li>' for i, (n, s_, v) in enumerate(LEDGER))
def fp_title(t): x = t.split("/"); return f"<em>{e(x[0].strip())}</em><br>" + "<br>".join(e(y.strip()) for y in x[1:])
css = PRETENDARD + """body{font-family:"Pretendard Variable",Pretendard,sans-serif;background:#F3F4F6;color:#101114}nav{background:rgba(243,244,246,.86)}
em{font-style:normal;background:linear-gradient(transparent 56%,#D3F55A 56%,#D3F55A 92%,transparent 92%) no-repeat 0 0/0% 100%;padding:0 .06em;transition:background-size 1s cubic-bezier(.2,.7,.2,1) .45s}.on em,.lg.on em{background-size:100% 100%}
.hero{background:#ECF5CC;padding:clamp(48px,8vh,96px) 0 0;overflow:hidden}.hero .in{display:grid;grid-template-columns:1.05fr 1fr;gap:clamp(24px,4vw,64px);align-items:end}
.hero .chip{display:inline-flex;align-items:center;gap:12px;font-weight:800;font-size:17px}.hero .chip img{width:48px;height:48px;border-radius:12px;box-shadow:0 6px 16px rgba(16,17,20,.12)}
.hero h1{font-size:clamp(42px,5.6vw,80px);line-height:1.12;letter-spacing:-.05em;font-weight:900;margin:26px 0 20px}.hero h1 em{background-image:linear-gradient(transparent 56%,#C4EC40 56%,#C4EC40 92%,transparent 92%)}
.hero p{font-size:clamp(17px,1.4vw,20px);line-height:1.6;color:#4A5160;margin:0 0 32px;max-width:480px}.hero .tx{padding-bottom:clamp(56px,9vh,110px)}
.hero .vis{position:relative;height:clamp(460px,62vh,600px)}.hero .vis .phone{position:absolute;--w:clamp(230px,21vw,280px);left:2%;top:0}.hero .vis .phone.p2{left:auto;right:0;top:90px;--w:clamp(210px,19vw,250px)}
.lg{position:absolute;left:-6%;bottom:36px;width:min(380px,82%);background:#fff;border-radius:22px;padding:22px 24px 10px;box-shadow:0 30px 70px rgba(16,17,20,.18);z-index:2}
.lg .lb{font-size:13px;color:#9AA0AA}.lg .amt{font-size:38px;font-weight:900;letter-spacing:-.04em;font-variant-numeric:tabular-nums;margin:4px 0 8px}.lg .amt small{font-size:.5em;margin-left:2px}
.lg ul{list-style:none;margin:0;padding:0}.lg li{display:flex;justify-content:space-between;align-items:baseline;padding:11px 0;border-top:1px solid #E3E5E9;font-size:15px;opacity:0;transform:translateY(8px);transition:opacity .6s,transform .6s;transition-delay:calc(.9s + var(--i)*.14s)}
.lg li small{color:#9AA0AA;font-size:12px;margin-left:8px}.lg li b{font-variant-numeric:tabular-nums}.lg li b.mn{color:#E5484D}.lg.on li{opacity:1;transform:none}
.btn.main{background:#101114;color:#fff}.btn.soon{background:#101114;color:#fff;opacity:.92}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;padding:clamp(56px,8vw,96px) 0 0}.stats div{background:#fff;border-radius:24px;padding:28px 26px}.stats b{display:block;font-size:clamp(30px,3.4vw,44px);font-weight:900;letter-spacing:-.04em}.stats span{color:#5B616C;font-size:15px}
.calc{padding:clamp(80px,11vw,140px) 0}.calc .in{display:grid;grid-template-columns:1fr 1fr;gap:clamp(32px,6vw,90px);align-items:center}.calc h2{font-size:clamp(32px,4.4vw,54px);line-height:1.18;letter-spacing:-.05em;font-weight:900;margin:0 0 18px}.calc .sub{font-size:18px;color:#5B616C;line-height:1.6;margin:0}
.box{background:#fff;border-radius:28px;padding:clamp(26px,3vw,40px);box-shadow:0 20px 60px rgba(16,17,20,.08)}.box label{display:block;font-size:14px;color:#9AA0AA;margin-bottom:8px}.box .row{margin-bottom:26px}
.box input[type=text]{width:100%;border:0;border-bottom:2px solid #101114;font:inherit;font-size:34px;font-weight:800;padding:4px 0;background:transparent;font-variant-numeric:tabular-nums;outline:none}
.box input[type=range]{width:100%;accent-color:#101114;height:28px}.hv{font-size:22px;font-weight:800;font-variant-numeric:tabular-nums}.res{border-top:1px solid #E3E5E9;padding-top:22px}.res .lb{font-size:14px;color:#9AA0AA}.res .v{font-size:clamp(36px,4vw,48px);font-weight:900;letter-spacing:-.04em;font-variant-numeric:tabular-nums;margin-top:4px}
.res .need{font-size:17px;font-weight:700;margin-top:8px;min-height:24px}.note{font-size:13px;color:#9AA0AA;line-height:1.6;margin-top:16px}
.feat{padding:clamp(72px,10vw,120px) 0;border-top:1px solid #E3E5E9}.feat .in{display:grid;grid-template-columns:1fr 1fr;gap:70px;align-items:center}.feat.rev .tx{order:2}.feat .vis{display:flex;justify-content:center}.feat .phone{--w:clamp(230px,min(22vw,40vh),290px)}
.feat .k{display:inline-block;font-weight:800;font-size:14px;background:#101114;color:#D3F55A;border-radius:8px;padding:5px 10px}.feat h3{font-size:clamp(30px,4vw,48px);letter-spacing:-.05em;line-height:1.18;margin:16px 0 18px;font-weight:900}.feat p{font-size:18px;color:#5B616C;line-height:1.7;margin:0;max-width:430px}
.why{padding:clamp(72px,9vw,110px) 0;background:#101114;color:#fff}.why .grid{display:grid;grid-template-columns:repeat(3,1fr);gap:40px}.why h4{font-size:22px;margin:0 0 10px;font-weight:800}.why h4:before{content:"";display:block;width:28px;height:6px;border-radius:3px;background:#D3F55A;margin-bottom:18px}.why p{margin:0;color:#B5BAC4;line-height:1.7}
.end{padding:120px 24px;text-align:center;background:#ECF5CC}.end img{width:96px;height:96px;border-radius:24px;margin:0 auto 24px;box-shadow:0 10px 30px rgba(16,17,20,.15)}.end h2{font-size:clamp(30px,4.6vw,52px);letter-spacing:-.05em;margin:0 0 30px;font-weight:900}.end small{display:block;margin-top:20px;color:#5B616C}.end small a{text-decoration:underline}
""" + """.hero .vis .phone{transition:transform 1.2s cubic-bezier(.2,.7,.2,1),opacity 1s}.hero .vis:not(.on) .phone{transform:translateX(-40px) rotate(-4deg);opacity:0}.hero .vis:not(.on) .phone.p2{transform:translateX(50px) rotate(5deg)}.hero .vis .phone.p2{transition-delay:.15s}
.hero .vis.on .phone{animation:fl 6s ease-in-out 1.4s infinite}.hero .vis.on .phone.p2{animation-delay:2.6s}@keyframes fl{50%{transform:translateY(-10px)}}
.lg{transition:transform 1s cubic-bezier(.2,.7,.2,1) .5s,opacity .8s .5s}.vis:not(.on) .lg{transform:translateY(40px) scale(.96);opacity:0}
.stats div{position:relative;overflow:hidden}.stats div:after{content:"";position:absolute;left:0;bottom:0;height:5px;width:100%;background:#D3F55A;transform:scaleX(0);transform-origin:left;transition:transform 1.1s cubic-bezier(.2,.7,.2,1) .4s}.stats div.on:after{transform:none}
.stats b{display:block;transform-origin:left bottom;transition:transform .7s cubic-bezier(.34,1.6,.5,1) .25s}.stats div:not(.on) b{transform:scale(.6) translateY(10px)}
.box input[type=range]{transition:none}.res .v{transition:color .3s}.res.pop .v{animation:pp .45s}@keyframes pp{40%{transform:scale(1.06)}}
.feat .vis{position:relative}.fx{position:absolute;z-index:2;background:#fff;border-radius:16px;padding:12px 16px;box-shadow:0 18px 44px rgba(16,17,20,.16);font-size:15px;font-weight:700;white-space:nowrap;transition:transform .9s cubic-bezier(.34,1.5,.5,1) .7s,opacity .6s .7s;font-variant-numeric:tabular-nums}
.vis:not(.on) .fx{opacity:0;transform:translateY(24px) scale(.9)}.fx small{display:block;font-size:12px;color:#9AA0AA;font-weight:600;margin-bottom:2px}.fx .big{font-size:24px;font-weight:900;letter-spacing:-.03em}
.fx.hol{left:2%;top:18%}.fx.hol .ck{display:inline-flex;width:22px;height:22px;border-radius:11px;background:#101114;color:#D3F55A;align-items:center;justify-content:center;font-size:13px;margin-right:8px;vertical-align:2px}
.fx.run{right:0;top:22%}.fx.run .dot{display:inline-block;width:8px;height:8px;border-radius:4px;background:#E5484D;margin-right:6px;animation:bl 1.4s infinite;vertical-align:2px}@keyframes bl{50%{opacity:.25}}
.fx.dial{left:0;bottom:22%;padding:14px 20px}.roll{display:inline-flex;height:1.15em;overflow:hidden;vertical-align:bottom}.roll span{display:block;line-height:1.15em}.roll i{display:flex;flex-direction:column;font-style:normal;transition:transform 1.6s cubic-bezier(.2,.7,.2,1) 1.1s}.vis:not(.on) .roll i{transform:translateY(0)}.vis.on .roll i{transform:translateY(calc(-1.15em * var(--n)))}
.fx.calc2{right:-2%;bottom:20%}.fx.calc2 .eq{display:block;font-size:22px;font-weight:900;margin-top:4px;clip-path:inset(0 100% 0 0);transition:clip-path 1s steps(14) 1.6s}.vis.on .fx.calc2 .eq{clip-path:inset(0 0 0 0)}
.why h4:before{transform:scaleX(0);transform-origin:left;transition:transform .9s cubic-bezier(.2,.7,.2,1) .35s}.why .on h4:before{transform:none}
.end img{transition:transform 1s cubic-bezier(.34,1.6,.5,1) .2s}.end:not(.on) img{transform:scale(.6) rotate(-12deg)}.end.on img{animation:bob 4s ease-in-out 1.4s infinite}@keyframes bob{50%{transform:translateY(-8px) rotate(-3deg)}}
.end h2 .ul{background:linear-gradient(transparent 60%,#C4EC40 60%,#C4EC40 92%,transparent 92%) no-repeat 0 0/0% 100%;transition:background-size 1s .6s}.end.on h2 .ul{background-size:100% 100%}
.fx.sev{right:-2%;top:30%}.fx.sev .big{display:inline-block;background:linear-gradient(transparent 56%,#D3F55A 56%,#D3F55A 92%,transparent 92%)}
.fx.job{left:-2%;top:26%;padding:12px}.fx.job span{display:block;padding:9px 14px;border-radius:12px;border:1px solid #E3E5E9;margin-top:6px;font-size:14px;animation:jb 6.6s infinite;animation-play-state:paused}.fx.job span:first-of-type{margin-top:4px}.vis.on .fx.job span{animation-play-state:running}
.fx.job span:nth-of-type(2){animation-delay:2.2s}.fx.job span:nth-of-type(3){animation-delay:4.4s}@keyframes jb{0%,30%{background:#101114;color:#D3F55A;border-color:#101114}34%,100%{background:#fff;color:#101114;border-color:#E3E5E9}}
@media(max-width:900px){.fx.hol{left:0;top:auto;bottom:6%}.fx.run{right:0;top:8%}.fx.dial{left:0;bottom:10%}.fx.calc2{right:0;bottom:8%}.fx.sev{right:0;top:auto;bottom:8%}.fx.job{left:0;top:auto;bottom:4%}}
@media(max-width:900px){.hero .in,.calc .in,.feat .in{grid-template-columns:minmax(0,1fr)}.hero .tx{padding-bottom:0}.hero .vis{height:740px;margin-top:20px}.hero .vis .phone{--w:210px;left:4%}.hero .vis .phone.p2{--w:180px;top:70px}.lg{left:auto;right:2%;top:410px;bottom:auto;width:300px}.lg .amt{font-size:30px}.feat.rev .tx{order:0}.stats,.why .grid{grid-template-columns:1fr}.feat .phone{--w:240px}}"""
mins = "".join(f"<span>{x:02d}</span>" for x in [52, 54, 56, 58, 0])   # 다이얼이 돌아 10:00에 멈춤
FX = {"home_scrolled": '<div class="fx hol"><small>주휴수당</small><span class="ck">✓</span><span class="big">+30,960원</span></div>',
      "clock": '<div class="fx run"><small><span class="dot"></span>근무 중</small><span class="big"><span id="earn">23,625</span>원</span></div>',
      "input": f'<div class="fx dial"><small>출근</small><span class="big"><span class="roll"><i style="--n:1"><span>09</span><span>10</span></i></span>:<span class="roll"><i style="--n:4">{mins}</i></span></span></div>',
      "pay": '<div class="fx calc2"><small>기본급</small>105시간 30분<span class="eq">= 1,096,050원</span></div>',
      # 1.3.0(판 카드 #149): 퇴직금 = 숫자 세기(앱 시연 값 1,020,607원), 하는 일 고르기 = 선택이 차례로 바뀜(앱 묶음 이름)
      "severance": '<div class="fx sev"><small>예상 퇴직금</small><span class="big"><span id="sevn" data-to="1020607">0</span>원</span></div>',
      "flow": '<div class="fx job"><small>어떤 일을 하세요?</small><span>매장 알바</span><span>월급 직원</span><span>배달·대리</span></div>'}
feats = "".join(f"""<section class="feat{' rev' if i % 2 else ''}"><div class="in"><div class="tx r"><span class="k">{e(sc[k]['kicker'])}</span><h3>{fp_title(sc[k]['title'])}</h3><p>{e(sc[k]['body'])}</p></div><div class="vis r d1">{phone(S[k], sc[k]['kicker'])}{FX[k]}</div></div></section>""" for i, k in enumerate(["home_scrolled", "severance", "clock", "flow", "input", "pay"]))
body = f"""<header class="hero"><div class="in"><div class="tx r"><span class="chip"><img src="icon.png" alt="">{e(a['ko_name'])}</span><h1>{fp_title(m['hero_title'])}</h1><p>{e(m['hero_sub'])}</p>{store_btn(a)}</div>
<div class="vis r d1">{phone(S['home'], '홈')}{phone(S['clock'], '근무 중', 'p2')}<div class="lg" id="lg"><div class="lb">11월 예상 실수령액</div><div class="amt"><em><span id="lga">0</span><small>원</small></em></div><ul>{ledger}</ul></div></div></div></header>
<div class="in"><div class="stats">{''.join(f'<div class="r d{i}"><b>{e(n)}</b><span>{e(l)}</span></div>' for i, (n, l) in enumerate(m['stats']))}</div></div>
<section class="calc" id="calc"><div class="in"><div class="r"><h2>{fp_title(C['FP_CALC_T'])}</h2><p class="sub">{e(C['FP_CALC_SUB'])}</p></div>
<div class="box r d1"><div class="row"><label for="cw">{e(C['FP_CALC_WAGE'])}</label><input id="cw" type="text" inputmode="numeric" value="10,320"></div>
<div class="row"><label for="ch">{e(C['FP_CALC_HOURS'])} <span class="hv" id="chv">20</span></label><input id="ch" type="range" min="0" max="40" step="1" value="20"></div>
<div class="res"><div class="lb">{e(C['FP_CALC_OK'])}</div><div class="v"><span id="cr">0</span>원</div><div class="need" id="cn"></div></div><div class="note">{e(C['FP_CALC_NOTE'])}</div></div></div></section>
{feats}
<section class="why"><div class="in grid">{''.join(f'<div class="r d{i}"><h4>{e(w["title"])}</h4><p>{e(w["body"])}</p></div>' for i, w in enumerate(m['why']))}</div></section>
<section class="end r"><img src="icon.png" alt=""><h2><span class="ul">{e(m['cta'])}</span></h2>{store_btn(a)}<small><a href="{e(a['privacy'])}">{e(C['LINK_PRIVACY'])}</a></small></section>"""
NEED = json.dumps(C["FP_CALC_NEED"], ensure_ascii=False)
js = """const lg=document.getElementById('lg'),lga=document.getElementById('lga');new IntersectionObserver((es,ob)=>{if(!es[0].isIntersecting)return;ob.disconnect();lg.classList.add('on');
const to=1122690,t0=performance.now()+(matchMedia('(prefers-reduced-motion: reduce)').matches?-9e9:400),f=t=>{const p=Math.max(0,Math.min(1,(t-t0)/1500));lga.textContent=Math.round(to*(1-Math.pow(1-p,3))).toLocaleString();if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)},{threshold:.2}).observe(lg);
const cw=document.getElementById('cw'),ch=document.getElementById('ch'),chv=document.getElementById('chv'),cr=document.getElementById('cr'),cn=document.getElementById('cn'),NEED=""" + NEED + """;
let calc=()=>{const w=+(cw.value.replace(/[^0-9]/g,''))||0,h=+ch.value;chv.textContent=h;const hol=x=>Math.round(Math.min(8,Math.min(40,x)/5)*w);
cr.textContent=(h>=15?hol(h):0).toLocaleString();cn.textContent=h<15?NEED.replace('{h}',15-h).replace('{w}',hol(15).toLocaleString()):''};
let demo=true;cw.addEventListener('input',()=>{demo=false;const n=+(cw.value.replace(/[^0-9]/g,''))||0;cw.value=n?n.toLocaleString():'';calc()});ch.addEventListener('input',()=>{demo=false;calc()});
const res=document.querySelector('.res');let last=-1;const calc0=calc;calc=()=>{calc0();const v=cr.textContent;if(v!==last){res.classList.remove('pop');void res.offsetWidth;res.classList.add('pop');last=v}};
const RM=matchMedia('(prefers-reduced-motion: reduce)').matches;
new IntersectionObserver((es,ob)=>{if(!es[0].isIntersecting)return;ob.disconnect();if(RM){calc();return}ch.value=0;calc();let h=0;const st=setInterval(()=>{if(!demo){clearInterval(st);return}h+=1;ch.value=h;calc();if(h>=20)clearInterval(st)},70)},{threshold:.5}).observe(document.getElementById('calc'));
const sevn=document.getElementById('sevn');new IntersectionObserver((es,ob)=>{if(!es[0].isIntersecting)return;ob.disconnect();const to=+sevn.dataset.to;if(RM){sevn.textContent=to.toLocaleString();return}const t0=performance.now()+700,f=t=>{const p=Math.max(0,Math.min(1,(t-t0)/1400));sevn.textContent=Math.round(to*(1-Math.pow(1-p,3))).toLocaleString();if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)},{threshold:.4}).observe(sevn);
const earn=document.getElementById('earn');let ev=23625;if(!RM)setInterval(()=>{ev+=3;earn.textContent=ev.toLocaleString()},1050);calc();"""
write(a, css, body, js)

# ───────────────────────── 로아리: 밤하늘 모빌형 ─────────────────────────
# 2026-11-16: 스토어 스크린샷(app/Loary/tools/store/compose.py 3차)과 같은 문장·같은 화면. 첫 화면 바탕은 스토어 헤더 모빌 영상(글자 없음).
# 사장님 "최대한 섹션마다 애니메이션" → 첫 화면·기능 7개·안내·마무리 전부 움직임 하나씩. 글자·숫자는 앱 실제 문구·시연 값(측정 44dB)만.
a = A["loary"]; m = a["m"]; S = a["shots"]; sc = {x["screen"]: x for x in m["scenes"]}
for f in ("hero.mp4", "hero_poster.webp"): shutil.copy(f"raw/loary/{f}", f"{OUT}/loary/{f}")
open(f"{OUT}/loary/config.json", "w").write(json.dumps(L("loary_config.json")) + "\n")  # 앱 원격 스위치(검은 화면 배너). docs 는 빌드마다 지워지므로 여기서 다시 씀
def lo_hl(t, w): return br(t).replace(e(w), f"<em>{e(w)}</em>", 1) if w else br(t)
LO_SOUNDS = ["엄마 뱃속", "심장 박동", "백색 소음", "핑크 소음", "브라운 소음", "빗소리", "선풍기", "포근한 바람"]   # 앱 소리 이름(ko Localizable)
LO_FX = {
 "s2_picker": '<div class="fx pick"><span class="eq"><i></i><i></i><i></i><i></i></span><span class="rot">' + "".join(f'<b style="--i:{i}">{e(n)}</b>' for i, n in enumerate(LO_SOUNDS)) + '</span></div>',
 "s3_night": '<div class="fx cry"><span class="ring"></span><span class="a">울음 감지</span><span class="b">다시 켰어요</span></div>',
 "s4_volume": '<div class="fx db"><small>지금 소리 재기</small><span class="big"><span class="n" data-to="44">0</span>dB</span><span class="bar"><i></i><u></u></span><span class="lim">50dB</span></div>',
 "s5_sleep": '<div class="dim"></div><div class="fx off"><span class="mo"></span>화면 끄기</div>',
 "s6_mix": '<div class="fx mix"><span class="c1">심장 박동</span><span class="pl">+</span><span class="c2">빗소리</span></div>',
 "s7_week": '<div class="fx wk"><small>일주일간 잠든 시간</small><span class="dots">' + "".join(f'<i style="--i:{i}">{d}</i>' for i, d in enumerate("월화수목금토일")) + '</span></div>',
 "s8_tools": '<div class="fx tl">' + "".join(f'<span style="--i:{i}"><b>✓</b>{t}</span>' for i, t in enumerate(["수유등", "소음 측정", "녹음"])) + '</div>',
}
css = PRETENDARD + """body{font-family:"Pretendard Variable",Pretendard,sans-serif;background:#ECEAFB;color:#101634}nav{background:rgba(4,11,34,.72);color:#EEF0FF}
em{font-style:normal;color:#5848C8}.dark em{color:#B9B0FF}
.btn.main,.btn.soon{background:#B9B0FF;color:#040B22;opacity:1}
.hero{position:relative;background:#040B22;color:#EEF0FF;overflow:hidden;padding:clamp(40px,6vh,72px) 0 0}
.hero video,.hero .poster{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:.55;pointer-events:none}.hero .poster{background:#040B22 center/cover no-repeat}
.hero:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(4,11,34,.2),rgba(4,11,34,.75) 70%,#040B22);pointer-events:none}
.hero .in{position:relative;z-index:1;display:grid;grid-template-columns:1.05fr .95fr;gap:40px;align-items:end}
.chip{display:inline-flex;align-items:center;gap:10px;font-weight:800;font-size:16px;background:rgba(255,255,255,.08);padding:6px 16px 6px 6px;border-radius:16px;backdrop-filter:blur(8px)}.chip img{width:36px;height:36px;border-radius:10px}
.hero .k{display:block;font-size:clamp(17px,1.4vw,20px);color:#C8C4F0;font-weight:600;margin:28px 0 10px}
.hero h1{font-size:clamp(40px,5.4vw,76px);line-height:1.14;letter-spacing:-.045em;font-weight:800;margin:0 0 20px}
.hero p{font-size:clamp(16px,1.3vw,19px);line-height:1.7;color:#AEB3D6;margin:0 0 32px;max-width:470px}.hero .tx{padding-bottom:clamp(64px,10vh,120px)}
.hero .vis{position:relative;height:clamp(500px,64vh,640px);display:flex;justify-content:center}.hero .vis .phone{--w:clamp(240px,22vw,300px);position:absolute;top:30px}
.hero .vis .phone{animation:lofl 7s ease-in-out infinite}@keyframes lofl{50%{transform:translateY(-14px)}}
.hero .h1l{display:block;opacity:0;transform:translateY(24px);transition:opacity .9s,transform .9s cubic-bezier(.2,.7,.2,1)}.hero .on .h1l{opacity:1;transform:none}.hero .on .h1l+.h1l{transition-delay:.25s}
.hero h1 em{background:linear-gradient(90deg,#B9B0FF,#EEF0FF,#B9B0FF) 0 0/200% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;animation:losh 5s linear infinite}@keyframes losh{to{background-position:-200% 0}}
.feat{padding:clamp(56px,7vw,100px) 0}.feat .in{display:grid;grid-template-columns:1fr 1fr;gap:clamp(24px,5vw,80px);align-items:center}.feat.rev .tx{order:2}.feat .tx{max-width:470px;justify-self:end}.feat.rev .tx{justify-self:start}
.feat .k{font-size:clamp(16px,1.3vw,19px);color:#606484;font-weight:600;margin:0 0 12px;display:block}.feat h3{font-size:clamp(30px,3.4vw,46px);line-height:1.2;letter-spacing:-.045em;font-weight:800;margin:0}
.pro{display:inline-block;font-size:13px;font-weight:800;color:#fff;background:#5848C8;border-radius:8px;padding:3px 9px;margin-bottom:14px}
.feat .vis{position:relative;display:flex;justify-content:center;background:#fff;border-radius:36px;padding:clamp(32px,4vw,56px) 0 0;overflow:hidden;height:clamp(440px,46vw,620px)}.feat .phone{--w:clamp(230px,22vw,300px);box-shadow:0 24px 60px rgba(16,22,52,.18)}
.feat:nth-of-type(odd) .vis{background:#E1DEF8}
.fx{position:absolute;z-index:3;background:#fff;color:#101634;border-radius:18px;padding:12px 16px;box-shadow:0 18px 44px rgba(16,22,52,.18);font-size:15px;font-weight:700;white-space:nowrap;transition:transform .9s cubic-bezier(.34,1.5,.5,1) .5s,opacity .6s .5s;animation:none}
.vis:not(.on) .fx{opacity:0;transform:translateY(24px) scale(.92)}.fx small{display:block;font-size:12px;color:#8A8FAE;font-weight:600;margin-bottom:3px}.fx .big{font-size:26px;font-weight:900;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
/* 소리 고르기: 이름이 차례로 바뀌고 이퀄라이저가 움직임 */
.fx.pick{left:4%;bottom:20%;display:flex;align-items:center;gap:12px;padding:14px 18px}.eq{display:flex;gap:3px;align-items:flex-end;height:20px}.eq i{width:4px;border-radius:2px;background:#5848C8;animation:loeq 1s ease-in-out infinite}.eq i:nth-child(2){animation-delay:.2s}.eq i:nth-child(3){animation-delay:.4s}.eq i:nth-child(4){animation-delay:.1s}@keyframes loeq{0%,100%{height:5px}50%{height:20px}}
.rot{position:relative;display:inline-block;width:6.2em;height:1.3em}.rot b{position:absolute;left:0;top:0;opacity:0;animation:lorot 16s infinite;animation-delay:calc(var(--i)*2s)}@keyframes lorot{0%{opacity:0;transform:translateY(8px)}3%,11%{opacity:1;transform:none}14%,100%{opacity:0;transform:translateY(-8px)}}
/* 울음 감지 → 다시 켰어요 */
.fx.cry{right:4%;top:42%;padding:14px 20px 14px 46px;min-width:150px}.fx.cry .ring{position:absolute;left:18px;top:50%;width:14px;height:14px;margin-top:-7px;border-radius:50%;background:#E5484D}.fx.cry .ring:after{content:"";position:absolute;inset:0;border-radius:50%;border:2px solid #E5484D;animation:lopu 1.6s ease-out infinite}@keyframes lopu{to{transform:scale(2.6);opacity:0}}
.fx.cry .a,.fx.cry .b{display:block;animation:locry 6s infinite}.fx.cry .b{position:absolute;left:46px;top:14px;color:#5848C8;opacity:0;animation-name:locry2}.fx.cry .ring{animation:locol 6s infinite}@keyframes locry{0%,45%{opacity:1}50%,95%{opacity:0}100%{opacity:1}}@keyframes locry2{0%,45%{opacity:0}50%,95%{opacity:1}100%{opacity:0}}@keyframes locol{0%,45%{background:#E5484D}50%,95%{background:#5848C8}}
/* 소리 크기: 0 → 44dB, 50dB 선 */
.fx.db{left:6%;bottom:16%;width:220px;padding:16px 20px}.fx.db .bar{position:relative;display:block;height:8px;border-radius:4px;background:#ECEAFB;margin-top:10px}.fx.db .bar i{position:absolute;left:0;top:0;bottom:0;border-radius:4px;background:#5848C8;width:0;transition:width 1.6s cubic-bezier(.2,.7,.2,1) .9s}.vis.on .fx.db .bar i{width:44%}.fx.db .bar u{position:absolute;left:50%;top:-4px;bottom:-4px;width:2px;background:#101634}.fx.db .lim{position:absolute;right:20px;bottom:30px;font-size:11px;color:#8A8FAE}
/* 검은 화면: 화면이 천천히 어두워짐 */
.dim{position:absolute;z-index:2;left:50%;top:clamp(32px,4vw,56px);width:var(--w);transform:translateX(-50%);aspect-ratio:1320/2868;border-radius:calc(var(--w)*.16);background:#000;opacity:0;pointer-events:none;--w:clamp(230px,22vw,300px)}.vis.on .dim{animation:lodim 7s ease-in-out 1s infinite}@keyframes lodim{0%,15%{opacity:0}45%,80%{opacity:.82}100%{opacity:0}}
.fx.off{left:50%;bottom:10%;transform:translateX(-50%);background:#0E1E4A;color:#EEF0FF;display:flex;align-items:center;gap:10px}.vis:not(.on) .fx.off{transform:translate(-50%,24px)}.mo{width:16px;height:16px;border-radius:50%;box-shadow:inset -5px -2px 0 0 #B9B0FF;animation:lomo 7s ease-in-out infinite}@keyframes lomo{50%{transform:rotate(-25deg)}}
/* 섞기: 두 소리가 다가와 붙음 */
.fx.mix{left:50%;bottom:14%;transform:translateX(-50%);display:flex;align-items:center;gap:8px;background:transparent;box-shadow:none;padding:0}.vis:not(.on) .fx.mix{transform:translate(-50%,24px)}.fx.mix span{background:#fff;border-radius:999px;padding:10px 16px;box-shadow:0 12px 30px rgba(16,22,52,.16)}.fx.mix .pl{background:#5848C8;color:#fff;padding:6px 11px}.fx.mix .c1{animation:lomx1 6s ease-in-out infinite}.fx.mix .c2{animation:lomx2 6s ease-in-out infinite}.fx.mix .pl{animation:lomxp 6s ease-in-out infinite}
@keyframes lomx1{0%,15%{transform:translateX(-40px);opacity:.4}40%,85%{transform:none;opacity:1}100%{transform:translateX(-40px);opacity:.4}}@keyframes lomx2{0%,15%{transform:translateX(40px);opacity:.4}40%,85%{transform:none;opacity:1}100%{transform:translateX(40px);opacity:.4}}@keyframes lomxp{0%,30%{transform:scale(0)}45%,85%{transform:scale(1)}100%{transform:scale(0)}}
/* 일주일: 요일이 차례로 켜짐 */
.fx.wk{right:6%;bottom:14%;padding:14px 18px}.fx.wk .dots{display:flex;gap:6px}.fx.wk i{font-style:normal;width:26px;height:26px;border-radius:13px;display:flex;align-items:center;justify-content:center;font-size:12px;background:#ECEAFB;color:#8A8FAE;animation:lowk 7s infinite;animation-delay:calc(var(--i)*.35s)}@keyframes lowk{0%,5%{background:#ECEAFB;color:#8A8FAE}12%,80%{background:#5848C8;color:#fff}90%,100%{background:#ECEAFB;color:#8A8FAE}}
/* 도구: 하나씩 체크 */
.fx.tl{left:6%;top:18%;display:flex;flex-direction:column;gap:8px;background:transparent;box-shadow:none;padding:0}.fx.tl span{background:#fff;border-radius:14px;padding:10px 14px;box-shadow:0 12px 30px rgba(16,22,52,.14);display:flex;align-items:center;gap:8px;animation:lotl 6s infinite;animation-delay:calc(var(--i)*.5s)}.fx.tl b{width:20px;height:20px;border-radius:10px;background:#ECEAFB;color:#fff;font-size:11px;display:flex;align-items:center;justify-content:center;animation:lotlb 6s infinite;animation-delay:calc(var(--i)*.5s)}
@keyframes lotl{0%{opacity:0;transform:translateX(-16px)}8%,85%{opacity:1;transform:none}100%{opacity:0}}@keyframes lotlb{0%,15%{background:#ECEAFB}25%,100%{background:#5848C8}}
/* 안내 카드: 달이 숨 쉬듯 빛남 */
.note{padding:clamp(56px,8vw,100px) 0}.note .card{max-width:760px;margin:0 auto;background:#fff;border-radius:28px;padding:clamp(28px,4vw,44px);display:grid;grid-template-columns:auto 1fr;gap:22px;align-items:start}
.note .moon{width:40px;height:40px;border-radius:50%;box-shadow:inset -10px -4px 0 0 #5848C8;animation:loglow 4s ease-in-out infinite}@keyframes loglow{50%{filter:drop-shadow(0 0 12px rgba(88,72,200,.6))}}.note h3{margin:0 0 8px;font-size:20px;font-weight:800}.note p{margin:0;line-height:1.7;color:#4A4F70}
/* 마무리: 별이 반짝이고 아이콘이 흔들림 */
.end{position:relative;overflow:hidden;text-align:center;padding:clamp(90px,11vw,140px) 24px;background:#040B22;color:#EEF0FF}.end img{position:relative;width:96px;height:96px;border-radius:24px;margin:0 auto 26px;transition:transform 1s cubic-bezier(.34,1.6,.5,1) .2s}.end:not(.on) img{transform:scale(.6) rotate(-12deg)}.end.on img{animation:lobob 4s ease-in-out 1.4s infinite}@keyframes lobob{50%{transform:translateY(-8px) rotate(-3deg)}}
.end h2{position:relative;font-size:clamp(30px,4.2vw,50px);font-weight:800;letter-spacing:-.045em;margin:0 0 30px}.end small{position:relative;display:block;margin-top:20px;opacity:.6}.end small a{text-decoration:underline}.end .btn{position:relative}
.st{position:absolute;width:3px;height:3px;border-radius:50%;background:#fff;animation:lotw 3s ease-in-out infinite}@keyframes lotw{0%,100%{opacity:.15}50%{opacity:.9}}
@media(max-width:900px){.hero .in,.feat .in{grid-template-columns:minmax(0,1fr)}.hero .tx{padding-bottom:0}.hero .vis{height:520px}.hero .vis .phone{--w:230px}.feat.rev .tx{order:0}.feat .tx,.feat.rev .tx{justify-self:start}.feat .vis{height:460px}.feat .phone,.dim{--w:240px}.fx{font-size:13px}.fx.pick,.fx.tl,.fx.db{left:3%}.fx.cry,.fx.wk{right:3%}.fx.wk i{width:22px;height:22px}}
.fx.pick{bottom:4%}.fx.mix{bottom:3%}.fx.tl{top:auto;bottom:5%}.fx.db{bottom:3%}.fx.cry{top:auto;bottom:4%}@media(prefers-reduced-motion:reduce){.hero video{display:none}}"""
def lo_feat(i, k):
    x = sc[k]; rev = " rev" if i % 2 else ""
    return f"""<section class="feat{rev}"><div class="in"><div class="tx r"><span class="k">{e(x['kicker'])}</span><h3>{lo_hl(x['title'], x.get('hl'))}</h3></div><div class="vis r d1">{phone(S[k], x['kicker'])}{LO_FX[k]}</div></div></section>"""
import random; random.seed(7)
stars = "".join(f'<i class="st" style="left:{random.uniform(2,98):.1f}%;top:{random.uniform(4,96):.1f}%;animation-delay:{random.uniform(0,3):.2f}s"></i>' for _ in range(40))
t1, t2 = (y.strip() for y in m["hero_title"].split("/"))
body = f"""<header class="hero dark"><div class="poster" style="background-image:url(hero_poster.webp)"></div><video src="hero.mp4" poster="hero_poster.webp" autoplay muted loop playsinline preload="metadata" aria-hidden="true"></video>
<div class="in"><div class="tx r"><span class="chip"><img src="icon.png" alt="">{e(a['ko_name'])}</span><span class="k">{e(m['hero_kicker'])}</span><h1><span class="h1l">{e(t1)}</span><span class="h1l">{lo_hl(t2, m['hero_hl'])}</span></h1><p>{e(m['hero_sub'])}</p>{store_btn(a)}</div>
<div class="vis r d1">{phone(S['s1_home'], '홈 화면')}</div></div></header>
{''.join(lo_feat(i, k) for i, k in enumerate(x['screen'] for x in m['scenes']))}
<section class="note"><div class="in"><div class="card r"><span class="moon"></span><div><h3>{e(m['note_title'])}</h3><p>{e(m['note'])}</p></div></div></div></section>
<section class="end dark r">{stars}<img src="icon.png" alt=""><h2>{e(m['cta'])}</h2>{store_btn(a)}<small><a href="{e(a['privacy'])}">{e(C['LINK_PRIVACY'])}</a></small></section>"""
js = """const lv=document.querySelectorAll('.feat .vis');const lo=new IntersectionObserver(es=>es.forEach(x=>{if(!x.isIntersecting)return;lo.unobserve(x.target);x.target.classList.add('on');const n=x.target.querySelector('.n');if(n){const to=+n.dataset.to,t0=performance.now()+900,f=t=>{const p=Math.max(0,Math.min(1,(t-t0)/1600));n.textContent=Math.round(to*(1-Math.pow(1-p,3)));if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)}}),{threshold:.3});lv.forEach(v=>lo.observe(v));
const hv=document.querySelector('.hero video');if(hv&&matchMedia('(prefers-reduced-motion: reduce)').matches)hv.pause();"""
write(a, css, body, js)

# ───────────────────────── 잔상: 현상(흐림 → 선명)형 ─────────────────────────
# 2026-11-17: 스토어 1.4.0 스크린샷과 같은 문장·같은 화면. 첫 화면 바탕은 스토어 헤더 배너 영상(글자 없음).
# 사장님 2026-11-17: 흐림(잔상) 효과는 글자에만, 이미지·카드는 흐림 없이. 헤더는 레퍼런스(1 Second Everyday·Day One·Retro·Timehop) 따라
# 밝은 바탕 가운데 정렬 명조 제목 + 가운데 폰 + 주변에 앱 샘플 사진 폴라로이드(날짜·'1년 전 오늘')가 천천히 떠다님. 배경 영상 없음.
a = A["afterimage"]; m = a["m"]; S = a["shots"]; sc = {x["screen"]: x for x in m["scenes"]}
AI_POL = [(0, "2026.11.08", -7, "l1"), (1, "2026.11.02", 5, "l2"), (3, "2026.10.22", -4, "l3"), (5, "1년 전 오늘", 6, "r1"), (9, "2026.04.03", -5, "r2"), (13, "2025.12.24", 4, "r3")]   # 앱 샘플 사진(StoreSamples, Pexels)
for n, *_ in AI_POL: save(f"raw/afterimage/p{n}.jpg", f"{OUT}/afterimage/p{n}.webp", 480)
def ai_hl(t, w): return br(t).replace(e(w), f"<em>{e(w)}</em>", 1) if w else br(t)
AI_Q = ["오늘 먹은 음식은 무엇인가요?", "지금 손에 들고 있는 건 무엇인가요?", "창밖 풍경은 어떤 모습인가요?", "지금 마시는 음료는 무엇인가요?"]   # Services/Prompts.swift
AI_P = ["내일", "일주일", "한 달", "1년", "3년", "5년"]                                                                       # 기간 이름(앱)
AI_FX = {
 "s2_sheet": '<div class="fx q"><small>오늘의 질문</small><span class="rot">' + "".join(f'<b style="--i:{i}">{e(x)}</b>' for i, x in enumerate(AI_Q)) + '</span></div>',
 "s3_menu": '<div class="fx per">' + "".join(f'<span style="--i:{i}">{e(x)}</span>' for i, x in enumerate(AI_P)) + '</div>',
 "s1_pending": f'<div class="fx wd"><img src="{S["widget"]}" alt="홈 화면 위젯"></div>',
 "s5_letter": '<div class="fx nt"><span class="ic"><img src="icon.png" alt=""></span><span><small>잔상 · 오전 9:00</small>기다리던 사진이 현상됐어요</span></div>',
 "s6_detail": '<div class="fx dy"><small>DIARY</small><span>이 사진, 어떤 순간이었어요?<i class="cr"></i></span></div>',
 "s7_otd": '<div class="fx yr"><span class="y1">1년 전 오늘</span><span class="y2">2년 전 오늘</span></div>',
 "s8_roll": '<div class="fx rl"><small>필름 한 통</small><span class="big"><span class="n" data-to="5">0</span>/24장</span><span class="bar"><i></i></span></div>',
 "s9_settings": '<div class="fx ck">' + "".join(f'<span style="--i:{i}"><b>✓</b>{t}</span>' for i, t in enumerate(["앱 잠금 설정", "iCloud 자동 백업", "사진과 일기 내보내기"])) + '</div>',
}
css = "@import url('https://fonts.googleapis.com/css2?family=Nanum+Myeongjo:wght@700;800&display=swap');" + PRETENDARD + """body{font-family:"Pretendard Variable",Pretendard,sans-serif;background:#E6EBF1;color:#1C273A}nav{background:rgba(28,39,58,.72);color:#EEF2F8}
h1,h2,h3{font-family:"Nanum Myeongjo",serif}em{font-style:normal;color:#3D6FAE}.dark em{color:#8CB4E6}
.btn.main,.btn.soon{background:#1C273A;color:#fff;opacity:1;gap:10px;box-shadow:0 10px 24px rgba(28,39,58,.18)}.btn.main:hover{background:#2A3850}.end .btn.main{background:#EEF2F8;color:#1C273A;box-shadow:none}.end .btn.main:hover{background:#fff}
/* 글자만 현상(흐림 → 선명, 한 번). 이미지·카드는 흐림 없이 살짝 떠오름 */
.tx.r,.end.r h2{opacity:0;filter:blur(12px);transform:none;transition:opacity 1.2s ease,filter 1.4s ease}.tx.r.on,.end.r.on h2{opacity:1;filter:blur(0)}.end.r{opacity:1;transform:none}
.feat .vis{opacity:0;transform:translateY(28px);transition:opacity .9s ease,transform .9s cubic-bezier(.2,.7,.2,1)}.feat .vis.on{opacity:1;transform:none}
.hero{position:relative;background:#E6EBF1;color:#1C273A;overflow:hidden;text-align:center;padding:clamp(56px,9vh,96px) 0 0}
.hero .tx{position:relative;z-index:2;max-width:760px;margin:0 auto;padding:0 20px}
.chip{display:inline-flex;align-items:center;gap:10px;font-weight:800;font-size:16px;background:#fff;padding:6px 16px 6px 6px;border-radius:16px;box-shadow:0 6px 18px rgba(28,39,58,.08)}.chip img{width:34px;height:34px;border-radius:9px}
.hero .k{display:block;font-size:clamp(17px,1.4vw,20px);color:#5E6B80;font-weight:600;margin:26px 0 10px}
.hero h1{font-size:clamp(42px,6vw,84px);line-height:1.15;letter-spacing:-.03em;font-weight:800;margin:0 0 18px}
.hero p{font-size:clamp(16px,1.3vw,19px);line-height:1.7;color:#5E6B80;margin:0 auto 30px;max-width:520px}
.hero .h1l{display:inline;opacity:0;filter:blur(14px);transition:opacity 1.3s,filter 1.5s}.hero .on .h1l{opacity:1;filter:blur(0)}.hero .on .h1l+.h1l{transition-delay:.45s}.hero h1 br{display:block}
.stage{position:relative;height:clamp(520px,58vw,700px);margin-top:clamp(40px,6vh,64px);max-width:1200px;margin-left:auto;margin-right:auto}
.stage .phone{--w:clamp(250px,22vw,310px);position:absolute;left:50%;top:0;transform:translateX(-50%);z-index:2;box-shadow:0 40px 90px rgba(28,39,58,.25)}
.pol{position:absolute;z-index:1;width:clamp(130px,13vw,190px);background:#fff;padding:8px 8px 0;border-radius:4px;box-shadow:0 18px 40px rgba(28,39,58,.18);transform:rotate(var(--r));animation:aipf 9s ease-in-out infinite;animation-delay:var(--d)}
.pol img{width:100%;aspect-ratio:1;object-fit:cover}.pol span{display:block;font-family:"SF Mono",ui-monospace,Menlo,monospace;font-size:12px;letter-spacing:.06em;color:#5E6B80;padding:9px 2px 11px;text-align:left}.pol span.t{color:#3D6FAE;font-family:inherit;font-weight:700;letter-spacing:0}
@keyframes aipf{0%,100%{transform:rotate(var(--r)) translateY(0)}50%{transform:rotate(var(--r)) translateY(-14px)}}
.pol.l1{left:4%;top:4%}.pol.l2{left:15%;top:42%}.pol.l3{left:1%;top:70%}.pol.r1{right:6%;top:2%}.pol.r2{right:16%;top:40%}.pol.r3{right:2%;top:68%}
.feat{padding:clamp(56px,7vw,100px) 0}.feat .in{display:grid;grid-template-columns:1fr 1fr;gap:clamp(24px,5vw,80px);align-items:center}.feat.rev .tx{order:2}.feat .tx{max-width:480px;justify-self:end}.feat.rev .tx{justify-self:start}
.feat .k{font-size:clamp(16px,1.3vw,19px);color:#5E6B80;font-weight:600;margin:0 0 12px;display:block}.feat h3{font-size:clamp(28px,3.2vw,44px);line-height:1.3;letter-spacing:-.03em;font-weight:800;margin:0}
.pro{display:inline-block;font-size:13px;font-weight:800;color:#fff;background:#3D6FAE;border-radius:8px;padding:3px 9px;margin-bottom:14px}
.feat .vis{position:relative;display:flex;justify-content:center;background:#fff;border-radius:36px;padding:clamp(32px,4vw,56px) 0 0;overflow:hidden;height:clamp(440px,46vw,620px)}.feat .phone{--w:clamp(230px,22vw,300px);box-shadow:0 24px 60px rgba(28,39,58,.18)}
.feat:nth-of-type(odd) .vis{background:#D3DBE5}
.fx{position:absolute;z-index:3;background:#fff;color:#1C273A;border-radius:18px;padding:12px 16px;box-shadow:0 18px 44px rgba(28,39,58,.18);font-size:15px;font-weight:700;white-space:nowrap;transition:opacity .8s ease 1s,translate .8s cubic-bezier(.2,.7,.2,1) 1s;animation:none}
.vis:not(.on) .fx{opacity:0;translate:0 16px}.fx small{display:block;font-size:12px;color:#8592A6;font-weight:600;margin-bottom:3px}.fx .big{font-size:26px;font-weight:900;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
/* 오늘의 질문: 질문이 흐려졌다 선명해지며 바뀜 */
.fx.q{left:4%;top:14%;bottom:auto;padding:14px 18px}.rot{position:relative;display:block;width:15em;height:1.35em}.rot b{position:absolute;left:0;top:0;opacity:0;animation:airot 14s infinite;animation-delay:calc(var(--i)*3.5s)}@keyframes airot{0%{opacity:0;transform:translateY(8px)}3%,20%{opacity:1;transform:none}24%,100%{opacity:0;transform:translateY(-8px)}}
/* 기간: 내일 → 5년 차례로 켜짐 */
.fx.per{left:50%;top:12%;bottom:auto;transform:translateX(-50%);display:flex;gap:6px;padding:8px}.fx.per span{padding:8px 11px;border-radius:12px;font-size:14px;color:#8592A6;animation:aiper 9s infinite;animation-delay:calc(var(--i)*1.2s)}@keyframes aiper{0%,2%{background:transparent;color:#8592A6}6%,14%{background:#1C273A;color:#fff}20%,100%{background:transparent;color:#8592A6}}
/* 위젯: 홈 화면 위젯이 떠오름 */
.fx.wd{left:50%;bottom:7%;width:min(78%,340px);transform:translateX(-50%);padding:0;border-radius:22px;overflow:hidden;background:transparent;animation:aiwd 7s ease-in-out 2.4s infinite}.fx.wd img{width:100%}@keyframes aiwd{50%{transform:translate(-50%,-10px)}}
/* 알림: 위에서 내려왔다 올라감 */
.fx.nt{left:50%;top:7%;width:min(84%,360px);transform:translateX(-50%);display:flex;align-items:center;gap:12px;border-radius:20px;background:rgba(255,255,255,.96);animation:aint 6.5s ease-in-out 2s infinite}.fx.nt .ic img{width:38px;height:38px;border-radius:9px}.fx.nt span{white-space:normal}@keyframes aint{0%{transform:translate(-50%,-130%);opacity:0}12%,70%{transform:translate(-50%,0);opacity:1}82%,100%{transform:translate(-50%,-130%);opacity:0}}
/* 일기: 깜빡이는 입력 막대 */
.fx.dy{right:5%;bottom:16%;padding:14px 18px;font-weight:600}.cr{display:inline-block;width:2px;height:1.05em;margin-left:3px;vertical-align:-3px;background:#3D6FAE;animation:aicr 1s steps(1) infinite}@keyframes aicr{50%{opacity:0}}
/* 같은 날: 1년 전 → 2년 전 */
.fx.yr{left:5%;top:30%;display:flex;flex-direction:column;gap:8px;background:transparent;box-shadow:none;padding:0}.fx.yr span{background:#fff;border-radius:999px;padding:10px 16px;box-shadow:0 12px 30px rgba(28,39,58,.16)}.fx.yr .y1{animation:aiy 7s infinite}.fx.yr .y2{animation:aiy 7s 1.4s infinite}@keyframes aiy{0%{opacity:0;transform:translateX(-12px)}10%,75%{opacity:1;transform:none}90%,100%{opacity:0;transform:translateX(-12px)}}
/* 필름 한 통: 0 → 5/24장 */
.fx.rl{right:5%;bottom:14%;width:220px;padding:16px 20px}.fx.rl .bar{display:block;height:8px;border-radius:4px;background:#E6EBF1;margin-top:10px;overflow:hidden}.fx.rl .bar i{display:block;height:100%;width:0;background:#C2603F;transition:width 1.6s cubic-bezier(.2,.7,.2,1) 1.4s}.vis.on .fx.rl .bar i{width:20.8%}
/* 보관: 하나씩 체크 */
.fx.ck{left:5%;top:auto;bottom:6%;display:flex;flex-direction:column;gap:8px;background:transparent;box-shadow:none;padding:0}.fx.ck span{background:#fff;border-radius:14px;padding:10px 14px;box-shadow:0 12px 30px rgba(28,39,58,.14);display:flex;align-items:center;gap:8px;animation:aick 7s infinite;animation-delay:calc(var(--i)*.6s)}.fx.ck b{width:20px;height:20px;border-radius:10px;background:#E6EBF1;color:#fff;font-size:11px;display:flex;align-items:center;justify-content:center;animation:aickb 7s infinite;animation-delay:calc(var(--i)*.6s)}
@keyframes aick{0%{opacity:0;transform:translateX(-16px)}8%,85%{opacity:1;transform:none}100%{opacity:0}}@keyframes aickb{0%,15%{background:#E6EBF1}25%,100%{background:#3D6FAE}}
.note{padding:clamp(56px,8vw,100px) 0}.note .card{max-width:760px;margin:0 auto;background:#fff;border-radius:28px;padding:clamp(28px,4vw,44px);display:grid;grid-template-columns:auto 1fr;gap:22px;align-items:start}
.note .ico{width:38px;height:44px;background:#fff;border:1px solid #D3DBE5;border-radius:3px;padding:4px 4px 10px;box-shadow:0 6px 14px rgba(28,39,58,.12)}.note .ico i{display:block;width:100%;height:100%;background:#8CB4E6}
.note h3{margin:0 0 8px;font-size:20px;font-weight:800}.note p{margin:0;line-height:1.7;color:#4A5568}
.end{position:relative;overflow:hidden;text-align:center;padding:clamp(90px,11vw,140px) 24px;background:#1C273A;color:#EEF2F8}.end img{position:relative;width:96px;height:96px;border-radius:24px;margin:0 auto 26px}
.end h2{position:relative;font-size:clamp(30px,4.2vw,50px);font-weight:800;letter-spacing:-.03em;margin:0 0 30px}.end small{position:relative;display:block;margin-top:20px;opacity:.6}.end small a{text-decoration:underline}.end .btn{position:relative}
@media(max-width:900px){.feat .in{grid-template-columns:minmax(0,1fr)}.stage{height:560px}.stage .phone{--w:230px}.pol{width:112px;padding:6px 6px 0}.pol span{font-size:10px;padding:6px 1px 8px}.pol.l1{left:-4%;top:2%}.pol.l2{left:-6%;top:44%}.pol.l3{display:none}.pol.r1{right:-1%;top:8%}.pol.r2{right:-6%;top:52%}.pol.r3{display:none}.feat.rev .tx{order:0}.feat .tx,.feat.rev .tx{justify-self:start}.feat .vis{height:460px}.feat .phone{--w:240px}.fx{font-size:13px}.fx.q,.fx.yr,.fx.ck{left:3%}.fx.dy,.fx.rl{right:3%}.rot{width:13em}.fx.per span{padding:6px 8px;font-size:12px}}
@media(prefers-reduced-motion:reduce){.tx.r,.end.r h2,.hero .h1l,.feat .vis,.fx{filter:none!important;opacity:1!important;transform:none!important}}"""
def ai_feat(i, k):
    x = sc[k]; rev = " rev" if i % 2 else ""
    return f"""<section class="feat{rev}"><div class="in"><div class="tx r"><span class="k">{e(x['kicker'])}</span><h3>{ai_hl(x['title'], x.get('hl'))}</h3></div><div class="vis">{phone(S[k], x['kicker'])}{AI_FX[k]}</div></div></section>"""
t1, t2 = (y.strip() for y in m["hero_title"].split("/"))
pols = "".join(f'<figure class="pol {c}" style="--r:{r}deg;--d:{-i*1.4:.1f}s"><img src="p{n}.webp" alt="" loading="lazy"><span class="{'t' if not lab[0].isdigit() else ''}">{e(lab)}</span></figure>' for i, (n, lab, r, c) in enumerate(AI_POL))
body = f"""<header class="hero"><div class="tx r"><span class="chip"><img src="icon.png" alt="">{e(a['ko_name'])}</span><span class="k">{e(m['hero_kicker'])}</span><h1><span class="h1l">{e(t1)}</span><br><span class="h1l">{ai_hl(t2, m['hero_hl'])}</span></h1><p>{e(m['hero_sub'])}</p>{store_btn(a)}</div>
<div class="stage">{pols}{phone(S['s1_pending'], '대기 화면')}</div></header>
{''.join(ai_feat(i, k) for i, k in enumerate(x['screen'] for x in m['scenes']))}
<section class="note"><div class="in"><div class="card r"><span class="ico"><i></i></span><div><h3>{e(m['note_title'])}</h3><p>{e(m['note'])}</p></div></div></div></section>
<section class="end dark r"><img src="icon.png" alt=""><h2>{e(m['cta'])}</h2>{store_btn(a)}<small><a href="{e(a['privacy'])}">{e(C['LINK_PRIVACY'])}</a></small></section>"""
js = """const av=document.querySelectorAll('.feat .vis');const ao=new IntersectionObserver(es=>es.forEach(x=>{if(!x.isIntersecting)return;ao.unobserve(x.target);x.target.classList.add('on');const n=x.target.querySelector('.n');if(n){const to=+n.dataset.to,t0=performance.now()+1400,f=t=>{const p=Math.max(0,Math.min(1,(t-t0)/1600));n.textContent=Math.round(to*(1-Math.pow(1-p,3)));if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)}}),{threshold:.3});av.forEach(v=>ao.observe(v));
"""
write(a, css, body, js)

exec(open("tools/services.py").read())  # 웹 서비스 소개 페이지(판 카드 #711)

# ───────────────────────── 메인(스튜디오) ─────────────────────────
cards = ""
for i, a in enumerate(apps):
    bg, fg, ac = TONE[a["slug"]]; m = a["m"]; hs = (a["hero"] + [x["screen"] for x in a["m"]["scenes"] if x["screen"] not in a["hero"]])[:2]
    font = ' style="font-family:\'Nanum Myeongjo\',serif"' if a["slug"] in ("maejeum", "chaekkan", "afterimage", "brain-sixpack") else ""
    cw_ = " cw" if i == len(apps) - 1 and i % 3 == 1 else ""
    cards += f"""<a class="card c{i}{cw_} k-{a['slug']} r" href="/{a['slug']}/" style="--bg:{bg};--fg:{fg};--ac:{ac}"><div class="tx"><span class="nm"><img src="/{a['slug']}/icon.png" alt="">{e(a['ko_name'])}</span><h2{font}>{br(m['hero_title'])}</h2><span class="go">{e(C['BTN_MORE'])} →</span></div>
<div class="ph">{''.join(phone(f"/{a['slug']}/{a['shots'][h]}", a['ko_name']) for h in hs[:2])}</div></a>"""
# 웹 서비스 줄(판 카드 #711): 앱 카드 아래 따로. 누르면 importants-app.com/<서비스>/ 소개 페이지
svc_cards = "".join(f"""<a class="card cw sv r" href="/{sl}/" style="--bg:{s.get('card_bg', s['tone'][0])};--fg:{s['tone'][1]};--ac:{s['tone'][2]}"><div class="tx"><span class="nm">{svc_word(s)}</span><h2>{br(s['hero_title'])}</h2><span class="go">{e(C['BTN_MORE'])} →</span></div>
<div class="ph">{''.join(phone(f"/{sl}/{s['_shots'][h]}", s['name']) for h in s['hero'][:2])}</div></a>""" for sl, s in SVC.items())
if svc_cards: svc_cards = f'<section class="in svcs"><h2 class="svh r">웹 서비스</h2><div class="wall">{svc_cards}</div></section><style>.svcs{{padding-bottom:20px}}.svh{{font-size:clamp(26px,2.8vw,36px);font-weight:900;letter-spacing:-.04em;margin:0 0 22px}}.svcs .wall{{padding-bottom:70px}}.sv .sw{{font-size:20px;font-weight:900;letter-spacing:-.03em}}.sv .sw em{{font-style:normal;color:var(--ac)}}</style>'
css = """@import url('https://fonts.googleapis.com/css2?family=Nanum+Myeongjo:wght@800&display=swap');""" + PRETENDARD + """
body{font-family:"Pretendard Variable",Pretendard,sans-serif;background:#FAFAF8;color:#16181D}nav{background:rgba(250,250,248,.85)}
.hero{padding:clamp(64px,12vh,128px) 0 clamp(48px,7vh,80px)}.hero h1{font-size:clamp(44px,6.4vw,92px);line-height:1.06;letter-spacing:-.055em;font-weight:900;margin:0}.hero p{font-size:clamp(17px,1.4vw,20px);color:#5E6370;margin:26px 0 0}
.wall{display:grid;grid-template-columns:repeat(2,1fr);gap:20px;padding-bottom:90px}.card{position:relative;border-radius:40px;background:var(--bg);color:var(--fg);overflow:hidden;min-height:620px;display:flex;flex-direction:column;transition:transform .35s cubic-bezier(.2,.7,.2,1)}
.card:hover{transform:translateY(-6px)}.card .tx{padding:clamp(32px,3.6vw,48px) clamp(28px,3.6vw,48px) 0}.nm{display:inline-flex;align-items:center;gap:10px;font-weight:800;font-size:16px}.nm img{width:40px;height:40px;border-radius:10px}
.card h2{font-size:clamp(30px,3.4vw,44px);line-height:1.15;letter-spacing:-.045em;margin:22px 0 14px;font-weight:900}.go{font-weight:800;color:var(--ac)}
.ph{margin-top:auto;display:flex;justify-content:center;align-items:flex-start;gap:18px;height:340px;padding-top:36px}.ph .phone{--w:200px;transition:transform .5s cubic-bezier(.2,.7,.2,1)}.ph .phone:first-child{margin-top:44px}
.k-lucky-bite .ph .phone{transition:transform .55s cubic-bezier(.34,1.7,.5,1)}.k-lucky-bite:hover .ph .phone:first-child{transform:rotate(-9deg) translateY(-12px)}.k-lucky-bite:hover .ph .phone:last-child{transform:rotate(7deg) translateY(-20px)}.k-brain-sixpack .ph .phone{transition:transform .35s cubic-bezier(.3,1.4,.5,1)}.k-brain-sixpack .ph .phone:last-child{transition-delay:.12s}.k-brain-sixpack:hover .ph .phone{transform:translateY(-26px)}.k-officekit .ph .phone{transition:transform .5s cubic-bezier(.2,.8,.2,1)}.k-officekit .ph .phone:last-child{z-index:1}.k-officekit:hover .ph .phone:first-child{transform:translateX(42px) scale(.9)}.k-officekit:hover .ph .phone:last-child{transform:translateX(-42px) scale(.96)}.k-maejeum .ph .phone{transition:transform 1.4s cubic-bezier(.2,.6,.2,1)}.k-maejeum:hover .ph .phone{transform:translateY(-10px)}.k-maejeum:hover .ph .phone:last-child{transition-delay:.15s}.card:hover{transform:translateY(-4px)}.k-chaekkan .ph .phone{transition:transform .8s cubic-bezier(.2,.7,.2,1)}.k-chaekkan:hover .ph .phone:first-child{transform:translateY(-10px) rotate(-2deg)}.k-chaekkan:hover .ph .phone:last-child{transform:translateY(-16px) rotateY(-12deg)}.k-reckoner .ph .phone{transition:transform .22s cubic-bezier(.3,1.8,.5,1)}.k-reckoner:hover .ph .phone:first-child{transform:translateY(-14px)}.k-reckoner:hover .ph .phone:last-child{transform:translateY(-14px) scale(1.04)}.k-floorlog .ph .phone{transition:transform .9s cubic-bezier(.2,.7,.2,1)}.k-floorlog:hover .ph .phone{transform:translateY(-12px)}.k-fairlypaid .ph .phone{transition:transform .5s cubic-bezier(.34,1.56,.5,1)}.k-fairlypaid:hover .ph .phone:first-child{transform:translateY(-14px) rotate(-3deg)}.k-fairlypaid:hover .ph .phone:last-child{transform:translateY(-24px) rotate(3deg);transition-delay:.08s}.k-floorlog:hover .ph .phone:last-child{transition-delay:.25s}.k-loary .ph .phone{transition:transform 1.15s cubic-bezier(.3,.7,.2,1)}.k-loary:hover .ph .phone:first-child{transform:translateY(-10px)}.k-loary:hover .ph .phone:last-child{transform:translateY(-18px);transition-delay:.14s}.k-afterimage .ph .phone{transition:transform .6s cubic-bezier(.2,.8,.2,1)}.k-afterimage:hover .ph .phone:first-child{transform:translateY(-8px) rotate(-2.5deg)}.k-afterimage:hover .ph .phone:last-child{transform:translateY(-20px) rotate(2.5deg);transition-delay:.1s}
.c0,.c3,.c6,.cw{grid-column:span 2;min-height:0;height:clamp(480px,62vh,560px);flex-direction:row}.c0 .tx,.c3 .tx,.c6 .tx,.cw .tx{flex:1;padding:clamp(40px,5vw,64px);align-self:center}.c0 h2,.c3 h2,.c6 h2,.cw h2{font-size:clamp(34px,3.6vw,50px)}.c0 .ph,.c3 .ph,.c6 .ph,.cw .ph{flex:1;height:100%;padding-top:clamp(40px,6vh,64px)}.c0 .ph .phone,.c3 .ph .phone,.c6 .ph .phone{--w:clamp(180px,16vw,220px)}.c0 .ph,.c3 .ph,.c6 .ph{gap:clamp(14px,2vw,24px);flex:0 0 50%}.c0 .tx,.c3 .tx,.c6 .tx{min-width:0}.c3{flex-direction:row-reverse}
@media(max-width:860px){.wall{grid-template-columns:1fr}.cw{grid-column:auto;height:auto;flex-direction:column}.c0 .tx,.c3 .tx,.c6 .tx,.cw .tx{align-self:stretch;flex:none}.cw .tx{padding:40px 30px 0}.cw .ph{height:300px;padding-top:30px;flex:none}.c0,.c3,.c6{grid-column:auto;flex-direction:column}.c0 .tx,.c3 .tx,.c6 .tx{padding:40px 30px 0}.card .tx{padding:36px 30px 0}.ph .phone,.c0 .ph .phone,.c3 .ph .phone,.c6 .ph .phone{--w:140px}.ph{gap:12px;height:300px}.c0 .ph,.c3 .ph,.c6 .ph{height:300px;padding-top:30px;flex:none}.card{min-height:0}}"""
org = {"@context": "https://schema.org", "@type": "Organization", "name": "Importants Studio", "url": f"{BASE}/", "logo": f"{BASE}/favicon.png", "email": MAIL, "sameAs": SAME_AS}
site = {"@context": "https://schema.org", "@type": "WebSite", "name": "Importants Studio", "url": f"{BASE}/", "inLanguage": "ko"}
lst = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{BASE}/{a['slug']}/", "name": a["seo"]["store_name"]} for i, a in enumerate(apps)] + [{"@type": "ListItem", "position": len(apps) + j + 1, "url": f"{BASE}/{sl}/", "name": s["seo"]["title"]} for j, (sl, s) in enumerate(SVC.items())]}
import re as _re
def home_more():
    """새 주소 홈: 같은 도메인의 도구·새 글로 잇는 칸(제목은 도구·블로그 페이지의 기존 영어 제목 그대로)."""
    ms = os.path.join(ROOT, "main-site")
    tsrc = open(f"{ms}/src/data/tools.ts").read()
    def ttl(i):
        m = _re.search(r'id: "' + _re.escape(i) + r'"[^\n]*?title: "([^"]+)"', tsrc); return m.group(1) if m else i
    tools = ["ladder", "roulette", "wage", "decibel", "dday", "pdf-merge"]
    posts = []
    for f in os.listdir(f"{ms}/src/content/blog"):
        t = open(f"{ms}/src/content/blog/{f}").read().split("---")[1]
        tt = _re.search(r'^title: "?(.+?)"?$', t, _re.M).group(1); d = _re.search(r"^date: (\S+)", t, _re.M).group(1)
        posts.append((d, f[:-3], tt))
    posts = sorted(posts, reverse=True)[:3]
    tl = "".join(f'<a class="hm-t" href="/tools/{i}/">{e(ttl(i))}<span>→</span></a>' for i in tools)
    pl = "".join(f'<a class="hm-p" href="/blog/{slug}/"><img src="/blog/{slug}/1.webp" alt="" loading="lazy"><b>{e(tt)}</b></a>' for d, slug, tt in posts)
    return (f'<section class="in hm"><div class="hm-h"><h2>Tools</h2><a href="/tools/">View all →</a></div><div class="hm-tg">{tl}</div></section>'
            f'<section class="in hm"><div class="hm-h"><h2>Blog</h2><a href="/blog/">View all →</a></div><div class="hm-pg">{pl}</div></section>'
            '<style>.hm{margin-top:clamp(56px,7vw,96px)}.hm-h{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:18px}.hm-h h2{margin:0;font-size:clamp(24px,2.4vw,30px);font-weight:900;letter-spacing:-.04em}.hm-h a{font-size:15px;font-weight:700;opacity:.6}'
            '.hm-tg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.hm-t{display:flex;justify-content:space-between;align-items:center;padding:18px 20px;border-radius:18px;background:rgba(0,0,0,.04);font-weight:800;font-size:16px}'
            '.hm-pg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}.hm-p{display:grid;gap:10px}.hm-p img{width:100%;aspect-ratio:3/2;object-fit:cover;border-radius:18px}.hm-p b{font-size:16px;line-height:1.45;letter-spacing:-.02em}'
            '@media (max-width:720px){.hm-tg{grid-template-columns:repeat(2,minmax(0,1fr))}.hm-pg{grid-template-columns:1fr}}</style>')

og_image(f"{OUT}/og.png", "#FAFAF8", "#16181D", "#5E6370", [f"{OUT}/{a['slug']}/icon.png" for a in apps], "Importants Studio", C["STUDIO_SUB"])
open(f"{OUT}/index.html", "w").write(page("/", "Importants Studio | 아이폰 앱과 무료 웹 도구", "책칸, 뽑기 한입, FloorLog 같은 아이폰 앱과 사다리타기, 제비뽑기, PDF 합치기처럼 설치 없이 쓰는 무료 웹 도구를 만들어요.", css,  # 검색 결과 제목·설명(2026-11-23 사장님 문장, 판 카드 #101): 길면 잘려서 짧게
    f'<header class="hero"><div class="in r"><h1>{br(C["STUDIO_HEADLINE"])}</h1><p>{e(C["STUDIO_SUB"])}</p></div></header><div class="in wall">{cards}</div>{svc_cards}',
    extra="".join(f'\n<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (org, site, lst))))


# 층간소음 신고 순서 안내(판 카드 #1076, 2026-12-19, 대표님 '일단 진행해봐'): 네이버 '층간소음 신고' 월 13,030 · '해결방법' 6,570 — 앱 밖에서 방법을 찾는 사람에게 닿는 페이지 하나.
# 문장 tools/noise_report.json(FloorLog 세션 사실 확인·문구 세션 검토). 그림은 실제 앱 캡처(해결 탭 raw/floorlog/steps.png, 관리사무소 알림 서류 paper.png)만. 받기 링크 ct=noise-report
NR = L("noise_report.json") if os.path.exists("tools/noise_report.json") else None
if NR and not OLD:
    _a = A["floorlog"]; _bg, _fg, _ac = TONE["floorlog"]; _D = f"{OUT}/floorlog/noise-report"; os.makedirs(_D, exist_ok=True)
    _steps_img = save("raw/floorlog/steps.png", f"{_D}/steps.webp", 760); _paper = save("raw/floorlog/paper.png", f"{_D}/paper.webp", 900)
    _rec = save("raw/floorlog/record.png", f"{_D}/record.webp", 760)
    _chips = "".join(f'<a href="#s{i+1}" data-i="{i}"><b>{i+1}</b><span>{e(x["name"])}</span></a>' for i, x in enumerate(NR["steps"]))
    def _step(i, x):
        tag = f'<span class="tag">{e(x["tag"])}</span>' if x.get("tag") else ""
        ps = "".join(f"<p>{e(t)}</p>" for t in x["p"]); li = "".join(f"<li>{e(t)}</li>" for t in x["li"])
        ev = "".join(f"<li>{e(t)}</li>" for t in x["ev"])
        lk = f'<a class="ext" href="{e(x["link"][1])}" target="_blank" rel="noopener">{e(x["link"][0])} ↗</a>' if x.get("link") else ""
        fig = f'<figure class="paper r d1"><img src="{_paper}" alt="FloorLog 가 만든 관리사무소 알림 서류" loading="lazy" width="900" height="1273"></figure>' if x.get("img") == "paper" else ""
        return (f'<section class="st{" has" if fig else ""}" id="s{i+1}"><div class="in"><div class="tx"><div class="num r">{i+1}</div><h2 class="r">{e(x["h"])}{tag}</h2><div class="r d1">{ps}<ul class="facts">{li}</ul>{lk}</div>'
                f'<div class="ev r d2"><h3>{e(x["ev_t"])}</h3><ul>{ev}</ul></div><p class="app r d2"><img src="../icon.png" alt="" width="28" height="28">{e(x["app"])}</p></div>{fig}</div></section>')
    _body = (f'<header class="nrh"><div class="in"><div class="tx r"><span class="k">FloorLog 안내</span><h1>{e(NR["h1"])}</h1><p>{e(NR["lead"])}</p>'
             f'<div class="flow">{"".join(f"<span style=--i:{i}>{e(x["name"])}</span>" for i, x in enumerate(NR["steps"]))}</div></div>'
             f'<div class="nrph r d1"><img src="{_steps_img}" alt="FloorLog 해결 탭 — 다섯 단계" width="760" height="1652"></div></div></header>'
             f'<div class="chips"><div class="in"><div class="bar"><i></i></div>{_chips}</div></div>'
             + "".join(_step(i, x) for i, x in enumerate(NR["steps"]))
             + f'<section class="nrend"><div class="in"><div class="tx r"><h2>{e(NR["end_h"])}</h2><p>{e(NR["end_p"])}</p>{store_btn(_a)}</div><div class="nrph r d1"><img src="{_rec}" alt="FloorLog 소음 기록 화면" loading="lazy" width="760" height="1652"></div></div></section>'
             + '<section class="guide"><div class="in"><div class="gfaq r"><h2>자주 묻는 질문</h2>' + "".join(f"<details><summary>{e(q['q'])}</summary><p>{e(q['a'])}</p></details>" for q in NR["faq"]) + '</div></div></section>')
    _css = (f"body{{background:{_bg};color:{_fg}}}nav{{background:color-mix(in srgb,{_bg} 82%,transparent)}}:root{{--ac:{_ac}}}"
            ".r{opacity:0;transform:translateY(22px);transition:opacity .7s ease,transform .8s cubic-bezier(.2,.7,.2,1)}.r.on{opacity:1;transform:none}.d1{transition-delay:.1s}.d2{transition-delay:.2s}"
            ".nrh{padding:clamp(48px,7vw,96px) 0 clamp(32px,4vw,56px)}.nrh .in{display:grid;grid-template-columns:1.15fr .85fr;gap:clamp(28px,5vw,72px);align-items:center}"
            ".k{display:inline-block;font-size:14px;font-weight:700;color:var(--ac);margin-bottom:14px}.nrh h1{font-size:clamp(32px,4.6vw,56px);line-height:1.2;letter-spacing:-.04em;margin:0 0 18px}.nrh p{font-size:clamp(17px,1.6vw,20px);line-height:1.7;opacity:.8;margin:0 0 26px}"
            ".flow{display:flex;flex-wrap:wrap;gap:8px 6px;align-items:center}.flow span{font-size:14px;font-weight:700;padding:8px 13px;border-radius:99px;background:#fff;opacity:0;transform:translateX(-10px);animation:fin .5s cubic-bezier(.2,.7,.2,1) forwards;animation-delay:calc(.35s + var(--i)*.12s)}"
            ".flow span:not(:last-child)::after{content:'→';margin-left:10px;opacity:.35;font-weight:400}@keyframes fin{to{opacity:1;transform:none}}"
            ".nrph img{width:100%;height:auto;max-width:320px;margin:0 auto;border-radius:38px;box-shadow:0 30px 70px rgba(29,43,43,.22),0 0 0 8px #1D2B2B}"
            ".chips{position:sticky;top:62px;z-index:20;background:color-mix(in srgb," + _bg + " 90%,transparent);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-bottom:1px solid rgba(29,43,43,.08)}"
            ".chips .in{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;padding-top:10px;padding-bottom:12px;position:relative}.chips .in::-webkit-scrollbar{display:none}"
            ".chips a{display:flex;align-items:center;gap:7px;flex:none;padding:7px 13px 7px 7px;border-radius:99px;font-size:14px;font-weight:600;opacity:.55;transition:opacity .25s,background .25s}.chips a b{display:grid;place-items:center;width:24px;height:24px;border-radius:50%;background:rgba(29,43,43,.1);font-size:13px;transition:background .25s,color .25s}"
            ".chips a.on{opacity:1;background:#fff}.chips a.on b{background:var(--ac);color:#fff}.chips .bar{position:absolute;left:clamp(20px,5vw,56px);right:clamp(20px,5vw,56px);bottom:0;height:2px;background:rgba(29,43,43,.08)}.chips .bar i{display:block;height:100%;width:0;background:var(--ac);transition:width .2s linear}"
            ".st{padding:clamp(56px,7vw,96px) 0;border-bottom:1px solid rgba(29,43,43,.08);scroll-margin-top:120px}.st .in{display:grid;grid-template-columns:minmax(0,720px) 1fr;gap:clamp(28px,5vw,64px);align-items:start}"
            ".num{font-size:clamp(56px,7vw,88px);font-weight:800;line-height:1;color:var(--ac);letter-spacing:-.05em;margin-bottom:10px}.st h2{font-size:clamp(26px,3vw,38px);line-height:1.3;letter-spacing:-.035em;margin:0 0 18px;display:flex;flex-wrap:wrap;align-items:center;gap:10px}"
            ".tag{font-size:13px;font-weight:700;padding:5px 11px;border-radius:99px;background:rgba(29,43,43,.08);letter-spacing:0}.st p{font-size:17px;line-height:1.8;opacity:.85;margin:0 0 14px}"
            ".facts{margin:0 0 18px;padding:0;list-style:none}.facts li{position:relative;padding:0 0 10px 18px;font-size:16.5px;line-height:1.75;opacity:.85}.facts li::before{content:'';position:absolute;left:2px;top:.72em;width:6px;height:6px;border-radius:50%;background:var(--ac)}"
            ".ext{display:inline-block;margin:0 0 18px;font-weight:700;color:var(--ac);border-bottom:1px solid currentColor}"
            ".ev{background:#fff;border-radius:22px;padding:22px 24px;margin:8px 0 18px}.ev h3{font-size:15px;margin:0 0 10px;color:var(--ac)}.ev ul{margin:0;padding-left:20px}.ev li{font-size:16px;line-height:1.75;margin-bottom:4px}"
            ".app{display:flex;gap:12px;align-items:flex-start;font-size:16px!important;line-height:1.7;opacity:1!important}.app img{width:28px;height:28px;border-radius:7px;flex:none;margin-top:2px}"
            ".paper{margin:0;position:sticky;top:140px;justify-self:end;width:100%;max-width:400px}.paper img{width:100%;height:auto;border-radius:10px;box-shadow:0 24px 60px rgba(29,43,43,.18);transform:rotate(1.5deg);transition:transform .6s cubic-bezier(.2,.7,.2,1)}.paper:hover img{transform:rotate(0) scale(1.02)}"
            ".nrend{padding:clamp(64px,8vw,110px) 0}.nrend .in{display:grid;grid-template-columns:1.1fr .9fr;gap:clamp(28px,5vw,72px);align-items:center}.nrend h2{font-size:clamp(28px,3.6vw,44px);line-height:1.25;letter-spacing:-.04em;margin:0 0 16px}.nrend p{font-size:18px;line-height:1.75;opacity:.82;margin:0 0 26px}"
            ".btn.main{display:inline-flex;align-items:center;gap:9px;padding:15px 26px;border-radius:99px;background:#1D2B2B;color:#fff;font-weight:700;font-size:17px}.stores{display:inline-flex;gap:10px;flex-wrap:wrap}"
            "@media(max-width:820px){.nrh .in,.st .in,.nrend .in{grid-template-columns:minmax(0,1fr)}.paper img{transform:none}.nrph img{max-width:240px}.paper{position:static}.nrh{padding-top:32px}}"
            "@media(prefers-reduced-motion:reduce){.r,.flow span{opacity:1!important;transform:none!important;animation:none!important;transition:none!important}}" + GUIDE_CSS)
    _js = ("{const ch=[...document.querySelectorAll('.chips a')],ss=ch.map(a=>document.querySelector(a.getAttribute('href'))),bar=document.querySelector('.chips .bar i');"
           "const up=()=>{let k=-1;ss.forEach((s,i)=>{if(s.getBoundingClientRect().top<innerHeight*.45)k=i});ch.forEach((a,i)=>a.classList.toggle('on',i===k));"
           "const f=ss[0].getBoundingClientRect().top+scrollY,l=ss[ss.length-1],t=l.getBoundingClientRect().bottom+scrollY;bar.style.width=Math.max(0,Math.min(100,(scrollY+innerHeight*.45-f)/(t-f)*100))+'%';"
           "if(k>=0){const a=ch[k],p=a.parentElement;p.scrollTo({left:a.offsetLeft-p.clientWidth/2+a.offsetWidth/2,behavior:'smooth'})}};addEventListener('scroll',up,{passive:true});up()}"
           "document.querySelectorAll('.storebtn').forEach(b=>{if(/ct=/.test(b.href))b.href=b.href.replace(/ct=[^&]*/,'ct=noise-report')});")
    _ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in NR["faq"]]}
    _how = {"@context": "https://schema.org", "@type": "HowTo", "name": NR["h1"], "description": NR["lead"], "step": [{"@type": "HowToStep", "position": i + 1, "name": x["h"], "url": f"{BASE}/floorlog/noise-report/#s{i+1}", "text": " ".join(x["p"] + x["li"])} for i, x in enumerate(NR["steps"])]}
    _crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Importants Studio", "item": f"{BASE}/"}, {"@type": "ListItem", "position": 2, "name": "FloorLog", "item": f"{BASE}/floorlog/"}, {"@type": "ListItem", "position": 3, "name": "층간소음 신고 순서", "item": f"{BASE}/floorlog/noise-report/"}]}
    _extra = "".join(f'\n<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (_ld, _how, _crumbs)) + f'\n<meta name="apple-itunes-app" content="app-id={_a["id"]}">'
    open(f"{_D}/index.html", "w").write(page("/floorlog/noise-report/", NR["title"], NR["desc"], _css, _body, _js, _extra, icon="/floorlog/icon.png", og="/floorlog/og.png"))

today = datetime.date.today().isoformat()
open(f"{OUT}/sitemap.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{today}</lastmod></url>" for p in ["/"] + [f"/{a['slug']}/" for a in apps] + [f"/{sl}/" for sl in SVC] + (["/floorlog/noise-report/"] if NR else []) + [lp for a in apps for l, lp in ALTS.get(a['slug'], {}).items() if l != "ko"]) + "</urlset>\n")
open(f"{OUT}/robots.txt", "w").write(f"User-agent: *\nAllow: /\nDisallow: /review/\nSitemap: {BASE}/sitemap.xml\n")
rss = "".join(f"<item><title>{e(a['seo']['store_name'])}</title><link>{BASE}/{a['slug']}/</link><guid>{BASE}/{a['slug']}/</guid><description>{e(a['seo']['description'])}</description></item>" for a in apps)
open(f"{OUT}/rss.xml", "w").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Importants Studio</title><link>{BASE}/</link><description>{e(C["STUDIO_SUB"])}</description><language>ko</language><lastBuildDate>{datetime.datetime.now(datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")}</lastBuildDate>{rss}</channel></rss>\n')
for f in os.listdir("static"): shutil.copy(os.path.join("static", f), OUT)  # 검색엔진 소유 확인 HTML 파일 등
shutil.copytree("review", f"{OUT}/review")  # 앱 심사관용 견본 파일(목록·검색 노출 안 함)
if OLD: open(f"{OUT}/CNAME", "w").write("apps.importants-studio.com\n"); open(f"{OUT}/.nojekyll", "w").write("")
print("built", [a["slug"] for a in apps])
