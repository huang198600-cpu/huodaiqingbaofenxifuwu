# Feedback System Verification Checklist

## Pre-Deployment Checklist

### Code and Tests
- [ ] All unit tests pass: `pytest tests/test_feedback*.py -v`
- [ ] Integration test passes: `pytest tests/test_feedback_e2e.py -v`
- [ ] Database migration successful: `python scripts/migrate_add_feedback_fields.py`
- [ ] jieba dependency installed: `pip list | grep jieba`

### Configuration
- [ ] Environment variables set (see .env.example)
- [ ] DingTalk spreadsheet has required columns
- [ ] Backup directory exists: `mkdir -p backups/keywords`
- [ ] Log directory exists: `mkdir -p logs`

## Manual Testing

### Test 1: Manual Sync
```bash
python scripts/sync_feedback.py
```

**Expected Results:**
- Script runs without errors
- Connects to DingTalk API successfully
- Fetches feedback from spreadsheet
- Updates database records
- Logs output: "Synced X feedback records to database"

**Verification:**
```bash
# Check database for feedback fields
python -c "
from src.models.database import async_session_maker, TenderTable
from sqlalchemy import select
import asyncio

async def check():
    async with async_session_maker() as session:
        stmt = select(TenderTable).where(TenderTable.is_useful.isnot(None))
        result = await session.execute(stmt)
        tenders = result.scalars().all()
        print(f'Found {len(tenders)} records with feedback')

asyncio.run(check())
"
```

### Test 2: Manual Optimization
```bash
python scripts/analyze_and_optimize.py
```

**Expected Results:**
- Script runs without errors
- Analyzes feedback data
- Generates optimization suggestions
- Creates backup of current config
- Outputs suggestions to console

**Verification:**
```bash
# Check backup created
ls -lt backups/keywords/

# Check suggestions in output
# Should include sections:
# - New Search Terms (5+ upvotes)
# - New Filter Keywords (3+ downvotes)
# - Trusted Domains (80%+ useful rate)
```

### Test 3: Cron Script
```bash
./scripts/scheduled_feedback_sync.sh
```

**Expected Results:**
- Script runs without errors
- Sync executes successfully
- Log file created: `logs/feedback_sync.log`

**Verification:**
```bash
# Check log file
tail logs/feedback_sync.log

# Should see entries like:
# [2026-02-11 12:00:00] Starting feedback sync...
# [2026-02-11 12:00:05] Synced 10 feedback records to database
```

### Test 4: DingTalk Field Mapping
**Setup:**
1. Push a test record to DingTalk spreadsheet
2. Verify the following columns exist:
   - `有用性` (SingleSelect: 有用/无用/未知)
   - `反馈说明` (Text)
   - `反馈时间` (DateTime)

**Test Steps:**
1. Mark the test record as "有用"
2. Add feedback reason: "E2E测试"
3. Run: `python scripts/sync_feedback.py`
4. Check database

**Verification:**
```python
from src.models.database import async_session_maker, TenderTable
from sqlalchemy import select
import asyncio

async def verify():
    async with async_session_maker() as session:
        stmt = select(TenderTable).where(
            TenderTable.source_url == "your_test_url"
        )
        result = await session.execute(stmt)
        tender = result.scalar_one()

        print(f"is_useful: {tender.is_useful}")
        print(f"feedback_reason: {tender.feedback_reason}")
        print(f"feedback_time: {tender.feedback_time}")

        assert tender.is_useful == True
        assert tender.feedback_reason == "E2E测试"
        assert tender.feedback_time is not None
        print("✅ DingTalk sync verified!")

asyncio.run(verify())
```

## Post-Deployment Monitoring

### Immediate Checks (After First Cron Run)
- [ ] Check logs: `tail logs/feedback_sync.log`
- [ ] Verify no errors in log output
- [ ] Confirm sync executed: `grep "Synced.*feedback records" logs/feedback_sync.log`

### Backup Verification
- [ ] Check backup directory: `ls -lt backups/keywords/`
- [ ] Verify backup files created after optimization runs
- [ ] Confirm backup JSON format is valid

### 24-Hour Monitoring
- [ ] Check feedback accumulation:
  ```bash
  python -c "
  from src.models.database import async_session_maker, TenderTable
  from sqlalchemy import select, func
  import asyncio

  async def stats():
      async with async_session_maker() as session:
          # Total feedback
          total_stmt = select(func.count()).where(TenderTable.is_useful.isnot(None))
          total = await session.execute(total_stmt)
          print(f'Total feedback: {total.scalar()}')

          # Useful feedback
          useful_stmt = select(func.count()).where(TenderTable.is_useful == True)
          useful = await session.execute(useful_stmt)
          print(f'Useful: {useful.scalar()}')

          # Not useful feedback
          not_useful_stmt = select(func.count()).where(TenderTable.is_useful == False)
          not_useful = await session.execute(not_useful_stmt)
          print(f'Not useful: {not_useful.scalar()}')

  asyncio.run(stats())
  "
  ```

### Review First Optimization Suggestions
After 24+ hours of feedback collection:
```bash
python scripts/analyze_and_optimize.py
```

