"""Donnees d'exemple pour le mode demo (hors-ligne, sans Internet)."""
from .model import TeamForm
from .pipeline import analyse_match

# (buts marques, buts encaisses) sur les derniers matchs, du plus recent au plus ancien.
_FIXTURES = [
    ("Premier League", "20:00",
     TeamForm("Manchester City", [(3, 0), (2, 1), (4, 1), (2, 0), (1, 1), (3, 1)]),
     TeamForm("Sheffield Utd", [(0, 2), (1, 3), (0, 1), (1, 2), (0, 2), (2, 2)])),
    ("LaLiga", "21:00",
     TeamForm("Real Madrid", [(2, 0), (3, 1), (1, 0), (2, 1), (4, 0), (1, 1)]),
     TeamForm("Getafe", [(0, 0), (1, 1), (0, 1), (1, 0), (0, 2), (1, 1)])),
    ("Serie A", "18:30",
     TeamForm("Inter", [(2, 1), (1, 0), (3, 1), (2, 0), (1, 1), (2, 1)]),
     TeamForm("Empoli", [(0, 1), (1, 2), (0, 0), (1, 1), (0, 2), (1, 1)])),
    ("Bundesliga", "15:30",
     TeamForm("Bayern Munich", [(4, 1), (3, 0), (2, 2), (5, 1), (2, 1), (3, 2)]),
     TeamForm("Bochum", [(1, 3), (0, 2), (2, 2), (1, 1), (0, 3), (1, 2)])),
    ("Ligue 1", "17:00",
     TeamForm("PSG", [(3, 1), (2, 0), (2, 1), (4, 0), (1, 1), (3, 0)]),
     TeamForm("Le Havre", [(1, 1), (0, 2), (1, 1), (0, 1), (1, 2), (0, 0)])),
    ("Eredivisie", "14:30",
     TeamForm("PSV", [(4, 0), (3, 1), (2, 1), (5, 0), (3, 2), (2, 0)]),
     TeamForm("Heracles", [(1, 2), (2, 3), (0, 2), (1, 1), (2, 2), (1, 3)])),
    ("Premier League", "16:00",
     TeamForm("Brighton", [(1, 1), (2, 2), (1, 0), (0, 1), (2, 1), (1, 2)]),
     TeamForm("Brentford", [(2, 2), (1, 1), (0, 2), (2, 1), (1, 1), (3, 2)])),
]


def demo_analyses():
    out = []
    for league, ko, home, away in _FIXTURES:
        out.append(analyse_match(home, away, league=league, kickoff=ko))
    return out
