from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from hisoire.audio import synthesize_chapter_audio
from hisoire.models import HeroProfile, StorySituation, VoiceBlock
from hisoire.renderer import render_letter_html
from hisoire.workflow import generate_chapter

load_dotenv()

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"

OUTPUT_DIR.mkdir(exist_ok=True)
(OUTPUT_DIR / "audio").mkdir(exist_ok=True)
(OUTPUT_DIR / "drawings").mkdir(exist_ok=True)
(OUTPUT_DIR / "voices").mkdir(exist_ok=True)

app = FastAPI(title="Hi'soire — API & Réception")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerateChapterRequest(BaseModel):
    situation_id: str = "leo_ch4"
    choix_override: str | None = None
    avis_override: str | None = None
    avis_parent: str | None = None
    vocal_enfant_texte: str | None = None
    min_score: int = 80
    max_iterations: int = 3


class CreateHeroRequest(BaseModel):
    prenom: str
    age: int = 7
    classe: str = "CE1"
    niveau_lecture: str = "Lit des phrases courtes"
    apparence: str = "Cheveux châtains, pull coloré"
    caractere: str = "Curieux et courageux"
    univers: str = "Médiéval"
    style_graphique: str = "BD européenne"
    proches: list[str] = []
    gouts_enfant: str = ""
    valeurs_parent: str = ""


class AudioRequest(BaseModel):
    situation_id: str = "leo_ch4"
    voice: Literal["Fr_male", "Fr_female"] = "Fr_female"
    speed: float = 0.90
    duo_mode: bool = False
    blocks: list[VoiceBlock] | None = None


class ParentFeedbackRequest(BaseModel):
    choix_enfant: str = ""
    avis_enfant: str = ""
    avis_parent: str = ""
    vocal_enfant_texte: str = ""


# Store en mémoire pour le POC (initialisé depuis data/)
HEROES_STORE: dict[str, HeroProfile] = {
    h["id"]: HeroProfile(**h)
    for h in json.loads((DATA_DIR / "heroes.json").read_text(encoding="utf-8"))
}
SITUATIONS_STORE: dict[str, StorySituation] = {
    s["id"]: StorySituation(**s)
    for s in json.loads((DATA_DIR / "situations.json").read_text(encoding="utf-8"))
}
BACKOFFICE_STORE: list[dict] = json.loads(
    (DATA_DIR / "stories_backoffice.json").read_text(encoding="utf-8")
)
CHAPTER_CACHE: dict[str, dict] = {}
FEEDBACKS_LOG: list[dict] = []


@app.get("/api/data")
def get_initial_data() -> dict:
    return {
        "heroes": [h.model_dump() for h in HEROES_STORE.values()],
        "situations": [s.model_dump() for s in SITUATIONS_STORE.values()],
        "backoffice": BACKOFFICE_STORE,
    }


@app.post("/api/heroes")
def create_hero_profile(req: CreateHeroRequest) -> dict:
    slug = re.sub(r"[^a-z0-9]+", "_", req.prenom.lower()).strip("_") or "heros"
    hero_id = slug
    if hero_id in HEROES_STORE:
        hero_id = f"{slug}_{len(HEROES_STORE) + 1}"

    hero = HeroProfile(
        id=hero_id,
        prenom=req.prenom.strip(),
        age=req.age,
        classe=req.classe,
        niveau_lecture=req.niveau_lecture,
        apparence=req.apparence,
        caractere=req.caractere,
        univers=req.univers,
        style_graphique=req.style_graphique,
        proches=req.proches,
        gouts_enfant=req.gouts_enfant,
        valeurs_parent=req.valeurs_parent,
    )
    HEROES_STORE[hero.id] = hero

    sit_id = f"{hero.id}_ch1"
    situation = StorySituation(id=sit_id, hero_id=hero.id, chapitre_cible=1)
    SITUATIONS_STORE[sit_id] = situation

    BACKOFFICE_STORE.insert(
        0,
        {
            "enfant": hero.prenom,
            "univers": hero.univers,
            "chapitre": "1 / 12",
            "statut": "Lettre à générer",
            "attente": "Les agents",
            "derniere_lettre": None,
            "relances": 0,
            "histoires_terminees": 0,
        },
    )
    return {"hero": hero.model_dump(), "situation": situation.model_dump()}


