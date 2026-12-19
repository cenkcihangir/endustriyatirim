#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_seo.py — Endüstri Yatırım Gündemi
--------------------------------------
posts.json'u okur ve Google'ın indeksleyebileceği SEO çıktılarını üretir:
  1) haber/<slug>.html   → her haber için gerçek, taranabilir statik sayfa
  2) sitemap.xml         → ana sayfa + tüm haber sayfaları
  3) robots.txt          → sitemap referansı ile

Kullanım:  python3 build_seo.py
(posts.json ve index.html ile ayni klasörde çalıştırın.)
"""

import json, os, html, datetime, urllib.parse, re

# ---- ayarlar ----------------------------------------------------------------
DOMAIN   = "https://www.endustriyatirim.com.tr"   # CNAME: www kanonik
POSTS    = "posts.json"
OUT_DIR  = "haber"        # statik haber sayfalari bu klasöre yazilir
SITE     = "Endüstri Yatırım Gündemi"

EMOJI  = {"yol":"🛣️","su":"💧","enerji":"⚡","osb":"🏭","bina":"🏥","uluslararasi":"🌍","sirket":"🏢"}
CATLABEL = {"yol":"YOL / ULAŞTIRMA","su":"SU & ATIKSU","enerji":"ENERJİ","osb":"OSB / SANAYİ",
            "bina":"BİNA","uluslararasi":"ULUSLARARASI","sirket":"ŞİRKET & EKONOMİ"}
CATHUE = {"yol":"#b0812a","su":"#2f7d84","enerji":"#c0662a","osb":"#565aa0",
          "bina":"#3a8064","uluslararasi":"#9a4f79","sirket":"#5c7089"}

TR_MONTHS = ["","Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz",
             "Ağustos","Eylül","Ekim","Kasım","Aralık"]

def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)

URL_RE = re.compile(r'https?://[^\s<>()]+[^\s<>().,;:!?\'"]')
def linkify(s):
    """Metni güvenli şekilde kaçırır; içindeki http(s) linklerini tıklanabilir <a> yapar."""
    s = str(s if s is not None else "")
    out = []; last = 0
    for m in URL_RE.finditer(s):
        out.append(esc(s[last:m.start()]))
        u = m.group(0)
        out.append(f'<a href="{esc(u)}" target="_blank" rel="noopener" '
                   f'style="color:var(--amber-deep);word-break:break-word">{esc(u)}</a>')
        last = m.end()
    out.append(esc(s[last:]))
    return "".join(out)

def slug_of(p):
    if p.get("slug"): return p["slug"]
    b = p.get("baslik","").lower()
    b = re.sub(r"[^a-z0-9ığüşöç]+","-",b); return b.strip("-")

def abs_img(gorsel, cat):
    """gorsel göreli 'images/..' → mutlak URL. Boşsa kategori kapak SVG'si."""
    g = (gorsel or "").strip()
    if g:
        if g.startswith("http"): return g
        return f"{DOMAIN}/{g.lstrip('/')}"
    return f"{DOMAIN}/images/_placeholder-{cat}.jpg"   # yoksa da OG boş kalmasin

def fmt_date(iso):
    try:
        d = datetime.datetime.fromisoformat(iso)
        return f"{d.day} {TR_MONTHS[d.month]} {d.year}"
    except Exception:
        return iso

def iso_date(iso):
    try:
        return datetime.datetime.fromisoformat(iso).date().isoformat()
    except Exception:
        return datetime.date.today().isoformat()

