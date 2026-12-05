"""
Source de donnees : OpenLigaDB (https://www.openligadb.de).

API publique, OUVERTE, SANS CLE et sans protection anti-robot : on a le droit
de l'interroger librement. Un seul appel par championnat ramene toute la
saison (matchs joues + a venir), donc on calcule la forme des equipes et les
matchs du jour hors-ligne, sans spammer le serveur.

Couverture : championnats allemands (Bundesliga = bl1, 2. Bundesliga = bl2).
Pour plus de championnats, voir football_data.py (API football-data.org, cle
gratuite).
"""
from __future__ import annotations
import time
from datetime import datetime, date as _date
from typing import List, Dict, Optional

import requests

from .model import TeamForm
from .pipeline import MatchAnalysis, analyse_match

BASE = "https://api.openligadb.de"
# (code OpenLigaDB, nom lisible)
LEAGUES = [("bl1", "Bundesliga"), ("bl2", "2. Bundesliga")]
HEADERS = {"Accept": "application/json", "User-Agent": "MoneyPlug/1.0"}


def _season_for(d: _date) -> int:
    """Saison OpenLigaDB = annee de debut (aout -> juin). Nov 2026 -> 2026."""
    return d.year if d.month >= 7 else d.year - 1


def _get(url: str, retries: int = 2) -> Optional[list]:
    for attempt in range(retries + 1):
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
            if r.status_code == 200:
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(1.0 * (attempt + 1))
    return None


def _final_score(match: dict):
    """Renvoie (butsTeam1, butsTeam2) du resultat final, ou None."""
    results = match.get("matchResults") or []
    # resultTypeID 2 = "Endergebnis" (score final) chez OpenLigaDB
    for r in results:
        if r.get("resultTypeID") == 2:
            return r.get("pointsTeam1"), r.get("pointsTeam2")
    if results:  # sinon, dernier resultat connu
        r = results[-1]
        return r.get("pointsTeam1"), r.get("pointsTeam2")
    # dernier recours : compter les buts
    goals = match.get("goals") or []
    if goals:
        g = goals[-1]
        return g.get("scoreTeam1"), g.get("scoreTeam2")
    return None, None


def _match_date(match: dict) -> Optional[_date]:
    s = match.get("matchDateTimeUTC") or match.get("matchDateTime")
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def collect_analyses(day: str, max_matches: int = 20,
                     form_n: int = 8) -> List[MatchAnalysis]:
    """Matchs programmes a la date `day` dans les championnats suivis, avec la
    forme recente de chaque equipe, prets pour les combines."""
    target = _date.fromisoformat(day)
    season = _season_for(target)

    all_matches: List[dict] = []
    for code, _name in LEAGUES:
        data = _get(f"{BASE}/getmatchdata/{code}/{season}")
        if data:
            for m in data:
                m["_league"] = _name
            all_matches.extend(data)

    if not all_matches:
        return []

    # Forme : pour chaque equipe, ses derniers matchs finis (recents -> anciens).
    finished = [m for m in all_matches if m.get("matchIsFinished")]
    finished.sort(key=lambda m: m.get("matchDateTimeUTC") or "", reverse=True)

    form: Dict[int, List] = {}
    names: Dict[int, str] = {}
    corners_f: Dict[int, list] = {}
    for m in finished:
        t1 = m.get("team1", {}); t2 = m.get("team2", {})
        id1, id2 = t1.get("teamId"), t2.get("teamId")
        names[id1] = t1.get("teamName", "?"); names[id2] = t2.get("teamName", "?")
        g1, g2 = _final_score(m)
        if g1 is None or g2 is None:
            continue
        form.setdefault(id1, [])
        form.setdefault(id2, [])
        if len(form[id1]) < form_n:
            form[id1].append((g1, g2))     # (marques, encaisses) team1
        if len(form[id2]) < form_n:
            form[id2].append((g2, g1))     # team2

    # Matchs du jour (a venir, a la date demandee).
    upcoming = [m for m in all_matches
                if not m.get("matchIsFinished") and _match_date(m) is not None]
    todays = [m for m in upcoming if _match_date(m) == target]
    if not todays:
        # Repli : la prochaine journee qui a des matchs (>= date demandee).
        future_dates = sorted({_match_date(m) for m in upcoming if _match_date(m) >= target})
        if future_dates:
            nextd = future_dates[0]
            todays = [m for m in upcoming if _match_date(m) == nextd]
            print(f"  (Pas de match le {target}. Prochaine journee : {nextd})")
    todays.sort(key=lambda m: m.get("matchDateTimeUTC") or "")

    analyses: List[MatchAnalysis] = []
    for m in todays[:max_matches]:
        t1 = m.get("team1", {}); t2 = m.get("team2", {})
        id1, id2 = t1.get("teamId"), t2.get("teamId")
        hf = TeamForm(t1.get("teamName", "Dom"), form.get(id1, []))
        af = TeamForm(t2.get("teamName", "Ext"), form.get(id2, []))
        if len(hf.results) < 3 or len(af.results) < 3:
            continue
        ko = ""
        d = m.get("matchDateTimeUTC")
        if d:
            try:
                ko = datetime.fromisoformat(d.replace("Z", "+00:00")).strftime("%H:%M")
            except ValueError:
                pass
        analyses.append(analyse_match(hf, af, league=m.get("_league", ""), kickoff=ko))
    return analyses
