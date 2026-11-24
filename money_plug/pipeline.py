"""
Construction des combines a partir des probabilites du modele.

Regle d'honnetete centrale : la "cote equitable" d'un pari = 1 / probabilite.
Un combine a cote ~2.5 a donc une probabilite estimee de ~40%. On ne maquille
jamais ce chiffre. On range les combines dans la fourchette de cote demandee
(par defaut 2.0 - 3.0) et on affiche la vraie proba estimee.
"""
from __future__ import annotations
from dataclasses import dataclass
from itertools import combinations
from typing import List, Dict, Tuple

from .model import TeamForm, market_probabilities

# Marches "serieux" (vrai signal statistique). Les marches in-play exotiques
# (corner dans les 5 premieres minutes, etc.) sont VOLONTAIREMENT exclus :
# un modele honnete ne peut pas les estimer de maniere fiable.
LEG_MIN_PROB = 0.50   # on evite les paris trop incertains
LEG_MAX_PROB = 0.88   # on evite les paris quasi certains (cote ridicule)


@dataclass
class Leg:
    match: str
    league: str
    market: str
    prob: float
    kickoff: str = ""

    @property
    def fair_odds(self) -> float:
        return 1.0 / self.prob if self.prob > 0 else 999.0


@dataclass
class Combo:
    legs: List[Leg]

    @property
    def prob(self) -> float:
        p = 1.0
        for l in self.legs:
            p *= l.prob
        return p

    @property
    def fair_odds(self) -> float:
        return 1.0 / self.prob if self.prob > 0 else 999.0


@dataclass
class MatchAnalysis:
    match: str
    league: str
    kickoff: str
    lam_home: float
    lam_away: float
    probs: Dict[str, float]


def analyse_match(home: TeamForm, away: TeamForm, league: str = "",
                  kickoff: str = "") -> MatchAnalysis:
    probs, (lh, la) = market_probabilities(home, away)
    return MatchAnalysis(
        match=f"{home.name} - {away.name}", league=league, kickoff=kickoff,
        lam_home=lh, lam_away=la, probs=probs,
    )


def legs_from_analyses(analyses: List[MatchAnalysis]) -> List[Leg]:
    legs: List[Leg] = []
    for a in analyses:
        for market, p in a.probs.items():
            if LEG_MIN_PROB <= p <= LEG_MAX_PROB:
                legs.append(Leg(match=a.match, league=a.league, market=market,
                                prob=p, kickoff=a.kickoff))
    # du plus probable au moins probable
    legs.sort(key=lambda l: l.prob, reverse=True)
    return legs


def build_combos(analyses: List[MatchAnalysis], n_combos: int = 3,
                 max_legs: int = 3, odds_min: float = 2.0,
                 odds_max: float = 3.0) -> List[Combo]:
    """Assemble jusqu'a n_combos combines de <= max_legs events, chacun avec
    une cote equitable dans [odds_min, odds_max]. Les events d'un meme combine
    viennent de matchs DIFFERENTS (independance => on peut multiplier les
    probas). On classe par probabilite estimee decroissante (les plus surs
    d'abord, a l'interieur de la fourchette de cote)."""
    legs = legs_from_analyses(analyses)

    candidates: List[Combo] = []
    for size in range(1, max_legs + 1):
        for subset in combinations(legs, size):
            matches = {l.match for l in subset}
            if len(matches) != size:           # un seul pari par match
                continue
            combo = Combo(list(subset))
            if odds_min <= combo.fair_odds <= odds_max:
                candidates.append(combo)

    # tri : proba estimee decroissante
    candidates.sort(key=lambda c: c.prob, reverse=True)

    # selection gloutonne en privilegiant la diversite (peu de matchs partages)
    chosen: List[Combo] = []
    used_matches: set[str] = set()
    for c in candidates:
        cm = {l.match for l in c.legs}
        if chosen and len(cm & used_matches) > 0:
            continue  # on prefere des combines sans match commun
        chosen.append(c)
        used_matches |= cm
        if len(chosen) >= n_combos:
            break
    # si pas assez de combines "disjoints", on complete en autorisant le partage
    if len(chosen) < n_combos:
        seen = {tuple(sorted(l.market + l.match for l in c.legs)) for c in chosen}
        for c in candidates:
            key = tuple(sorted(l.market + l.match for l in c.legs))
            if key in seen:
                continue
            chosen.append(c)
            seen.add(key)
            if len(chosen) >= n_combos:
                break
    return chosen[:n_combos]
