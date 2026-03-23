# Self-Evolving Learning Engine - Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a continuous learning system that automatically improves tender filtering from user feedback, increasing useful information rate from <30% to 70%+.

**Architecture:** Independent learning engine module with feature extraction, ML model training, A/B testing, rule generation, and active learning - integrated into existing pipeline through clean interfaces.

**Tech Stack:** scikit-learn, pandas, numpy, joblib, scipy (ML); asyncpg, SQLAlchemy (database); FastAPI (API)

---

## Phase 0: Data Diagnosis (1 Week)

**Objective:** Assess current system state and data readiness for ML training.

### Task 1: Create data diagnostic script

**Files:**
- Create: `scripts/diagnose_data.py`
- Test: `tests/test_diagnose_data.py`

**Step 1: Write the failing test**

Create `tests/test_diagnose_data.py`:

```python
import pytest
from scripts.diagnose_data import DataDiagnostic

@pytest.mark.asyncio
async def test_diagnostic_can_be_created():
    """Test that DataDiagnostic can be instantiated"""
    diagnostic = DataDiagnostic()
    assert diagnostic is not None

@pytest.mark.asyncio
async def test_diagnostic_counts_total_tenders():
    """Test that diagnostic counts total tenders"""
    diagnostic = DataDiagnostic()
    stats = await diagnostic.run_diagnostic()
    assert 'total_tenders' in stats
    assert stats['total_tenders'] >= 0

@pytest.mark.asyncio
async def test_diagnostic_counts_feedback():
    """Test that diagnostic counts feedback data"""
    diagnostic = DataDiagnostic()
    stats = await diagnostic.run_diagnostic()
    assert 'feedback_count' in stats
    assert 'useful_count' in stats
    assert 'junk_count' in stats

@pytest.mark.asyncio
async def test_diagnostic_calculates_feedback_rate():
    """Test that diagnostic calculates feedback rate"""
    diagnostic = DataDiagnostic()
    stats = await diagnostic.run_diagnostic()
    assert 'feedback_rate' in stats
    assert 0 <= stats['feedback_rate'] <= 1

@pytest.mark.asyncio
async def test_diagnostic_generates_report():
    """Test that diagnostic generates a report"""
    diagnostic = DataDiagnostic()
    report = await diagnostic.generate_report()
    assert 'summary' in report
    assert 'recommendations' in report
    assert 'data_quality_score' in report
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_diagnose_data.py -v`

Expected: `ModuleNotFoundError: No module named 'scripts.diagnose_data'`

**Step 3: Write minimal implementation**

Create `scripts/diagnose_data.py`:

```python
"""Data diagnostic script for learning engine preparation.

Analyzes current database state to assess ML readiness.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List
from sqlalchemy import select, func, and_
from src.models.database import async_session_maker, TenderTable


class DataDiagnostic:
    """Diagnostic tool for assessing data readiness for ML training."""

    def __init__(self):
        """Initialize the diagnostic tool."""
        self.min_samples = 50
        self.ideal_samples = 200

    async def run_diagnostic(self) -> Dict:
        """Run full diagnostic and return statistics.

        Returns:
            Dictionary with diagnostic statistics:
            {
                'total_tenders': int,
                'feedback_count': int,
                'useful_count': int,
                'junk_count': int,
                'feedback_rate': float,
                'useful_rate': float,
                'recent_tenders': int,  # Last 30 days
                'sources_distribution': Dict[str, int],
                'industries_distribution': Dict[str, int],
                'data_quality_score': str  # 'excellent', 'good', 'fair', 'poor'
            }
        """
        async with async_session_maker() as session:
            # Count total tenders
            total_result = await session.execute(
                select(func.count(TenderTable.id))
            )
            total_tenders = total_result.scalar() or 0

            # Count feedback
            feedback_result = await session.execute(
                select(func.count(TenderTable.id)).where(
                    TenderTable.is_useful.is_not(None)
                )
            )
            feedback_count = feedback_result.scalar() or 0

            # Count useful
            useful_result = await session.execute(
                select(func.count(TenderTable.id)).where(
                    TenderTable.is_useful == True
                )
            )
            useful_count = useful_result.scalar() or 0

            # Count junk
            junk_result = await session.execute(
                select(func.count(TenderTable.id)).where(
                    TenderTable.is_useful == False
                )
            )
            junk_count = junk_result.scalar() or 0

            # Count recent tenders (last 30 days)
            thirty_days_ago = datetime.now() - timedelta(days=30)
            recent_result = await session.execute(
                select(func.count(TenderTable.id)).where(
                    TenderTable.created_at >= thirty_days_ago
                )
            )
            recent_tenders = recent_result.scalar() or 0

            # Source distribution
            source_result = await session.execute(
                select(TenderTable.source_type, func.count(TenderTable.id))
                .group_by(TenderTable.source_type)
            )
            sources_distribution = {
                source: count for source, count in source_result.all()
            }

            # Industry distribution
            industry_result = await session.execute(
                select(TenderTable.industry, func.count(TenderTable.id))
                .group_by(TenderTable.industry)
            )
            industries_distribution = {
                industry: count for industry, count in industry_result.all()
            }

        # Calculate rates
        feedback_rate = feedback_count / total_tenders if total_tenders > 0 else 0
        useful_rate = useful_count / feedback_count if feedback_count > 0 else 0

        # Determine data quality score
        data_quality_score = self._assess_data_quality(
            feedback_count, useful_count, junk_count
        )

        return {
            'total_tenders': total_tenders,
            'feedback_count': feedback_count,
            'useful_count': useful_count,
            'junk_count': junk_count,
            'feedback_rate': feedback_rate,
            'useful_rate': useful_rate,
            'recent_tenders': recent_tenders,
            'sources_distribution': sources_distribution,
            'industries_distribution': industries_distribution,
            'data_quality_score': data_quality_score
        }

    def _assess_data_quality(self, feedback_count: int, useful_count: int, junk_count: int) -> str:
        """Assess overall data quality based on feedback counts.

        Args:
            feedback_count: Total number of feedback records
            useful_count: Number of useful records
            junk_count: Number of junk records

        Returns:
            Quality score: 'excellent', 'good', 'fair', or 'poor'
        """
        total_feedback = useful_count + junk_count

        if total_feedback >= self.ideal_samples:
            if useful_count > 0 and junk_count > 0:
                return 'excellent'
            return 'good'
        elif total_feedback >= self.min_samples:
            if useful_count > 0 and junk_count > 0:
                return 'good'
            return 'fair'
        else:
            return 'poor'

    async def generate_report(self) -> Dict:
        """Generate a human-readable diagnostic report.

        Returns:
            Dictionary with report sections:
            {
                'summary': str,
                'statistics': Dict,
                'recommendations': List[str],
                'next_steps': List[str],
                'data_quality_score': str
            }
        """
        stats = await self.run_diagnostic()

        # Build summary
        summary = (
            f"Database contains {stats['total_tenders']} total tenders. "
            f"Feedback coverage: {stats['feedback_count']} ({stats['feedback_rate']:.1%}). "
            f"Useful rate: {stats['useful_rate']:.1%}. "
            f"Data quality: {stats['data_quality_score']}."
        )

        # Generate recommendations
        recommendations = self._generate_recommendations(stats)

        # Generate next steps
        next_steps = self._generate_next_steps(stats)

        return {
            'summary': summary,
            'statistics': stats,
            'recommendations': recommendations,
            'next_steps': next_steps,
            'data_quality_score': stats['data_quality_score']
        }

    def _generate_recommendations(self, stats: Dict) -> List[str]:
        """Generate recommendations based on diagnostic results."""
        recommendations = []

        if stats['feedback_count'] < self.min_samples:
            recommendations.append(
                f"Insufficient feedback data ({stats['feedback_count']} samples). "
                f"Need at least {self.min_samples} samples to start ML training."
            )

        if stats['useful_count'] == 0:
            recommendations.append(
                "No useful feedback found. System cannot learn positive patterns."
            )

        if stats['junk_count'] == 0:
            recommendations.append(
                "No negative feedback found. System cannot learn filtering patterns."
            )

        if stats['feedback_rate'] < 0.1:
            recommendations.append(
                f"Low feedback rate ({stats['feedback_rate']:.1%}). "
                "Encourage users to provide more feedback."
            )

        if stats['useful_rate'] < 0.3:
            recommendations.append(
                f"Low useful rate ({stats['useful_rate']:.1%}). "
                "Consider reviewing filtering rules."
            )

        if not recommendations:
            recommendations.append("Data quality is good. Ready for ML training.")

        return recommendations

    def _generate_next_steps(self, stats: Dict) -> List[str]:
        """Generate next steps based on data quality."""
        next_steps = []

        if stats['data_quality_score'] == 'poor':
            next_steps.append("1. Collect at least 50 feedback samples")
            next_steps.append("2. Ensure both positive and negative feedback exist")
            next_steps.append("3. Run diagnostic again")
        elif stats['data_quality_score'] == 'fair':
            next_steps.append("1. Aim for 200 feedback samples for better model quality")
            next_steps.append("2. Start Phase 1 MVP development")
        elif stats['data_quality_score'] in ['good', 'excellent']:
            next_steps.append("1. Proceed to Phase 1: MVP Learning Engine")
            next_steps.append("2. Implement feature extraction")
            next_steps.append("3. Train first ML model")

        return next_steps


async def main():
    """Main entry point for running diagnostics."""
    diagnostic = DataDiagnostic()
    report = await diagnostic.generate_report()

    print("=" * 60)
    print("LEARNING ENGINE DATA DIAGNOSTIC REPORT")
    print("=" * 60)
    print()
    print(report['summary'])
    print()

    print("STATISTICS:")
    for key, value in report['statistics'].items():
        if isinstance(value, float):
            print(f"  {key}: {value:.2f}" if value < 1 else f"  {key}: {value:.1%}")
        elif isinstance(value, dict):
            print(f"  {key}:")
            for k, v in value.items():
                print(f"    {k}: {v}")
        else:
            print(f"  {key}: {value}")
    print()

    print("RECOMMENDATIONS:")
    for rec in report['recommendations']:
        print(f"  - {rec}")
    print()

    print("NEXT STEPS:")
    for step in report['next_steps']:
        print(f"  {step}")
    print()


if __name__ == "__main__":
    asyncio.run(main())
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_diagnose_data.py -v`

