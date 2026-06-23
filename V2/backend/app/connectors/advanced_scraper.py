import logging
import asyncio
from typing import AsyncGenerator
from urllib.parse import urlparse
from pydantic import BaseModel

from scrapling import Fetcher
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

from app.models.raw_record import RawJobRecord
from app.models.job import Job

logger = logging.getLogger(__name__)

class ScrapedJob(BaseModel):
    title: str
    company: str
    location: str
    description: str
    apply_url: str

class AdvancedScraperConnector:
    """
    A generic connector that uses Scrapling to bypass anti-bot protections
    and Crawl4AI to convert the DOM into clean Markdown.
    Used for Official Careers Pages that don't have a structured API.
    """
    
    async def fetch_jobs_for_company(self, company_url: str) -> AsyncGenerator[dict, None]:
        """
        1. Uses Scrapling to fetch the main careers page.
        2. Extracts links that look like job postings.
        3. Uses Crawl4AI to render and extract Markdown from each job posting.
        """
        logger.info(f"Advanced Scraping initialized for URL: {company_url}")
        
        # Phase 1: Fetch links using Scrapling (stealthy)
        fetcher = Fetcher()
        try:
            page = fetcher.get(company_url)
            # Find all links that might be job postings
            # This is a generic heuristic; specific ATS may need specific patterns
            all_links = page.css('a::attr(href)')
            
            job_links = []
            domain = f"{urlparse(company_url).scheme}://{urlparse(company_url).netloc}"
            
            for link in all_links:
                href = link.strip()
                if not href: continue
                # Basic heuristic: contains job, careers, role, or posting
                if any(k in href.lower() for k in ['/job/', '/careers/', '/role/', '/position/', '/posting/']):
                    full_url = href if href.startswith('http') else f"{domain}{href if href.startswith('/') else '/' + href}"
                    if full_url not in job_links:
                        job_links.append(full_url)
                        
            logger.info(f"Found {len(job_links)} potential job links via Scrapling on {company_url}")
            
        except Exception as e:
            logger.error(f"Scrapling failed for {company_url}: {e}")
            return
            
        # Limit to 10 for safety during generic scrapes
        job_links = job_links[:10]
        
        # Phase 2: Extract Markdown using Crawl4AI (headless browser)
        browser_config = BrowserConfig(headless=True, verbose=False)
        run_config = CrawlerRunConfig(
            markdown_generator=DefaultMarkdownGenerator(),
            wait_until="networkidle"
        )
        
        async with AsyncWebCrawler(config=browser_config) as crawler:
            for job_url in job_links:
                try:
                    logger.info(f"Crawl4AI scraping job URL: {job_url}")
                    result = await crawler.arun(url=job_url, config=run_config)
                    if result.success:
                        yield {
                            "source_url": job_url,
                            "markdown": result.markdown_v2.raw_markdown,
                            "title": result.metadata.get("title", "Unknown Title"),
                            # Try to extract location from metadata or assume unknown
                            "location": "unknown" 
                        }
                    else:
                        logger.warning(f"Crawl4AI failed for {job_url}: {result.error_message}")
                except Exception as e:
                    logger.error(f"Error crawling {job_url}: {e}")
                    
    def map_to_job(self, payload: dict, company_name: str, fallback_slug: str = None) -> Job:
        """Maps the generic scraped Markdown into a structured Job."""
        url = payload.get("source_url", "")
        
        # Since we use a generic scraper, the ID is just a hash of the URL
        import hashlib
        job_id = hashlib.md5(url.encode()).hexdigest()
        
        title = payload.get("title", "")
        # Clean up title if it contains the company name
        title = title.replace(company_name, "").replace("|", "").replace("-", "").strip()
        if not title:
            title = "Job Posting"
            
        return Job(
            canonical_fingerprint="unknown",
            canonical_id="unknown",
            title=title,
            company=company_name,
            location_raw=payload.get("location", "unknown"),
            remote_scope="unknown", # will be inferred
            employment_type="full-time",
            apply_url=url,
            source_url=url,
            source_job_id=job_id,
            description=payload.get("markdown", ""),
            description_clean=payload.get("markdown", ""),
            source="official_careers_page",
            raw_payload=payload
        )