# ---- statik sayfa şablonu ---------------------------------------------------
PAGE_CSS = """
:root{--paper:#faf8f4;--card:#fff;--ink:#14202e;--ink-soft:#3c4a5a;--muted:#75828f;
--line:#e7e2d8;--navy:#0e2038;--navy-2:#16304f;--amber:#b0812a;--amber-deep:#916a1f}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--paper);color:var(--ink);line-height:1.62;
font-family:"Inter",system-ui,-apple-system,Segoe UI,Roboto,sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
img{display:block;max-width:100%}
.serif{font-family:"Source Serif 4",Georgia,serif}
.mono{font-family:"IBM Plex Mono",ui-monospace,monospace}
.wrap{max-width:760px;margin:0 auto;padding:0 22px}
.topbar{background:var(--navy);color:#c7d2df;font-size:12.5px}
.topbar .wrap{display:flex;align-items:center;justify-content:space-between;height:40px}
.mast{border-bottom:1px solid var(--line);background:var(--card)}
.mast .wrap{padding:16px 22px}
.mast .logo{display:flex;align-items:center;gap:12px}
.mast .logo .mk{width:46px;height:46px;flex:none;object-fit:contain}
.mast .logo .bt{font-family:"Source Serif 4",Georgia,serif;font-weight:700;font-size:21px;line-height:1;letter-spacing:-.01em;color:var(--navy)}
.mast .logo span{display:block;font-size:10.5px;color:var(--muted);font-family:"IBM Plex Mono",monospace;letter-spacing:.14em;text-transform:uppercase;margin-top:5px}
article{background:var(--card);border:1px solid var(--line);border-radius:14px;
margin:26px auto;padding:34px 34px 30px;border-left:5px solid var(--spine,#b0812a)}
.kicker{font-family:"IBM Plex Mono",monospace;font-size:12px;font-weight:600;
letter-spacing:.06em;text-transform:uppercase}
.ozel{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:10px 0 2px}
.ozel .ozel-b{background:#b4231a;color:#fff;font-family:"IBM Plex Mono",monospace;font-size:11px;font-weight:700;letter-spacing:.09em;padding:4px 9px;border-radius:4px}
.ozel .ozel-t{font-family:"IBM Plex Mono",monospace;font-size:11.5px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:#b4231a}
h1{font-family:"Source Serif 4",Georgia,serif;font-weight:700;font-size:31px;
line-height:1.22;margin:12px 0 14px;letter-spacing:-.01em}
.spot{font-size:18px;color:var(--ink-soft);font-weight:500;margin-bottom:16px}
.amet{display:flex;gap:10px;flex-wrap:wrap;color:var(--muted);font-size:13px;
font-family:"IBM Plex Mono",monospace;margin-bottom:20px}
.hero{border-radius:10px;overflow:hidden;margin-bottom:24px;border:1px solid var(--line)}
.hero img{width:100%;height:auto}
.body p{margin:0 0 16px;font-size:16.5px}
.detail{background:#faf8f2;border:1px solid var(--line);border-radius:10px;padding:18px 20px;margin:22px 0}
.detail .dt{font-family:"IBM Plex Mono",monospace;font-size:12px;font-weight:600;
letter-spacing:.06em;text-transform:uppercase;color:var(--amber-deep);margin-bottom:10px}
.detail .row{display:flex;gap:14px;padding:7px 0;border-top:1px solid var(--line);font-size:14.5px}
.detail .row:first-of-type{border-top:0}
.detail .k{flex:0 0 116px;color:var(--muted);font-weight:600}
.detail .v{flex:1}
.detail ul{margin:0;padding-left:18px}
.degerlendirme{background:#fbf7ef;border:1px solid var(--line);border-left:4px solid var(--amber-deep);border-radius:10px;padding:18px 22px;margin:24px 0}
.degerlendirme .dt{font-family:"IBM Plex Mono",monospace;font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--amber-deep);margin-bottom:10px}
.degerlendirme p{margin:0 0 12px;font-size:16px;line-height:1.6;color:var(--ink-soft)}
.degerlendirme p:last-child{margin-bottom:0}
.body h3.sec{font-family:"Source Serif 4",Georgia,serif;font-size:21px;font-weight:700;color:var(--navy);margin:26px 0 10px;padding-bottom:6px;border-bottom:2px solid var(--line);letter-spacing:-.01em}
.body h4.sub{font-size:17px;font-weight:700;color:var(--navy);margin:20px 0 8px;padding-left:10px;border-left:3px solid var(--amber-deep,#b0812a)}
.tags{display:flex;flex-wrap:wrap;gap:7px;margin:22px 0 4px}
.tags a{font-size:12px;color:var(--amber-deep);background:#f3e8cd;
border-radius:20px;padding:4px 11px}
.src{margin-top:22px;padding-top:16px;border-top:1px solid var(--line);
display:flex;justify-content:space-between;align-items:center;gap:14px;
color:var(--muted);font-size:13.5px;flex-wrap:wrap}
.li{display:inline-flex;align-items:center;gap:6px;color:#0a66c2;font-weight:600}
.li svg{width:17px;height:17px}
.cta{display:block;text-align:center;background:var(--navy);color:#fff;
border-radius:10px;padding:13px;margin:26px auto 0;max-width:760px;font-weight:600;font-size:14.5px}
.back{color:var(--muted);font-size:13.5px;font-weight:600}
footer{border-top:1px solid var(--line);background:var(--card);margin-top:30px;
padding:26px 0;color:var(--muted);font-size:12.5px}
footer .wrap{display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap}
.news-cta{background:linear-gradient(160deg,var(--navy),var(--navy-2));color:#fff;
padding:24px 26px;border-radius:14px;margin:26px auto 0;max-width:760px}
.news-cta .k{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.14em;
text-transform:uppercase;color:#e7c778}
.news-cta h3{font-family:"Source Serif 4",Georgia,serif;font-weight:700;font-size:21px;
margin:9px 0 6px;line-height:1.2}
.news-cta p{font-size:13.5px;color:#c3d0de;margin-bottom:14px}
.news-cta .f{display:flex;gap:8px}
.news-cta input{flex:1;border:0;border-radius:8px;padding:11px 12px;font-size:13.5px;
font-family:"Inter",sans-serif;outline:none}
.news-cta button{background:var(--amber);color:#fff;border:0;border-radius:8px;
padding:11px 18px;font-weight:600;font-size:13.5px;cursor:pointer;white-space:nowrap}
.news-cta button:hover{background:var(--amber-deep)}
.news-cta button:disabled{opacity:.7;cursor:default}
.news-cta .ok{font-size:13px;color:#8fe0a8;margin-top:10px;display:none}
@media(max-width:640px){article{padding:24px 20px}h1{font-size:25px}.spot{font-size:16px}
.news-cta .f{flex-direction:column}
.mast .logo .mk{width:40px;height:40px}.mast .logo .bt{font-size:18px}
.mast .logo span{font-size:9px;letter-spacing:.1em}}
"""