@app.put("/api/heroes/{hero_id}")
def update_hero_profile(hero_id: str, req: CreateHeroRequest) -> dict:
    if hero_id not in HEROES_STORE:
        raise HTTPException(status_code=404, detail="Profil enfant introuvable")
    updated = HeroProfile(
        id=hero_id,
        prenom=req.prenom.strip(),
        age=req.age,
        classe=req.classe,
        niveau_lecture=req.niveau_lecture,
        apparence=req.apparence,
        caractere=req.caractere,
        univers=req.univers,
        style_graphique=req.style_graphique,
        proches=req.proches,
        gouts_enfant=req.gouts_enfant,
        valeurs_parent=req.valeurs_parent,
    )
    HEROES_STORE[hero_id] = updated
    return {"hero": updated.model_dump()}


@app.post("/api/situations/{situation_id}/drawing")
async def upload_child_drawing(situation_id: str, file: UploadFile = File(...)) -> dict:
    if situation_id not in SITUATIONS_STORE:
        raise HTTPException(status_code=404, detail="Situation introuvable")
    ext = Path(file.filename or "dessin.jpg").suffix or ".jpg"
    dest = OUTPUT_DIR / "drawings" / f"{situation_id}{ext}"
    dest.write_bytes(await file.read())
    SITUATIONS_STORE[situation_id].dessin_enfant_path = str(dest)
    return {"ok": True, "drawing_url": f"/drawings/{dest.name}"}


@app.get("/drawings/{filename}")
def serve_drawing(filename: str) -> FileResponse:
    path = OUTPUT_DIR / "drawings" / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Dessin introuvable")
    return FileResponse(path)


@app.post("/api/situations/{situation_id}/voice")
async def upload_child_voice(situation_id: str, file: UploadFile = File(...)) -> dict:
    if situation_id not in SITUATIONS_STORE:
        raise HTTPException(status_code=404, detail="Situation introuvable")
    ext = Path(file.filename or "vocal.webm").suffix or ".webm"
    dest = OUTPUT_DIR / "voices" / f"{situation_id}{ext}"
    dest.write_bytes(await file.read())
    SITUATIONS_STORE[situation_id].vocal_enfant_path = str(dest)
    return {"ok": True, "voice_url": f"/voices/{dest.name}"}


@app.get("/voices/{filename}")
def serve_voice(filename: str) -> FileResponse:
    path = OUTPUT_DIR / "voices" / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Vocal introuvable")
    return FileResponse(path)


@app.post("/api/situations/{situation_id}/feedback")
def receive_parent_feedback(situation_id: str, req: ParentFeedbackRequest) -> dict:
    if situation_id not in SITUATIONS_STORE:
        raise HTTPException(status_code=404, detail="Situation introuvable")

    sit = SITUATIONS_STORE[situation_id]
    if req.choix_enfant.strip():
        sit.choix_enfant = req.choix_enfant.strip()
    if req.avis_enfant.strip():
        sit.avis_precedent = req.avis_enfant.strip()
    if req.avis_parent.strip():
        sit.avis_parent = req.avis_parent.strip()
    if req.vocal_enfant_texte.strip():
        sit.vocal_enfant_texte = req.vocal_enfant_texte.strip()

    hero = HEROES_STORE.get(sit.hero_id)
    hero_name = hero.prenom if hero else sit.hero_id

    for row in BACKOFFICE_STORE:
        if row["enfant"].lower() == hero_name.lower():
            row["statut"] = "Lettre à générer"
            row["attente"] = "Les agents"

    feedback_id = f"FB-{len(FEEDBACKS_LOG) + 1:03d}"
    received_at = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
    entry = {
        "feedback_id": feedback_id,
        "received_at": received_at,
        "situation_id": situation_id,
        "hero": hero_name,
        "choix_enfant": sit.choix_enfant,
        "avis_enfant": sit.avis_precedent,
        "avis_parent": sit.avis_parent,
        "vocal_enfant_texte": sit.vocal_enfant_texte,
        "has_drawing": bool(sit.dessin_enfant_path),
        "drawing_url": f"/drawings/{Path(sit.dessin_enfant_path).name}" if sit.dessin_enfant_path else None,
        "has_voice_audio": bool(sit.vocal_enfant_path),
        "voice_url": f"/voices/{Path(sit.vocal_enfant_path).name}" if sit.vocal_enfant_path else None,
    }
    FEEDBACKS_LOG.insert(0, entry)
    print(f"[MODULE EXTERNE] Retour parent reçu {feedback_id} pour {hero_name} ({situation_id}): choix='{sit.choix_enfant}'")
    return {
        "ok": True,
        "feedback_id": feedback_id,
        "received_at": received_at,
        "message": f"Retours reçus par le module externe ({feedback_id}) pour {hero_name}",
        "entry": entry,
    }


