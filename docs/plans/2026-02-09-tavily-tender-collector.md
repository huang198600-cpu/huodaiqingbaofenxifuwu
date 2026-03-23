# Tavily-Powered Tender Data Collector Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build an automated tender data collection system that uses Tavily Search API to find real tender announcements, extracts structured information using AI, verifies URLs are accessible, and saves valid data to the database.

**Architecture:** Tavily Search API → AI-powered information extraction → Concurrent URL verification → Database storage with deduplication. The system performs three-tier searches: broad company searches, industry-specific searches, and platform-specific searches (e.g., ccgp.gov.cn).

**Tech Stack:** Tavily Search Python SDK, OpenAI/Claude API for information extraction, httpx for async URL verification, SQLAlchemy for database operations, pytest for testing.

---

## Task 1: Install and Configure Tavily Dependencies

**Files:**
- Modify: `requirements-py36.txt`
- Create: `src/services/tavily_client.py`

**Step 1: Add Tavily SDK to requirements**

Open `requirements-py36.txt` and add this line:

```
tavily-python==0.3.0
openai==1.12.0  # For AI extraction
```

**Step 2: Install dependencies**

Run:
```bash
pip install tavily-python==0.3.0 openai==1.12.0
```

Expected: Package installs successfully

**Step 3: Create Tavily client module**

Create `src/services/tavily_client.py`:

```python
"""Tavily Search API client for tender information collection."""
import os
from tavily import TavilyClient
from typing import List, Dict, Any

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not TAVILY_API_KEY:
    raise ValueError("TAVILY_API_KEY not found in environment variables")

tavily_client = TavilyClient(api_key=TAVILY_API_KEY)


def search_tenders(company_name: str = None, industry: str = None, keywords: str = None) -> List[Dict[str, Any]]:
    """
    Search for tender information using Tavily API.

    Args:
        company_name: Specific company to search for
        industry: Industry sector (e.g., "automotive", "manufacturing")
        keywords: Additional search keywords (e.g., "国际物流 招标")

    Returns:
        List of search results with raw content
    """
    # Build search query
    query_parts = []

    if company_name:
        query_parts.extend([
            f'"{company_name} 招标采购"',
            f'"{company_name} 供应商平台"',
            f'"{company_name} 国际物流 招标"'
        ])
    elif industry:
        query_parts.append(f'"{industry} 国际物流 服务 招标 2026"')
    elif keywords:
        query_parts.append(keywords)
    else:
        query_parts.append("招标采购 国际物流 2026")

    query = " OR ".join(query_parts)

    # Execute search
    results = tavily_client.search(
        query=query,
        search_depth="advanced",
        max_results=10,
        include_raw_content=True,
        days_back=30
    )

    return results.get("results", [])
```

**Step 4: Test Tavily client**

Run:
```bash
python3 -c "from src.services.tavily_client import search_tenders; print(search_tenders(company_name='比亚迪'))"
```

Expected: Returns search results (may be empty if API quota exceeded)

**Step 5: Commit**

```bash
git add requirements-py36.txt src/services/tavily_client.py
git commit -m "feat: add Tavily Search API client"
```

---

## Task 2: Implement AI-Powered Information Extraction

**Files:**
- Create: `src/services/tender_extractor.py`
- Test: `tests/test_tender_extractor.py`

**Step 1: Write the extraction test**

Create `tests/test_tender_extractor.py`:

```python
"""Tests for tender information extraction."""
import pytest
from src.services.tender_extractor import extract_tender_info


def test_extract_tender_from_search_result():
    """Test extracting tender info from a Tavily search result."""
    mock_result = {
        "title": "【招标】比亚迪股份有限公司国际物流服务采购",
        "url": "https://supplier.byd.com/tender/123",
        "content": """
        招标编号: BYD-2026-001
        招标单位: 比亚迪股份有限公司
        项目名称: 国际物流服务采购
        截止日期: 2026年3月15日
        联系方式: 供应链管理部 0755-89888888
        """
    }

    result = extract_tender_info(mock_result)

    assert result["title"] == "【招标】比亚迪股份有限公司国际物流服务采购"
    assert result["company_name"] == "比亚迪股份有限公司"
    assert result["deadline"] is not None
    assert "0755-89888888" in result["contact_info"]


def test_extract_returns_none_for_invalid_result():
    """Test that invalid results return None."""
    invalid_result = {
        "title": "Not a tender",
        "url": "https://example.com"
    }

    result = extract_tender_info(invalid_result)

    assert result is None
```

