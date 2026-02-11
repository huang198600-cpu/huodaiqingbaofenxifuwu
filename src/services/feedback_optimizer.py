"""Feedback optimizer engine for improving search and filter rules.

This module analyzes feedback data to generate optimization suggestions.
"""

import os
import json
import shutil
from collections import Counter
from datetime import datetime
from typing import List, Dict, Set
from urllib.parse import urlparse

import jieba

from src.models.database import TenderTable
from src.config import (
    MIN_FEEDBACK_THRESHOLD,
    USEFUL_KEYWORDS_TOP_N,
    JUNK_KEYWORDS_TOP_N,
    TRUSTED_DOMAINS_TOP_N,
    BACKUP_DIR,
    MAX_BACKUPS
)

# Common Chinese stop words to filter out
STOP_WORDS = {
    # Common business terms
    '招标', '采购', '公告', '公示', '邀请', '公告', '信息', '通知',
    '项目', '工程', '服务', '业务', '工作', '事务',

    # Common verbs
    '进行', '开展', '实施', '执行', '完成', '办理',

    # Common logistics terms (too generic)
    '物流', '运输', '货运', '配送', '仓储', '供应链',
    '国际', '国内', '海运', '空运', '陆运', '铁路',

    # Common company suffixes
    '有限公司', '股份有限公司', '公司', '集团', '企业',
    '股份', '有限', '责任', '公司', '集团',

    # Common words in tender titles
    '年度', '季度', '月份', '服务', '项目', '业务',
    '供应商', '服务商', '合作', '合作方', '中标',

    # Numbers and date terms
    '一', '二', '三', '四', '五', '六', '七', '八', '九', '十',
    '1', '2', '3', '4', '5', '6', '7', '8', '9', '0',
    '年', '月', '日', '时', '分',

    # Common filler words
    '的', '了', '在', '是', '我', '有', '和', '就',
    '不', '人', '都', '一', '一个', '上', '也', '很',
    '到', '说', '要', '去', '你', '会', '着', '没有',
    '看', '好', '自己', '这',

    # Domain-related
    'www', 'http', 'https', 'com', 'cn', 'org', 'net',

    # Other common terms
    '关于', '如下', '如下', '等', '等等', '及', '与',
}


def extract_keywords_from_text(text: str, top_n: int = 10) -> List[str]:
    """Extract keywords from Chinese text using jieba.

    Args:
        text: Input text to extract keywords from
        top_n: Maximum number of keywords to return

    Returns:
        List of top keywords by frequency
    """
    if not text:
        return []

    # Use jieba to segment Chinese text
    words = jieba.cut(text)

    # Filter out stop words and short words
    keywords = [
        word.strip()
        for word in words
        if word.strip()
        and len(word.strip()) >= 2  # At least 2 characters
        and word.strip() not in STOP_WORDS
    ]

    # Count keyword frequency
    keyword_counts = Counter(keywords)

    # Return top N keywords
    return [word for word, count in keyword_counts.most_common(top_n)]


