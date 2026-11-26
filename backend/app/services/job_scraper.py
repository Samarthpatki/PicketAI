import asyncio
import html
import logging
import re
from typing import Any
from urllib.parse import urljoin, urlparse
import httpx
from bs4 import BeautifulSoup
from app.models.jobs import ATSType

logger = logging.getLogger("picketai.job_scraper")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
}


def normalize_careers_url(raw_url: str) -> str:
    """
    Normalizes flexible user input like 'tcs.com', 'www.wipro.com', or 'https://...'
    into a valid https:// URL without requiring strict protocol entry.
    """
    cleaned = raw_url.strip()
    if not cleaned.startswith(("http://", "https://")):
        cleaned = f"https://{cleaned}"
    return cleaned


def detect_ats_type(url: str) -> ATSType:
    lower = url.lower()
    if "greenhouse.io" in lower:
        return ATSType.GREENHOUSE
    if "lever.co" in lower:
        return ATSType.LEVER
    if "ashbyhq.com" in lower:
        return ATSType.ASHBY
    if "myworkdayjobs.com" in lower or "workday.com" in lower:
        return ATSType.WORKDAY
    return ATSType.CUSTOM


def _extract_slug(url: str) -> str:
    parsed = urlparse(url)
    parts = [p for p in parsed.path.split("/") if p]
    return parts[0] if parts else ""


def _strip_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    unescaped = html.unescape(raw_html)
    soup = BeautifulSoup(unescaped, "html.parser")
    return " ".join(soup.get_text(separator=" ").split())


async def _fetch_greenhouse(slug: str) -> list[dict[str, Any]]:
    api_url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
    logger.info(f"[Greenhouse API] Fetching {api_url}")
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        resp = await client.get(api_url, headers=HEADERS)
        resp.raise_for_status()
        data = resp.json()
        jobs = []
        for j in data.get("jobs", []):
            depts = [d.get("name") for d in j.get("departments", []) if d.get("name")]
            jobs.append({
                "title": j.get("title", "Untitled Role"),
                "location": j.get("location", {}).get("name", "Remote / Flexible"),
                "department": ", ".join(depts) if depts else None,
                "job_url": j.get("absolute_url", ""),
                "description": _strip_html(j.get("content", "")),
            })
        logger.info(f"[Greenhouse API] Extracted {len(jobs)} jobs for slug '{slug}'")
        return jobs


async def _fetch_lever(slug: str) -> list[dict[str, Any]]:
    api_url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
    logger.info(f"[Lever API] Fetching {api_url}")
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        resp = await client.get(api_url, headers=HEADERS)
        resp.raise_for_status()
        data = resp.json()
        jobs = []
        for j in data:
            cats = j.get("categories", {})
            desc_parts = [j.get("descriptionPlain", "")]
            for lst in j.get("lists", []):
                desc_parts.append(lst.get("text", "") + ": " + _strip_html(lst.get("content", "")))
            jobs.append({
                "title": j.get("text", "Untitled Role"),
                "location": cats.get("location", "Remote / Flexible"),
                "department": cats.get("team") or cats.get("department"),
                "job_url": j.get("hostedUrl", ""),
                "description": "\n".join(p for p in desc_parts if p),
            })
        logger.info(f"[Lever API] Extracted {len(jobs)} jobs for slug '{slug}'")
        return jobs


async def _fetch_ashby(slug: str) -> list[dict[str, Any]]:
    api_url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}"
    logger.info(f"[Ashby API] Fetching {api_url}")
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        resp = await client.get(api_url, headers=HEADERS)
        resp.raise_for_status()
        data = resp.json()
        jobs = []
        for j in data.get("jobs", []):
            jobs.append({
                "title": j.get("title", "Untitled Role"),
                "location": j.get("location", "Remote / Flexible"),
                "department": j.get("department"),
                "job_url": j.get("jobUrl", ""),
                "description": _strip_html(j.get("descriptionHtml", "") or j.get("descriptionPlain", "")),
            })
        logger.info(f"[Ashby API] Extracted {len(jobs)} jobs for slug '{slug}'")
        return jobs


def _sync_playwright_render(url: str) -> str:
    """
    Runs Playwright synchronously in a worker thread to avoid Windows SelectorEventLoop
    NotImplementedError inside Uvicorn.
    """
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent=HEADERS["User-Agent"])
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(3000)
        content = page.content()
        browser.close()
        return content


