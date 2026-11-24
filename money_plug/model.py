"""
Money Plug - moteur d'analyse statistique (modele de Poisson).

Principe honnete : on estime la force offensive/defensive de chaque equipe a
partir de ses derniers matchs, on en deduit le nombre de buts attendu de part
et d'autre, puis on calcule des PROBABILITES pour chaque marche. Aucune
promesse de certitude : une proba de 0.55 veut dire 55%, pas "sur".

Aucune dependance externe, aucune IA : juste des maths (Poisson).
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import List, Dict, Tuple

# Priors de ligue (moyennes typiques du football europeen).
LEAGUE_HOME_GOALS = 1.45   # buts moyens de l'equipe a domicile
LEAGUE_AWAY_GOALS = 1.15   # buts moyens de l'equipe a l'exterieur
MAX_GOALS = 8              # on plafonne les scorelines calcules a 8-8


def poisson_pmf(k: int, lam: float) -> float:
    """Probabilite d'observer exactement k evenements pour une moyenne lam."""
    if lam <= 0:
        return 1.0 if k == 0 else 0.0
    return math.exp(-lam) * (lam ** k) / math.factorial(k)


@dataclass
class TeamForm:
    """Forme recente d'une equipe : liste de (buts_marques, buts_encaisses)."""
    name: str
    results: List[Tuple[int, int]] = field(default_factory=list)  # recents -> anciens
    # moyennes de corners marques/concedes si disponibles (sinon None)
    corners_for: float | None = None
    corners_against: float | None = None

    def _weighted_avgs(self) -> Tuple[float, float, int]:
        """Moyenne ponderee (les matchs recents comptent plus) des buts
        marques et encaisses, + nombre de matchs."""
        if not self.results:
            return LEAGUE_HOME_GOALS, LEAGUE_AWAY_GOALS, 0
        scored = conceded = wsum = 0.0
        for i, (gf, ga) in enumerate(self.results):
            w = 0.85 ** i          # le plus recent (i=0) pese 1, puis decroit
            scored += w * gf
            conceded += w * ga
            wsum += w
        return scored / wsum, conceded / wsum, len(self.results)


def _shrink(team_avg: float, prior: float, n_matches: int, strength: float = 5.0) -> float:
    """Rapproche la moyenne de l'equipe du prior de ligue quand on a peu de
    matchs. Evite la surconfiance sur un petit echantillon (ex : 2 matchs)."""
    w = n_matches / (n_matches + strength)
    return w * team_avg + (1 - w) * prior


def expected_goals(home: TeamForm, away: TeamForm) -> Tuple[float, float]:
    """Nombre de buts attendu pour l'equipe a domicile et a l'exterieur."""
    h_scored, h_conceded, h_n = home._weighted_avgs()
    a_scored, a_conceded, a_n = away._weighted_avgs()

    # On lisse vers les priors selon la taille d'echantillon.
    h_att = _shrink(h_scored, LEAGUE_HOME_GOALS, h_n)
    h_def = _shrink(h_conceded, LEAGUE_AWAY_GOALS, h_n)
    a_att = _shrink(a_scored, LEAGUE_AWAY_GOALS, a_n)
    a_def = _shrink(a_conceded, LEAGUE_HOME_GOALS, a_n)

    # Attendu = (attaque de l'un + defense de l'autre) / 2, recentre sur le prior.
    lam_home = (h_att / LEAGUE_HOME_GOALS) * (a_def / LEAGUE_HOME_GOALS) * LEAGUE_HOME_GOALS
    lam_away = (a_att / LEAGUE_AWAY_GOALS) * (h_def / LEAGUE_AWAY_GOALS) * LEAGUE_AWAY_GOALS
    # Bornes raisonnables pour eviter les valeurs absurdes.
    lam_home = min(max(lam_home, 0.2), 4.5)
    lam_away = min(max(lam_away, 0.2), 4.0)
    return lam_home, lam_away


def score_matrix(lam_home: float, lam_away: float) -> List[List[float]]:
    """Matrice des probabilites P(score = i-j)."""
    hp = [poisson_pmf(i, lam_home) for i in range(MAX_GOALS + 1)]
    ap = [poisson_pmf(j, lam_away) for j in range(MAX_GOALS + 1)]
    return [[hp[i] * ap[j] for j in range(MAX_GOALS + 1)] for i in range(MAX_GOALS + 1)]


def market_probabilities(home: TeamForm, away: TeamForm) -> Dict[str, float]:
    """Calcule les probabilites de tous les marches modelisables d'un match."""
    lam_h, lam_a = expected_goals(home, away)
    m = score_matrix(lam_h, lam_a)
    n = len(m)

    p_home = sum(m[i][j] for i in range(n) for j in range(n) if i > j)
    p_draw = sum(m[i][i] for i in range(n))
    p_away = sum(m[i][j] for i in range(n) for j in range(n) if i < j)

    p_over25 = sum(m[i][j] for i in range(n) for j in range(n) if i + j >= 3)
    p_over15 = sum(m[i][j] for i in range(n) for j in range(n) if i + j >= 2)
    p_over35 = sum(m[i][j] for i in range(n) for j in range(n) if i + j >= 4)
    p_btts = sum(m[i][j] for i in range(1, n) for j in range(1, n))

    probs = {
        "1 (domicile gagne)": p_home,
        "N (match nul)": p_draw,
        "2 (exterieur gagne)": p_away,
        "1X (domicile ou nul)": p_home + p_draw,
        "X2 (exterieur ou nul)": p_away + p_draw,
        "12 (pas de nul)": p_home + p_away,
        "Plus de 1.5 buts": p_over15,
        "Moins de 1.5 buts": 1 - p_over15,
        "Plus de 2.5 buts": p_over25,
        "Moins de 2.5 buts": 1 - p_over25,
        "Plus de 3.5 buts": p_over35,
        "Les deux equipes marquent (BTTS oui)": p_btts,
        "Une equipe ne marque pas (BTTS non)": 1 - p_btts,
    }

    # Corners : uniquement si on a des donnees reelles. Sinon, on NE DEVINE PAS.
    if (home.corners_for is not None and away.corners_against is not None
            and away.corners_for is not None and home.corners_against is not None):
        lam_corners = ((home.corners_for + away.corners_against) / 2
                       + (away.corners_for + home.corners_against) / 2)
        p_over_85 = 1 - sum(poisson_pmf(k, lam_corners) for k in range(0, 9))
        p_over_95 = 1 - sum(poisson_pmf(k, lam_corners) for k in range(0, 10))
        probs["Plus de 8.5 corners"] = p_over_85
        probs["Plus de 9.5 corners"] = p_over_95

    return probs, (lam_h, lam_a)