# ---- haftalık bülten (abone ol) kutusu — ana sayfadaki .news-cta ile birebir ----
NEWSLETTER_HTML = """  <section class="news-cta" aria-label="Haftalık Bülten">
    <div class="k">Haftalık Bülten</div>
    <h3>Her Pazartesi 08:00</h3>
    <p>Haftanın öne çıkan ihale ve yatırım haberleri e-posta kutunuza gelsin.</p>
    <div class="f">
      <input id="mail" type="email" placeholder="E-posta adresiniz" />
      <button id="sub" type="button">Abone Ol</button>
    </div>
    <div class="ok" id="okmsg">✓ Teşekkürler! Abonelik isteğiniz alındı.</div>
  </section>"""

# Web3Forms — ana sayfadakiyle aynı access key (info@endustriyatirim.com.tr)
NEWSLETTER_JS = """<script>
(function(){
  var KEY="63d73025-c068-4d92-a994-ed92c878153d";
  var btn=document.getElementById("sub");
  if(!btn) return;
  btn.addEventListener("click", async function(){
    var m=document.getElementById("mail"), ok=document.getElementById("okmsg");
    if(!(m && /.+@.+\\..+/.test(m.value))){ if(m) m.focus(); return; }
    btn.disabled=true; btn.textContent="Gönderiliyor…";
    try{
      var r=await fetch("https://api.web3forms.com/submit",{
        method:"POST",
        headers:{"Accept":"application/json","Content-Type":"application/json"},
        body:JSON.stringify({access_key:KEY,subject:"Yeni Bülten Aboneliği",
          from_name:"Endüstri Yatırım Gündemi — Bülten",email:m.value,
          message:"Yeni bülten abonelik isteği: "+m.value,botcheck:""})
      });
      var j=await r.json().catch(function(){return {};});
      if(r.ok && j.success!==false){ ok.textContent="✓ Teşekkürler! Aboneliğiniz alındı."; ok.style.display="block"; m.value=""; }
      else { ok.textContent="Bir sorun oluştu, lütfen tekrar deneyin."; ok.style.display="block"; }
    }catch(err){ ok.textContent="Bağlantı hatası, lütfen tekrar deneyin."; ok.style.display="block"; }
    btn.disabled=false; btn.textContent="Abone Ol";
  });
})();
</script>"""

