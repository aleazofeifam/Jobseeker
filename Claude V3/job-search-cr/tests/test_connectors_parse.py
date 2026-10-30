"""Pruebas de parseo de conectores con fixtures (sin red)."""
from datetime import date, timedelta

from job_search.sources.ats_public import (
    parse_ashby, parse_greenhouse, parse_lever, parse_smartrecruiters,
)
from job_search.sources.bigtech import parse_amazon, parse_microsoft
from job_search.sources.boards import parse_himalayas, parse_remoteok, parse_wwr_rss
from job_search.sources.workday import parse_workday, parse_workday_posted


def test_parse_greenhouse():
    payload = {"jobs": [{
        "id": 123, "title": "Enterprise Account Executive",
        "absolute_url": "https://boards.greenhouse.io/acme/jobs/123",
        "location": {"name": "Remote - Costa Rica"},
        "content": "<p>Sell <b>data</b> platform</p>",
        "departments": [{"name": "Sales"}],
        "first_published": "2026-07-01T10:00:00-04:00",
    }]}
    jobs = parse_greenhouse(payload)
    assert len(jobs) == 1
    j = jobs[0]
    assert j.source_job_id == "123"
    assert j.location_text == "Remote - Costa Rica"
    assert "Sell data platform" in j.description
    assert j.posted_date == date(2026, 7, 1)


def test_parse_lever():
    payload = [{
        "id": "ab-1", "text": "Sales Director LATAM",
        "hostedUrl": "https://jobs.lever.co/acme/ab-1",
        "categories": {"location": "Remote - LATAM", "team": "Sales",
                       "commitment": "Full-time"},
        "workplaceType": "remote",
        "createdAt": 1751500800000,
        "descriptionPlain": "Lead LATAM sales.",
    }]
    jobs = parse_lever(payload)
    assert len(jobs) == 1
    assert jobs[0].workplace_hint == "remote"
    assert jobs[0].location_text == "Remote - LATAM"


def test_parse_ashby():
    payload = {"jobs": [{
        "id": "x1", "title": "Customer Success Director",
        "jobUrl": "https://jobs.ashbyhq.com/acme/x1",
        "location": "Remote", "isRemote": True,
        "department": "Customer Success",
        "publishedAt": "2026-07-10T00:00:00Z",
        "descriptionPlain": "Own retention and expansion.",
    }]}
    jobs = parse_ashby(payload)
    assert len(jobs) == 1
    assert jobs[0].workplace_hint == "remote"


def test_parse_smartrecruiters():
    payload = {"content": [{
        "id": "744", "name": "Country Manager",
        "location": {"city": "San José", "country": "cr"},
        "releasedDate": "2026-07-05T08:00:00.000Z",
    }]}
    jobs = parse_smartrecruiters(payload, "acme")
    assert len(jobs) == 1
    assert "jobs.smartrecruiters.com/acme/744" in jobs[0].application_url
    assert "San José" in jobs[0].location_text


def test_parse_workday_and_posted():
    today = date(2026, 7, 18)
    assert parse_workday_posted("Posted Today", today) == today
    assert parse_workday_posted("Posted 3 Days Ago", today) == today - timedelta(days=3)
    assert parse_workday_posted("Posted 30+ Days Ago", today) == today - timedelta(days=31)
    payload = {"jobPostings": [{
        "title": "Account Executive", "externalPath": "/job/CR-San-Jose/AE_R-1",
        "locationsText": "Costa Rica", "postedOn": "Posted Yesterday",
        "bulletFields": ["R-1"],
    }], "total": 1}
    jobs = parse_workday(payload, "redhat.wd5.myworkdayjobs.com", "jobs")
    assert jobs[0].application_url == \
        "https://redhat.wd5.myworkdayjobs.com/en-US/jobs/job/CR-San-Jose/AE_R-1"
    assert jobs[0].source_job_id == "R-1"


def test_parse_microsoft():
    payload = {"operationResult": {"result": {"jobs": [{
        "jobId": "17777", "title": "Account Executive",
        "postingDate": "2026-07-08T00:00:00+00:00",
        "properties": {"locations": ["San José, Costa Rica"],
                       "profession": "Sales",
                       "workSiteFlexibility": "Up to 50% work from home"},
    }]}}}
    jobs = parse_microsoft(payload)
    assert len(jobs) == 1
    assert jobs[0].workplace_hint == "hybrid"
    assert "17777" in jobs[0].application_url


def test_parse_amazon():
    payload = {"jobs": [{
        "id_icims": "290", "title": "Sales Manager",
        "job_path": "/en/jobs/290/sales-manager",
        "location": "San Jose, Costa Rica",
        "posted_date": "July 2, 2026",
        "description_short": "Lead AWS sales.",
    }]}
    jobs = parse_amazon(payload)
    assert len(jobs) == 1
    assert jobs[0].application_url.startswith("https://www.amazon.jobs/")
    assert jobs[0].posted_date == date(2026, 7, 2)


def test_parse_remoteok_skips_legal_and_filters():
    payload = [
        {"legal": "aviso"},
        {"id": "1", "position": "Account Executive", "company": "Acme",
         "url": "https://remoteok.com/remote-jobs/1", "location": "Worldwide",
         "date": "2026-07-11T00:00:00+00:00", "description": "Sell SaaS",
         "salary_min": 90000, "salary_max": 120000},
        {"id": "2", "position": "Rust Engineer", "company": "Acme",
         "url": "https://remoteok.com/remote-jobs/2", "location": "Worldwide",
         "date": "2026-07-11T00:00:00+00:00", "description": "Write Rust"},
    ]
    jobs = parse_remoteok(payload)
    urls = {j.application_url for j in jobs}
    assert "https://remoteok.com/remote-jobs/1" in urls
    assert all(j.title != "" for j in jobs)


def test_parse_wwr_rss():
    xml = """<?xml version="1.0"?><rss><channel>
      <item><title>Acme: Senior Account Executive</title>
        <link>https://weworkremotely.com/jobs/acme-ae</link>
        <region>Latin America</region>
        <pubDate>Fri, 10 Jul 2026 12:00:00 +0000</pubDate>
        <description>Sell to LATAM enterprises</description></item>
    </channel></rss>"""
    jobs = parse_wwr_rss(xml)
    assert len(jobs) == 1
    assert jobs[0].employer_name == "Acme"
    assert jobs[0].title == "Senior Account Executive"
    assert jobs[0].remote_region_hint == "Latin America"


def test_parse_himalayas():
    payload = {"jobs": [{
        "title": "Sales Director", "companyName": "Acme",
        "applicationLink": "https://himalayas.app/companies/acme/jobs/sd",
        "locationRestrictions": ["Costa Rica", "Mexico"],
        "pubDate": 1752105600, "excerpt": "Lead sales",
    }]}
    jobs = parse_himalayas(payload)
    assert len(jobs) == 1
    assert "Costa Rica" in jobs[0].location_text
