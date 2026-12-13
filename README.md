# Surveillance IA (`surveillance-ia`)

Client Python minimal en lecture seule et interface en ligne de commande pour interroger l'API Web **DHIS2** et extraire des données épidémiologiques agrégées au format CSV en vue de leur analyse et modélisation par IA.

## Fonctionnalités

- **Recherche d'éléments de données** (`elements`) : recherche insensible à la casse par nom dans DHIS2.
- **Exploration de la pyramide sanitaire** (`niveaux`) : listage des niveaux d'unités d'organisation (pays, région, district…).
- **Extraction analytique vers CSV** (`extraire`) : récupération des valeurs agrégées par période (`LAST_52_WEEKS`, `LAST_12_MONTHS` ou périodes explicites) et par niveau d'agrégation.
- **Client robuste en lecture seule** (`Dhis2Client`) : validation des codes HTTP, détection des redirections HTML/non-JSON et gestion claire des erreurs d'authentification.

## Prérequis et installation

- Python `>= 3.10`

```bash
# Avec uv (recommandé)
uv sync

# Ou avec pip
pip install -e .
```

## Configuration

Copiez le modèle [.env.example](.env.example) vers `.env`, renseignez vos identifiants DHIS2, puis exportez les variables dans votre shell :

```bash
cp .env.example .env
set -a; source .env; set +a
```

Variables attendues :
- `DHIS2_URL` : URL de base de l'instance DHIS2
- `DHIS2_USER` : nom d'utilisateur
- `DHIS2_PASSWORD` : mot de passe

## Utilisation

```bash
# Rechercher des éléments de données liés au paludisme
uv run python -m surveillance_ia.extract elements paludisme

# Lister les niveaux d'unités d'organisation
uv run python -m surveillance_ia.extract niveaux

# Extraire les données agrégées vers un fichier CSV
uv run python -m surveillance_ia.extract extraire \
  --elements ID1,ID2 \
  --niveau 3 \
  --periodes LAST_52_WEEKS \
  --sortie data/brut.csv
```

### Format du CSV généré

```text
periode,unite_id,unite,element_id,element,valeur
```

## Tests

```bash
uv run pytest
```

## Structure du projet

```text
.
├── pyproject.toml              # Dépendances (requests, pytest) et configuration
├── .env.example                # Modèle de configuration DHIS2
├── surveillance_ia/
│   ├── __init__.py
│   ├── dhis2.py                # Client HTTP DHIS2 en lecture seule et parseur /api/analytics
│   └── extract.py              # Interface CLI (elements, niveaux, extraire)
└── tests/
    └── test_extract.py         # Tests unitaires
```

## Licence

Ce projet est distribué sous licence [MIT](LICENSE).