class FeedbackOptimizer:
    """Optimizer for analyzing feedback and generating suggestions."""

    def __init__(self):
        """Initialize the optimizer."""
        self.backup_dir = BACKUP_DIR
        os.makedirs(self.backup_dir, exist_ok=True)

    def fetch_feedback_tenders(self) -> List[TenderTable]:
        """Fetch all tenders with feedback from database.

        Returns:
            List of tenders with user feedback
        """
        # This would be implemented using database queries
        # For now, return empty list - will be populated by sync script
        return []

    def extract_keywords_from_tenders(
        self,
        tenders: List[TenderTable],
        text_fields: List[str] = None
    ) -> List[str]:
        """Extract keywords from multiple tenders.

        Args:
            tenders: List of tenders to analyze
            text_fields: Fields to extract keywords from (default: title, description)

        Returns:
            List of top keywords across all tenders
        """
        if text_fields is None:
            text_fields = ['title', 'description']

        all_keywords = []

        for tender in tenders:
            # Combine text from specified fields
            text_parts = []
            for field in text_fields:
                if hasattr(tender, field):
                    value = getattr(tender, field)
                    if value:
                        text_parts.append(str(value))

            # Extract keywords from combined text
            combined_text = ' '.join(text_parts)
            keywords = extract_keywords_from_text(combined_text, top_n=20)
            all_keywords.extend(keywords)

        # Count and return top keywords
        keyword_counts = Counter(all_keywords)
        return [word for word, count in keyword_counts.most_common(USEFUL_KEYWORDS_TOP_N)]

    def extract_domains_from_tenders(self, tenders: List[TenderTable]) -> List[str]:
        """Extract trusted domains from tenders.

        Args:
            tenders: List of tenders to analyze

        Returns:
            List of unique domain names
        """
        domains = set()

        for tender in tenders:
            if hasattr(tender, 'source_url') and tender.source_url:
                try:
                    parsed = urlparse(tender.source_url)
                    domain = parsed.netloc.lower()

                    # Remove www. prefix if present
                    if domain.startswith('www.'):
                        domain = domain[4:]

                    domains.add(domain)
                except Exception:
                    continue

        return sorted(list(domains))[:TRUSTED_DOMAINS_TOP_N]

    async def analyze_feedback(self, tenders: List[TenderTable]) -> Dict:
        """Analyze feedback data and generate optimization suggestions.

        Args:
            tenders: List of tenders with feedback to analyze

        Returns:
            Dictionary with optimization suggestions:
            {
                'new_search_terms': List[str],  # Suggested search terms
                'new_filter_keywords': List[str],  # Suggested junk filters
                'trusted_domains': List[str],  # Trusted domains
                'useful_keywords': List[str],  # Keywords from useful records
                'junk_keywords': List[str],  # Keywords from junk records
                'stats': Dict  # Analysis statistics
            }
        """
        # Check minimum threshold
        if len(tenders) < MIN_FEEDBACK_THRESHOLD:
            return {
                'new_search_terms': [],
                'new_filter_keywords': [],
                'trusted_domains': [],
                'useful_keywords': [],
                'junk_keywords': [],
                'stats': {
                    'total_tenders': len(tenders),
                    'useful_count': 0,
                    'junk_count': 0,
                    'below_threshold': True
                }
            }

        # Separate by feedback type
        useful_tenders = [t for t in tenders if t.feedback == 'useful']
        junk_tenders = [t for t in tenders if t.feedback == 'junk']

        # Extract keywords from useful records
        useful_keywords = self.extract_keywords_from_tenders(useful_tenders)

        # Extract keywords from junk records (for filtering)
        junk_keywords = self.extract_keywords_from_tenders(junk_tenders)

        # Extract trusted domains from useful records
        trusted_domains = self.extract_domains_from_tenders(useful_tenders)

        # Generate suggestions
        suggestions = {
            'new_search_terms': useful_keywords[:USEFUL_KEYWORDS_TOP_N],
            'new_filter_keywords': junk_keywords[:JUNK_KEYWORDS_TOP_N],
            'trusted_domains': trusted_domains,
            'useful_keywords': useful_keywords,
            'junk_keywords': junk_keywords,
            'stats': {
                'total_tenders': len(tenders),
                'useful_count': len(useful_tenders),
                'junk_count': len(junk_tenders),
                'below_threshold': False
            }
        }

        return suggestions

    def backup_config(self, config_file: str = 'keywords_config.json') -> str:
        """Create backup of current configuration.

        Args:
            config_file: Path to config file to backup

        Returns:
            Path to created backup file
        """
        if not os.path.exists(config_file):
            return ""

        # Create backup filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_file = os.path.join(
            self.backup_dir,
            f"{os.path.basename(config_file)}.{timestamp}.bak"
        )

        # Copy file to backup
        shutil.copy2(config_file, backup_file)

        # Clean old backups
        self._cleanup_old_backups(config_file)

        return backup_file

    def _cleanup_old_backups(self, config_file: str):
        """Remove old backups keeping only MAX_BACKUPS most recent.

        Args:
            config_file: Original config file name
        """
        base_name = os.path.basename(config_file)
        pattern = f"{base_name}.*.bak"

        # Get all backup files for this config
        backups = []
        for filename in os.listdir(self.backup_dir):
            if filename.startswith(base_name) and filename.endswith('.bak'):
                filepath = os.path.join(self.backup_dir, filename)
                backups.append((filepath, os.path.getmtime(filepath)))

        # Sort by modification time (oldest first)
        backups.sort(key=lambda x: x[1])

        # Remove old backups if we have too many
        while len(backups) > MAX_BACKUPS:
            filepath, _ = backups.pop(0)
            try:
                os.remove(filepath)
            except Exception:
                pass

    def apply_optimization(
        self,
        suggestions: Dict,
        config_file: str = 'keywords_config.json',
        dry_run: bool = False
    ) -> Dict:
        """Apply optimization suggestions to configuration.

        Args:
            suggestions: Optimization suggestions from analyze_feedback()
            config_file: Path to config file to update
            dry_run: If True, don't actually apply changes

        Returns:
            Dictionary with apply results:
            {
                'backup_file': str,  # Path to backup file
                'changes': Dict,  # Changes that would be/were applied
                'success': bool
            }
        """
        # Create backup first
        backup_file = self.backup_config(config_file)

        # Load existing config
        existing_config = {}
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                existing_config = json.load(f)

        # Prepare changes
        changes = {
            'new_search_terms': suggestions.get('new_search_terms', []),
            'new_filter_keywords': suggestions.get('new_filter_keywords', []),
            'new_trusted_domains': suggestions.get('trusted_domains', [])
        }

        if dry_run:
            return {
                'backup_file': backup_file,
                'changes': changes,
                'success': True,
                'dry_run': True
            }

        # Apply changes (merge with existing)
        updated_config = existing_config.copy()

        # Add new search terms (avoiding duplicates)
        if 'search_terms' not in updated_config:
            updated_config['search_terms'] = []

        existing_terms = set(updated_config['search_terms'])
        for term in changes['new_search_terms']:
            if term not in existing_terms:
                updated_config['search_terms'].append(term)

        # Add new filter keywords (avoiding duplicates)
        if 'junk_keywords' not in updated_config:
            updated_config['junk_keywords'] = []

        existing_filters = set(updated_config['junk_keywords'])
        for keyword in changes['new_filter_keywords']:
            if keyword not in existing_filters:
                updated_config['junk_keywords'].append(keyword)

        # Add trusted domains
        if 'trusted_domains' not in updated_config:
            updated_config['trusted_domains'] = []

        existing_domains = set(updated_config['trusted_domains'])
        for domain in changes['new_trusted_domains']:
            if domain not in existing_domains:
                updated_config['trusted_domains'].append(domain)

        # Add metadata
        updated_config['_last_optimized'] = datetime.now().isoformat()
        updated_config['_optimized_from_feedback'] = True

        # Write updated config
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(updated_config, f, ensure_ascii=False, indent=2)

        return {
            'backup_file': backup_file,
            'changes': changes,
            'success': True,
            'dry_run': False
        }