def degerlendirme_box(p):
    dv = p.get("degerlendirme")
    if not dv:
        return ""
    paras = [dv] if isinstance(dv, str) else list(dv)
    inner = "".join(f"<p>{esc(x)}</p>" for x in paras if str(x).strip())
    if not inner:
        return ""
    return f'<div class="degerlendirme"><div class="dt">Editör Değerlendirmesi</div>{inner}</div>'

def detail_box(p):
    rows=[]
    def row(k,v): rows.append(f'<div class="row"><span class="k">{k}</span><span class="v">{v}</span></div>')
    if p.get("ikn"):   row("İKN", f'<span class="mono">{esc(p["ikn"])}</span>')
    if p.get("idare"): row("İdare", esc(p["idare"]))
    if p.get("yer"):   row("Yer", esc(p["yer"]))
    if p.get("kapsam"):
        lis="".join(f"<li>{esc(x)}</li>" for x in p["kapsam"])
        row("Kapsam", f"<ul>{lis}</ul>")
    if p.get("sure"):  row("Süre", esc(p["sure"]))
    if p.get("ihaleTarihi"): row("İhale Tarihi", esc(p["ihaleTarihi"]))
    if p.get("usul"):  row("Usul", esc(p["usul"]))
    if p.get("dokuman") and p["dokuman"] not in ("—","-",""):
        row("Doküman", f'<a href="{esc(p["dokuman"])}" target="_blank" rel="noopener" style="color:var(--amber-deep)">İhale dokümanı →</a>')
    if not (p.get("ikn") or p.get("idare") or p.get("kapsam")): return ""
    return f'<div class="detail"><div class="dt">İhale Bilgileri</div>{"".join(rows)}</div>'

LI_SVG = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.63-1.85 3.36-1.85 3.6 0 4.27 2.37 4.27 5.45v6.29zM5.34 7.43a2.06 2.06 0 110-4.13 2.06 2.06 0 010 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.72v20.56C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.72V1.72C24 .77 23.2 0 22.22 0z"/></svg>'