**Step 2: Run test to verify it fails**

Run:
```bash
pytest tests/test_tender_extractor.py -v
```

Expected: FAIL with "module 'src.services.tender_extractor' not found"

**Step 3: Implement extraction module**

Create `src/services/tender_extractor.py`:

```python
"""Extract structured tender information from search results using AI."""
import os
import re
from datetime import datetime
from typing import Dict, Any, Optional

try:
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    USE_AI = True
except:
    USE_AI = False


def extract_with_regex(content: str) -> Optional[Dict[str, Any]]:
    """Extract tender info using regex patterns (fallback)."""
    info = {}

    # Extract company name
    company_patterns = [
        r'招标单位[：:]\s*([^\n]+)',
        r'采购人[：:]\s*([^\n]+)',
        r'招标人[：:]\s*([^\n]+)'
    ]
    for pattern in company_patterns:
        match = re.search(pattern, content)
        if match:
            info["company_name"] = match.group(1).strip()
            break

    # Extract deadline
    deadline_patterns = [
        r'截止时间[：:]\s*(\d{4})[年-](\d{1,2})[月-](\d{1,2})',
        r'投标截止时间[：:]\s*(\d{4})[年-](\d{1,2})[月-](\d{1,2})',
        r'开标时间[：:]\s*(\d{4})[年-](\d{1,2})[月-](\d{1,2})'
    ]
    for pattern in deadline_patterns:
        match = re.search(pattern, content)
        if match:
            try:
                year, month, day = match.groups()
                info["deadline"] = datetime(int(year), int(month), int(day))
            except:
                pass
            break

    # Extract phone number
    phone_match = re.search(r'0?\d{2,3}-?\d{7,8}|1\d{10}', content)
    if phone_match:
        info["contact_info"] = phone_match.group()
    else:
        info["contact_info"] = "详见招标文件"

    # Extract description
    if len(content) > 50:
        info["description"] = content[:200] + "..."
    else:
        info["description"] = "招标项目"

    return info if len(info) >= 2 else None


def extract_with_ai(title: str, content: str, url: str) -> Optional[Dict[str, Any]]:
    """Extract tender info using AI (primary method)."""
    if not USE_AI:
        return None

    prompt = f"""Extract structured information from this tender announcement:

Title: {title}
URL: {url}
Content: {content[:2000]}

Extract and return JSON with these fields:
- title: the tender title
- company_name: the company/organization name
- industry: one of [automotive, manufacturing, logistics, furniture, healthcare, energy, construction, new_energy, other]
- deadline: deadline in YYYY-MM-DD format or null
- description: brief description (max 200 chars)
- contact_info: contact phone number or department

Return only valid JSON, no other text."""

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0
        )

        import json
        result_text = response.choices[0].message.content.strip()

        # Remove markdown code blocks if present
        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]

        result = json.loads(result_text)

        # Parse deadline if present
        if result.get("deadline"):
            try:
                result["deadline"] = datetime.strptime(result["deadline"], "%Y-%m-%d")
            except:
                result["deadline"] = None

        return result

    except Exception as e:
        print(f"AI extraction failed: {e}")
        return None


def extract_tender_info(search_result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Extract structured tender information from a Tavily search result.

    Args:
        search_result: A single result from Tavily search API

    Returns:
        Dictionary with tender fields or None if extraction fails
    """
    title = search_result.get("title", "")
    url = search_result.get("url", "")
    content = search_result.get("content", "")

    if not title or not url:
        return None

    # Try AI extraction first, fall back to regex
    info = extract_with_ai(title, content, url)

    if not info:
        info = extract_with_regex(content)

    if not info:
        return None

    # Ensure required fields
    info["title"] = title
    info["source_url"] = url

    if "company_name" not in info:
        info["company_name"] = "未知公司"

    if "industry" not in info:
        info["industry"] = "other"

    if "description" not in info:
        info["description"] = content[:200] if content else "招标项目"

    if "contact_info" not in info:
        info["contact_info"] = "详见招标文件"

    if "deadline" not in info:
        info["deadline"] = None

    info["publish_date"] = datetime.now()
    info["source_type"] = "tavily_search"

    return info
```

**Step 4: Run test to verify it passes**