async def _render_page_html(url: str) -> str:
    """Fetches HTML via httpx and falls back to threaded Playwright Chromium if JS-rendered or blocked."""
    html_content = ""
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=HEADERS)
            logger.info(f"[HTTP] GET {url} -> status {resp.status_code} ({len(resp.text)} bytes)")
            if resp.status_code == 200:
                html_content = resp.text
    except Exception as e:
        logger.warning(f"[HTTP] Fetch failed for {url}: {e}")

    soup = BeautifulSoup(html_content, "html.parser") if html_content else None
    text_len = len(soup.get_text(strip=True)) if soup else 0

    if text_len < 500:
        logger.info(f"[Playwright] Rendering page via thread worker: {url} (initial text_len={text_len})")
        try:
            rendered = await asyncio.to_thread(_sync_playwright_render, url)
            if rendered:
                html_content = rendered
            logger.info(f"[Playwright] Rendered {len(html_content)} bytes from {url}")
        except Exception as e:
            logger.warning(f"[Playwright] Render failed for {url}: {e}")

    return html_content


def _find_best_link(soup: BeautifulSoup, base_url: str, keywords: tuple[str, ...]) -> str | None:
    for a in soup.find_all("a", href=True):
        href = a["href"]
        label = " ".join(a.get_text().split()).lower()
        if any(k in href.lower() or k in label for k in keywords):
            candidate = urljoin(base_url, href)
            if candidate.startswith("http") and candidate.rstrip("/") != base_url.rstrip("/"):
                return candidate
    return None


async def _try_embedded_ats(html_content: str) -> tuple[ATSType, list[dict[str, Any]]] | None:
    gh_match = re.search(r"https?://(?:boards|job-boards)\.greenhouse\.io/([a-zA-Z0-9_-]+)", html_content)
    if gh_match:
        try:
            jobs = await _fetch_greenhouse(gh_match.group(1))
            if jobs:
                logger.info(f"[JobScraper] Pivoted to embedded Greenhouse board '{gh_match.group(1)}'")
                return ATSType.GREENHOUSE, jobs
        except Exception as e:
            logger.warning(f"[JobScraper] Embedded Greenhouse pivot failed: {e}")

    lever_match = re.search(r"https?://jobs\.lever\.co/([a-zA-Z0-9_-]+)", html_content)
    if lever_match:
        try:
            jobs = await _fetch_lever(lever_match.group(1))
            if jobs:
                logger.info(f"[JobScraper] Pivoted to embedded Lever board '{lever_match.group(1)}'")
                return ATSType.LEVER, jobs
        except Exception as e:
            logger.warning(f"[JobScraper] Embedded Lever pivot failed: {e}")

    ashby_match = re.search(r"https?://jobs\.ashbyhq\.com/([a-zA-Z0-9_-]+)", html_content)
    if ashby_match:
        try:
            jobs = await _fetch_ashby(ashby_match.group(1))
            if jobs:
                logger.info(f"[JobScraper] Pivoted to embedded Ashby board '{ashby_match.group(1)}'")
                return ATSType.ASHBY, jobs
        except Exception as e:
            logger.warning(f"[JobScraper] Embedded Ashby pivot failed: {e}")

    return None


