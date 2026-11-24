"""
Money Plug — point d'entree.

Usage :
    python -m money_plug.main                 # aujourd'hui, donnees Sofascore
    python -m money_plug.main --date 2026-11-25
    python -m money_plug.main --demo          # mode hors-ligne (donnees d'exemple)
    python -m money_plug.main --out coupon.html
"""
from __future__ import annotations
import argparse
import sys
from datetime import date as _date

from .pipeline import build_combos
from .report import print_console, render_html


def run(day: str, demo: bool, out: str, n_combos: int, max_legs: int,
        odds_min: float, odds_max: float, max_matches: int) -> int:
    if demo:
        from .sample_data import demo_analyses
        analyses = demo_analyses()
        source = "DEMO (donnees d'exemple)"
    else:
        try:
            from .sofascore import collect_analyses
        except ImportError:
            print("Le module requests est requis pour le mode live : "
                  "pip install requests")
            return 2
        print(f"Recuperation des matchs du {day} sur Sofascore...")
        analyses = collect_analyses(day, max_matches=max_matches)
        source = "Sofascore (live)"
        if not analyses:
            print("Aucune donnee recuperee. Causes possibles : pas de match "
                  "fiable aujourd'hui, Sofascore injoignable, ou limite de debit.")
            print("Essaie --demo pour voir le fonctionnement hors-ligne.")
            return 1

    combos = build_combos(analyses, n_combos=n_combos, max_legs=max_legs,
                          odds_min=odds_min, odds_max=odds_max)
    print(f"\nSource : {source}")
    print_console(day, combos, len(analyses))

    html = render_html(day, combos, analyses)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nRapport HTML ecrit : {out}  (ouvre-le dans ton navigateur)")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Money Plug - analyse de paris (honnete).")
    p.add_argument("--date", default=_date.today().isoformat(),
                   help="Date YYYY-MM-DD (defaut: aujourd'hui)")
    p.add_argument("--demo", action="store_true", help="Mode hors-ligne (exemple)")
    p.add_argument("--out", default="money_plug_coupon.html", help="Fichier HTML de sortie")
    p.add_argument("--combos", type=int, default=3, help="Nombre de combines (defaut 3)")
    p.add_argument("--max-legs", type=int, default=3, help="Events max par combine (defaut 3)")
    p.add_argument("--odds-min", type=float, default=2.0, help="Cote min du combine")
    p.add_argument("--odds-max", type=float, default=3.0, help="Cote max du combine")
    p.add_argument("--max-matches", type=int, default=25, help="Matchs max a analyser")
    a = p.parse_args(argv)
    return run(a.date, a.demo, a.out, a.combos, a.max_legs,
               a.odds_min, a.odds_max, a.max_matches)


if __name__ == "__main__":
    sys.exit(main())
