# 💸 Money Plug

Analyse statistique de paris sportifs. Récupère les matchs du jour sur
**Sofascore**, analyse la forme des équipes, et propose **3 combinés** d'au plus
3 événements, avec une cote estimée entre ~2 et 3.

Le moteur est un **modèle de Poisson** (pur calcul statistique) — **aucune
dépendance à l'API Claude ni à aucune IA**. Tu peux le lancer même sans
abonnement Claude, hors ligne pour la démo.

---

## ⚠️ À lire d'abord (c'est important)

Money Plug te donne des **probabilités estimées honnêtes**, pas des certitudes.

- Une cote de **2.5 = environ 40 % de chances**. Une cote de **2.0 = 50 %**.
  Un combiné « sûr à 80 % » avec une cote de 2–3 **n'existe pas** : ce serait
  une contradiction mathématique.
- Sur la durée, les paris sont **perdants par construction** : le bookmaker
  intègre une marge dans chaque cote. Aucun modèle ne change ça.
- Les marchés exotiques (corner dans les 5 premières minutes, etc.) sont
  **volontairement exclus** : ils ne sont pas modélisables de façon fiable, et
  les afficher comme « sûrs » serait malhonnête.
- **Ne parie jamais de l'argent dont tu as besoin.** Ceci est une analyse, un
  outil d'aide à la décision — pas un conseil financier ni une machine à cash.

Le but de cet outil est de te montrer la **vraie** probabilité derrière chaque
pari, pour que tu décides en connaissance de cause (ou que tu décides de ne pas
parier).

---

## Installation

Il te faut **Python 3.10+**. Ensuite, dans un terminal, dans ce dossier :

```bash
pip install -r requirements.txt
```

## Utilisation

```bash
# Mode démo (hors-ligne, données d'exemple) — pour voir tout de suite :
python -m money_plug.main --demo

# Les vrais matchs du jour (données Sofascore, nécessite Internet) :
python -m money_plug.main

# Une date précise :
python -m money_plug.main --date 2026-11-25

# Régler la fourchette de cote ou le nombre de combinés :
python -m money_plug.main --odds-min 2 --odds-max 3 --combos 3 --max-legs 3
```

Chaque exécution affiche les combinés dans le terminal **et** génère un
**rapport HTML** (`money_plug_coupon.html`) à ouvrir dans ton navigateur.

## Lancer tous les jours automatiquement

### Windows (Planificateur de tâches)
Double-clique sur `run_windows.bat` pour tester. Pour l'automatiser :
Planificateur de tâches → Créer une tâche → Déclencheur quotidien (ex. 10h) →
Action : démarrer un programme → `run_windows.bat`.

### Linux / Mac (cron)
```
0 10 * * *  cd /chemin/vers/moneyplug && python3 -m money_plug.main >> money_plug.log 2>&1
```

---

## Comment ça marche (pour comprendre, et bidouiller)

```
money_plug/
├── model.py       Le modèle de Poisson : force attaque/défense -> buts attendus -> probabilités
├── pipeline.py    Transforme les probabilités en "paris" et assemble les combinés
├── sofascore.py   Récupère matchs du jour + forme des équipes sur Sofascore
├── report.py      Affichage console + rapport HTML
├── sample_data.py Données d'exemple pour le mode démo
└── main.py        Point d'entrée (ligne de commande)
```

1. Pour chaque équipe, on regarde ses derniers matchs et on estime sa force
   offensive et défensive (en lissant vers la moyenne quand il y a peu de
   données, pour éviter la surconfiance).
2. On en déduit le **nombre de buts attendu** de chaque côté, puis la
   probabilité de chaque score, et donc de chaque marché (1X2, over/under,
   BTTS, double chance, corners si données dispo).
3. On garde les paris ni trop incertains ni quasi certains, et on assemble des
   combinés dont la **cote équitable** (= 1 / probabilité) tombe dans ta
   fourchette. On affiche la **vraie** proba estimée du combiné.

### Envie d'aller plus loin ?
- Brancher les **vraies cotes 1xbet** permettrait de calculer la *valeur* (EV) :
  parier seulement quand la cote du bookmaker dépasse la cote équitable du
  modèle. C'est la seule façon rationnelle de parier. Le code est prêt à
  recevoir ces cotes (il manque juste la source, qui demande l'accès aux cotes).
- Ajouter l'historique des confrontations directes, les blessures, la fatigue.

---

*Money Plug v1.0 — un outil honnête. La meilleure analyse du monde ne rend pas
un pari « sûr ». Joue pour le plaisir, avec de l'argent que tu peux perdre, ou
ne joue pas.*
