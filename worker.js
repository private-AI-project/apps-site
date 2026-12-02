// importants-app.com 앞단(판 카드 #617, 2026-12-02)
// - www.importants-app.com → importants-app.com 301
// - 끝 슬래시 없는 주소의 넘김(정적 자산이 주는 307)을 301 로 바꾼다. 구글이 영구 이동으로 읽게.
// 나머지는 정적 자산을 그대로 낸다.
export default {
  async fetch(req, env) {
    const u = new URL(req.url);
    if (u.hostname === "www.importants-app.com") {
      u.hostname = "importants-app.com";
      return Response.redirect(u.toString(), 301);
    }
    const res = await env.ASSETS.fetch(req);
    if (res.status === 307 || res.status === 308) {
      const loc = res.headers.get("location");
      if (loc) return new Response(null, { status: 301, headers: { location: loc, "cache-control": "public, max-age=3600" } });
    }
    return res;
  },
};
