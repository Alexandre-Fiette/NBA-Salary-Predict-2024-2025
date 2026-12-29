# 🏀 NBA Moneyball : quels joueurs sont payés à leur juste prix ?

[![Tests](https://github.com/Alexandre-Fiette/NBA-Salary-Predict-2024-2025/actions/workflows/tests.yml/badge.svg)](https://github.com/Alexandre-Fiette/NBA-Salary-Predict-2024-2025/actions/workflows/tests.yml)

Cette application compare le salaire des joueurs NBA à celui que leurs statistiques, en attaque et en défense, laissent attendre, et explique chaque estimation. On y choisit la saison : six saisons passées pour vérifier le modèle, et 2026-27, en cours, pour prévoir. Un second modèle prévoit le prochain contrat de chaque joueur.

**[Ouvrir l'application](https://nba-salary-predict-2024-2025-dc3ehknomqkajgstbf3dyz.streamlit.app/)** (si elle est en veille, un clic suffit pour la réveiller)

![Accueil animé](docs/accueil.png)

![Salaire réel et salaire estimé](docs/marche.png)

## Ce que montre l'application

- **À la une** : les chiffres les plus frappants de la saison (prix d'un match, d'un point) sous un terrain en 3D, le jeu « Money Time » (60 secondes de questions sur les salaires, et un défi du jour), et la répartition des salaires en ballons.
- **Marché** : les joueurs les plus sous-payés et surpayés selon le modèle, avec des filtres par équipe, poste, âge et salaire. Un nom ou un point du graphique ouvre la fiche du joueur.
- **Joueurs** : salaire et valeur saison par saison, joueurs au profil proche, contribution de chaque statistique à l'estimation, profil face aux autres joueurs du poste. Un second joueur peut être ajouté pour une comparaison.
- **Équipes** : pour chaque équipe, la valeur estimée de ses contrats comparée à ce qu'elle les paie, avec sa marge d'erreur, puis le détail de l'effectif.
- **Contrats** : pour la saison en cours, le contrat que chaque joueur sans salaire connu peut obtenir. Pour une saison passée, ces prévisions face aux contrats vraiment signés.
- **Défense** : l'impact défensif de chaque joueur face à son salaire, et les meilleurs défenseurs par poste.
- **Atelier** : le meilleur cinq possible pour un budget, avec les joueurs imposés de ton choix, et un simulateur qui montre comment l'estimation change quand un joueur progresse.
- **Méthode** : le fonctionnement des modèles, leur erreur saison par saison, les liens vers les pages d'origine et le téléchargement des estimations.

![Prévision des prochains contrats](docs/contrats.png)

![Comparaison de deux joueurs](docs/comparaison.png)

![Meilleur cinq pour un budget](docs/atelier.png)

## Résultats

Chaque saison est estimée par un modèle qui n'a appris que sur les saisons précédentes, et jamais sur le joueur estimé.

| Saison | Contrats jugés | Écart moyen du modèle | Écart en prédisant le salaire moyen | R² |
| --- | --- | --- | --- | --- |
| 2020-21 | 332 | 3,7 M$ | 8,3 M$ | 0,73 |
| 2021-22 | 336 | 3,3 M$ | 8,5 M$ | 0,77 |
| 2022-23 | 331 | 3,5 M$ | 9,5 M$ | 0,79 |
| 2023-24 | 331 | 3,6 M$ | 10,1 M$ | 0,82 |
| 2024-25 | 322 | 4,1 M$ | 11,0 M$ | 0,81 |
| 2025-26 | 329 | 4,3 M$ | 11,9 M$ | 0,83 |
| 2026-27, au 28 décembre 2026 | 319 | 4,9 M$ | 12,8 M$ | 0,79 |

L'écart en dollars grandit avec le plafond salarial, passé de 109 à 165 M$ sur la période.

### Prévoir le prochain contrat

Un salaire en cours a souvent été négocié des années plus tôt. Un second modèle CatBoost n'apprend donc que sur des moments de signature : ce qu'on savait d'un joueur une saison, et le salaire de son nouveau contrat la saison suivante. Écart moyen sur des contrats jamais vus, avec les seules saisons précédentes et d'autres joueurs :

| Contrat signé pour | Contrats | Second modèle | Modèle général | Salaire reconduit | Sorties de contrat rookie : second modèle | Modèle général |
| --- | --- | --- | --- | --- | --- | --- |
| 2021-22 | 181 | **2,2 M$** | 3,6 M$ | 4,3 M$ | **3,1 M$** (18 joueurs) | 4,1 M$ |
| 2022-23 | 163 | **2,8 M$** | 3,3 M$ | 4,2 M$ | **4,5 M$** (21 joueurs) | 5,0 M$ |
| 2023-24 | 180 | **3,3 M$** | 3,6 M$ | 5,6 M$ | **4,0 M$** (22 joueurs) | 4,5 M$ |
| 2024-25 | 162 | **3,3 M$** | 4,9 M$ | 6,3 M$ | **4,3 M$** (23 joueurs) | 7,6 M$ |
| 2025-26 | 166 | **2,9 M$** | 4,3 M$ | 5,3 M$ | **4,0 M$** (21 joueurs) | 6,9 M$ |
| 2026-27 | 151 | **3,5 M$** | 5,1 M$ | 7,0 M$ | **6,3 M$** (17 joueurs) | 7,1 M$ |
| **Total** | 1003 | **3,0 M$** | 4,1 M$ | 5,4 M$ | **4,3 M$** (122 joueurs) | 5,9 M$ |

- L'erreur baisse d'environ 27 %, et le second modèle est meilleur pour chacune des six saisons. Avec deux autres répartitions des joueurs, ou un autre seuil pour repérer les nouveaux contrats, l'écart est du même ordre.
- Incertitude : en rééchantillonnant les joueurs 2000 fois, l'erreur du second modèle reste entre 2,7 et 3,3 M$, et la baisse entre 23 et 31 % (14 à 37 % pour les seules sorties de contrat rookie, moins nombreuses).
- Références plus fortes : une régression linéaire avec les mêmes variables se trompe de 3,7 M$, et un modèle qui ne connaît que le salaire actuel, l'âge et la draft de 4,4 M$. Sans le salaire actuel, le second modèle reste à 3,1 M$ : le gain ne vient donc pas de cette variable. Pour les sorties de contrat rookie, l'avance sur la régression linéaire (4,3 contre 4,7 M$) est trop petite pour être sûre.
- La moitié de ces contrats sont proches du salaire minimum, plus faciles à prévoir. Au-dessus de 20 % du plafond, l'erreur monte à 6,8 M$, contre 7,8 avec le modèle général.
- La marge affichée contient le vrai salaire dans 69 % des cas.
- Le salaire actuel et le rang de draft servent de variables : ils sont connus avant la signature. Ils ne servent pas au modèle général, qui cherche à deviner le salaire actuel.
- Un nouveau contrat est repéré quand le salaire change plus que ne le permet un contrat en cours (8 % par an). Une signature à un salaire presque égal passe donc inaperçue, à l'apprentissage comme au test, et un joueur qui quitte la ligue n'est pas compté.
- Certains joueurs avaient déjà signé pendant la saison qui sert à la prévision.
- Les variables ont été choisies sur les saisons 2020-21 à 2022-23 ; le gain se retrouve sur les trois suivantes.

### Choix du modèle

Tous les modèles sont testés dans les mêmes conditions, sur les sept saisons et avec trois répartitions des joueurs (`python comparaison.py`).

| Modèle | Écart moyen | En part du plafond | Écart à la sortie du contrat rookie |
| --- | --- | --- | --- |
| Random Forest, statistiques d'une saison (ancien modèle) | 5,0 M$ | 3,72 % | 6,2 M$ |
| CatBoost, statistiques d'une saison | 4,6 M$ | 3,38 % | 6,7 M$ |
| Régression linéaire, trois saisons | 4,7 M$ | 3,47 % | 5,6 M$ |
| Random Forest, trois saisons | 4,2 M$ | 3,17 % | 5,8 M$ |
| Extra Trees, trois saisons | 4,1 M$ | 3,10 % | 5,4 M$ |
| CatBoost visant l'erreur quadratique, trois saisons | 4,1 M$ | 3,06 % | 6,1 M$ |
| CatBoost, trois saisons, sans la défense | 4,0 M$ | 2,95 % | 6,6 M$ |
| **CatBoost, trois saisons, avec la défense** | **3,9 M$** | **2,93 %** | **6,2 M$** |

- L'erreur baisse d'environ 20 %. Le gain vient surtout des trois saisons de statistiques et du modèle CatBoost, réglé pour réduire l'erreur absolue.
- La défense ne change presque pas l'erreur moyenne : 0,02 point de plafond, moins que la variation d'un essai à l'autre. Le marché paie surtout l'attaque et le temps de jeu.
- Pour les joueurs qui sortent de leur contrat rookie, ce modèle n'est pas meilleur que l'ancien, et Extra Trees fait mieux : c'est le rôle du second modèle. La dernière colonne compare l'estimation, au plafond de la saison, au salaire suivant ; le tableau des contrats tient compte de la hausse du plafond.
- Moyenne de plusieurs CatBoost, mélange avec Extra Trees ou un SVR, poids plus fort des saisons récentes : aucun essai ne gagne plus de 0,05 M$. Le modèle n'a pas été compliqué pour si peu.
- Ces mêmes saisons ont servi à choisir le modèle : l'erreur sur une saison nouvelle peut être un peu plus élevée.

## Méthode

1. **Données.** Statistiques, salaires, drafts et plafonds salariaux de 2017-18 à 2026-27 (statistiques depuis 2015-16), une ligne par joueur et par saison. Les salaires 2024-25 ont été recoupés avec les fichiers d'origine du projet.
2. **Contrats.** Le salaire d'un contrat rookie dépend du rang de draft, pas des statistiques. Le modèle apprend donc seulement sur les contrats négociés d'une saison entière, puis estime ce que vaudraient les rookies sur ce marché.
3. **Modèle.** CatBoost estime le salaire en part du plafond salarial, à partir de 13 variables : âge, minutes jouées, titularisations, minutes par match, quatre statistiques d'attaque (points, passes, rebonds offensifs, réussite au tir) et cinq de défense (rebonds défensifs, interceptions, contres, impact défensif, points encaissés). Hors l'âge, chacune est une moyenne sur trois saisons, la plus récente comptant le plus.
4. **Évaluation.** Le modèle d'une saison n'apprend que sur les saisons d'avant. Les joueurs sont aussi répartis en 5 groupes, chacun estimé par un modèle qui ne l'a jamais vu : sinon, il retrouverait l'ancien salaire du joueur.
5. **Explication.** Les valeurs SHAP viennent de ces mêmes modèles : la moyenne de départ et les contributions s'additionnent pour donner l'estimation affichée.

## Limites

- Une estimation reflète trois saisons : un joueur qui progresse vite est estimé trop bas, un joueur en déclin trop haut.
- Les statistiques défensives se calculent à partir des feuilles de match et dépendent des coéquipiers : elles ne voient ni le marquage ni les tirs gênés.
- L'ancienneté réduirait encore l'erreur moyenne, mais elle ferait sous-estimer les joueurs qui sortent de leur contrat rookie. Elle est donc écartée.
- Les statistiques 2026-27 s'arrêtent au 28 décembre 2026 : les estimations bougeront d'ici la fin de la saison.
- Le contrat maximum n'est pas une variable du modèle : il se déduit du salaire, donc il lui donnerait la réponse.
- La marge d'erreur dépend du niveau de l'estimation. Si l'écart est plus petit, l'application ne juge pas le joueur sous-payé ni surpayé.
- Un joueur payé moins que le minimum annuel (contrat de 10 jours, two-way ou signé en cours de saison) reste visible, mais n'est pas jugé.
- Le classement des équipes ne mesure pas la qualité de leur gestion : les mêmes contrats répartis au hasard entre les équipes donneraient des écarts aussi grands. Un joueur transféré est compté dans sa dernière équipe, avec tout son salaire.
- Les contrats rookie sont repérés par une règle (choix du premier tour, quatre premières saisons, salaire qui ne baisse pas). Elle retrouve les 110 contrats rookie connus de 2024-25.

## Lancer le projet

Testé avec Python 3.13.

```bash
pip install -r requirements.txt
streamlit run app_nba.py
```

Pour recalculer les données et le modèle, puis lancer les tests :

```bash
pip install -r requirements-dev.txt
python import_saisons.py  # télécharge environ 340 pages la première fois, compter 20 minutes
python saisons.py
python contrats.py
pytest
```

## Fichiers

| Fichier | Rôle |
| --- | --- |
| `data_prep_final.py` | Première version des données, 2024-25 seulement, gardée comme contrôle |
| `ml_logic.py` | Première version du modèle et de l'évaluation, et calcul de la marge |
| `import_saisons.py` | Télécharge les saisons et écrit `donnees/saisons.csv` |
| `saisons.py` | Estime chaque saison, puis écrit les prévisions, les explications et les scores |
| `contrats.py` | Prévoit le prochain contrat, et mesure l'erreur sur les contrats passés |
| `simulateur.py` | Exporte les modèles CatBoost et les rejoue avec numpy, sans installer CatBoost sur le serveur |
| `cinq.py` | Cherche le meilleur cinq pour un budget (solution exacte) |
| `comparaison.py` | Compare les modèles essayés, dans les conditions de l'application |
| `equipes.py` | Bilan de chaque équipe et sa marge d'erreur |
| `app_nba.py` | Application Streamlit : les huit onglets |
| `accueil.py` | Accueil : cartes animées, jeu « Money Time », tas de ballons |
| `front/` | Code du navigateur : bandeau, jeu, cartes, styles, et scènes 3D (`scene.js`, avec [three.js](https://threejs.org)). Après un changement de `scene.js`, lancer `front/construire.sh`, qui écrit `static/scene.js` |
| `faits.py` | Calcule les chiffres marquants d'une saison |
| `ui.py` | Styles, blocs HTML et graphiques |
| `rookie_contracts.csv` | Choix du premier tour 2021 à 2024 et leur salaire 2024-25 selon le barème |
| `tests/` | Tests des données et de l'interface |

Données : [Basketball Reference](https://www.basketball-reference.com/), dont les [conditions](https://www.sports-reference.com/data_use.html) limitent la réutilisation. Contrats rookie : Hoops Rumors ([2021](https://hoopsrumors.com/2021/08/rookie-scale-salaries-for-2021-nba-first-round-picks.html), [2022](https://www.hoopsrumors.com/2022/07/rookie-scale-salaries-for-2022-nba-first-round-picks.html), [2023](https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html), [2024](https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html), [options 2024-25](https://www.hoopsrumors.com/2023/11/recap-of-2024-25-rookie-scale-option-decisions.html)). Police : Barlow (licence OFL). Projet réalisé par Alexandre Fiette.
