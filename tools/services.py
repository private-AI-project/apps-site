# 웹 서비스 소개 페이지(판 카드 #711, 2026-12-04 대표님: 서비스를 소개하고 바로가기 버튼을 넣으라는 것).
# build.py 안에서 exec 로 돌아 page·phone·save·guide 같은 build.py 함수를 그대로 쓴다. 정보·문구는 tools/services.json, 화면은 raw/<slug>/.
# 앱 페이지와 같은 틀(첫 화면·기능 장면·질문형 본문·끝 버튼)이고, 앱스토어 버튼 자리에 서비스 바로가기(?from=importants-app).
SVC = {k: v for k, v in json.load(open("tools/services.json")).items() if not k.startswith("_") and v.get("live")}
SVC_JS = "{const hb=document.querySelector('.svcbtn'),nb=document.querySelector('nav');if(hb&&nb)new IntersectionObserver(([x])=>nb.classList.toggle('got',!x.isIntersecting&&x.boundingClientRect.top<0)).observe(hb)}" + "document.querySelectorAll('.svcbtn').forEach(b=>b.addEventListener('click',()=>{try{window.gtag&&gtag('event','service_click',{service:b.dataset.slug,at:b.dataset.at})}catch(e){}}));"

def svc_btn(sl, s, at, cls="main"):
    return f'<a class="btn {cls} svcbtn" data-slug="{sl}" data-at="{at}" href="{e(s["url"])}?from=importants-app" rel="noopener">{e(s["btn"])} →</a>'

def svc_word(s):  # 서비스 사이트 맨 위 글자 로고처럼: 이름 뒤 반을 강조색으로(티켓파이터 → 티켓 + 파이터)
    n = s["name"]; h = len(n) // 2
    return f'<span class="sw">{e(n[:h])}<em>{e(n[h:])}</em></span>'

