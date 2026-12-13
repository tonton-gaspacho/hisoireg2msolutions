# Hi'soire — Prototype Hackathon Hypersphere (« AI Agents for Good »)

Prototype réalisé dans le cadre du défi G2M Solutions (Hackathon Hypersphere, 12 décembre 2026) : feuilleton illustré sur papier adapté CP → CM2 et application compagnon Android.

## Contenu du dépôt
- `agents/`, `tal/` : pipeline multi-agents de génération/relecture et analyse linguistique.
- `android/` : application compagnon Android (Jetpack Compose, Media3).
- `app.py`, `hisoire/`, `prompts/`, `templates/` : API FastAPI, rendu lettre A4 et tableau de réception `/reception`.
- `data/` : jeux de données fictifs (aucune donnée d'enfant réel).

## Lancement rapide
```powershell
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```
Application Android :
```powershell
cd android
gradle assembleDebug
adb reverse tcp:8000 tcp:8000
adb install -r app\build\outputs\apk\debug\app-debug.apk
```

## Licences & Éléments tiers (Articles 3 & 4 de l'Accord de Participation)
- **Code original** : fourni sous **Licence MIT** (voir `LICENSE`). Les auteurs restent titulaires de leurs droits.
- **Élément tiers retiré (`eManulex / Manulex`)** : conformément à l'Article 4 de l'accord de participation, le fichier `data/Manulex.xls` (soumis à sa propre licence académique/éditoriale, incompatible avec une redistribution sous licence MIT) a été **retiré de cette livraison**. `tal/vocabulary_analyzer.py` reste compatible si vous fournissez votre propre exemplaire autorisé de `Manulex.xls` en local.
- **Bibliothèques tierces** : Python 3.12 (PSF), FastAPI / Uvicorn / Pydantic / Jinja2 (MIT / BSD), Kotlin / Jetpack Compose / Material 3 / Media3 / OkHttp (Apache 2.0).
- Aucune clé API ni donnée personnelle n'est présente dans ce dépôt.