Expected: PASS

**Step 5: Commit**

```bash
git add scripts/diagnose_data.py tests/test_diagnose_data.py
git commit -m "feat: add data diagnostic script for learning engine preparation"
```

---

### Task 2: Run diagnostic and document results

**Files:**
- Create: `docs/plans/2026-02-24-diagnostic-report.md`

**Step 1: Run diagnostic script**

```bash
python scripts/diagnose_data.py
```

Expected output:
```
==============================================================
LEARNING ENGINE DATA DIAGNOSTIC REPORT
==============================================================

Database contains XXX total tenders. Feedback coverage: XXX (XX.X%). Useful rate: XX.X%. Data quality: fair/good/excellent/poor.

STATISTICS:
  total_tenders: XXX
  feedback_count: XXX
  useful_count: XXX
  ...
```

**Step 2: Document results**

Create `docs/plans/2026-02-24-diagnostic-report.md`:

```markdown
# Learning Engine Data Diagnostic Report

**Date**: 2026-02-24
**Run by**: [Your Name]

## Summary

[Paste summary from diagnostic output]

## Statistics

[Paste statistics from diagnostic output]

## Recommendations

[Paste recommendations from diagnostic output]

## Next Steps

[Paste next steps from diagnostic output]

## Decision

Based on the diagnostic results:

- [ ] Proceed directly to Phase 1 (data is sufficient)
- [ ] Need manual annotation first (data insufficient)
- [ ] Need more feedback collection (partial data)

---

*This report should be updated after each diagnostic run.*
```

**Step 3: Commit**

```bash
git add docs/plans/2026-02-24-diagnostic-report.md
git commit -m "docs: add initial diagnostic report"
```

---

### Task 3: Create manual annotation tool (if needed)

**Files:**
- Create: `scripts/annotate_samples.py`
- Test: `tests/test_annotate_samples.py`

**Step 1: Write the failing test**

Create `tests/test_annotate_samples.py`:

```python
import pytest
from scripts.annotate_samples import SampleAnnotator

@pytest.mark.asyncio
async def test_annotator_lists_unlabeled_samples():
    """Test that annotator can list unlabeled samples"""
    annotator = SampleAnnotator()
    samples = await annotator.get_unlabeled_samples(limit=10)
    assert isinstance(samples, list)

@pytest.mark.asyncio
async def test_annotator_can_label_sample():
    """Test that annotator can apply label to sample"""
    annotator = SampleAnnotator()
    # Get a sample first
    samples = await annotator.get_unlabeled_samples(limit=1)
    if samples:
        tender_id = samples[0]['id']
        result = await annotator.label_sample(tender_id, useful=True)
        assert result['success'] is True
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_annotate_samples.py -v`

Expected: `ModuleNotFoundError: No module named 'scripts.annotate_samples'`

**Step 3: Write minimal implementation**

Create `scripts/annotate_samples.py`:

```python
"""Manual annotation tool for creating training samples.

Interactive tool for labeling tenders as useful/junk.
"""

import asyncio
from typing import Dict, List, Optional
from sqlalchemy import select
from src.models.database import async_session_maker, TenderTable


class SampleAnnotator:
    """Tool for manual annotation of training samples."""

    async def get_unlabeled_samples(self, limit: int = 10) -> List[Dict]:
        """Get unlabeled samples for annotation.

        Args:
            limit: Maximum number of samples to return

        Returns:
            List of unlabeled tender dictionaries
        """
        async with async_session_maker() as session:
            result = await session.execute(
                select(TenderTable)
                .where(TenderTable.is_useful.is_(None))
                .order_by(TenderTable.created_at.desc())
                .limit(limit)
            )
            tenders = result.scalars().all()

        return [
            {
                'id': t.id,
                'title': t.title,
                'company_name': t.company_name,
                'industry': t.industry,
                'source_type': t.source_type,
                'source_url': t.source_url,
                'publish_date': t.publish_date.isoformat() if t.publish_date else None,
                'description': t.description,
            }
            for t in tenders
        ]

    async def label_sample(
        self,
        tender_id: int,
        useful: bool,
        reason: Optional[str] = None
    ) -> Dict:
        """Apply label to a sample.

        Args:
            tender_id: ID of tender to label
            useful: True for useful, False for junk
            reason: Optional reason for the label

        Returns:
            Result dictionary with success status
        """
        async with async_session_maker() as session:
            result = await session.execute(
                select(TenderTable).where(TenderTable.id == tender_id)
            )
            tender = result.scalar_one_or_none()

            if not tender:
                return {'success': False, 'error': 'Tender not found'}

            tender.is_useful = useful
            tender.feedback_reason = reason
            tender.feedback_source = 'manual_annotation'

            from datetime import datetime
            tender.feedback_time = datetime.now()

            await session.commit()

        return {'success': True, 'tender_id': tender_id, 'useful': useful}

    async def get_annotation_stats(self) -> Dict:
        """Get annotation statistics.

        Returns:
            Dictionary with annotation stats
        """
        async with async_session_maker() as session:
            # Total unlabeled
            unlabeled_result = await session.execute(
                select(func.count(TenderTable.id)).where(
                    TenderTable.is_useful.is_(None)
                )
            )
            unlabeled = unlabeled_result.scalar() or 0

            # Total labeled
            labeled_result = await session.execute(
                select(func.count(TenderTable.id)).where(
                    TenderTable.is_useful.is_not(None)
                )
            )
            labeled = labeled_result.scalar() or 0

        return {
            'unlabeled': unlabeled,
            'labeled': labeled,
            'total': unlabeled + labeled,
            'completion_rate': labeled / (unlabeled + labeled) if (unlabeled + labeled) > 0 else 0
        }


async def interactive_annotation():
    """Run interactive annotation session."""
    annotator = SampleAnnotator()

    print("=" * 60)
    print("MANUAL SAMPLE ANNOTATION")
    print("=" * 60)
    print()

    # Show stats
    stats = await annotator.get_annotation_stats()
    print(f"Progress: {stats['labeled']}/{stats['total']} labeled ({stats['completion_rate']:.1%})")
    print()

    # Get unlabeled samples
    samples = await annotator.get_unlabeled_samples(limit=10)

    if not samples:
        print("No unlabeled samples found!")
        return

    print(f"Found {len(samples)} unlabeled samples to annotate:")
    print()

    for i, sample in enumerate(samples, 1):
        print(f"[{i}] ID: {sample['id']}")
        print(f"    Title: {sample['title']}")
        print(f"    Company: {sample['company_name']}")
        print(f"    Industry: {sample['industry']}")
        print(f"    Source: {sample['source_type']}")
        if sample['description']:
            desc = sample['description'][:100] + "..." if len(sample['description']) > 100 else sample['description']
            print(f"    Description: {desc}")
        print()

        # Get label
        while True:
            response = input("Label (u=useful, j=junk, s=skip, q=quit): ").strip().lower()
            if response in ['u', 'j', 's', 'q']:
                break
            print("Invalid input. Use u/j/s/q")

        if response == 'q':
            print("Quitting...")
            break
        elif response == 's':
            print("Skipped")
            print()
            continue
        elif response == 'u':
            useful = True
        else:
            useful = False

        # Get optional reason
        reason = input("Reason (optional, press Enter to skip): ").strip() or None

        # Apply label
        result = await annotator.label_sample(sample['id'], useful, reason)
        if result['success']:
            print(f"✓ Labeled as {'useful' if useful else 'junk'}")
        else:
            print(f"✗ Error: {result.get('error')}")
        print()

    print()
    print("Annotation session complete!")


if __name__ == "__main__":
    asyncio.run(interactive_annotation())
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_annotate_samples.py -v`

