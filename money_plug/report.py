"""Rendu des resultats : console + rapport HTML facon 'coupon'."""
from __future__ import annotations
import html
from typing import List
from datetime import datetime

from .pipeline import Combo, MatchAnalysis


def confidence_label(prob: float) -> str:
    if prob >= 0.50:
        return "correcte"
    if prob >= 0.42:
        return "moyenne"
    return "faible (pari risque)"


def print_console(date: str, combos: List[Combo], n_matches: int) -> None:
    print("=" * 62)
    print(f"  MONEY PLUG  -  {date}")
    print(f"  {n_matches} matchs analyses  |  {len(combos)} combines proposes")
    print("=" * 62)
    print("RAPPEL HONNETE : une cote de 2.5 = ~40% de chances, pas 'sur'.")
    print("Aucun combine ci-dessous n'est garanti. Ne parie jamais de l'argent")
    print("dont tu as besoin. Ceci est une analyse, pas un conseil financier.\n")
    if not combos:
        print("Aucun combine dans la fourchette de cote demandee aujourd'hui.")
        print("(Peu de matchs fiables, ou donnees insuffisantes.)")
        return
    for i, c in enumerate(combos, 1):
        print(f"--- COMBINE {i}  |  cote estimee {c.fair_odds:.2f}  "
              f"|  proba estimee {c.prob*100:.0f}%  ({confidence_label(c.prob)})")
        for l in c.legs:
            print(f"    - {l.match}  [{l.league}]  {l.kickoff}")
            print(f"        -> {l.market}   (proba {l.prob*100:.0f}%, "
                  f"cote equitable {l.fair_odds:.2f})")
        print()


def render_html(date: str, combos: List[Combo], analyses: List[MatchAnalysis]) -> str:
    def esc(s): return html.escape(str(s))
    cards = []
    for i, c in enumerate(combos, 1):
        legs_html = "".join(
            f'<div class="leg"><div class="lh"><span class="mt">{esc(l.match)}</span>'
            f'<span class="lg">{esc(l.league)} · {esc(l.kickoff)}</span></div>'
            f'<div class="pick">{esc(l.market)}</div>'
            f'<div class="lp">proba {l.prob*100:.0f}% · cote équitable {l.fair_odds:.2f}</div></div>'
            for l in c.legs)
        cards.append(
            f'<div class="combo"><div class="ch"><h3>Combiné {i}</h3>'
            f'<div class="odds"><span>{c.fair_odds:.2f}</span><small>cote estimée</small></div></div>'
            f'<div class="prob">Probabilité estimée du combiné : '
            f'<b>{c.prob*100:.0f}%</b> <span class="conf">({confidence_label(c.prob)})</span></div>'
            f'{legs_html}</div>')
    if not combos:
        cards.append('<div class="combo"><p>Aucun combiné dans la fourchette '
                     'de cote demandée aujourd\'hui. Peu de matchs fiables ou '
                     'données insuffisantes — mieux vaut s\'abstenir.</p></div>')

    rows = "".join(
        f'<tr><td>{esc(a.match)}</td><td>{esc(a.league)}</td>'
        f'<td>{a.lam_home:.2f} - {a.lam_away:.2f}</td>'
        f'<td>{a.probs.get("1 (domicile gagne)",0)*100:.0f}% / '
        f'{a.probs.get("N (match nul)",0)*100:.0f}% / '
        f'{a.probs.get("2 (exterieur gagne)",0)*100:.0f}%</td>'
        f'<td>{a.probs.get("Plus de 2.5 buts",0)*100:.0f}%</td></tr>'
        for a in analyses)

    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Money Plug — {esc(date)}</title>
<style>
:root{{--bg:#0c1118;--card:#151d2b;--line:#263349;--txt:#e6ecf5;--mut:#8da2c0;--acc:#28c76f;--warn:#ffb020;--bad:#ff5a65}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--txt);font-family:system-ui,Segoe UI,sans-serif;line-height:1.5}}
.wrap{{max-width:900px;margin:0 auto;padding:22px}}
h1{{font-size:1.7rem;margin:.2em 0}}.sub{{color:var(--mut);font-size:.9rem}}
.banner{{background:rgba(255,176,32,.1);border:1px solid var(--warn);border-radius:10px;padding:12px 16px;margin:16px 0;font-size:.92rem}}
.banner b{{color:var(--warn)}}
.grid{{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));margin-top:10px}}
.combo{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px}}
.ch{{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--line);padding-bottom:8px;margin-bottom:8px}}
.ch h3{{margin:0;color:var(--acc)}}
.odds{{text-align:right}}.odds span{{font-size:1.5rem;font-weight:700;font-variant-numeric:tabular-nums}}.odds small{{display:block;color:var(--mut);font-size:.7rem}}
.prob{{font-size:.92rem;margin-bottom:10px}}.conf{{color:var(--mut)}}
.leg{{border-top:1px dashed var(--line);padding:8px 0}}
.lh{{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}}.mt{{font-weight:600}}.lg{{color:var(--mut);font-size:.8rem}}
.pick{{color:var(--acc);font-weight:600;margin:2px 0}}.lp{{color:var(--mut);font-size:.8rem}}
table{{width:100%;border-collapse:collapse;margin-top:10px;font-size:.85rem}}
th,td{{border:1px solid var(--line);padding:6px 9px;text-align:left}}th{{background:#101826;color:var(--mut)}}
h2{{margin-top:28px;font-size:1.2rem}}.foot{{color:var(--mut);font-size:.8rem;margin-top:24px}}
details{{margin-top:8px}}summary{{cursor:pointer;color:var(--mut)}}
</style></head><body><div class="wrap">
<h1>💸 Money Plug</h1>
<div class="sub">Analyse du {esc(date)} · modèle statistique (Poisson) · aucune IA, aucune promesse de gain</div>
<div class="banner"><b>À lire avant de parier.</b> Une cote de 2.5 signifie « ~40% de chances », pas « sûr ».
Aucun combiné ici n'est garanti, et sur la durée les paris sont perdants par construction (marge du bookmaker).
Ceci est une <b>analyse</b>, pas un conseil financier. Ne mise jamais de l'argent dont tu as besoin.</div>
<h2>Les combinés du jour</h2>
<div class="grid">{''.join(cards)}</div>
<h2>Détail des matchs analysés</h2>
<p class="sub">Buts attendus (modèle) et probabilités clés par match.</p>
<details open><summary>Voir le tableau d'analyse</summary>
<table><tr><th>Match</th><th>Ligue</th><th>Buts attendus (dom-ext)</th><th>1 / N / 2</th><th>+2.5 buts</th></tr>
{rows}</table></details>
<div class="foot">Généré par Money Plug. Les marchés in-play exotiques (corner dans les 5 premières minutes, etc.)
sont volontairement exclus : ils ne sont pas modélisables de façon fiable, et les afficher comme « sûrs » serait malhonnête.</div>
</div></body></html>"""