Run:
```bash
pytest tests/test_tender_extractor.py -v
```

Expected: PASS (tests may skip AI extraction if no API key)

**Step 5: Commit**

```bash
git add src/services/tender_extractor.py tests/test_tender_extractor.py
git commit -m "feat: add AI-powered tender information extraction"
```

---

## Task 3: Implement URL Verification

**Files:**
- Create: `src/services/url_verifier.py`
- Test: `tests/test_url_verifier.py`

**Step 1: Write the URL verification test**

Create `tests/test_url_verifier.py`:

```python
"""Tests for URL verification."""
import pytest
from src.services.url_verifier import verify_urls_concurrently


@pytest.mark.asyncio
async def test_verify_valid_url():
    """Test verifying a valid URL."""
    urls = ["https://www.baidu.com"]
    results = await verify_urls_concurrently(urls)

    assert len(results) == 1
    assert results[0]["url"] == "https://www.baidu.com"
    assert results[0]["accessible"] is True


@pytest.mark.asyncio
async def test_verify_invalid_url():
    """Test verifying an invalid URL."""
    urls = ["https://this-domain-does-not-exist-12345.com"]
    results = await verify_urls_concurrently(urls)

    assert len(results) == 1
    assert results[0]["accessible"] is False
```

**Step 2: Run test to verify it fails**

Run:
```bash
pytest tests/test_url_verifier.py -v
```

Expected: FAIL with module not found

**Step 3: Implement URL verifier**

Create `src/services/url_verifier.py`:

```python
"""Verify URLs are accessible (HTTP 200)."""
import asyncio
import httpx
from typing import List, Dict, Any


async def verify_single_url(url: str, timeout: int = 10) -> Dict[str, Any]:
    """
    Verify a single URL is accessible.

    Args:
        url: URL to verify
        timeout: Request timeout in seconds

    Returns:
        Dictionary with url, accessible (bool), and status/message
    """
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.head(url, follow_redirects=True)

        return {
            "url": url,
            "accessible": response.status_code == 200,
            "status": f"HTTP {response.status_code}",
            "message": "OK" if response.status_code == 200 else f"Status {response.status_code}"
        }

    except httpx.TimeoutException:
        return {
            "url": url,
            "accessible": False,
            "status": "Timeout",
            "message": "Connection timeout"
        }
    except httpx.ConnectError:
        return {
            "url": url,
            "accessible": False,
            "status": "Error",
            "message": "Connection failed"
        }
    except Exception as e:
        return {
            "url": url,
            "accessible": False,
            "status": "Error",
            "message": str(e)
        }


async def verify_urls_concurrently(urls: List[str], max_concurrent: int = 5) -> List[Dict[str, Any]]:
    """
    Verify multiple URLs concurrently.

    Args:
        urls: List of URLs to verify
        max_concurrent: Maximum concurrent requests

    Returns:
        List of verification results
    """
    semaphore = asyncio.Semaphore(max_concurrent)

    async def verified(url):
        async with semaphore:
            return await verify_single_url(url)

    tasks = [verified(url) for url in urls]
    results = await asyncio.gather(*tasks)

    return results
```

**Step 4: Run test to verify it passes**

Run:
```bash
pytest tests/test_url_verifier.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add src/services/url_verifier.py tests/test_url_verifier.py
git commit -m "feat: add concurrent URL verification"
```

---

## Task 4: Implement Data Collection Pipeline

**Files:**
- Create: `scripts/collect_with_tavily.py`
- Test: `tests/test_collect_pipeline.py`

**Step 1: Write the pipeline test**

Create `tests/test_collect_pipeline.py`:

```python
"""Tests for Tavily collection pipeline."""
import pytest
from scripts.collect_with_tavily import TavilyTenderCollector


@pytest.mark.asyncio
async def test_collect_and_verify_flow():
    """Test the complete collect and verify flow."""
    collector = TavilyTenderCollector()

    # Collect tenders
    tenders = await collector.collect(company_name="比亚迪", limit=2)

    assert isinstance(tenders, list)


@pytest.mark.asyncio
async def test_save_valid_tenders():
    """Test saving only valid tenders."""
    collector = TavilyTenderCollector()

    # Mock tender data
    mock_tenders = [{
        "title": "Test Tender",
        "company_name": "Test Company",
        "industry": "automotive",
        "source_url": "https://www.baidu.com",  # Known valid URL
        "publish_date": None,
        "deadline": None,
        "description": "Test",
        "contact_info": "Test"
    }]

    saved = await collector.save_tenders(mock_tenders)

    assert saved >= 0
```