**What to Look For:**
- New search terms with 5+ upvotes
- New filter keywords with 3+ downvotes
- Trusted domains with 80%+ useful rate
- Actionable insights for improving data quality

## Rollback Plan

### If Critical Issues Occur

**1. Stop Cron Jobs**
```bash
crontab -e
# Comment out the feedback sync line:
# 0 */6 * * * cd /home/hr/huodaiqingbaofenxifuwu && ./scripts/scheduled_feedback_sync.sh >> logs/feedback_sync.log 2>&1
```

**2. Restore Config from Backup**
```bash
# List available backups
ls -lt backups/keywords/

# Restore latest backup
python -c "
import json
from pathlib import Path

latest = sorted(Path('backups/keywords').glob('keywords_*.json'))[-1]
print(f'Restoring from {latest}')

with open(latest, 'r') as f:
    backup = json.load(f)

# Copy to src/keywords_config.json
with open('src/keywords_config.json', 'w') as f:
    json.dump(backup, f, indent=2, ensure_ascii=False)

print('✅ Config restored')
"
```

**3. Drop Feedback Columns (If Needed)**
```bash
python -c "
from src.database import engine
import asyncio

async def drop_columns():
    async with engine.begin() as conn:
        await conn.execute('ALTER TABLE tenders DROP COLUMN IF EXISTS is_useful')
        await conn.execute('ALTER TABLE tenders DROP COLUMN IF EXISTS feedback_reason')
        await conn.execute('ALTER TABLE tenders DROP COLUMN IF EXISTS feedback_time')
        print('✅ Feedback columns dropped')

asyncio.run(drop_columns())
"
```

**4. Verify System Stability**
```bash
# Test API endpoints
python scripts/test_endpoints.sh

# Test data collection
python scripts/collect_with_tavily.py company 比亚迪 --dry-run

# Test DingTalk push
python scripts/test_dingtalk_api.py
```

## Performance Metrics

### Expected Performance
- **Sync Time**: < 30 seconds for 1000 records
- **Optimization Time**: < 10 seconds for 1000 feedback records
- **Database Impact**: Minimal (3 new columns, indexed)
- **Cron Overhead**: ~1 minute every 6 hours

### Monitoring Commands
```bash
# Check database size
psql -c "SELECT pg_size_pretty(pg_total_relation_size('tenders'));"

# Check slow queries
psql -c "SELECT query, mean_exec_time FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 10;"

# Check feedback sync performance
grep "Synced.*feedback records" logs/feedback_sync.log | tail -20
```

## Troubleshooting

### Issue: Sync Fails with DingTalk API Error
**Solution:**
1. Check network connectivity: `curl -I https://api.dingtalk.com`
2. Verify credentials in .env
3. Check spreadsheet permissions
4. Review error logs: `cat logs/feedback_sync.log`

### Issue: No Feedback Synced
**Possible Causes:**
1. No feedback marked in DingTalk spreadsheet
2. Column names don't match
3. Date filter excluding records

**Solution:**
```bash
# Debug sync with verbose output
python scripts/sync_feedback.py --debug
```

### Issue: Optimization Returns Empty Suggestions
**Possible Causes:**
1. Not enough feedback data (< 10 records)
2. Feedback doesn't meet thresholds
3. jieba not installed

**Solution:**
```bash
# Check feedback count
python -c "
from src.models.database import async_session_maker, TenderTable
from sqlalchemy import select, func
import asyncio

async def count():
    async with async_session_maker() as session:
        stmt = select(func.count()).where(TenderTable.is_useful.isnot(None))
        result = await session.execute(stmt)
        print(f'Total feedback: {result.scalar()}')

asyncio.run(count())
"

# Lower thresholds temporarily for testing
# Edit src/services/feedback_optimizer.py
# Set MIN_UPVOTES=1, MIN_DOWNVOTES=1
```

### Issue: Cron Job Not Running
**Solution:**
```bash
# Check cron service
systemctl status cron

# View cron logs
grep CRON /var/log/syslog

# Test cron job manually
./scripts/scheduled_feedback_sync.sh
```

## Success Criteria

The feedback system is considered successfully deployed when:

1. ✅ All tests pass (unit + integration)
2. ✅ Cron job runs successfully every 6 hours
3. ✅ Feedback syncs from DingTalk to database
4. ✅ Optimization generates actionable suggestions
5. ✅ No errors in logs for 24 hours
6. ✅ Performance metrics within expected range
7. ✅ Rollback plan documented and tested

## Next Steps After Verification

1. **Monitor for 1 week** - Collect feedback and observe patterns
2. **Review first optimization** - Apply suggestions if valuable
3. **Tune thresholds** - Adjust MIN_UPVOTES, MIN_DOWNVOTES based on data
4. **Expand automation** - Consider auto-applying suggestions with confidence scores
5. **User feedback** - Gather feedback from team using the system

## Contact and Support

For issues or questions:
- Check logs: `logs/feedback_sync.log`
- Review test results: `pytest tests/test_feedback*.py -v`
- Run diagnostics: `python scripts/analyze_and_optimize.py --debug`
- Consult rollback plan above
