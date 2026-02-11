#!/usr/bin/env python3
"""
Analyze feedback and optimize search rules.
Run after syncing feedback to analyze and apply optimizations.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from sqlalchemy import select
from src.models.database import TenderTable, async_session_maker
from src.services.feedback_optimizer import FeedbackOptimizer


class AdaptedTender:
    """Adapter to make TenderTable compatible with FeedbackOptimizer."""

    def __init__(self, tender: TenderTable):
        self._tender = tender

    @property
    def feedback(self):
        """Convert is_useful boolean to feedback string."""
        if self._tender.is_useful is True:
            return 'useful'
        elif self._tender.is_useful is False:
            return 'junk'
        return None

    def __getattr__(self, name):
        """Delegate all other attributes to the original tender."""
        return getattr(self._tender, name)


async def fetch_feedback_tenders():
    """Fetch all tenders with feedback from database.

    Returns:
        List of AdaptedTender objects with feedback
    """
    async with async_session_maker() as session:
        # Fetch tenders with feedback
        result = await session.execute(
            select(TenderTable).where(
                TenderTable.is_useful.isnot(None)
            )
        )
        tenders = result.scalars().all()

        # Adapt to expected interface
        return [AdaptedTender(t) for t in tenders]


async def analyze_and_optimize():
    """Run feedback analysis and apply optimizations."""
    print("\n" + "="*70)
    print("Feedback Analysis and Optimization")
    print("="*70)

    optimizer = FeedbackOptimizer()

    # Fetch tenders with feedback
    print("\n📊 Fetching feedback data from database...")
    tenders = await fetch_feedback_tenders()

    if not tenders:
        print("ℹ️  No feedback data found in database")
        print("   Run 'python scripts/sync_feedback_from_dingtalk.py' first")
        return {
            'new_search_terms': [],
            'new_filter_keywords': [],
            'trusted_domains': [],
            'useful_keywords': [],
            'junk_keywords': [],
            'stats': {'total_tenders': 0}
        }

    print(f"✅ Found {len(tenders)} tenders with feedback")

    # Analyze feedback
    print("\n📊 Analyzing feedback data...")
    suggestions = await optimizer.analyze_feedback(tenders)

    if not suggestions["new_search_terms"] and not suggestions["new_filter_keywords"]:
        print("ℹ️  No optimization suggestions generated")
        return suggestions

    print(f"\n✅ Analysis complete:")
    print(f"  - New search terms: {len(suggestions['new_search_terms'])}")
    print(f"  - New filter keywords: {len(suggestions['new_filter_keywords'])}")
    print(f"  - Trusted domains: {len(suggestions['trusted_domains'])}")

    if suggestions["new_search_terms"]:
        print(f"\n🔍 Suggested search terms:")
        for term in suggestions["new_search_terms"][:5]:
            print(f"  - {term}")

    if suggestions["new_filter_keywords"]:
        print(f"\n🚫 Suggested filter keywords:")
        for kw in suggestions["new_filter_keywords"][:5]:
            print(f"  - {kw}")

    # Apply optimizations
    print(f"\n⚙️  Applying optimizations...")
    result = optimizer.apply_optimization(suggestions)
    backup_path = result.get('backup_file', 'N/A')

    print(f"\n✅ Optimization complete!")
    print(f"📦 Config backed up to: {backup_path}")
    print("="*70)

    return suggestions


async def main():
    """Main function."""
    await analyze_and_optimize()


if __name__ == "__main__":
    asyncio.run(main())