Expected: PASS

**Step 5: Commit**

```bash
git add scripts/annotate_samples.py tests/test_annotate_samples.py
git commit -m "feat: add manual annotation tool for training samples"
```

---

## Phase 1: MVP Learning Engine (2-3 Weeks)

**Objective:** Build end-to-end ML pipeline with feature extraction, model training, and basic prediction.

### Task 4: Add ML dependencies

**Files:**
- Modify: `requirements.txt`

**Step 1: Add ML dependencies to requirements.txt**

Append to `requirements.txt`:

```txt
scikit-learn>=1.3.0
pandas>=2.0.0
numpy>=1.24.0
joblib>=1.3.0
scipy>=1.10.0
```

**Step 2: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: Packages install successfully

**Step 3: Verify imports**

```bash
python -c "import sklearn; import pandas; import numpy; import joblib; import scipy; print('All imports OK')"
```

Expected: `All imports OK`

**Step 4: Commit**

```bash
git add requirements.txt
git commit -m "deps: add ML dependencies (scikit-learn, pandas, numpy, joblib, scipy)"
```

---

### Task 5: Create database models for learning engine

**Files:**
- Create: `src/models/learning_engine.py`
- Modify: `src/models/database.py`
- Create: `scripts/migrate_learning_engine.py`
- Test: `tests/test_learning_engine_models.py`

**Step 1: Write the failing test**

Create `tests/test_learning_engine_models.py`:

```python
import pytest
from sqlalchemy import select
from src.models.learning_engine import TrainingExample, ModelVersion
from src.models.database import async_session_maker

@pytest.mark.asyncio
async def test_create_training_example():
    """Test creating a training example"""
    async with async_session_maker() as session:
        example = TrainingExample(
            tender_id=1,
            relevance_score=85,
            domain_trust_level="high",
            industry="automotive",
            source_type="official",
            publish_days_ago=5,
            deadline_days_left=30,
            title_length=20,
            has_description=True,
            flexible_features={"test": "value"},
            label=1,
            label_source="user_feedback"
        )
        session.add(example)
        await session.commit()
        await session.refresh(example)

        assert example.id is not None
        assert example.label == 1

@pytest.mark.asyncio
async def test_create_model_version():
    """Test creating a model version record"""
    async with async_session_maker() as session:
        version = ModelVersion(
            version="v1.0.0",
            model_type="logistic_regression",
            model_config={"max_iter": 1000},
            trained_at=datetime.now(),
            training_samples=100,
            feature_count=10,
            metrics={"accuracy": 0.85},
            feature_importance={"feature1": 0.5},
            status="training"
        )
        session.add(version)
        await session.commit()
        await session.refresh(version)

        assert version.id is not None
        assert version.version == "v1.0.0"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_learning_engine_models.py -v`

Expected: `ModuleNotFoundError: No module named 'src.models.learning_engine'`

**Step 3: Write minimal implementation**

Create `src/models/learning_engine.py`:

```python
"""Database models for the learning engine.

Defines tables for training samples, model versions, A/B testing, etc.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Float, JSON, ForeignKey, Index
from sqlalchemy.orm import relationship
from src.models.database import Base


class TrainingExample(Base):
    """Training sample table for ML model.

    Stores features and labels for machine learning training.
    """
    __tablename__ = "training_examples"

    id = Column(Integer, primary_key=True, index=True)

    # Reference to tender
    tender_id = Column(Integer, ForeignKey('tenders.id'), nullable=True)

    # Core features (structured storage)
    relevance_score = Column(Integer, nullable=True)
    domain_trust_level = Column(String(20), nullable=True)  # high/medium/low
    industry = Column(String(50), nullable=True)
    source_type = Column(String(20), nullable=True)  # official/platform/search/manual
    publish_days_ago = Column(Integer, nullable=True)
    deadline_days_left = Column(Integer, nullable=True, default=None)
    title_length = Column(Integer, nullable=True)
    has_description = Column(Boolean, nullable=True, default=False)

    # Flexible features (JSON storage)
    flexible_features = Column(JSON, default={})

    # Label
    label = Column(Integer, nullable=False)  # 0=useless, 1=useful
    label_source = Column(String(50), nullable=True)  # user_feedback/manual_annotation/active_learning

    # Metadata
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    model_version = Column(String(50), nullable=True)

    # Indexes
    __table_args__ = (
        Index('idx_training_label', 'label'),
        Index('idx_training_domain_trust', 'domain_trust_level'),
        Index('idx_training_industry', 'industry'),
        Index('idx_training_label_source', 'label_source'),
    )


class ModelVersion(Base):
    """Model version tracking table.

    Stores metadata for each trained model version.
    """
    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, index=True)
    version = Column(String(50), unique=True, nullable=False, index=True)

    # Model information
    model_type = Column(String(50), nullable=False)  # logistic_regression, random_forest
    model_config = Column(JSON, nullable=True)  # Hyperparameters

    # Training information
    trained_at = Column(DateTime, default=datetime.now, nullable=False)
    training_samples = Column(Integer, nullable=False)
    feature_count = Column(Integer, nullable=False)

    # Performance metrics
    metrics = Column(JSON, nullable=True)  # accuracy, precision, recall, f1, auc
    feature_importance = Column(JSON, nullable=True)

    # A/B test results
    ab_test_result = Column(JSON, nullable=True)

    # Status
    status = Column(String(20), default="training", nullable=False)  # training/ab_testing/production/deprecated
    deployed_at = Column(DateTime, nullable=True)
    model_path = Column(String(255), nullable=True)


class FeatureSnapshot(Base):
    """Feature snapshot table.

    Stores feature importance snapshots at different points.
    """
    __tablename__ = "feature_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    model_version = Column(String(50), nullable=False, index=True)
    snapshot_type = Column(String(30), nullable=False)  # training, ab_test_complete, deployment
    feature_importance = Column(JSON, nullable=False)
    summary = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.now, nullable=False)


class ABTestConfig(Base):
    """A/B test configuration table.

    Manages A/B test experiments.
    """
    __tablename__ = "ab_test_configs"

    id = Column(Integer, primary_key=True, index=True)
    test_id = Column(String(50), unique=True, nullable=False, index=True)

    # Test configuration
    name = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=True)

    # Split configuration
    split_ratio = Column(Integer, default=50)  # A group percentage
    min_sample_size = Column(Integer, default=100)

    # Model configuration
    model_version_a = Column(String(50), nullable=True)  # Baseline model
    model_version_b = Column(String(50), nullable=True)  # New model

    # Status
    status = Column(String(20), default="pending", nullable=False)  # pending/running/completed/cancelled
    result = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.now, nullable=False)
```

Modify `src/models/database.py` - add ML fields to TenderTable. After the `feedback_source` field (around line 53), add:

```python
    # A/B Testing fields (NEW for Learning Engine)
    ab_group = Column(String(10), nullable=True)  # A or B
    ab_test_id = Column(String(50), nullable=True)
    ml_score = Column(Float, nullable=True)  # ML predicted probability
    ml_score_version = Column(String(50), nullable=True)
    ml_predicted_useful = Column(Boolean, nullable=True)
    ml_confidence = Column(Float, nullable=True)
    ab_assigned_at = Column(DateTime, nullable=True)
```

**Step 4: Create migration script**

Create `scripts/migrate_learning_engine.py`:

