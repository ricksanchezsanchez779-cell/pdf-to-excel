#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gera previas personalizadas do Site Express a partir de sites-express/leads-preview.json.

Uso:
    python gerar_previa.py                # gera todas as previas da lista
    python gerar_previa.py bad-bone       # gera so o slug informado

Base visual: restaurante.html (CSS reaproveitado). O HTML gerado e autocontido.
Dados publicos vieram do perfil do Google Maps de cada negocio; itens/precos/horarios
sao ILUSTRATIVOS e ficam marcados como tal na previa ate o cliente confirmar os reais.
"""
import html
import io
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(BASE, "restaurante.html")
LEADS_DIR = os.path.join(BASE, "leads-preview")

WPP_ICON = (
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Z'
    'm5.3 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.2-.7-2.6-1-4.3-3.7-4.4-3.9-.1-.2-1.1-1.4-1.1-2.8 '
    '0-1.3.7-2 1-2.2.2-.3.5-.4.8-.4h.5c.2 0 .4 0 .6.5l.8 1.9c.1.2.1.4 0 .6l-.4.6-.3.3c-.1.1-.3.3-.1.6'
    '.2.3.8 1.3 1.8 2.2 1.2 1.1 2.2 1.4 2.6 1.5.3.1.5.1.7-.1l.9-1c.2-.2.4-.2.6-.1l1.8.9c.2.1.4.2.4.3'
    '.1.1.1.6-.2 1.2Z"/></svg>'
)


def esc(s):
    return html.escape(str(s or ""), quote=True)


def extract_css():
    raw = io.open(TEMPLATE, encoding="utf-8").read()
    m = re.search(r"<style>(.*?)</style>", raw, re.S)
    if not m:
        raise SystemExit("CSS nao encontrado em restaurante.html")
    return m.group(1)


EXTRA_CSS = """
/* previa Site Express */
.preview-bar{background:#1f1b17;color:#f5efe6;font-size:13px;line-height:1.45;padding:10px 0}
.preview-bar .wrap{display:flex;gap:10px;align-items:flex-start}
.preview-bar b{color:#fb923c}
.preview-tag{display:inline-block;background:#fb923c;color:#1f1b17;font-weight:700;border-radius:6px;padding:1px 7px;margin-right:8px;white-space:nowrap;font-size:12px}
.rev-summary{display:flex;align-items:center;gap:28px;flex-wrap:wrap;margin-bottom:26px}
.rev-score{font-family:var(--serif);font-size:64px;line-height:1;color:#fff}
.rev-stars{color:#fbbf24;letter-spacing:3px;font-size:18px}
.rev-cta{background:rgba(255,255,255,.06);border:1px dashed rgba(255,255,255,.25);border-radius:18px;padding:22px}
.rev-cta p{color:#c9c0b3;margin:0}
"""


def wa_link(digits, msg):
    from urllib.parse import quote
    return "https://wa.me/%s?text=%s" % (digits, quote(msg, safe=""))


def render_highlights(d):
    out = []
    for h in d["highlights"]:
        price = '<span class="price">%s</span>' % esc(h["price"]) if h.get("price") else ""
        out.append(
            '      <article class="card">\n'
            '        <img src="%s" alt="%s" loading="lazy">\n'
            '        <div class="card-body">\n'
            '          <h3>%s</h3>\n'
            '          <p>%s</p>\n'
            '          %s\n'
            '        </div>\n'
            '      </article>' % (h["img"], esc(h["alt"]), esc(h["title"]), esc(h["desc"]), price)
        )
    return "\n".join(out)


def render_menu(d):
    cols = []
    for cat in d["menu"]:
        items = []
        for it in cat["items"]:
            items.append(
                '        <div class="menu-item"><span><b>%s</b><small>%s</small></span><span class="p">%s</span></div>'
                % (esc(it["name"]), esc(it["desc"]), esc(it["price"]))
            )
        cols.append(
            '      <div>\n        <h3 class="menu-cat">%s</h3>\n%s\n      </div>'
            % (esc(cat["name"]), "\n".join(items))
        )
    return "\n".join(cols)


def render_stats(d):
    return "\n".join(
        '        <div class="stat"><b>%s</b><span>%s</span></div>' % (esc(s["b"]), esc(s["span"]))
        for s in d["stats"]
    )


def render_chips(d):
    return "\n".join('        <span class="chip">%s</span>' % c for c in d["chips"])


def render_hours(d):
    return "\n".join(
        '          <tr><td>%s</td><td>%s</td></tr>' % (esc(r["d"]), esc(r["h"])) for r in d["hours"]
    )


def build(d, css):
    name = esc(d["name"])
    wa = wa_link(d["wa_digits"], d["wa_msg"])
    maps_q = d["maps_query"].replace(" ", "+")
    page_title = "%s — %s" % (d["name"], d["tagline"])
    desc = "%s — %s. %s" % (d["name"], d["tagline"], d["lead"])

    return """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{desc}">
<title>{page_title}</title>
<style>{css}{extra}</style>
</head>
<body id="inicio">

<div class="preview-bar">
  <div class="wrap"><span><span class="preview-tag">PRÉVIA</span><b>Prévia personalizada feita para {name}.</b> Itens, preços e horários aqui são ilustrativos: ajusto tudo com os dados reais antes de publicar. Nada foi publicado no seu nome.</span></div>
</div>

<header class="topbar">
  <div class="wrap">
    <a class="brand" href="#inicio"><span class="brand-mark">{brand_short}</span><span>{brand_html}</span></a>
    <nav class="nav" aria-label="Navegação">
      <a href="#destaques">Destaques</a>
      <a href="#sobre">Sobre</a>
      <a href="#cardapio">Cardápio</a>
      <a href="#avaliacoes">Avaliações</a>
      <a href="#visite">Horários</a>
    </nav>
    <a class="btn wa small" href="{wa}" target="_blank" rel="noopener">{cta_short}</a>
  </div>
</header>

<section class="hero">
  <div class="wrap hero-grid">
    <div>
      <p class="eyebrow">{eyebrow}</p>
      <h1>{h1}</h1>
      <p class="lead">{lead}</p>
      <div class="hero-cta">
        <a class="btn wa" href="{wa}" target="_blank" rel="noopener">{cta}</a>
        <a class="btn ghost" href="#cardapio">Ver o cardápio</a>
      </div>
      <div class="chips">
{chips}
      </div>
    </div>
    <div class="hero-art">
      <img src="{hero_img}" alt="{name}" loading="eager">
      <div class="badge">
        <span class="star">★</span>
        <span><b>{rating} no Google</b><small>{reviews} avaliações de clientes</small></span>
      </div>
    </div>
  </div>
</section>

<section id="destaques">
  <div class="wrap">
    <div class="sec-head">
      <div>
        <p class="eyebrow">Destaques</p>
        <h2>{highlights_title}</h2>
      </div>
      <a class="btn ghost small" href="#cardapio">Cardápio completo</a>
    </div>
    <div class="cards">
{highlights}
    </div>
  </div>
</section>

<section class="about" id="sobre">
  <div class="wrap about-grid">
    <div>
      <p class="eyebrow">{about_eyebrow}</p>
      <h2>{about_title}</h2>
      <p style="margin-top:16px">{about_1}</p>
      <p>{about_2}</p>
      <div class="stats">
{stats}
      </div>
    </div>
    <img src="{about_img}" alt="Ambiente de {name}" loading="lazy">
  </div>
</section>

<section id="cardapio">
  <div class="wrap">
    <div class="sec-head">
      <div>
        <p class="eyebrow">Cardápio</p>
        <h2>{menu_title}</h2>
        <p>{menu_note}</p>
      </div>
    </div>
    <div class="menu-grid">
{menu}
    </div>
  </div>
</section>

<section class="reviews" id="avaliacoes">
  <div class="wrap">
    <div class="sec-head">
      <div>
        <p class="eyebrow">Reputação</p>
        <h2>O que dizem os clientes</h2>
      </div>
    </div>
    <div class="rev-summary">
      <div><div class="rev-score">{rating}</div><div class="rev-stars">★★★★★</div></div>
      <div><p style="color:#f5efe6;font-family:var(--serif);font-size:22px;margin-bottom:4px">Nota no Google</p><p style="color:#c9c0b3;margin:0">{reviews} avaliações públicas do seu perfil</p></div>
    </div>
    <div class="rev-cta">
      <p><b style="color:#fff">Prévia:</b> esta área recebe 3 comentários reais do seu perfil no Google (com nome e nota), escolhidos por você. Não inventei nenhum depoimento — na entrega eu copio os reais e você aprova.</p>
    </div>
  </div>
</section>

<section id="visite">
  <div class="wrap">
    <div class="sec-head">
      <div>
        <p class="eyebrow">Venha nos visitar</p>
        <h2>Horários e endereço</h2>
      </div>
    </div>
    <div class="visit-grid">
      <div class="info-card">
        <h3>Horários</h3>
        <table class="hours">
{hours}
        </table>
        <p style="font-size:12px;color:var(--muted);margin:10px 0 0">{hours_note}</p>
        <p class="addr" style="margin-top:18px"><b>{addr1}</b><br>{addr2}</p>
        <a class="btn wa" style="margin-top:6px" href="{wa}" target="_blank" rel="noopener">{cta}</a>
      </div>
      <div class="map-cta">
        <div class="pin">📍</div>
        <h3 style="font-size:22px;margin-bottom:8px">Como chegar</h3>
        <p>{maps_note}</p>
        <a class="btn ghost small" href="https://www.google.com/maps/search/?api=1&query={maps_q}" target="_blank" rel="noopener">Abrir rota no Google Maps</a>
      </div>
    </div>
  </div>
</section>

<footer>
  <div class="wrap foot">
    <span><b>{name}</b> — {footer_line}</span>
    <span>{addr1} • {addr2}</span>
  </div>
</footer>

<a class="float" href="{wa}" target="_blank" rel="noopener" aria-label="{cta}">
  {wpp_icon}
  WhatsApp
</a>

</body>
</html>
""".format(
        desc=esc(desc),
        page_title=esc(page_title),
        css=css,
        extra=EXTRA_CSS,
        name=name,
        brand_short=esc(d["brand_short"]),
        brand_html=d["brand_html"],
        wa=wa,
        cta_short=esc(d["cta_short"]),
        cta=esc(d["cta"]),
        eyebrow=esc(d["eyebrow"]),
        h1=d["h1"],
        lead=esc(d["lead"]),
        chips=render_chips(d),
        hero_img=d["hero_img"],
        rating=esc(d["rating"]),
        reviews=esc(d["reviews"]),
        highlights_title=esc(d["highlights_title"]),
        highlights=render_highlights(d),
        about_eyebrow=esc(d["about_eyebrow"]),
        about_title=d["about_title"],
        about_1=d["about_1"],
        about_2=d["about_2"],
        stats=render_stats(d),
        about_img=d["about_img"],
        menu_title=esc(d["menu_title"]),
        menu_note=esc(d["menu_note"]),
        menu=render_menu(d),
        hours=render_hours(d),
        hours_note=esc(d["hours_note"]),
        addr1=esc(d["addr1"]),
        addr2=esc(d["addr2"]),
        maps_note=esc(d["maps_note"]),
        maps_q=maps_q,
        footer_line=esc(d["footer_line"]),
        wpp_icon=WPP_ICON,
    )


def main():
    css = extract_css()
    leads = []
    for fn in sorted(os.listdir(LEADS_DIR)):
        if fn.endswith(".json"):
            leads.append(json.load(io.open(os.path.join(LEADS_DIR, fn), encoding="utf-8")))
    wanted = set(a.lower() for a in sys.argv[1:])
    made = []
    for d in leads:
        if wanted and d["slug"].lower() not in wanted:
            continue
        out = os.path.join(BASE, "previa-%s.html" % d["slug"])
        io.open(out, "w", encoding="utf-8", newline="\n").write(build(d, css))
        made.append(os.path.basename(out))
    print("Geradas:", ", ".join(made) if made else "(nenhuma)")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
