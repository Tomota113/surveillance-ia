# surveillance-ia

## Rôle
Extraction et modélisation des données de surveillance épidémiologique (DHIS2) au Mali.

## Stack
Python, uv, requests, pytest. Configuration DHIS2 dans `.env` (modèle : .env.example).

## Lancer
```bash
uv sync   # puis voir le README pour lancer l'extraction (surveillance_ia/extract.py)
```

## Tester
```bash
uv run pytest
```