def article_page(p):
    slug = slug_of(p)
    cat  = p.get("cat","sirket")
    url  = f"{DOMAIN}/haber/{slug}.html"
    img  = abs_img(p.get("gorsel"), cat)
    title = f'{p.get("baslik","")} — {SITE}'
    desc  = p.get("spot","") or (p.get("govde",[""])[0] if p.get("govde") else "")
    desc  = re.sub(r"\s+"," ",desc).strip()[:300]
    def _ln(x):
        x=str(x)
        if x.startswith("### "): return f'<h4 class="sub">{esc(x[4:])}</h4>'
        return f'<h3 class="sec">{esc(x[3:])}</h3>' if x.startswith("## ") else f"<p>{linkify(x)}</p>"
    body  = "".join(_ln(x) for x in p.get("govde",[])) or f"<p>{esc(p.get('spot',''))}</p>"
    tags  = "".join(f"<a>{esc(t)}</a>" for t in p.get("hashtags",[]))
    hue   = CATHUE.get(cat,"#b0812a")
    catlbl= f'{EMOJI.get(cat,"📌")} {esc(p.get("kategori", CATLABEL.get(cat,"")))}'
    ozel_html = '<div class="ozel"><span class="ozel-b">ÖZEL HABER</span><span class="ozel-t">Endüstri Yatırım Gündemi Özel Haberi</span></div>' if p.get("ozel") else ""

    ld = {
        "@context":"https://schema.org","@type":"NewsArticle",
        "headline": p.get("baslik",""),
        "description": desc,
        "image":[img],
        "datePublished": p.get("tarih",""),
        "dateModified": p.get("tarih",""),
        "author":{"@type":"Organization","name":SITE},
        "publisher":{"@type":"Organization","name":SITE,
                     "url":DOMAIN},
        "mainEntityOfPage":{"@type":"WebPage","@id":url},
        "url":url,
    }
    ldjson = json.dumps(ld, ensure_ascii=False)

    # ---- GA4 (ziyaret istatistiği) — SPA ile aynı çerez onayı (eyg_cookie) ----
    _ga_pp = json.dumps(f"/haber/{slug}")
    _ga_pt = json.dumps(f"{p.get('baslik','')} — {SITE}")
    ga4_block = (
        '<script>(function(){'
        'var GA_ID="G-RNV0C7KBG7";'
        'var PP=' + _ga_pp + ',PT=' + _ga_pt + ';'
        'function loadGA(){if(window.__gaLoaded||!GA_ID)return;window.__gaLoaded=true;'
        'var s=document.createElement("script");s.async=true;'
        's.src="https://www.googletagmanager.com/gtag/js?id="+GA_ID;document.head.appendChild(s);'
        'window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};'
        'gtag("js",new Date());gtag("config",GA_ID,{send_page_view:false});'
        'gtag("event","page_view",{page_title:PT,page_path:PP,page_location:location.href});}'
        'function c(){try{return localStorage.getItem("eyg_cookie");}catch(e){return null;}}'
        'function sv(v){try{localStorage.setItem("eyg_cookie",v);}catch(e){}}'
        'function bar(){if(document.getElementById("eyg-cookie"))return;'
        'var d=document.createElement("div");d.id="eyg-cookie";'
        'd.style.cssText="position:fixed;left:12px;right:12px;bottom:12px;z-index:9999;max-width:780px;margin:0 auto;background:#0f1b2b;color:#cdd8e5;border:1px solid #27384d;border-radius:12px;padding:14px 16px;font:13px/1.5 Inter,system-ui,Arial,sans-serif;display:flex;flex-wrap:wrap;gap:12px;align-items:center;box-shadow:0 8px 30px rgba(0,0,0,.35)";'
        'var sp=document.createElement("span");sp.style.cssText="flex:1;min-width:200px";'
        'sp.innerHTML=\'Bu sitede ziyaret istatistiklerini \\u00f6l\\u00e7mek i\\u00e7in \\u00e7erezler kullan\\u0131yoruz. Analitik \\u00e7erezler yaln\\u0131zca onay\\u0131n\\u0131zla \\u00e7al\\u0131\\u015f\\u0131r. <a href="/kvkk.html#cerez" style="color:#e7c778">\\u00c7erez Politikas\\u0131</a>\';'
        'var ok=document.createElement("button");ok.textContent="Kabul Et";ok.style.cssText="border:0;border-radius:9px;padding:10px 18px;font:600 13px Inter,sans-serif;cursor:pointer;background:#e7c778;color:#1a1200";'
        'var no=document.createElement("button");no.textContent="Reddet";no.style.cssText="border:1px solid #39506b;border-radius:9px;padding:10px 16px;font:600 13px Inter,sans-serif;cursor:pointer;background:transparent;color:#cdd8e5";'
        'ok.onclick=function(){sv("accept");d.remove();loadGA();};'
        'no.onclick=function(){sv("reject");d.remove();};'
        'd.appendChild(sp);d.appendChild(ok);d.appendChild(no);document.body.appendChild(d);}'
        'function init(){var v=c();if(v==="accept"){loadGA();}else if(v!=="reject"){bar();}}'
        'if(document.readyState!=="loading"){init();}else{document.addEventListener("DOMContentLoaded",init);}'
        '})();</script>'
    )

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4865543511794911" crossorigin="anonymous"></script>
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}"/>
<link rel="canonical" href="{esc(url)}"/>
<link rel="icon" href="{DOMAIN}/favicon.ico" sizes="any"/>
<link rel="icon" type="image/png" sizes="48x48" href="{DOMAIN}/favicon-48x48.png"/>
<link rel="icon" type="image/png" sizes="192x192" href="{DOMAIN}/favicon-192x192.png"/>
<link rel="apple-touch-icon" sizes="180x180" href="{DOMAIN}/apple-touch-icon.png"/>
<meta name="robots" content="index,follow,max-image-preview:large"/>
<meta property="og:type" content="article"/>
<meta property="og:site_name" content="{esc(SITE)}"/>
<meta property="og:title" content="{esc(p.get('baslik',''))}"/>
<meta property="og:description" content="{esc(desc)}"/>
<meta property="og:url" content="{esc(url)}"/>
<meta property="og:image" content="{esc(img)}"/>
<meta property="article:published_time" content="{esc(p.get('tarih',''))}"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{esc(p.get('baslik',''))}"/>
<meta name="twitter:description" content="{esc(desc)}"/>
<meta name="twitter:image" content="{esc(img)}"/>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&family=Inter:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500;600&display=swap" rel="stylesheet"/>
<style>{PAGE_CSS}</style>
<script type="application/ld+json">{ldjson}</script>
{ga4_block}
</head>
<body>
<div class="topbar"><div class="wrap"><span class="mono">{esc(fmt_date(p.get('tarih','')))}</span><a href="{DOMAIN}/">endustriyatirim.com.tr</a></div></div>
<header class="mast"><div class="wrap">
  <a class="logo" href="{DOMAIN}/">
    <img class="mk" src="{DOMAIN}/images/logo-mark.png" alt="Endüstri Yatırım Gündemi" width="46" height="46"/>
    <div>
      <div class="bt">Endüstri Yatırım Gündemi</div>
      <span>İhale · Altyapı · Sanayi Yatırımları</span>
    </div>
  </a>
