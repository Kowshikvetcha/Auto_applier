"""
Resume PDF rendering via Jinja2 + WeasyPrint.
"""

from __future__ import annotations

import uuid
from pathlib import Path

import structlog
from jinja2 import Environment, FileSystemLoader

from jobagent.config import get_settings
from jobagent.tailor.tailor import TailoredProfile

log = structlog.get_logger()


def _get_template_env() -> Environment:
    templates_dir = Path(__file__).parent / "templates"
    return Environment(loader=FileSystemLoader(str(templates_dir)), autoescape=True)


async def render_pdf(
    tailored_profile: TailoredProfile,
    cover_letter: str,
    user_id: str,
    job_id: str,
) -> Path:
    """
    Render a tailored resume to PDF (or HTML fallback) and save it to the file store.
    Returns the path to the generated file.
    """
    settings = get_settings()
    env = _get_template_env()
    template = env.get_template("resume.html")

    html_content = template.render(
        profile=tailored_profile.model_dump(),
        cover_letter=cover_letter,
    )

    # Ensure user-specific directory exists
    user_dir = settings.file_store_path / user_id
    user_dir.mkdir(parents=True, exist_ok=True)

    stem = f"resume_{job_id[:8]}_{uuid.uuid4().hex[:8]}"

    # WeasyPrint: HTML → PDF
    try:
        from weasyprint import HTML
        pdf_path = user_dir / f"{stem}.pdf"
        HTML(string=html_content).write_pdf(str(pdf_path))
        return pdf_path
    except ImportError:
        # WeasyPrint not installed — save as HTML with the correct extension
        html_path = user_dir / f"{stem}.html"
        html_path.write_text(html_content, encoding="utf-8")
        log.warning(
            "render.weasyprint_not_installed",
            path=str(html_path),
            message="WeasyPrint is not installed; resume saved as HTML instead of PDF. "
                    "Run: pip install weasyprint",
        )
        return html_path
    except Exception as exc:
        # WeasyPrint installed but rendering failed (e.g. missing system fonts)
        html_path = user_dir / f"{stem}.html"
        html_path.write_text(html_content, encoding="utf-8")
        log.error(
            "render.pdf_failed",
            path=str(html_path),
            error=str(exc),
            message="PDF rendering failed; HTML fallback saved instead.",
        )
        return html_path
