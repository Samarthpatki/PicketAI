import asyncio
import html
import logging
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

GENERATED_RESUMES_DIR = Path(__file__).resolve().parents[2] / "data" / "generated_resumes"
GENERATED_RESUMES_DIR.mkdir(parents=True, exist_ok=True)


def _strip_latex_to_html(latex_source: str) -> str:
    """
    Converts Samarth's structured LaTeX resume into clean, ATS-friendly HTML
    for Playwright Chromium PDF rendering when pdflatex is not installed locally.
    """
    # Extract body between \begin{document} and \end{document}
    body_match = re.search(r"\\begin\{document\}(.*?)\\end\{document\}", latex_source, re.DOTALL)
    body = body_match.group(1) if body_match else latex_source

    # Remove LaTeX comments
    body = re.sub(r"(?m)^%.*$", "", body)

    # Extract header name & subtitle
    name_match = re.search(r"\\textbf\{\\Huge\s*\\scshape\s*(.*?)\}", body)
    candidate_name = name_match.group(1).strip() if name_match else "Samarth Patki"

    # Extract sections
    sections = re.split(r"\\section\{(.*?)\}", body)
    html_parts = [
        f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  @page {{ size: letter; margin: 0.45in 0.55in; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #111827; font-size: 9.8pt; line-height: 1.35; margin: 0; }}
  .header {{ text-align: center; border-bottom: 1.5px solid #1e293b; padding-bottom: 8px; margin-bottom: 10px; }}
  .header h1 {{ font-size: 20pt; margin: 0 0 4px 0; letter-spacing: 0.5px; text-transform: uppercase; }}
  .header .contact {{ font-size: 8.8pt; color: #374151; }}
  h2 {{ font-size: 11pt; text-transform: uppercase; letter-spacing: 0.8px; border-bottom: 1px solid #374151; padding-bottom: 2px; margin: 10px 0 6px 0; color: #0f172a; }}
  ul {{ margin: 3px 0 6px 16px; padding: 0; }}
  li {{ margin-bottom: 3px; }}
  .subhead {{ display: flex; justify-content: space-between; font-weight: 700; margin-top: 6px; }}
  .submeta {{ display: flex; justify-content: space-between; font-style: italic; font-size: 9pt; color: #374151; margin-bottom: 2px; }}
  .proj {{ font-weight: 600; margin-top: 6px; }}
</style>
</head>
<body>
<div class="header">
  <h1>{html.escape(candidate_name)}</h1>
  <div class="contact">patkisamarth@gmail.com | +91-90114-63690 | samarthpatki.com | linkedin.com/in/samarthpatki | github.com/Samarthpatki</div>
</div>
"""
    ]

    def clean_tex(txt: str) -> str:
        txt = re.sub(r"\\textbf\{(.*?)\}", r"<strong>\1</strong>", txt)
        txt = re.sub(r"\\textit\{(.*?)\}", r"<em>\1</em>", txt)
        txt = re.sub(r"\\underline\{(.*?)\}", r"\1", txt)
        txt = re.sub(r"\\href\{.*?\}\{(.*?)\}", r"\1", txt)
        txt = txt.replace(r"\&", "&").replace(r"\%", "%").replace(r"\_", "_").replace(r"\vert", "|")
        txt = re.sub(r"\\(small|normalsize|large|Huge|scshape|vspace\{.*?\}|hspace\{.*?\})", "", txt)
        txt = re.sub(r"\\(resumeSubHeadingListStart|resumeSubHeadingListEnd|resumeItemListStart|resumeItemListEnd)", "", txt)
        txt = re.sub(r"\\begin\{itemize\}.*?\]", "", txt)
        txt = txt.replace(r"\end{itemize}", "")
        txt = txt.replace("--", "–").replace("\\\\", "<br/>")
        return txt.strip()

    for i in range(1, len(sections), 2):
        sec_title = clean_tex(sections[i])
        sec_body = sections[i + 1] if i + 1 < len(sections) else ""
        html_parts.append(f"<h2>{html.escape(sec_title)}</h2>")

        # Replace \resumeSubheading{1}{2}{3}{4}
        sec_body = re.sub(
            r"\\resumeSubheading\s*\{(.*?)\}\s*\{(.*?)\}\s*\{(.*?)\}\s*\{(.*?)\}",
            lambda m: f'<div class="subhead"><span>{clean_tex(m.group(1))}</span><span>{clean_tex(m.group(2))}</span></div>'
                      f'<div class="submeta"><span>{clean_tex(m.group(3))}</span><span>{clean_tex(m.group(4))}</span></div>',
            sec_body,
            flags=re.DOTALL,
        )
        # Replace \resumeProjectHeading{1}
        sec_body = re.sub(
            r"\\resumeProjectHeading\s*\{(.*?)\}",
            lambda m: f'<div class="proj">{clean_tex(m.group(1))}</div>',
            sec_body,
            flags=re.DOTALL,
        )
        # Replace \resumeItem{...}
        items = re.findall(r"\\resumeItem\{(.*?)\}", sec_body, flags=re.DOTALL)
        if items:
            # Keep subheadings in order if present, or render items
            sec_body = re.sub(
                r"\\resumeItem\{(.*?)\}",
                lambda m: f"<li>{clean_tex(m.group(1))}</li>",
                sec_body,
                flags=re.DOTALL,
            )
            sec_body = re.sub(r"(<li>.*?</li>)", r"<ul>\1</ul>", sec_body, flags=re.DOTALL)
            sec_body = sec_body.replace("</ul><ul>", "")
        else:
            sec_body = re.sub(r"\\item\s*", "• ", sec_body)

        cleaned = clean_tex(sec_body)
        cleaned = re.sub(r"[{}]", "", cleaned)
        html_parts.append(f"<div>{cleaned}</div>")

    html_parts.append("</body></html>")
    return "\n".join(html_parts)


async def compile_resume_to_pdf(latex_source: str, output_filename: str) -> Path | None:
    """
    Compiles LaTeX resume to PDF.
    1. Tries native `pdflatex` if installed on the system.
    2. Falls back to Playwright Chromium HTML-to-PDF rendering (100% free & zero external deps).
    """
    # Strip markdown code fences if LLM wrapped output in ```latex ... ```
    clean_latex = re.sub(r"^```(?:latex|tex)?\s*", "", latex_source.strip())
    clean_latex = re.sub(r"\s*```$", "", clean_latex)

    safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", output_filename)
    target_pdf = GENERATED_RESUMES_DIR / f"{safe_name}.pdf"

    # Strategy 1: Native pdflatex
    if shutil.which("pdflatex"):
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                tex_path = Path(tmpdir) / f"{safe_name}.tex"
                tex_path.write_text(clean_latex, encoding="utf-8")
                proc = subprocess.run(
                    ["pdflatex", "-interaction=nonstopmode", "-output-directory", tmpdir, str(tex_path)],
                    capture_output=True,
                    timeout=30,
                )
                compiled_pdf = Path(tmpdir) / f"{safe_name}.pdf"
                if proc.returncode == 0 and compiled_pdf.exists():
                    target_pdf.write_bytes(compiled_pdf.read_bytes())
                    return target_pdf
        except Exception as e:
            logger.warning(f"pdflatex failed, falling back to Chromium PDF: {e}")

    # Strategy 2: Threaded Playwright Chromium HTML-to-PDF (safe on Windows Uvicorn)
    try:
        from playwright.sync_api import sync_playwright
        html_content = _strip_latex_to_html(clean_latex)

        def _render_pdf():
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.set_content(html_content, wait_until="load")
                page.pdf(path=str(target_pdf), format="Letter", print_background=True)
                browser.close()

        await asyncio.to_thread(_render_pdf)
        if target_pdf.exists():
            return target_pdf
    except Exception as e:
        logger.error(f"Chromium PDF generation failed: {e}")

    return None