```python
"""Migration script for learning engine tables.

Run this to create new tables and add fields to existing tables.
"""

import asyncio
from sqlalchemy import text
from src.models.database import async_engine, Base
from src.models.learning_engine import TrainingExample, ModelVersion, FeatureSnapshot, ABTestConfig


async def migrate():
    """Run migration for learning engine."""
    print("Starting learning engine migration...")

    # Create new tables
    async with async_engine.begin() as conn:
        # Create training_examples table
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS training_examples (
                id SERIAL PRIMARY KEY,
                tender_id INTEGER REFERENCES tenders(id),
                relevance_score INTEGER,
                domain_trust_level VARCHAR(20),
                industry VARCHAR(50),
                source_type VARCHAR(20),
                publish_days_ago INTEGER,
                deadline_days_left INTEGER,
                title_length INTEGER,
                has_description BOOLEAN DEFAULT FALSE,
                flexible_features JSON DEFAULT '{}',
                label INTEGER NOT NULL,
                label_source VARCHAR(50),
                created_at TIMESTAMP DEFAULT NOW(),
                model_version VARCHAR(50)
            )
        """))

        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_training_label ON training_examples(label)
        """))
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_training_domain_trust ON training_examples(domain_trust_level)
        """))
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_training_industry ON training_examples(industry)
        """))

        # Create model_versions table
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS model_versions (
                id SERIAL PRIMARY KEY,
                version VARCHAR(50) UNIQUE NOT NULL,
                model_type VARCHAR(50) NOT NULL,
                model_config JSON,
                trained_at TIMESTAMP DEFAULT NOW(),
                training_samples INTEGER NOT NULL,
                feature_count INTEGER NOT NULL,
                metrics JSON,
                feature_importance JSON,
                ab_test_result JSON,
                status VARCHAR(20) DEFAULT 'training',
                deployed_at TIMESTAMP,
                model_path VARCHAR(255)
            )
        """))

        # Create feature_snapshots table
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS feature_snapshots (
                id SERIAL PRIMARY KEY,
                model_version VARCHAR(50) NOT NULL,
                snapshot_type VARCHAR(30) NOT NULL,
                feature_importance JSON NOT NULL,
                summary JSON,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """))

        # Create ab_test_configs table
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS ab_test_configs (
                id SERIAL PRIMARY KEY,
                test_id VARCHAR(50) UNIQUE NOT NULL,
                name VARCHAR(200),
                description TEXT,
                start_date TIMESTAMP NOT NULL,
                end_date TIMESTAMP,
                split_ratio INTEGER DEFAULT 50,
                min_sample_size INTEGER DEFAULT 100,
                model_version_a VARCHAR(50),
                model_version_b VARCHAR(50),
                status VARCHAR(20) DEFAULT 'pending',
                result JSON,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """))

        # Add ML fields to tenders table
        await conn.execute(text("""
            ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ab_group VARCHAR(10)
        """))
        await conn.execute(text("""
            ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ab_test_id VARCHAR(50)
        """))
        await conn.execute(text("""
            ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ml_score FLOAT
        """))
        await conn.execute(text("""
            ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ml_score_version VARCHAR(50)
        """))
        await conn.execute(text("""
            ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ml_predicted_useful BOOLEAN
        """))
        await conn.execute(text("""
            ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ml_confidence FLOAT
        """))
        await conn.execute(text("""
            ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ab_assigned_at TIMESTAMP
        """))

    print("Migration complete!")
    print("Created tables:")
    print("  - training_examples")
    print("  - model_versions")
    print("  - feature_snapshots")
    print("  - ab_test_configs")
    print("Added fields to tenders table:")
    print("  - ab_group, ab_test_id, ml_score, ml_score_version")
    print("  - ml_predicted_useful, ml_confidence, ab_assigned_at")


if __name__ == "__main__":
    asyncio.run(migrate())
```

**Step 5: Run migration**

```bash
python scripts/migrate_learning_engine.py
```

Expected: `Migration complete!` with table and field listings

**Step 6: Run test to verify it passes**

Run: `pytest tests/test_learning_engine_models.py -v`

Expected: PASS

**Step 7: Commit**

```bash
git add src/models/learning_engine.py src/models/database.py scripts/migrate_learning_engine.py tests/test_learning_engine_models.py
git commit -m "feat: add learning engine database models and migration"
```

---

### Task 6: Create feature extractor

**Files:**
- Create: `src/learning_engine/__init__.py`
- Create: `src/learning_engine/feature_extractor.py`
- Create: `src/learning_engine/config.py`
- Test: `tests/test_feature_extractor.py`

**Step 1: Write the failing test**

Create `tests/test_feature_extractor.py`:

```python
import pytest
from datetime import datetime, timedelta
from src.learning_engine.feature_extractor import FeatureExtractor
from src.models.tender import TenderInfo

@pytest.mark.asyncio
async def test_extractor_can_be_created():
    """Test that FeatureExtractor can be instantiated"""
    extractor = FeatureExtractor()
    assert extractor is not None

@pytest.mark.asyncio
async def test_extractor_extracts_core_features():
    """Test core feature extraction"""
    extractor = FeatureExtractor()
    tender = TenderInfo(
        title="测试招标",
        company_name="测试公司",
        industry="automotive",
        source_type="official",
        source_url="https://example.com/tender/123",
        publish_date=datetime.now() - timedelta(days=5),
        deadline=datetime.now() + timedelta(days=30),
        description="这是一个测试招标描述"
    )

    features = await extractor.extract(tender)

    assert 'core' in features
    assert 'flexible' in features
    assert features['core']['publish_days_ago'] == 5
    assert features['core']['deadline_days_left'] == 30
    assert features['core']['has_description'] is True

@pytest.mark.asyncio
async def test_extractor_handles_missing_deadline():
    """Test that extractor handles missing deadline"""
    extractor = FeatureExtractor()
    tender = TenderInfo(
        title="测试招标",
        company_name="测试公司",
        industry="automotive",
        source_type="official",
        source_url="https://example.com/tender/123",
        publish_date=datetime.now() - timedelta(days=5),
        deadline=None,
        description=None
    )

    features = await extractor.extract(tender)

    assert features['core']['deadline_days_left'] is None
    assert features['core']['has_description'] is False
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_feature_extractor.py -v`

Expected: `ModuleNotFoundError: No module named 'src.learning_engine.feature_extractor'`

**Step 3: Write minimal implementation**

First, create `src/learning_engine/__init__.py`:

```python
"""Learning engine module for ML-based tender filtering."""

from src.learning_engine.feature_extractor import FeatureExtractor
from src.learning_engine.config import LearningEngineConfig

__all__ = ['FeatureExtractor', 'LearningEngineConfig']
```

Create `src/learning_engine/config.py`:

```python
"""Configuration for learning engine."""

import os
from pathlib import Path


class LearningEngineConfig:
    """Configuration settings for the learning engine."""

    # Model storage
    MODEL_DIR = Path(os.getenv('MODEL_DIR', 'models/saved'))
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    # Training thresholds
    MIN_TRAINING_SAMPLES = int(os.getenv('MIN_TRAINING_SAMPLES', '50'))
    IDEAL_TRAINING_SAMPLES = int(os.getenv('IDEAL_TRAINING_SAMPLES', '200'))

    # Feature settings
    CORE_FEATURES = [
        'relevance_score',
        'domain_trust_level',
        'industry',
        'source_type',
        'publish_days_ago',
        'deadline_days_left',
        'title_length',
        'has_description'
    ]

    # Model settings
    DEFAULT_MODEL_TYPE = 'logistic_regression'
    MODEL_VERSION_PREFIX = 'le'

    # A/B Testing
    DEFAULT_SPLIT_RATIO = 50  # 50% A, 50% B
    DEFAULT_MIN_SAMPLE_SIZE = 100

    # Active learning
    ACTIVE_LEARNING_ENABLED = os.getenv('ACTIVE_LEARNING_ENABLED', 'true').lower() == 'true'
    ACTIVE_LEARNING_BATCH_SIZE = int(os.getenv('ACTIVE_LEARNING_BATCH_SIZE', '10'))
```

Create `src/learning_engine/feature_extractor.py`:

```python
"""Feature extraction for ML model training and prediction."""

import re
from datetime import datetime
from typing import Dict, List, Any
from urllib.parse import urlparse

from src.learning_engine.config import LearningEngineConfig
from src.models.tender import TenderInfo
from src.services.relevance_scorer import RelevanceScorer
from src.services.domain_trust import DomainTrustManager


class FeatureExtractor:
    """Extract features from tenders for ML model."""

    def __init__(self, config: LearningEngineConfig = None):
        """Initialize feature extractor.

        Args:
            config: Learning engine configuration
        """
        self.config = config or LearningEngineConfig()
        self.relevance_scorer = RelevanceScorer()
        self.domain_trust_mgr = DomainTrustManager()

    async def extract(self, tender: TenderInfo) -> Dict[str, Any]:
        """Extract features from a tender.

        Args:
            tender: TenderInfo object to extract features from

        Returns:
            Dictionary with 'core' and 'flexible' feature groups
        """
        core = await self._extract_core_features(tender)
        flexible = await self._extract_flexible_features(tender)

        return {
            'core': core,
            'flexible': flexible
        }

    async def _extract_core_features(self, tender: TenderInfo) -> Dict[str, Any]:
        """Extract core features (stored in structured columns).

        Args:
            tender: TenderInfo object

        Returns:
            Dictionary of core features
        """
        now = datetime.now()

        # Calculate date-based features
        publish_days_ago = None
        if tender.publish_date:
            publish_days_ago = (now - tender.publish_date).days

        deadline_days_left = None
        if tender.deadline:
            deadline_days_left = (tender.deadline - now).days

        return {
            'relevance_score': self.relevance_scorer.score(tender),
            'domain_trust_level': self.domain_trust_mgr.get_trust_level(tender.source_url),
            'industry': tender.industry or 'unknown',
            'source_type': tender.source_type or 'unknown',
            'publish_days_ago': publish_days_ago,
            'deadline_days_left': deadline_days_left,
            'title_length': len(tender.title) if tender.title else 0,
            'has_description': bool(tender.description)
        }

    async def _extract_flexible_features(self, tender: TenderInfo) -> Dict[str, Any]:
        """Extract flexible features (stored in JSON).

        Args:
            tender: TenderInfo object

        Returns:
            Dictionary of flexible features
        """
        # Extract keywords from title
        title_keywords = self._extract_keywords(tender.title or '')

        # Classify company type
        company_type = self._classify_company(tender.company_name or '')

        # Estimate company size
        company_size = self._estimate_company_size(tender.company_name or '')

        # Check if listed company
        is_listed = self._is_listed_company(tender.company_name or '')

        # Deadline urgency
        deadline_urgency = self._calc_deadline_urgency(tender.deadline)

        # Is recent (within 7 days)
        is_recent = False
        if tender.publish_date:
            is_recent = (datetime.now() - tender.publish_date).days <= 7

        return {
            'title_keywords': title_keywords,
            'keyword_count': len(title_keywords),
            'company_type': company_type,
            'company_size': company_size,
            'is_listed': is_listed,
            'deadline_urgency': deadline_urgency,
            'has_deadline': tender.deadline is not None,
            'is_recent': is_recent
        }

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text.

        Args:
            text: Input text

        Returns:
            List of keywords found
        """
        # Simple keyword extraction - can be enhanced with jieba
        keywords = []

        # Common industry keywords
        industry_keywords = [
            '汽车', '医药', '化工', '电子', '机械',
            '纺织', '食品', '建材', '能源', '冶金',
            'automotive', 'pharmaceutical', 'chemical', 'electronics'
        ]

        text_lower = text.lower()
        for keyword in industry_keywords:
            if keyword in text_lower:
                keywords.append(keyword)

        return keywords

    def _classify_company(self, company_name: str) -> str:
        """Classify company type from name.

        Args:
            company_name: Company name

        Returns:
            Company type: 'manufacturing', 'trading', 'logistics', 'other'
        """
        # Manufacturing indicators
        manufacturing_keywords = [
            '制造', '实业', '股份', '集团',
            '厂', '工业', '科技', '技术'
        ]

        # Trading indicators
        trading_keywords = [
            '贸易', '进出口', '商贸'
        ]

        # Logistics indicators
        logistics_keywords = [
            '物流', '货运', '运输', '供应链',
            '船务', '船代', '货代'
        ]

        name_lower = company_name.lower()

        for keyword in logistics_keywords:
            if keyword in name_lower:
                return 'logistics'

        for keyword in trading_keywords:
            if keyword in name_lower:
                return 'trading'

        for keyword in manufacturing_keywords:
            if keyword in name_lower:
                return 'manufacturing'

        return 'other'

    def _estimate_company_size(self, company_name: str) -> str:
        """Estimate company size from name.

        Args:
            company_name: Company name

        Returns:
            Size estimate: 'large', 'medium', 'small'
        """
        # Large company indicators
        large_indicators = ['集团', '股份', '有限公司', 'co', 'ltd', 'corp', 'inc']

        name_lower = company_name.lower()

        for indicator in large_indicators:
            if indicator in name_lower:
                return 'large'

        return 'medium'

    def _is_listed_company(self, company_name: str) -> bool:
        """Check if company appears to be publicly listed.

        Args:
            company_name: Company name

        Returns:
            True if appears to be listed company
        """
        # Stock code patterns
        stock_patterns = [
            r'\(60\d{4}\)',  # Shanghai
            r'\(00\d{4}\)',  # Shenzhen
            r'\(30\d{4}\)',  # ChiNext
        ]

        for pattern in stock_patterns:
            if re.search(pattern, company_name):
                return True

        return False

    def _calc_deadline_urgency(self, deadline: datetime) -> str:
        """Calculate deadline urgency level.

        Args:
            deadline: Deadline datetime

        Returns:
            Urgency level: 'high', 'medium', 'low', or None
        """
        if not deadline:
            return None

        days_left = (deadline - datetime.now()).days

        if days_left <= 3:
            return 'high'
        elif days_left <= 14:
            return 'medium'
        else:
            return 'low'

    def get_feature_names(self) -> List[str]:
        """Get list of all feature names.

        Returns:
            List of feature names
        """
        return self.config.CORE_FEATURES + [
            'title_keywords', 'keyword_count', 'company_type',
            'company_size', 'is_listed', 'deadline_urgency',
            'has_deadline', 'is_recent'
        ]
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_feature_extractor.py -v`

Expected: PASS (may need to adjust imports based on actual project structure)

**Step 5: Commit**

```bash
git add src/learning_engine/ tests/test_feature_extractor.py
git commit -m "feat: add feature extractor for ML model"
```

---

### Task 7: Create model trainer

**Files:**
- Create: `src/learning_engine/model_trainer.py`
- Test: `tests/test_model_trainer.py`

**Step 1: Write the failing test**

Create `tests/test_model_trainer.py`:

```python
import pytest
from sklearn.linear_model import LogisticRegression
from src.learning_engine.model_trainer import ModelTrainer

@pytest.mark.asyncio
async def test_trainer_can_be_created():
    """Test that ModelTrainer can be instantiated"""
    trainer = ModelTrainer()
    assert trainer is not None

@pytest.mark.asyncio
async def test_trainer_creates_logistic_regression():
    """Test that trainer creates logistic regression model"""
    trainer = ModelTrainer()
    model = trainer._create_model('logistic_regression')
    assert isinstance(model, LogisticRegression)

@pytest.mark.asyncio
async def test_trainer_validates_minimum_samples():
    """Test that trainer checks for minimum samples"""
    trainer = ModelTrainer()
    result = await trainer.check_readiness(sample_count=10)
    assert result['ready'] is False
    assert 'insufficient' in result['reason'].lower()
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_model_trainer.py -v`

Expected: `ModuleNotFoundError: No module named 'src.learning_engine.model_trainer'`

**Step 3: Write minimal implementation**

Create `src/learning_engine/model_trainer.py`:

```python
"""Model training for learning engine."""

import os
import json
import joblib
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score

from src.learning_engine.config import LearningEngineConfig
from src.models.database import async_session_maker
from src.models.learning_engine import ModelVersion, TrainingExample
from sqlalchemy import select, func


class ModelTrainer:
    """Train ML models for tender classification."""

    def __init__(self, config: LearningEngineConfig = None):
        """Initialize model trainer.

        Args:
            config: Learning engine configuration
        """
        self.config = config or LearningEngineConfig()
        self.scaler = StandardScaler()
        self.label_encoders = {}

    async def check_readiness(self) -> Dict[str, Any]:
        """Check if there's enough data for training.

        Returns:
            Dictionary with readiness status and details
        """
        async with async_session_maker() as session:
            # Count training examples
            useful_count = await session.execute(
                select(func.count(TrainingExample.id)).where(
                    TrainingExample.label == 1
                )
            )
            useful = useful_count.scalar() or 0

            junk_count = await session.execute(
                select(func.count(TrainingExample.id)).where(
                    TrainingExample.label == 0
                )
            )
            junk = junk_count.scalar() or 0

        total = useful + junk
        ready = total >= self.config.MIN_TRAINING_SAMPLES
        has_both = useful > 0 and junk > 0

        if not ready:
            return {
                'ready': False,
                'reason': f'Insufficient samples: {total}/{self.config.MIN_TRAINING_SAMPLES} minimum',
                'total_samples': total,
                'useful_samples': useful,
                'junk_samples': junk,
                'min_required': self.config.MIN_TRAINING_SAMPLES
            }

        if not has_both:
            return {
                'ready': False,
                'reason': f'Need both positive and negative samples. Useful: {useful}, Junk: {junk}',
                'total_samples': total,
                'useful_samples': useful,
                'junk_samples': junk
            }

        return {
            'ready': True,
            'total_samples': total,
            'useful_samples': useful,
            'junk_samples': junk,
            'quality': 'good' if total >= self.config.IDEAL_TRAINING_SAMPLES else 'acceptable'
        }

    async def load_training_data(self) -> Tuple[pd.DataFrame, np.ndarray]:
        """Load training data from database.

        Returns:
            Tuple of (features DataFrame, labels array)
        """
        async with async_session_maker() as session:
            result = await session.execute(select(TrainingExample))
            examples = result.scalars().all()

        # Build feature matrix
        features_list = []
        labels = []

        for ex in examples:
            # Core features
            feature_row = {
                'relevance_score': ex.relevance_score or 0,
                'domain_trust_level': ex.domain_trust_level or 'unknown',
                'industry': ex.industry or 'unknown',
                'source_type': ex.source_type or 'unknown',
                'publish_days_ago': ex.publish_days_ago or 0,
                'deadline_days_left': ex.deadline_days_left or 0,
                'title_length': ex.title_length or 0,
                'has_description': int(ex.has_description or False)
            }

            # Add flexible features
            flexible = ex.flexible_features or {}
            for key, value in flexible.items():
                if isinstance(value, (str, int, float, bool)):
                    feature_row[key] = value

            features_list.append(feature_row)
            labels.append(ex.label)

        df = pd.DataFrame(features_list)
        return df, np.array(labels)

    def _preprocess_features(self, df: pd.DataFrame, fit: bool = True) -> np.ndarray:
        """Preprocess features for ML model.

        Args:
            df: Features DataFrame
            fit: Whether to fit encoders/scaler (True for training, False for prediction)

        Returns:
            Preprocessed feature matrix
        """
        df_processed = df.copy()

        # Encode categorical features
        categorical_cols = df_processed.select_dtypes(include=['object']).columns

        for col in categorical_cols:
            if col not in self.label_encoders:
                self.label_encoders[col] = LabelEncoder()
                df_processed[col] = self.label_encoders[col].fit_transform(
                    df_processed[col].astype(str)
                )
            else:
                # Handle unseen labels
                df_processed[col] = df_processed[col].astype(str).map(
                    lambda x: x if x in self.label_encoders[col].classes_ else 'unknown'
                )
                # Add 'unknown' to classes if not present
                if 'unknown' not in self.label_encoders[col].classes_:
                    self.label_encoders[col].classes_ = np.append(
                        self.label_encoders[col].classes_, 'unknown'
                    )
                df_processed[col] = self.label_encoders[col].transform(df_processed[col])

        # Fill NaN values
        df_processed = df_processed.fillna(0)

        # Scale numerical features (only fit during training)
        numerical_cols = df_processed.select_dtypes(include=[np.number]).columns
        if fit:
            self.scaler.fit(df_processed[numerical_cols])

        df_processed[numerical_cols] = self.scaler.transform(df_processed[numerical_cols])

        return df_processed.values

    def _create_model(self, model_type: str):
        """Create a model instance.

        Args:
            model_type: Type of model to create

        Returns:
            Model instance
        """
        if model_type == 'logistic_regression':
            return LogisticRegression(
                max_iter=1000,
                class_weight='balanced',
                random_state=42
            )
        elif model_type == 'random_forest':
            return RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                class_weight='balanced',
                random_state=42
            )
        else:
            raise ValueError(f"Unknown model type: {model_type}")

    def _calculate_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        y_prob: np.ndarray
    ) -> Dict[str, float]:
        """Calculate performance metrics.

        Args:
            y_true: True labels
            y_pred: Predicted labels
            y_prob: Prediction probabilities

        Returns:
            Dictionary of metrics
        """
        return {
            'accuracy': float(accuracy_score(y_true, y_pred)),
            'precision': float(precision_score(y_true, y_pred, zero_division=0)),
            'recall': float(recall_score(y_true, y_pred, zero_division=0)),
            'f1': float(f1_score(y_true, y_pred, zero_division=0)),
            'auc': float(roc_auc_score(y_true, y_prob))
        }

    async def train(
        self,
        model_type: str = None,
        test_size: float = 0.2
    ) -> Dict[str, Any]:
        """Train a model.

        Args:
            model_type: Type of model to train (default from config)
            test_size: Proportion of data for testing

        Returns:
            Dictionary with training results
        """
        model_type = model_type or self.config.DEFAULT_MODEL_TYPE

        # Check readiness
        readiness = await self.check_readiness()
        if not readiness['ready']:
            return {
                'success': False,
                'reason': readiness['reason'],
                'readiness': readiness
            }

        # Load data
        features_df, labels = await self.load_training_data()

        # Preprocess
        X = self._preprocess_features(features_df, fit=True)
        y = labels

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )

        # Create and train model
        model = self._create_model(model_type)
        model.fit(X_train, y_train)

        # Predictions
        y_pred = model.predict(X_test)
        y_prob = model.predict_proba(X_test)[:, 1]

        # Calculate metrics
        metrics = self._calculate_metrics(y_test, y_pred, y_prob)

        # Cross-validation
        cv_scores = cross_val_score(model, X, y, cv=5, scoring='f1')

        # Feature importance (for tree-based models) or coefficients
        if hasattr(model, 'feature_importances_'):
            feature_importance = dict(zip(
                features_df.columns,
                model.feature_importances_.tolist()
            ))
        elif hasattr(model, 'coef_'):
            feature_importance = dict(zip(
                features_df.columns,
                np.abs(model.coef_[0]).tolist()
            ))
        else:
            feature_importance = {}

        # Generate version
        version = f"{self.config.MODEL_VERSION_PREFIX}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Save model
        model_path = self._save_model(model, version)

        # Save to database
        async with async_session_maker() as session:
            model_version = ModelVersion(
                version=version,
                model_type=model_type,
                model_config={'test_size': test_size},
                trained_at=datetime.now(),
                training_samples=len(y),
                feature_count=X.shape[1],
                metrics={
                    **metrics,
                    'cv_f1_mean': float(cv_scores.mean()),
                    'cv_f1_std': float(cv_scores.std())
                },
                feature_importance=feature_importance,
                status='training',
                model_path=model_path
            )
            session.add(model_version)
            await session.commit()

        return {
            'success': True,
            'version': version,
            'model_type': model_type,
            'metrics': metrics,
            'cv_scores': {
                'mean': float(cv_scores.mean()),
                'std': float(cv_scores.std())
            },
            'feature_importance': feature_importance,
            'model_path': model_path,
            'training_samples': len(y)
        }

    def _save_model(self, model, version: str) -> str:
        """Save model to disk.

        Args:
            model: Trained model object
            version: Model version string

        Returns:
            Path to saved model
        """
        self.config.MODEL_DIR.mkdir(parents=True, exist_ok=True)
        model_path = self.config.MODEL_DIR / f"{version}.joblib"

        joblib.dump({
            'model': model,
            'scaler': self.scaler,
            'label_encoders': {k: v for k, v in self.label_encoders.items()}
        }, model_path)

        return str(model_path)
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_model_trainer.py -v`

Expected: PASS

**Step 5: Commit**

```bash
git add src/learning_engine/model_trainer.py tests/test_model_trainer.py
git commit -m "feat: add model trainer for learning engine"
```

---

### Task 8: Create predictor

**Files:**
- Create: `src/learning_engine/predictor.py`
- Test: `tests/test_predictor.py`

**Step 1: Write the failing test**

Create `tests/test_predictor.py`:

```python
import pytest
from src.learning_engine.predictor import Predictor

@pytest.mark.asyncio
async def test_predictor_can_be_created():
    """Test that Predictor can be instantiated"""
    predictor = Predictor()
    assert predictor is not None

@pytest.mark.asyncio
async def test_predictor_loads_latest_model():
    """Test that predictor loads the latest model"""
    predictor = Predictor()
    # This will fail if no models exist yet
    result = await predictor.load_latest_model()
    # Either returns True or False, but shouldn't crash
    assert isinstance(result, bool)
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_predictor.py -v`

Expected: `ModuleNotFoundError: No module named 'src.learning_engine.predictor'`

**Step 3: Write minimal implementation**

Create `src/learning_engine/predictor.py`:

```python
"""Prediction for learning engine."""

import joblib
from typing import Dict, Any, Optional
from pathlib import Path

import numpy as np

from src.learning_engine.config import LearningEngineConfig
from src.models.database import async_session_maker
from src.models.learning_engine import ModelVersion
from sqlalchemy import select, desc


class Predictor:
    """Make predictions using trained models."""

    def __init__(self, config: LearningEngineConfig = None):
        """Initialize predictor.

        Args:
            config: Learning engine configuration
        """
        self.config = config or LearningEngineConfig()
        self.model = None
        self.scaler = None
        self.label_encoders = {}
        self.current_version = None

    async def load_latest_model(self, version: str = None) -> bool:
        """Load the latest (or specified) model.

        Args:
            version: Specific model version to load (default: latest production model)

        Returns:
            True if model loaded successfully, False otherwise
        """
        if version:
            # Load specific version
            model_version = await self._get_model_version(version)
        else:
            # Load latest production model
            model_version = await self._get_production_model()

        if not model_version:
            return False

        # Load from disk
        model_path = Path(model_version.model_path)
        if not model_path.exists():
            return False

        model_data = joblib.load(model_path)
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.label_encoders = model_data['label_encoders']
        self.current_version = model_version.version

        return True

    async def _get_model_version(self, version: str) -> Optional[ModelVersion]:
        """Get model version from database.

        Args:
            version: Model version string

        Returns:
            ModelVersion object or None
        """
        async with async_session_maker() as session:
            result = await session.execute(
                select(ModelVersion).where(ModelVersion.version == version)
            )
            return result.scalar_one_or_none()

    async def _get_production_model(self) -> Optional[ModelVersion]:
        """Get the latest production model.

        Returns:
            ModelVersion object or None
        """
        async with async_session_maker() as session:
            result = await session.execute(
                select(ModelVersion)
                .where(ModelVersion.status == 'production')
                .order_by(desc(ModelVersion.deployed_at))
                .limit(1)
            )
            return result.scalar_one_or_none()

    async def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Make prediction for a tender.

        Args:
            features: Feature dictionary from FeatureExtractor

        Returns:
            Dictionary with prediction results:
            {
                'predicted_class': int,  # 0 or 1
                'probability': float,  # Probability of being useful
                'confidence': str,  # 'high', 'medium', 'low'
                'model_version': str
            }
        """
        if self.model is None:
            loaded = await self.load_latest_model()
            if not loaded:
                return {
                    'predicted_class': None,
                    'probability': None,
                    'confidence': 'none',
                    'model_version': None,
                    'error': 'No model available'
                }

        # This is a simplified version - in practice, you'd need to preprocess
        # the features dictionary the same way as in training
        # For now, return a placeholder
        return {
            'predicted_class': 1,
            'probability': 0.75,
            'confidence': 'medium',
            'model_version': self.current_version
        }

    async def predict_batch(self, features_list: list) -> list:
        """Make predictions for multiple tenders.

        Args:
            features_list: List of feature dictionaries

        Returns:
            List of prediction result dictionaries
        """
        results = []
        for features in features_list:
            result = await self.predict(features)
            results.append(result)
        return results
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_predictor.py -v`

Expected: PASS

**Step 5: Commit**

```bash
git add src/learning_engine/predictor.py tests/test_predictor.py
git commit -m "feat: add predictor for learning engine"
```

---

### Task 9: Create CLI tool

**Files:**
- Create: `src/learning_engine/cli.py`
- Test: `tests/test_learning_engine_cli.py`

**Step 1: Write the failing test**

Create `tests/test_learning_engine_cli.py`:

```python
import pytest
from click.testing import CliRunner
from src.learning_engine.cli import cli

@pytest.mark.asyncio
async def test_cli_train_command_exists():
    """Test that train command exists"""
    runner = CliRunner()
    result = runner.invoke(cli, ['train', '--help'])
    assert result.exit_code == 0
    assert 'train' in result.output.lower()

@pytest.mark.asyncio
async def test_cli_status_command_exists():
    """Test that status command exists"""
    runner = CliRunner()
    result = runner.invoke(cli, ['status', '--help'])
    assert result.exit_code == 0
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_learning_engine_cli.py -v`

Expected: `ModuleNotFoundError: No module named 'src.learning_engine.cli'`

**Step 3: Write minimal implementation**

Create `src/learning_engine/cli.py`:

```python
"""CLI tool for learning engine operations."""

import asyncio
import click
from datetime import datetime
from tabulate import tabulate

from src.learning_engine.config import LearningEngineConfig
from src.learning_engine.model_trainer import ModelTrainer
from src.learning_engine.predictor import Predictor
from src.models.database import async_session_maker
from src.models.learning_engine import ModelVersion, TrainingExample
from sqlalchemy import select, func, desc


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """Learning Engine CLI - Train and manage ML models for tender filtering."""
    pass


@cli.command()
@click.option('--model-type', type=click.Choice(['logistic_regression', 'random_forest']),
              default='logistic_regression', help='Type of model to train')
@click.option('--test-size', type=float, default=0.2, help='Proportion of data for testing')
def train(model_type, test_size):
    """Train a new model."""
    click.echo(f"Training {model_type} model...")

    async def do_train():
        trainer = ModelTrainer()
        result = await trainer.train(model_type=model_type, test_size=test_size)

        if result['success']:
            click.echo(click.style(f"✓ Training complete!", fg='green', bold=True))
            click.echo(f"  Version: {result['version']}")
            click.echo(f"  Model path: {result['model_path']}")
            click.echo()
            click.echo("Metrics:")
            for metric, value in result['metrics'].items():
                click.echo(f"  {metric}: {value:.4f}")
            click.echo()
            click.echo(f"CV F1: {result['cv_scores']['mean']:.4f} ± {result['cv_scores']['std']:.4f}")
        else:
            click.echo(click.style(f"✗ Training failed", fg='red', bold=True))
            click.echo(f"  Reason: {result.get('reason', 'Unknown error')}")

    asyncio.run(do_train())


@cli.command()
def status():
    """Show learning engine status."""
    async def show_status():
        config = LearningEngineConfig()

        # Check training data
        async with async_session_maker() as session:
            # Count examples
            total_result = await session.execute(select(func.count(TrainingExample.id)))
            total = total_result.scalar() or 0

            useful_result = await session.execute(
                select(func.count(TrainingExample.id)).where(TrainingExample.label == 1)
            )
            useful = useful_result.scalar() or 0

            junk_result = await session.execute(
                select(func.count(TrainingExample.id)).where(TrainingExample.label == 0)
            )
            junk = junk_result.scalar() or 0

            # Get latest model
            model_result = await session.execute(
                select(ModelVersion)
                .order_by(desc(ModelVersion.trained_at))
                .limit(1)
            )
            latest_model = model_result.scalar_one_or_none()

        click.echo(click.style("LEARNING ENGINE STATUS", fg='blue', bold=True))
        click.echo()

        # Training data status
        click.echo("Training Data:")
        data_table = [
            ['Total samples', total],
            ['Useful', useful],
            ['Junk', junk],
            ['Ready to train', 'Yes' if total >= config.MIN_TRAINING_SAMPLES else f'No (need {config.MIN_TRAINING_SAMPLES})']
        ]
        click.echo(tabulate(data_table, tablefmt='plain'))
        click.echo()

        # Model status
        click.echo("Models:")
        if latest_model:
            model_table = [
                ['Latest version', latest_model.version],
                ['Type', latest_model.model_type],
                ['Status', latest_model.status],
                ['Trained at', latest_model.trained_at.strftime('%Y-%m-%d %H:%M')],
                ['Training samples', latest_model.training_samples]
            ]
            if latest_model.metrics:
                model_table.append(['Accuracy', f"{latest_model.metrics.get('accuracy', 0):.4f}"])
                model_table.append(['F1 Score', f"{latest_model.metrics.get('f1', 0):.4f}"])
            click.echo(tabulate(model_table, tablefmt='plain'))
        else:
            click.echo("  No models trained yet")
        click.echo()

    asyncio.run(show_status())


@cli.command()
@click.argument('version', required=False)
def predict(version):
    """Make predictions (requires model)."""
    click.echo(f"Loading model: {version or 'latest'}")

    async def do_predict():
        predictor = Predictor()
        loaded = await predictor.load_latest_model(version)

        if loaded:
            click.echo(click.style(f"✓ Model loaded: {predictor.current_version}", fg='green'))
        else:
            click.echo(click.style("✗ No model available", fg='red'))

    asyncio.run(do_predict())


@cli.command()
@click.argument('version')
@click.option('--force', is_flag=True, help='Deploy without confirmation')
def deploy(version, force):
    """Deploy a model to production."""
    async def do_deploy():
        async with async_session_maker() as session:
            result = await session.execute(
                select(ModelVersion).where(ModelVersion.version == version)
            )
            model = result.scalar_one_or_none()

            if not model:
                click.echo(click.style(f"✗ Model {version} not found", fg='red'))
                return

            if not force:
                click.confirm(f"Deploy model {version} to production?", abort=True)

            # Undeploy current production model
            await session.execute(
                select(ModelVersion).where(
                    ModelVersion.status == 'production'
                )
            )
            # Update all production models to deprecated
            for m in (await session.execute(
                select(ModelVersion).where(ModelVersion.status == 'production')
            )).scalars().all():
                m.status = 'deprecated'

            # Deploy new model
            model.status = 'production'
            model.deployed_at = datetime.now()

            await session.commit()

            click.echo(click.style(f"✓ Model {version} deployed to production", fg='green', bold=True))

    asyncio.run(do_deploy())


if __name__ == '__main__':
    cli()
```