@app.get("/api/feedbacks")
def list_parent_feedbacks() -> dict:
    return {"count": len(FEEDBACKS_LOG), "feedbacks": FEEDBACKS_LOG}


@app.get("/reception", response_class=HTMLResponse)
def reception_dashboard() -> HTMLResponse:
    html = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Hi'soire — Réception des retours parents (Temps réel)</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; background: #0f131c; color: #f8fafc; margin: 0; padding: 28px; }
    .wrap { max-width: 920px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 16px; margin-bottom: 24px; }
    h1 { margin: 0; font-size: 24px; color: #f8fafc; }
    .subtitle { color: #94a3b8; font-size: 13px; margin-top: 4px; }
    .pill { background: rgba(52, 211, 153, 0.16); color: #34d399; padding: 6px 14px; border-radius: 999px; font-size: 13px; font-weight: 600; }
    .empty { background: #1e2536; border: 1px dashed rgba(255,255,255,0.15); border-radius: 16px; padding: 36px; text-align: center; color: #94a3b8; }
    .card { background: #1e2536; border: 1px solid rgba(245, 158, 11, 0.35); border-radius: 16px; padding: 18px 20px; margin-bottom: 14px; }
    .card-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
    .badge { background: rgba(245, 158, 11, 0.18); color: #fbbf24; padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
    .time { color: #94a3b8; font-size: 12px; }
    .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 10px; }
    .field { background: rgba(255,255,255,0.04); padding: 10px 12px; border-radius: 10px; }
    .label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: #94a3b8; margin-bottom: 4px; }
    .val { font-size: 14px; color: #f8fafc; font-weight: 500; }
    .media { margin-top: 12px; display: flex; gap: 14px; align-items: center; flex-wrap: wrap; }
    .media img { max-height: 120px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.15); }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1>Hi'soire — Module Externe (Réception Parents)</h1>
        <div class="subtitle">Interface locale en écoute temps réel des retours envoyés depuis l'application Android</div>
      </div>
      <div class="pill" id="status">En écoute...</div>
    </div>
    <div id="list"><div class="empty">En attente d'un retour depuis l'application Android...</div></div>
  </div>
  <script>
    async function poll() {
      try {
        const res = await fetch('/api/feedbacks');
        const data = await res.json();
        document.getElementById('status').textContent = 'Connecté · ' + data.count + ' retour(s) reçu(s)';
        const list = document.getElementById('list');
        if (!data.feedbacks || data.feedbacks.length === 0) {
          list.innerHTML = '<div class="empty">En attente d\\'un retour depuis l\\'application Android...</div>';
          return;
        }
        list.innerHTML = data.feedbacks.map(f => `
          <div class="card">
            <div class="card-head">
              <div><span class="badge">${f.feedback_id}</span> <strong style="margin-left:8px;font-size:16px">${f.hero}</strong> <span class="time">(${f.situation_id})</span></div>
              <div class="time">Reçu à ${f.received_at}</div>
            </div>
            <div class="grid">
              <div class="field"><div class="label">Choix de la suite</div><div class="val">${f.choix_enfant || '—'}</div></div>
              <div class="field"><div class="label">Niveau ressenti (enfant)</div><div class="val">${f.avis_enfant || '—'}</div></div>
              <div class="field"><div class="label">Avis du parent</div><div class="val">${f.avis_parent || '—'}</div></div>
              <div class="field"><div class="label">Résumé vocal enfant</div><div class="val">${f.vocal_enfant_texte || '—'}</div></div>
            </div>
            ${(f.drawing_url || f.voice_url) ? `
              <div class="media">
                ${f.drawing_url ? `<img src="${f.drawing_url}" alt="Dessin enfant" />` : ''}
                ${f.voice_url ? `<audio controls src="${f.voice_url}"></audio>` : ''}
              </div>` : ''}
          </div>
        `).join('');
      } catch (e) {
        document.getElementById('status').textContent = 'Erreur de connexion';
      }
    }
    poll();
    setInterval(poll, 1500);
  </script>
</body>
</html>"""
    return HTMLResponse(html)


@app.post("/api/chapters/generate")
def api_generate_chapter(req: GenerateChapterRequest) -> dict:
    if req.situation_id not in SITUATIONS_STORE:
        raise HTTPException(status_code=404, detail="Situation introuvable")

    situation = SITUATIONS_STORE[req.situation_id].model_copy()
    if req.choix_override is not None and req.choix_override.strip():
        situation.choix_enfant = req.choix_override.strip()
    if req.avis_override is not None and req.avis_override.strip():
        situation.avis_precedent = req.avis_override.strip()
    if req.avis_parent is not None and req.avis_parent.strip():
        situation.avis_parent = req.avis_parent.strip()
    if req.vocal_enfant_texte is not None and req.vocal_enfant_texte.strip():
        situation.vocal_enfant_texte = req.vocal_enfant_texte.strip()

    hero = HEROES_STORE[situation.hero_id]
    result = generate_chapter(
        hero=hero,
        situation=situation,
        min_score=req.min_score,
        max_iterations=req.max_iterations,
    )

    letter_path = OUTPUT_DIR / f"{situation.id}.html"
    render_letter_html(result, letter_path)

    payload = result.model_dump()
    payload["letter_url"] = f"/api/chapters/{situation.id}/letter"
    CHAPTER_CACHE[situation.id] = payload

    # Met à jour le statut backoffice si présent
    for row in BACKOFFICE_STORE:
        if row["enfant"].lower() == hero.prenom.lower():
            row["statut"] = "Lettre à relire"
            row["attente"] = "Le gestionnaire"

    return payload


@app.post("/api/backoffice/{enfant}/validate")
def validate_story(enfant: str) -> dict:
    for row in BACKOFFICE_STORE:
        if row["enfant"].lower() == enfant.lower():
            row["statut"] = "Lettre à envoyer"
            row["attente"] = "Le gestionnaire"
            return {"ok": True, "row": row}
    raise HTTPException(status_code=404, detail="Histoire introuvable")


@app.get("/api/chapters/{situation_id}/letter", response_class=HTMLResponse)
def get_letter_html(situation_id: str) -> HTMLResponse:
    letter_path = OUTPUT_DIR / f"{situation_id}.html"
    if not letter_path.exists():
        api_generate_chapter(GenerateChapterRequest(situation_id=situation_id))
    return HTMLResponse(letter_path.read_text(encoding="utf-8"))


@app.post("/api/audio/generate")
def api_generate_audio(req: AudioRequest) -> dict:
    blocks = req.blocks
    if not blocks:
        cached = CHAPTER_CACHE.get(req.situation_id)
        if not cached:
            cached = api_generate_chapter(GenerateChapterRequest(situation_id=req.situation_id))
        blocks = [VoiceBlock(**b) for b in cached["best_draft"]["blocs"]]

    filename = f"{req.situation_id}_{req.voice}_{'duo' if req.duo_mode else 'full'}.wav"
    out_path = OUTPUT_DIR / "audio" / filename
    path, engine, timestamps = synthesize_chapter_audio(
        blocks=blocks,
        voice_key=req.voice,
        speed=req.speed,
        duo_mode=req.duo_mode,
        out_path=out_path,
    )
    return {
        "audio_url": f"/audio/{path.name}",
        "engine": engine,
        "timestamps": timestamps,
    }


@app.get("/audio/{filename}")
def serve_audio(filename: str) -> FileResponse:
    path = OUTPUT_DIR / "audio" / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Audio introuvable")
    media_type = "audio/ogg" if path.suffix == ".ogg" else "audio/wav"
    return FileResponse(path, media_type=media_type)


@app.get("/")
def serve_index() -> dict:
    return {"service": "Hi'soire API", "reception": "/reception", "docs": "/docs"}