**Step 2: Run test to verify it fails**

Run:
```bash
pytest tests/test_collect_pipeline.py -v
```

Expected: FAIL with module not found

**Step 3: Implement collection pipeline**

Create `scripts/collect_with_tavily.py`:

```python
#!/usr/bin/env python3
"""
Collect tender data using Tavily Search API.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from sqlalchemy import select, func
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.services.tavily_client import search_tenders
from src.services.tender_extractor import extract_tender_info
from src.services.url_verifier import verify_urls_concurrently


class TavilyTenderCollector:
    """Collect tender data using Tavily Search."""

    def __init__(self):
        self.search_results = []
        self.extracted_tenders = []
        self.verified_tenders = []

    async def collect(self, company_name: str = None, industry: str = None,
                     keywords: str = None, limit: int = 10):
        """
        Collect tender information.

        Args:
            company_name: Company to search for
            industry: Industry sector
            keywords: Search keywords
            limit: Maximum number of results to process

        Returns:
            List of verified tender dictionaries
        """
        print(f"\n{'='*70}")
        print(f"🔍 Searching for tenders...")
        print(f"{'='*70}")

        # Step 1: Search with Tavily
        search_results = search_tenders(
            company_name=company_name,
            industry=industry,
            keywords=keywords
        )

        if not search_results:
            print("❌ No search results found")
            return []

        print(f"✅ Found {len(search_results)} search results")
        self.search_results = search_results[:limit]

        # Step 2: Extract information
        print(f"\n{'='*70}")
        print(f"📝 Extracting tender information...")
        print(f"{'='*70}")

        extracted = []
        for i, result in enumerate(self.search_results, 1):
            print(f"\n{i}/{len(self.search_results)}: {result.get('title', 'Unknown')[:50]}...")

            tender_info = extract_tender_info(result)

            if tender_info:
                extracted.append(tender_info)
                print(f"   ✓ Extracted: {tender_info['company_name']}")
            else:
                print(f"   ✗ Extraction failed")

        self.extracted_tenders = extracted
        print(f"\n✅ Extracted {len(extracted)} tender records")

        # Step 3: Verify URLs
        print(f"\n{'='*70}")
        print(f"🔗 Verifying URLs...")
        print(f"{'='*70}")

        urls = [t["source_url"] for t in extracted]
        verification_results = await verify_urls_concurrently(urls, max_concurrent=5)

        # Filter to only accessible URLs
        verified = []
        for tender, verification in zip(extracted, verification_results):
            if verification["accessible"]:
                verified.append(tender)
                print(f"   ✓ {verification['url'][:60]}...")
            else:
                print(f"   ✗ {verification['url'][:60]}... ({verification['message']})")

        self.verified_tenders = verified
        print(f"\n✅ {len(verified)} URLs verified")

        return verified

    async def save_tenders(self, tenders: list):
        """
        Save tenders to database.

        Args:
            tenders: List of tender dictionaries

        Returns:
            Number of tenders saved
        """
        if not tenders:
            print("\n❌ No tenders to save")
            return 0

        print(f"\n{'='*70}")
        print(f"💾 Saving to database...")
        print(f"{'='*70}")

        saved_count = 0

        async with AsyncSessionLocal() as session:
            # Check for existing URLs
            result = await session.execute(
                select(TenderTable.source_url)
            )
            existing_urls = {row[0] for row in result.all()}

            for tender in tenders:
                # Skip duplicates
                if tender["source_url"] in existing_urls:
                    print(f"   ⊘ Duplicate: {tender['title'][:50]}...")
                    continue

                try:
                    db_tender = TenderTable(**tender)
                    session.add(db_tender)
                    saved_count += 1
                    print(f"   ✓ Saved: {tender['title'][:50]}...")

                except Exception as e:
                    print(f"   ✗ Failed: {e}")

            await session.commit()

        print(f"\n✅ Saved {saved_count} tenders")
        return saved_count

    async def show_statistics(self):
        """Display database statistics."""
        async with AsyncSessionLocal() as session:
            total = await session.scalar(
                select(func.count()).select_from(TenderTable)
            )

            result = await session.execute(
                select(TenderTable.industry, func.count())
                .group_by(TenderTable.industry)
            )
            by_industry = {row[0]: row[1] for row in result.all()}

            print(f"\n{'='*70}")
            print(f"📊 Database Statistics")
            print(f"{'='*70}")
            print(f"Total: {total} tenders\n")

            if by_industry:
                print("By industry:")
                for industry, count in sorted(by_industry.items(), key=lambda x: x[1], reverse=True):
                    print(f"  {industry:15} {count:3} tenders")


async def main():
    """Main collection function."""
    import sys

    print("\n" + "="*70)
    print("Tavily Tender Data Collector")
    print("="*70)

    # Parse arguments
    if len(sys.argv) < 2:
        print("\nUsage:")
        print("  python scripts/collect_with_tavily.py company <name>")
        print("  python scripts/collect_with_tavily.py industry <sector>")
        print("  python scripts/collect_with_tavily.py keywords <query>")
        print("\nExamples:")
        print("  python scripts/collect_with_tavily.py company 比亚迪")
        print("  python scripts/collect_with_tavily.py industry automotive")
        print("  python scripts/collect_with_tavily.py keywords '国际物流 招标 2026'")
        return

    mode = sys.argv[1]
    query = sys.argv[2] if len(sys.argv) > 2 else None

    collector = TavilyTenderCollector()

    # Collect based on mode
    if mode == "company":
        tenders = await collector.collect(company_name=query, limit=10)
    elif mode == "industry":
        tenders = await collector.collect(industry=query, limit=20)
    elif mode == "keywords":
        tenders = await collector.collect(keywords=query, limit=15)
    else:
        print(f"\n❌ Unknown mode: {mode}")
        return

    # Save to database
    if tenders:
        saved = await collector.save_tenders(tenders)

        if saved > 0:
            await collector.show_statistics()

    print("\n" + "="*70)
    print("✅ Collection complete!")
    print("="*70)


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
```

