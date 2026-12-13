# Ce que l'app mobile appelle. Pour l'instant : liste des fiches et lecture du journal.
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from fiches import FicheInconnue, charger_fiche, lister_prenoms
from journal import lire_journal

app = FastAPI(title="Feuilleton G2M — agents")
# CORS ouvert : le front appelle depuis une autre origine pendant la démo
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def fiche_ou_404(prenom: str) -> dict:
    try:
        return charger_fiche(prenom)
    except FicheInconnue:
        raise HTTPException(404, f"Fiche inconnue : {prenom}")


@app.get("/fiches")
def route_fiches() -> list[str]:
    return lister_prenoms()


@app.get("/journal/{prenom}")
def route_journal(prenom: str) -> dict:
    ident = fiche_ou_404(prenom)["id"]
    return {"prenom": ident, "journal": lire_journal(ident)}
