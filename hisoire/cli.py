from __future__ import annotations

import argparse
import json
from pathlib import Path
from dotenv import load_dotenv

from hisoire.models import HeroProfile, StorySituation
from hisoire.renderer import render_letter_html
from hisoire.workflow import generate_chapter

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Hi'soire — Génération de chapitre multi-agents")
    parser.add_argument("--situation", default="leo_ch4", help="ID situation (nina_ch1, leo_ch4, ines_ch7, sacha_ch2)")
    parser.add_argument("--min-score", type=int, default=80)
    parser.add_argument("--max-iter", type=int, default=3)
    args = parser.parse_args()

    heroes = {h["id"]: HeroProfile(**h) for h in json.loads((ROOT / "data/heroes.json").read_text(encoding="utf-8"))}
    situations = {s["id"]: StorySituation(**s) for s in json.loads((ROOT / "data/situations.json").read_text(encoding="utf-8"))}

    situation = situations[args.situation]
    hero = heroes[situation.hero_id]

    result = generate_chapter(hero, situation, min_score=args.min_score, max_iterations=args.max_iter)

    out_dir = ROOT / "output"
    out_dir.mkdir(exist_ok=True)
    html_path = out_dir / f"{situation.id}.html"
    render_letter_html(result, html_path)

    print(f"=== Hi'soire : {hero.prenom} (Chapitre {situation.chapitre_cible}) ===")
    for it in result.iterations:
        print(f"  Itération {it.iteration} : score={it.review.score_total}/100 | statut={it.review.statut} | coût={it.cost_eur:.4f}€")
    print(f"Score retenu : {result.best_review.score_total}/100 | Coût total : {result.total_cost_eur:.4f}€ | Durée : {result.total_duration_sec}s")
    print(f"Lettre A4 générée : {html_path}")


if __name__ == "__main__":
    main()
