#!/bin/bash
# Scheduled feedback sync and optimization
# Run every 30 minutes via cron

cd /home/hr/huodaiqingbaofenxifuwu

# Sync feedback from DingTalk
echo "=== $(date) ===" >> logs/feedback_sync.log
python scripts/sync_feedback.py >> logs/feedback_sync.log 2>&1

# Analyze and optimize (after sync)
python scripts/analyze_and_optimize.py >> logs/feedback_optimize.log 2>&1
