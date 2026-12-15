# -*- coding: utf-8 -*-
"""Sponsorlu haber sayfaları: sponsorlu/<slug>.json -> sponsorlu/<slug>.html
Ana sayfada yer almaz, sitemap'te yer alır, indexlenebilir, Google reklam kodu ve reklam pop-up'ı yok.
Gövde blokları: p (\x01url\x02metin\x03 = bağlantı), h (ara başlık), fig (n. görsel + açıklama)."""
import json,glob,re,html
import build_seo as B
def inline(t):
    t=B.esc(t)
    return re.sub('\x01([^\x02]+)\x02(.*?)\x03',lambda m:f'<a href="{m.group(1)}" target="_blank" rel="noopener">{m.group(2)}</a>',t)
CSS=("<style>.body figure{margin:24px 0}.body figure img{width:100%;height:auto;border-radius:10px;border:1px solid var(--line);display:block}"
     ".body figcaption{font-size:13.5px;color:var(--muted,#5b6878);margin-top:8px;line-height:1.5}"
     ".body a{color:var(--amber-deep,#916a1f);font-weight:600}</style>")
for f in glob.glob("sponsorlu/*.json"):
    d=json.load(open(f,encoding="utf-8")); slug=d["slug"]
    imgs=[f"images/sponsorlu-{slug}-{i}.jpg" for i in range(1,5)]
    p={"slug":slug,"cat":"sirket","kategori":"Sponsorlu İçerik","baslik":d["baslik"],"spot":d["spot"],"gorsel":imgs[0],
       "govde":[],"kaynak":d["kaynak"],"hashtags":[],"tarih":d["tarih"],"ozel":False}
    h=B.article_page(p)
    parts=[]
    for b in d["blocks"]:
        if b["t"]=="p": parts.append(f"<p>{inline(b['x'])}</p>")
        elif b["t"]=="h": parts.append(f'<h3 class="sec">{B.esc(b["x"])}</h3>')
        else: parts.append(f'<figure><img src="{B.DOMAIN}/{imgs[b["n"]-1]}" alt="{B.esc(b["cap"])}" loading="lazy"/><figcaption>{B.esc(b["cap"])}</figcaption></figure>')
    h=re.sub(r'<div class="body">.*?</div>\n',lambda m:'<div class="body">'+"".join(parts)+'</div>\n',h,count=1,flags=re.S)
    h=re.sub(r'<script async src="https://pagead2[^>]*></script>\n','',h)
    # sponsorlu sayfa Google dizinine açık (index,follow): varsayılan robots etiketi korunur
    h=re.sub(r'<div class="hero">.*?</div>\n','',h,count=1,flags=re.S)
    h=re.sub(r'  <a class="cta"[^>]*>.*?</a>\n','',h,count=1)
    h=h.replace('<script src="/reklam-popup.js" defer></script>\n','')
    h=re.sub(r'<a class="li".*?</a>','',h,count=1,flags=re.S)
    h=h.replace('<div class="kicker"','<div class="ozel"><span class="ozel-b">SPONSORLU İÇERİK</span><span class="ozel-t">Bu içerik sponsor tarafından sağlanmıştır</span></div><div class="kicker"',1) if False else h
    h=h.replace('<h1>','<div class="ozel"><span class="ozel-b">SPONSORLU İÇERİK</span><span class="ozel-t">Sahneva Organizasyon</span></div><h1>',1)
    h=h.replace("</head>",CSS+"</head>",1)
    h=h.replace(f"{B.DOMAIN}/haber/{slug}.html",f"{B.DOMAIN}/sponsorlu/{slug}.html")
    open(f"sponsorlu/{slug}.html","w",encoding="utf-8").write(h)
    print("OK",f"sponsorlu/{slug}.html")