for sl, s in SVC.items():
    d = os.path.join(OUT, sl); os.makedirs(d, exist_ok=True)
    need = set(s["hero"]) | {x for sc in s["scenes"] for x in sc["shots"]}
    S = {k: save(f"raw/{sl}/{k}.png", f"{d}/{k}.webp", 900) for k in need}
    s["_shots"] = S
    bg, fg, ac = s["tone"]
    feats = "".join(
        f'<section class="feat{" rev" if i % 2 else ""}"><div class="in"><div class="tx r"><span class="k">{e(sc["kicker"])}</span><h3>{br(sc["title"])}</h3><p>{e(sc["body"])}</p></div>'
        f'<div class="vis{" two" if len(sc["shots"]) > 1 else ""} r d1">{"".join(phone(S[x], sc["kicker"]) for x in sc["shots"])}</div></div></section>'
        for i, sc in enumerate(s["scenes"]))
    body = (f'<header class="hero"><div class="in r">{svc_word(s)}<h1>{br(s["hero_title"])}</h1><p>{e(s["hero_sub"])}</p>{svc_btn(sl, s, "hero")}</div>'
            f'<div class="stage r d1">{"".join(phone(S[x], s["name"]) for x in s["hero"])}</div></header>'
            f'{feats}'
            f'<section class="end r">{svc_word(s)}<h2>{br(s["cta"])}</h2>{svc_btn(sl, s, "end")}</section>')
    gh, gld = guide(sl)
    if gh: body = body.replace('<section class="end', gh + '<section class="end', 1)
    css = PRETENDARD + f"""body{{font-family:"Pretendard Variable",Pretendard,sans-serif;background:{bg};color:{fg}}}nav{{background:color-mix(in srgb,{bg} 86%,transparent);border-bottom:1px solid color-mix(in srgb,{fg} 8%,transparent)}}
.sw{{display:inline-block;font-weight:900;font-size:22px;letter-spacing:-.03em}}.sw em{{font-style:normal;color:{ac}}}
.hero{{padding:clamp(40px,7vh,88px) 0 0;text-align:center;overflow:hidden}}.hero h1{{font-size:clamp(40px,5.4vw,76px);line-height:1.1;letter-spacing:-.05em;font-weight:800;margin:22px 0 18px}}.hero p{{font-size:clamp(17px,1.4vw,20px);line-height:1.6;opacity:.7;margin:0 auto 30px;max-width:600px}}
.btn.main{{background:{ac};color:#fff}}.stage{{display:flex;justify-content:center;gap:clamp(16px,2.4vw,32px);padding-top:56px;height:clamp(420px,calc(46vh + 56px),530px);overflow:hidden}}.stage .phone{{--w:clamp(230px,22vw,290px)}}.stage .phone:first-child{{--w:clamp(200px,19vw,250px);margin-top:70px}}
.feat{{padding:clamp(72px,10vw,120px) 0;border-top:1px solid color-mix(in srgb,{fg} 8%,transparent)}}.feat .in{{display:grid;grid-template-columns:1fr 1fr;gap:70px;align-items:center}}.feat.rev .tx{{order:2}}.feat .vis{{display:flex;justify-content:center}}.feat .phone{{--w:clamp(220px,min(22vw,38vh),280px)}}.feat .vis.two{{gap:24px;align-items:flex-start}}.feat .vis.two .phone{{--w:clamp(190px,min(18vw,33vh),240px)}}.feat .vis.two .phone:last-child{{margin-top:64px}}
.feat .k{{color:{ac};font-weight:700}}.feat h3{{font-size:clamp(30px,4vw,48px);letter-spacing:-.05em;line-height:1.18;margin:14px 0 18px;font-weight:800}}.feat p{{font-size:18px;opacity:.7;line-height:1.7;margin:0;max-width:430px}}
.end{{padding:120px 24px;text-align:center;background:{s.get("card_bg", bg)}}}.end h2{{font-size:clamp(30px,4.6vw,52px);letter-spacing:-.05em;margin:18px 0 30px;font-weight:800;line-height:1.2}}
@media(max-width:900px){{.feat .in{{grid-template-columns:minmax(0,1fr);gap:40px}}.feat.rev .tx{{order:0}}.stage{{height:340px;gap:14px;margin-top:20px}}.stage .phone{{--w:175px}}.stage .phone:first-child{{--w:150px;margin-top:60px}}.feat .vis.two{{gap:14px}}.feat .vis.two .phone{{--w:min(150px,41vw)}}.feat .vis.two .phone:last-child{{margin-top:40px}}.feat .phone{{--w:200px}}}}""" + (GUIDE_CSS if gh else "")
    og_image(f"{d}/og.png", bg, fg, ac, [], s["name"], s["seo"]["title"].split(" - ")[-1], f"raw/{sl}/{s['hero'][0]}.png")
    ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": s["name"], "url": s["url"], "applicationCategory": "EntertainmentApplication", "operatingSystem": "Web",
          "description": s["seo"]["description"], "keywords": ", ".join(s["seo"]["keywords"]), "screenshot": [f"{BASE}/{sl}/{S[h]}" for h in s["hero"]],
          "publisher": {"@type": "Organization", "name": "Importants Studio", "url": BASE, "sameAs": SAME_AS}, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Importants Studio", "item": f"{BASE}/"}, {"@type": "ListItem", "position": 2, "name": s["name"], "item": f"{BASE}/{sl}/"}]}
    meta = f'\n<meta name="keywords" content="{e(", ".join(s["seo"]["keywords"]))}"><script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script><script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>' + gld
    kw = f'<div class="in kw">{"".join(f"<span>{e(k)}</span>" for k in s["seo"]["keywords"])}</div>'
    cta = f'<a class="navget" style="--nb:{ac};--nf:#fff" href="{e(s["url"])}?from=importants-app" data-slug="{sl}">바로가기</a>'
    open(f"{d}/index.html", "w").write(page(f"/{sl}/", s["seo"]["title"], s["seo"]["description"], css + NAVGET_CSS, body + kw, SVC_JS, meta, og=f"/{sl}/og.png", cta=cta))