</div></header>

<main class="wrap">
  <article style="--spine:{hue}">
    <a class="back" href="{DOMAIN}/">← Tüm Haberler</a>
    <div class="kicker" style="color:{hue};margin-top:14px">{catlbl}</div>
    {ozel_html}
    <h1>{esc(p.get('baslik',''))}</h1>
    <p class="spot">{esc(p.get('spot',''))}</p>
    <div class="amet"><span>{esc(fmt_date(p.get('tarih','')))}</span><span>·</span><span>{esc(p.get('kaynak',''))}</span></div>
    <div class="hero"><img src="{esc(img)}" alt="{esc(p.get('baslik',''))}" width="900" height="506"/></div>
    <div class="body">{body}</div>
    {detail_box(p)}
    {degerlendirme_box(p)}
    <div class="tags">{tags}</div>
    <div class="src">
      <span>Kaynak: {linkify(p.get('kaynak','—'))}</span>
      <a class="li" href="{esc(p.get('linkedinUrl','https://www.linkedin.com/company/endustriyatirim'))}" target="_blank" rel="noopener">{LI_SVG} LinkedIn'de görüntüle</a>
    </div>
  </article>
  <a class="cta" href="{DOMAIN}/#haber/{esc(slug)}">Bu haberi portalda aç →</a>
{NEWSLETTER_HTML}
</main>