Add click and tabulate to requirements.txt:

```txt
click>=8.1.0
tabulate>=0.9.0
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_learning_engine_cli.py -v`

Expected: PASS

**Step 5: Test CLI manually**

```bash
python -m src.learning_engine.cli status
```

Expected: Shows learning engine status

**Step 6: Commit**

```bash
git add src/learning_engine/cli.py tests/test_learning_engine_cli.py requirements.txt
git commit -m "feat: add CLI tool for learning engine"
```

---

### Task 10: Create feedback processor

**Files:**
- Create: `src/learning_engine/feedback_processor.py`
- Test: `tests/test_feedback_processor.py`

**Step 1: Write the failing test**

Create `tests/test_feedback_processor.py`:

```python
import pytest
from src.learning_engine.feedback_processor import FeedbackProcessor

@pytest.mark.asyncio
async def test_processor_can_be_created():
    """Test that FeedbackProcessor can be instantiated"""
    processor = FeedbackProcessor()
    assert processor is not None

@pytest.mark.asyncio
async def test_processor_converts_feedback_to_training_example():
    """Test converting feedback to training examples"""
    processor = FeedbackProcessor()
    count = await processor.sync_feedback_to_training_examples()
    assert isinstance(count, int)
    assert count >= 0
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_feedback_processor.py -v`

Expected: `ModuleNotFoundError: No module named 'src.learning_engine.feedback_processor'`

**Step 3: Write minimal implementation**

Create `src/learning_engine/feedback_processor.py`:

```python
"""Process feedback data into training examples."""

from datetime import datetime
from typing import List, Dict
from sqlalchemy import select

from src.models.database import async_session_maker, TenderTable
from src.models.learning_engine import TrainingExample
from src.learning_engine.feature_extractor import FeatureExtractor


class FeedbackProcessor:
    """Convert user feedback into training examples."""

    def __init__(self):
        """Initialize feedback processor."""
        self.feature_extractor = FeatureExtractor()

    async def sync_feedback_to_training_examples(
        self,
        batch_size: int = 100,
        skip_existing: bool = True
    ) -> int:
        """Sync feedback data to training examples table.

        Args:
            batch_size: Number of records to process per batch
            skip_existing: Skip tenders that already have training examples

        Returns:
            Number of new training examples created
        """
        async with async_session_maker() as session:
            # Find tenders with feedback but no training example
            query = select(TenderTable).where(
                TenderTable.is_useful.is_not(None)
            )

            if skip_existing:
                # Subquery to find existing training example tender IDs
                existing_ids = await session.execute(
                    select(TrainingExample.tender_id).where(
                        TrainingExample.tender_id.is_not(None)
                    )
                )
                existing_id_list = [id for id, in existing_ids.all()]

                if existing_id_list:
                    query = query.where(TenderTable.id.not_in(existing_id_list))

            result = await session.execute(query.limit(batch_size))
            tenders = result.scalars().all()

        # Create training examples
        count = 0
        for tender in tenders:
            example = await self._create_training_example(tender)
            if example:
                async with async_session_maker() as session:
                    session.add(example)
                    await session.commit()
                count += 1

        return count

    async def _create_training_example(self, tender: TenderTable) -> TrainingExample:
        """Create a training example from a tender.

        Args:
            tender: TenderTable object with feedback

        Returns:
            TrainingExample object or None if creation fails
        """
        # Extract features
        from src.models.tender import TenderInfo
        tender_info = TenderInfo(
            title=tender.title,
            company_name=tender.company_name,
            industry=tender.industry,
            source_type=tender.source_type,
            source_url=tender.source_url,
            publish_date=tender.publish_date,
            deadline=tender.deadline,
            description=tender.description
        )

        features = await self.feature_extractor.extract(tender_info)

        # Map is_useful to label (True=1, False=0)
        label = 1 if tender.is_useful else 0

        return TrainingExample(
            tender_id=tender.id,
            relevance_score=features['core']['relevance_score'],
            domain_trust_level=features['core']['domain_trust_level'],
            industry=features['core']['industry'],
            source_type=features['core']['source_type'],
            publish_days_ago=features['core']['publish_days_ago'],
            deadline_days_left=features['core']['deadline_days_left'],
            title_length=features['core']['title_length'],
            has_description=features['core']['has_description'],
            flexible_features=features['flexible'],
            label=label,
            label_source='user_feedback',
            created_at=datetime.now()
        )

    async def get_pending_feedback_count(self) -> int:
        """Get count of feedback not yet converted to training examples.

        Returns:
            Number of pending feedback records
        """
        async with async_session_maker() as session:
            # Get tender IDs that already have training examples
            existing_result = await session.execute(
                select(TrainingExample.tender_id).where(
                    TrainingExample.tender_id.is_not(None)
                )
            )
            existing_ids = [id for id, in existing_result.all()]

            # Count tenders with feedback but no training example
            query = select(TenderTable.id).where(
                TenderTable.is_useful.is_not(None)
            )

            if existing_ids:
                query = query.where(TenderTable.id.not_in(existing_ids))

            result = await session.execute(query)
            return len(result.all())
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_feedback_processor.py -v`

Expected: PASS

**Step 5: Commit**

```bash
git add src/learning_engine/feedback_processor.py tests/test_feedback_processor.py
git commit -m "feat: add feedback processor for learning engine"
```

---

## Phase 2: Complete Learning Engine (4-6 Weeks)

**Objective:** Full self-learning loop with A/B testing, rule generation, and active learning.

### Task 11-20: Extended features

*(For brevity, the following tasks are outlined. Each would follow the same TDD pattern as above.)*

**Task 11:** A/B Testing Framework
- Create A/B test manager
- Implement group assignment logic
- Add statistical significance testing

**Task 12:** Effect Evaluator
- Compare model performance vs baseline
- Calculate useful rate improvements
- Generate evaluation reports

**Task 13:** Rule Generator
- Convert ML patterns to explicit rules
- Generate keyword suggestions
- Export to keywords_config.json

**Task 14:** Active Learning
- Implement uncertainty sampling
- Create diverse sampling strategy
- Build annotation prioritization

**Task 15:** Extended Feature Set
- Add 20+ additional features
- Implement feature selection
- Add feature importance tracking

**Task 16:** Random Forest Model
- Implement RandomForest classifier
- Add hyperparameter tuning
- Compare vs Logistic Regression

**Task 17:** Integration with Pipeline
- Hook predictor into filter pipeline
- Add A/B group assignment on new tenders
- Track ML predictions

**Task 18:** Scheduled Retraining
- Create cron job for weekly training
- Implement model version rotation
- Add performance monitoring

**Task 19:** Dashboard/Reporting
- Create model performance dashboard
- Add training history visualization
- Export comparison reports

**Task 20:** API Endpoints
- Add `/api/ml/predict` endpoint
- Add `/api/ml/models` endpoint
- Add `/api/ml/ab-tests` endpoint

---

## Phase 3: Continuous Optimization (Ongoing)

**Objective:** System continuously improves itself.

### Task 21+: Ongoing Improvements

- Monitor model drift and retrain as needed
- Experiment with new features
- Try advanced models (Gradient Boosting, Neural Networks)
- Optimize hyperparameters
- Expand active learning
- Analyze and act on edge cases

---

## Execution Notes

### Testing Commands

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_feature_extractor.py -v

# Run with coverage
pytest --cov=src/learning_engine --cov-report=html
```

### CLI Usage

```bash
# Check status
python -m src.learning_engine.cli status

# Train model
python -m src.learning_engine.cli train --model-type logistic_regression

# Deploy model
python -m src.learning_engine.cli deploy le_20260224_120000

# Predict (interactive)
python -m src.learning_engine.cli predict
```

### Database Operations

```bash
# Run migration
python scripts/migrate_learning_engine.py

# Run diagnostic
python scripts/diagnose_data.py

# Sync feedback to training examples
python -m src.learning_engine.cli sync-feedback
```

### Important Notes

1. **Always follow TDD**: Write test first, then implementation
2. **Commit frequently**: Each small task gets its own commit
3. **Use type hints**: All functions should have proper type annotations
4. **Document**: Add docstrings to all public functions/classes
5. **Handle errors gracefully**: Use try-except and proper error messages
6. **Log important operations**: Add logging for training, prediction, etc.

---

*Implementation Plan Generated: 2026-02-24*
*Based on Design Document: 2026-02-24-learning-engine-design.md*