async def _fetch_custom_page(careers_url: str) -> tuple[ATSType, list[dict[str, Any]], str]:
    """
    Multi-hop careers discovery:
    1. If a root domain (e.g. tcs.com) is given, finds its Careers page (or probes /careers).
    2. Checks if the Careers page links to an ATS board (Greenhouse/Lever/Ashby) or a "Search Jobs / Open Positions" portal.
    3. Extracts clean page text & links for Agent 1 to filter against Samarth's profile.
    """
    target_url = careers_url
    html_content = await _render_page_html(target_url)

    parsed = urlparse(target_url)
    # Step 1: Root domain -> Careers page
    if parsed.path in ("", "/"):
        discovered_career_url = None
        if html_content:
            soup = BeautifulSoup(html_content, "html.parser")
            discovered_career_url = _find_best_link(
                soup,
                target_url,
                ("career", "jobs", "join-us", "joinus", "openings", "hiring", "ibegin", "greenhouse", "lever", "ashby"),
            )
        if not discovered_career_url:
            discovered_career_url = f"{parsed.scheme}://{parsed.netloc}/careers"

        logger.info(f"[JobScraper] Root domain '{target_url}' -> following careers URL: {discovered_career_url}")
        target_url = discovered_career_url
        career_html = await _render_page_html(target_url)
        if career_html:
            html_content = career_html

    if not html_content:
        logger.warning(f"[JobScraper] Empty HTML returned for {target_url}")
        return ATSType.CUSTOM, [], ""

    # Check embedded ATS on careers page
    ats_pivot = await _try_embedded_ats(html_content)
    if ats_pivot:
        return ats_pivot[0], ats_pivot[1], ""

    # Step 2: Check if careers page has a "Search Jobs / View Openings" sub-portal link
    soup = BeautifulSoup(html_content, "html.parser")
    listings_url = _find_best_link(
        soup,
        target_url,
        ("search jobs", "view jobs", "open positions", "all jobs", "explore jobs", "job search", "ibegin", "myworkdayjobs", "greenhouse", "lever", "ashby"),
    )
    if listings_url and listings_url.rstrip("/") != target_url.rstrip("/"):
        logger.info(f"[JobScraper] Careers page '{target_url}' -> following job listings link: {listings_url}")
        listings_html = await _render_page_html(listings_url)
        if listings_html and len(listings_html) > 500:
            ats_pivot2 = await _try_embedded_ats(listings_html)
            if ats_pivot2:
                return ats_pivot2[0], ats_pivot2[1], ""
            target_url = listings_url
            html_content = listings_html
            soup = BeautifulSoup(html_content, "html.parser")

    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    links_summary = []
    seen_urls = set()
    for a in soup.find_all("a", href=True):
        href = urljoin(target_url, a["href"])
        label = " ".join(a.get_text().split())
        if label and len(label) > 3 and href not in seen_urls and href.startswith("http"):
            seen_urls.add(href)
            links_summary.append(f"- [{label}]({href})")

    page_text = " ".join(soup.get_text(separator=" ").split())
    logger.info(
        f"[JobScraper] Custom page parsed for {target_url}: {len(page_text)} text chars, {len(links_summary)} links"
    )
    if len(page_text) < 300 or (len(page_text) < 600 and "access denied" in page_text.lower()):
        logger.warning(f"[JobScraper] Blocked or empty content at {target_url} ({len(page_text)} chars)")
        return detect_ats_type(target_url), [], ""

    combined = f"CAREERS URL: {target_url}\nPAGE TEXT:\n{page_text[:10000]}\n\nEXTRACTED LINKS:\n" + "\n".join(links_summary[:120])
    return detect_ats_type(target_url), [], combined


async def scrape_company_jobs(careers_url: str) -> dict[str, Any]:
    """
    Main entry point to scrape jobs from a company's career URL.
    Returns { "ats_type": ATSType, "jobs": list[dict], "raw_content": str, "normalized_url": str }.
    """
    normalized_url = normalize_careers_url(careers_url)
    ats = detect_ats_type(normalized_url)
    slug = _extract_slug(normalized_url)
    logger.info(f"[JobScraper] Scanning '{normalized_url}' (detected ATS={ats.value}, slug='{slug}')")

    try:
        if ats == ATSType.GREENHOUSE and slug:
            jobs = await _fetch_greenhouse(slug)
            return {"ats_type": ats, "jobs": jobs, "raw_content": "", "normalized_url": normalized_url}
        elif ats == ATSType.LEVER and slug:
            jobs = await _fetch_lever(slug)
            return {"ats_type": ats, "jobs": jobs, "raw_content": "", "normalized_url": normalized_url}
        elif ats == ATSType.ASHBY and slug:
            jobs = await _fetch_ashby(slug)
            return {"ats_type": ats, "jobs": jobs, "raw_content": "", "normalized_url": normalized_url}
    except Exception as e:
        logger.warning(f"[JobScraper] Direct ATS API failed for {normalized_url} ({ats}): {e}, falling back to page scrape")

    detected_ats, jobs, raw_content = await _fetch_custom_page(normalized_url)
    return {
        "ats_type": detected_ats,
        "jobs": jobs,
        "raw_content": raw_content,
        "normalized_url": normalized_url,
    }