<footer><div class="wrap">
  <span>© {datetime.date.today().year} {esc(SITE)}</span>
  <span><a href="{DOMAIN}/">Ana sayfa</a> · <a href="{DOMAIN}/hakkimizda.html">Hakkımızda</a> · <a href="{DOMAIN}/kvkk.html">KVKK &amp; Gizlilik</a></span>
</div></footer>
<script src="/reklam-popup.js" defer></script>
{NEWSLETTER_JS}
</body>
</html>"""

# ---- link'li haber → dış adrese yönlendiren statik stub ---------------------
def redirect_page(p):
    """cat'ten bağımsız: p['link'] varsa kendi haber sayfası yerine o adrese
    yönlendiren küçük bir sayfa üretilir (ör. e-Bülten → /abone.html)."""
    link  = p["link"]
    title = f'{p.get("baslik","")} — {SITE}'
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>{esc(title)}</title>
<link rel="canonical" href="{esc(link)}"/>
<meta name="robots" content="noindex,follow"/>
<meta http-equiv="refresh" content="0; url={esc(link)}"/>
<script>location.replace({json.dumps(link)});</script>
<style>body{{font-family:"Inter",system-ui,sans-serif;background:#faf8f4;color:#3c4a5a;
display:flex;min-height:100vh;align-items:center;justify-content:center;margin:0;padding:24px;text-align:center}}
a{{color:#916a1f;font-weight:600}}</style>
</head>
<body>
<p>Yönlendiriliyorsunuz… <a href="{esc(link)}">Sayfaya git →</a></p>
</body>
</html>"""

# ---- sitemap + robots -------------------------------------------------------
# Elle hazırlanan (build_seo.py'nin üretmediği) statik sayfalar — sitemap'te kalıcı yer alır
STATIC_PAGES = [
    ("/reklam.html", "0.6", "monthly"),
    ("/sponsorlu/sanayi-fuarlarinda-urun-demosu-ekran-podyum-ve-prova.html", "0.7", "monthly"),
]

def build_sitemap(posts):
    today = datetime.date.today().isoformat()
    urls = [(f"{DOMAIN}/", today, "1.0", "hourly")]
    for path, pr, cf in STATIC_PAGES:
        urls.append((f"{DOMAIN}{path}", today, pr, cf))
    for p in posts:
        if p.get("link"):   # dış linke yönlenen haber (stub) sitemap'e girmez
            continue
        urls.append((f"{DOMAIN}/haber/{slug_of(p)}.html", iso_date(p.get("tarih","")), "0.8", "monthly"))
    body = "".join(
        f"  <url>\n    <loc>{esc(u)}</loc>\n    <lastmod>{lm}</lastmod>\n"
        f"    <changefreq>{cf}</changefreq>\n    <priority>{pr}</priority>\n  </url>\n"
        for (u, lm, pr, cf) in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{body}</urlset>\n")

def build_robots():
    return ("User-agent: *\n"
            "Allow: /\n\n"
            f"Sitemap: {DOMAIN}/sitemap.xml\n")

# ---- çalıştır ---------------------------------------------------------------
def main():
    posts = json.load(open(POSTS, encoding="utf-8"))
    os.makedirs(OUT_DIR, exist_ok=True)
    for p in posts:
        slug = slug_of(p)
        with open(os.path.join(OUT_DIR, f"{slug}.html"), "w", encoding="utf-8") as f:
            f.write(redirect_page(p) if p.get("link") else article_page(p))
    with open("sitemap.xml","w",encoding="utf-8") as f: f.write(build_sitemap(posts))
    with open("robots.txt","w",encoding="utf-8") as f: f.write(build_robots())
    print(f"OK  {len(posts)} haber sayfasi → {OUT_DIR}/")
    print("OK  sitemap.xml")
    print("OK  robots.txt")

if __name__ == "__main__":
    main()
