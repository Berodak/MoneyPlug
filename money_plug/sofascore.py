"""
Recuperation des donnees depuis l'API publique de Sofascore.

NOTE : Sofascore n'a pas d'API officielle documentee ; on utilise ses
endpoints JSON publics (ceux que le site lui-meme appelle). Ils peuvent
changer ou limiter le debit. A lancer sur TA machine (qui a Internet).
Sois raisonnable sur la frequence (le script met des pauses).
"""
from __future__ import annotations
import time
from typing import List, Dict, Optional

import requests

from .model import TeamForm
from .pipeline import MatchAnalysis, analyse_match

BASE = "https://api.sofascore.com/api/v1"
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/122.0 Safari/537.36"),
    "Accept": "application/json",
    "Referer": "https://www.sofascore.com/",
}

# Mots-cles de ligues jugees fiables (plus de donnees, modele plus pertinent).
TRUSTED_LEAGUES = [
    "premier league", "laliga", "la liga", "serie a", "bundesliga", "ligue 1",
    "eredivisie", "primeira liga", "champions league", "europa league",
    "championship", "liga portugal", "super lig", "pro league", "jupiler",
]


def _get(session: requests.Session, url: str, retries: int = 2) -> Optional[dict]:
    for attempt in range(retries + 1):
        try:
            r = session.get(url, headers=HEADERS, timeout=15)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                return None
        except requests.RequestException:
            pass
        time.sleep(1.2 * (attempt + 1))
    return None


def scheduled_football(session: requests.Session, date: str) -> List[dict]:
    """Tous les matchs de foot programmes a une date (YYYY-MM-DD)."""
    data = _get(session, f"{BASE}/sport/football/scheduled-events/{date}")
    if not data:
        return []
    return data.get("events", [])


def team_form(session: requests.Session, team_id: int, team_name: str,
              n: int = 8) -> TeamForm:
    """Construit la forme d'une equipe a partir de ses derniers matchs finis."""
    data = _get(session, f"{BASE}/team/{team_id}/events/last/0")
    results = []
    if data:
        events = data.get("events", [])
        # events: anciens -> recents ; on renverse pour avoir recents d'abord
        for ev in reversed(events):
            if ev.get("status", {}).get("type") != "finished":
                continue
            hs = ev.get("homeScore", {}).get("current")
            as_ = ev.get("awayScore", {}).get("current")
            if hs is None or as_ is None:
                continue
            if ev.get("homeTeam", {}).get("id") == team_id:
                results.append((hs, as_))       # (marques, encaisses) a domicile
            else:
                results.append((as_, hs))       # a l'exterieur
            if len(results) >= n:
                break
    return TeamForm(name=team_name, results=results)


def collect_analyses(date: str, max_matches: int = 25,
                     only_trusted: bool = True,
                     pause: float = 0.4) -> List[MatchAnalysis]:
    """Recupere les matchs du jour, calcule la forme des equipes et analyse
    chaque match. Renvoie une liste d'analyses pretes pour les combines."""
    session = requests.Session()
    events = scheduled_football(session, date)
    analyses: List[MatchAnalysis] = []
    done = 0
    for ev in events:
        if done >= max_matches:
            break
        tour = (ev.get("tournament", {}).get("name") or "").strip()
        league_l = tour.lower()
        if only_trusted and not any(k in league_l for k in TRUSTED_LEAGUES):
            continue
        if ev.get("status", {}).get("type") not in ("notstarted", "inprogress"):
            continue
        home = ev.get("homeTeam", {})
        away = ev.get("awayTeam", {})
        hid, aid = home.get("id"), away.get("id")
        if not hid or not aid:
            continue
        hf = team_form(session, hid, home.get("name", "Dom"))
        time.sleep(pause)
        af = team_form(session, aid, away.get("name", "Ext"))
        time.sleep(pause)
        # il faut un minimum de donnees pour que le modele ait un sens
        if len(hf.results) < 3 or len(af.results) < 3:
            continue
        ko = ""
        ts = ev.get("startTimestamp")
        if ts:
            ko = time.strftime("%H:%M", time.localtime(ts))
        analyses.append(analyse_match(hf, af, league=tour, kickoff=ko))
        done += 1
    return analyses
