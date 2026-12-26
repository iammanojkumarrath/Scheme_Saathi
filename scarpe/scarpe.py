#!/usr/bin/env python3
"""Scrape public pages from the JanSathi portal list with Playwright.

Each output row represents one visited page. The scraper follows same-host
HTML links up to ``--max-depth`` and never submits forms or enters credentials.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urldefrag, urljoin, urlparse

from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError


ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT = ROOT / "data/site/jansathi_official_portals_students_farmers_housing_jobs.csv"
DEFAULT_OUTPUT = ROOT / "data/information.csv"
SKIP_PATH_PARTS = (
    "/login", "/logout", "/signin", "/sign-in", "/register", "/registration",
    "/dashboard", "/profile", "/account", "/admin", "/otp", "/forgot-password",
)
SKIP_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".zip",
    ".jpg", ".jpeg", ".png", ".gif", ".svg", ".mp4", ".mp3", ".css", ".js",
}


def normalized_url(url: str) -> str:
    url, _fragment = urldefrag(url.strip())
    parsed = urlparse(url)
    return parsed._replace(scheme=parsed.scheme.lower(), netloc=parsed.netloc.lower()).geturl()


def should_skip(url: str) -> bool:
    parsed = urlparse(url)
    path = parsed.path.lower()
    if parsed.scheme not in {"http", "https"}:
        return True
    if any(part in path for part in SKIP_PATH_PARTS):
        return True
    return Path(path).suffix.lower() in SKIP_EXTENSIONS


def read_portals(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        required = {"Official_URL", "Portal_Name"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"Input CSV must contain columns: {', '.join(sorted(required))}")
        return [
            {str(k): (v or "").strip() for k, v in row.items() if k is not None}
            for row in reader
            if (row.get("Official_URL") or "").strip()
        ]


async def page_data(page: Any, url: str, timeout_ms: int) -> dict[str, Any]:
    status: int | None = None
    error = ""
    try:
        response = await page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
        status = response.status if response else None
        try:
            await page.wait_for_load_state("networkidle", timeout=min(timeout_ms, 5000))
        except PlaywrightTimeoutError:
            pass
    except Exception as exc:  # preserve failed URLs in the output
        error = f"{type(exc).__name__}: {exc}"[:1000]

    current_url = page.url if page.url and page.url != "about:blank" else url
    if error:
        return {"page_url": current_url, "http_status": status, "page_title": "",
                "meta_description": "", "headings": [], "page_text": "",
                "links": [], "error": error}
    try:
        values = await page.evaluate("""() => {
          const clean = s => (s || '').replace(/\\s+/g, ' ').trim();
          const body = document.body;
          const links = Array.from(document.querySelectorAll('a[href]')).map(a => ({
            text: clean(a.innerText || a.textContent), url: a.href
          })).filter(x => x.url && x.text).slice(0, 500);
          return {
            title: clean(document.title),
            description: clean(document.querySelector('meta[name="description"]')?.content),
            headings: Array.from(document.querySelectorAll('h1,h2,h3,h4')).map(e => clean(e.innerText || e.textContent)).filter(Boolean).slice(0, 200),
            text: clean(body?.innerText || body?.textContent).slice(0, 100000),
            links
          };
        }""")
        return {"page_url": current_url, "http_status": status,
                "page_title": values["title"], "meta_description": values["description"],
                "headings": values["headings"], "page_text": values["text"],
                "links": values["links"], "error": ""}
    except Exception as exc:
        return {"page_url": current_url, "http_status": status, "page_title": "",
                "meta_description": "", "headings": [], "page_text": "",
                "links": [], "error": f"{type(exc).__name__}: {exc}"[:1000]}


async def scrape_portal(browser: Any, portal: dict[str, str], args: argparse.Namespace) -> list[dict[str, Any]]:
    start_url = normalized_url(portal["Official_URL"])
    host = (urlparse(start_url).hostname or "").lower()
    context = await browser.new_context(ignore_https_errors=True, user_agent=args.user_agent)
    page = await context.new_page()
    queue: deque[tuple[str, int]] = deque([(start_url, 0)])
    visited: set[str] = set()
    rows: list[dict[str, Any]] = []
    while queue and len(visited) < args.max_pages_per_site:
        url, depth = queue.popleft()
        url = normalized_url(url)
        parsed = urlparse(url)
        if url in visited or should_skip(url) or (parsed.hostname or "").lower() != host:
            continue
        visited.add(url)
        scraped = await page_data(page, url, args.timeout_ms)
        row: dict[str, Any] = {**portal, **scraped,
                               "crawl_depth": depth,
                               "scraped_at_utc": datetime.now(timezone.utc).isoformat()}
        row["headings"] = json.dumps(row["headings"], ensure_ascii=False)
        row["links"] = json.dumps(row["links"], ensure_ascii=False)
        rows.append(row)
        if depth < args.max_depth:
            for link in scraped["links"]:
                target = normalized_url(urljoin(scraped["page_url"], link["url"]))
                target_parsed = urlparse(target)
                if (target_parsed.hostname or "").lower() == host and target not in visited and not should_skip(target):
                    queue.append((target, depth + 1))
        print(f"[{portal.get('Category', '')}] {scraped['http_status'] or 'ERR'} {scraped['page_url']}", flush=True)
    await context.close()
    return rows


async def run(args: argparse.Namespace) -> None:
    portals = read_portals(args.input)
    if not portals:
        raise ValueError(f"No portal URLs found in {args.input}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    all_rows: list[dict[str, Any]] = []
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        try:
            for portal in portals:
                try:
                    all_rows.extend(await scrape_portal(browser, portal, args))
                except Exception as exc:
                    all_rows.append({**portal, "page_url": portal["Official_URL"], "http_status": None,
                                     "page_title": "", "meta_description": "", "headings": "[]",
                                     "page_text": "", "links": "[]", "crawl_depth": 0,
                                     "scraped_at_utc": datetime.now(timezone.utc).isoformat(),
                                     "error": f"{type(exc).__name__}: {exc}"[:1000]})
                    print(f"[ERROR] {portal['Official_URL']}: {exc}", flush=True)
        finally:
            await browser.close()
    columns = list(portals[0].keys()) + ["page_url", "http_status", "page_title", "meta_description",
                                               "headings", "page_text", "links", "crawl_depth",
                                               "scraped_at_utc", "error"]
    # Preserve any additional metadata columns consistently.
    columns = list(dict.fromkeys(k for row in all_rows for k in row.keys()))
    with args.output.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(all_rows)
    successes = sum(not row.get("error") for row in all_rows)
    print(f"Saved {len(all_rows)} page rows ({successes} successful) to {args.output}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--max-depth", type=int, default=1,
                        help="same-host link depth beyond each listed URL (default: 1)")
    parser.add_argument("--max-pages-per-site", type=int, default=60)
    parser.add_argument("--timeout-ms", type=int, default=30000)
    parser.add_argument("--user-agent", default="JanSathiPublicPortalResearch/1.0 (+public-page indexing)")
    args = parser.parse_args()
    if args.max_depth < 0 or args.max_pages_per_site < 1:
        parser.error("--max-depth must be >= 0 and --max-pages-per-site must be >= 1")
    args.input = args.input.resolve()
    args.output = args.output.resolve()
    return args


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
