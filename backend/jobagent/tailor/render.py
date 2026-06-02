"""
Resume PDF rendering via Jinja2 + WeasyPrint.
"""

from __future__ import annotations

import uuid
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from jobagent.config import get_settings
from jobagent.tailor.tailor import TailoredProfile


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
    Render a tailored resume to PDF and save it to the file store.
    Returns the path to the generated PDF.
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

    pdf_filename = f"resume_{job_id[:8]}_{uuid.uuid4().hex[:8]}.pdf"
    pdf_path = user_dir / pdf_filename

    # WeasyPrint: HTML → PDF
    try:
        from weasyprint import HTML
        HTML(string=html_content).write_pdf(str(pdf_path))
    except ImportError:
        # Fallback: save HTML if WeasyPrint not installed
        html_path = pdf_path.with_suffix(".html")
        html_path.write_text(html_content, encoding="utf-8")
        return html_path

    return pdf_path