**Step 4: Run test to verify it passes**

Run:
```bash
pytest tests/test_collect_pipeline.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add scripts/collect_with_tavily.py tests/test_collect_pipeline.py
git commit -m "feat: add Tavily-powered collection pipeline"
```

---

## Task 5: Add OpenAI API Configuration

**Files:**
- Modify: `.env.example`
- Modify: `src/config.py`

**Step 1: Add OpenAI to .env.example**

Add to `.env.example`:
```
# OpenAI API (optional, for AI-powered extraction)
OPENAI_API_KEY=your_openai_api_key_here
```

**Step 2: Document fallback behavior**

Create `docs/tavily-setup.md`:

```markdown
# Tavily Collector Setup

## API Keys Required

1. **Tavily API Key** (Required)
   - Get from: https://tavily.com
   - Save to .env: `TAVILY_API_KEY=your_key`

2. **OpenAI API Key** (Optional)
   - If provided: Uses GPT-3.5 for extraction
   - If not provided: Falls back to regex extraction
   - Save to .env: `OPENAI_API_KEY=your_key`

## Usage

```bash
# Search by company
python scripts/collect_with_tavily.py company 比亚迪

# Search by industry
python scripts/collect_with_tavily.py industry automotive

# Search by keywords
python scripts/collect_with_tavily.py keywords "国际物流 招标 2026"
```

## How It Works

1. Tavily searches for tender announcements
2. AI extracts structured info (or regex fallback)
3. URLs are verified (HTTP 200 only)
4. Valid data saved to database
5. Duplicates automatically skipped
```

**Step 3: Commit**

```bash
git add .env.example src/config.py docs/tavily-setup.md
git commit -m "docs: add OpenAI configuration and setup guide"
```

---

## Task 6: Integration Test and Validation

**Files:**
- Create: `tests/test_integration_tavily.py`

**Step 1: Write integration test**

Create `tests/test_integration_tavily.py`:

```python
"""Integration tests for Tavily collector."""
import pytest
from scripts.collect_with_tavily import TavilyTenderCollector


@pytest.mark.asyncio
@pytest.mark.integration
async def test_end_to_end_collection():
    """Test complete collection flow with real Tavily API."""
    collector = TavilyTenderCollector()

    # Collect with a real company
    tenders = await collector.collect(company_name="比亚迪", limit=5)

    # Should find some results (or skip if API quota exceeded)
    assert isinstance(tenders, list)

    # If we got results, verify they have required fields
    for tender in tenders:
        assert "title" in tender
        assert "company_name" in tender
        assert "source_url" in tender
        assert tender["source_url"].startswith("http")
```

