# Feedback System Usage Guide

## Overview

The feedback system allows users to mark tender records as useful/useless in the DingTalk spreadsheet, and the system automatically analyzes this feedback to optimize search and filter rules.

## User Workflow

1. **View tenders in DingTalk AI 表格**
   - Open the spreadsheet with tender data

2. **Mark feedback**
   - In the "有用性" column, select one of:
     - ✅ 有用 - Mark high-quality leads
     - ❌ 无用 - Mark irrelevant or junk data
     - ⚪ 未评价 - Default (no feedback)

3. **Optional: Add explanation**
   - In the "反馈说明" column, add notes about why this is useful/useless

4. **System processes feedback**
   - Every 30 minutes, the system syncs feedback
   - Analyzes patterns in useful/useless records
   - Automatically updates search terms and filter rules

## Administrator Setup

### Manual Sync

```bash
# Sync feedback from DingTalk
python scripts/sync_feedback.py

# Analyze and optimize
python scripts/analyze_and_optimize.py
```

### Automatic Sync (Cron)

Edit crontab:
```bash
crontab -e
```

Add:
```bash
# Sync feedback every 30 minutes
*/30 * * * * /home/hr/huodaiqingbaofenxifuwu/scripts/scheduled_feedback_sync.sh
```

### View Logs

```bash
# Sync logs
tail -f logs/feedback_sync.log

# Optimization logs
tail -f logs/feedback_optimize.log

# Analysis history
cat backups/keywords/optimization_log.txt
```

### Rollback Configuration

If an optimization causes issues, rollback:

1. Find backup file:
```bash
ls -lt backups/keywords/
```

2. Restore manually (copy old config back)

## Monitoring

Check feedback statistics:

```bash
python -c "
import asyncio
from sqlalchemy import select, func
from src.models.database import TenderTable, async_session_maker

async def stats():
    async with async_session_maker() as session:
        total = await session.scalar(
            select(func.count()).select_from(TenderTable).where(TenderTable.is_useful.isnot(None))
        )
        useful = await session.scalar(
            select(func.count()).select_from(TenderTable).where(TenderTable.is_useful == True)
        )
        print(f'Total feedback: {total}')
        print(f'Useful: {useful} ({useful/total*100:.1f}%)' if total > 0 else 'No feedback yet')

asyncio.run(stats())
"
```

## Troubleshooting

### No feedback syncing

- Check DingTalk API credentials
- Verify spreadsheet ID in .env
- Check logs: `tail logs/feedback_sync.log`

### Optimization not running

- Check minimum feedback threshold (5 records)
- Verify logs: `tail logs/feedback_optimize.log`
- Manually run: `python scripts/analyze_and_optimize.py`

### Configuration broken after optimization

- Rollback using backup in `backups/keywords/`
- Disable auto-optimization by not running analyze script
