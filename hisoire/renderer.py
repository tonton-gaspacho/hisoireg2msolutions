from __future__ import annotations

from pathlib import Path
from jinja2 import Environment, FileSystemLoader

from hisoire.models import GenerationOutput

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def render_letter_html(result: GenerationOutput, output_path: Path | None = None) -> str:
    """Génère la lettre A4 prête à imprimer en HTML."""
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=True)
    template = env.get_template("letter.html")
    html = template.render(
        hero=result.hero,
        situation=result.situation,
        draft=result.best_draft,
        review=result.best_review,
    )
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html, encoding="utf-8")
    return html