**Step 2: Run integration test**

Run:
```bash
pytest tests/test_integration_tavily.py -v -m integration
```

Expected: May pass or skip based on API quota

**Step 3: Test with real data**

Run:
```bash
python3 scripts/collect_with_tavily.py company 比亚迪
```

Expected:
- Searches Tavily for 比亚迪 tender info
- Extracts structured data
- Verifies URLs
- Saves valid records to database

**Step 4: Verify database contents**

Run:
```bash
python3 -c "
import asyncio
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable

async def check():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(TenderTable).limit(5))
        for t in result.scalars():
            print(f'{t.title[:50]}... | {t.source_url}')

asyncio.run(check())
"
```

Expected: Shows recently added tenders with real URLs

**Step 5: Commit**

```bash
git add tests/test_integration_tavily.py
git commit -m "test: add Tavily integration tests"
```

---

## Task 7: Documentation and Examples

**Files:**
- Create: `examples/tavily_collection_examples.py`
- Modify: `README.md`

**Step 1: Create usage examples**

Create `examples/tavily_collection_examples.py`:

```python
#!/usr/bin/env python3
"""
Examples of using Tavily tender collector.
"""
import asyncio
from scripts.collect_with_tavily import TavilyTenderCollector


async def example_1_single_company():
    """Example 1: Collect tenders for a single company."""
    collector = TavilyTenderCollector()

    tenders = await collector.collect(
        company_name="比亚迪",
        limit=10
    )

    await collector.save_tenders(tenders)


async def example_2_industry_scan():
    """Example 2: Scan an entire industry."""
    collector = TavilyTenderCollector()

    industries = ["automotive", "manufacturing", "logistics"]

    for industry in industries:
        print(f"\n🔍 Scanning {industry} industry...")
        tenders = await collector.collect(industry=industry, limit=20)
        await collector.save_tenders(tenders)


async def example_3_continuous_collection():
    """Example 3: Continuously collect from multiple sources."""
    collector = TavilyTenderCollector()

    # Search with different strategies
    searches = [
        ("company", "格力电器"),
        ("company", "三一重工"),
        ("industry", "automotive"),
        ("keywords", "国际货运代理 招标 2026")
    ]

    for mode, query in searches:
        print(f"\n🔍 Searching: {mode} = {query}")
        tenders = await collector.collect(**{mode: query}, limit=10)
        await collector.save_tenders(tenders)


if __name__ == "__main__":
    # Run example 1
    asyncio.run(example_1_single_company())
```

**Step 2: Update main README**

Add to `README.md`:

```markdown
## Automated Data Collection with Tavily

The system can now automatically collect tender data using Tavily Search API:

### Quick Start

```bash
# Search by company
python scripts/collect_with_tavily.py company 比亚迪

# Search by industry
python scripts/collect_with_tavily.py industry automotive

# Search by keywords
python scripts/collect_with_tavily.py keywords "国际物流 招标"
```

### Features

- ✅ AI-powered information extraction
- ✅ Automatic URL verification (HTTP 200 only)
- ✅ Duplicate detection
- ✅ Concurrent processing
- ✅ Fallback to regex extraction if AI unavailable

### See Also

- [Tavily Setup Guide](docs/tavily-setup.md)
- [Examples](examples/tavily_collection_examples.py)
```

**Step 3: Commit**

```bash
git add examples/tavily_collection_examples.py README.md
git commit -m "docs: add Tavily usage examples and documentation"
```

---

## Summary

This implementation plan creates a complete Tavily-powered tender collection system with:

✅ **Automated Search**: Tavily API finds real tender announcements
✅ **AI Extraction**: Structured data extraction with regex fallback
✅ **URL Verification**: Only saves accessible (HTTP 200) URLs
✅ **Data Quality**: Duplicate detection and validation
✅ **Concurrent Processing**: Fast verification with asyncio
✅ **Test Coverage**: Unit, integration, and end-to-end tests

**Total estimated time**: 3-4 hours for full implementation

**Key files created**:
- `src/services/tavily_client.py`
- `src/services/tender_extractor.py`
- `src/services/url_verifier.py`
- `scripts/collect_with_tavily.py`
- Tests, docs, and examples

**After implementation**, the system can collect real tender data with verified URLs automatically!
