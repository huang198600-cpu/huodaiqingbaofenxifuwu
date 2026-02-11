"""Read feedback from DingTalk spreadsheet."""
import logging
from datetime import datetime
from typing import List, Dict, Any
from src.services.dingtalk import DingTalkClient

# Configure logger
logger = logging.getLogger(__name__)

try:
    from alibabacloud_dingtalk.notable_1_0 import models as notable_models
    from alibabacloud_tea_util import models as util_models
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False

# Field name constants for DingTalk spreadsheet
FIELD_USEFULNESS = "有用性"
FIELD_FEEDBACK_TIME = "反馈时间"
FIELD_SOURCE_URL = "来源URL"
FIELD_FEEDBACK_REASON = "反馈说明"

# Feedback value constants
FEEDBACK_USEFUL = "有用"
FEEDBACK_NOT_USEFUL = "无用"
FEEDBACK_NOT_RATED = "未评价"

# DateTime format constant
DINGTALK_DATETIME_FORMAT = "%Y-%m-%d %H:%M"


async def fetch_feedback_from_dingtalk(since: datetime) -> List[Dict[str, Any]]:
    """
    Fetch feedback records from DingTalk spreadsheet.

    Args:
        since: Only fetch records updated after this time

    Returns:
        List of feedback records with keys:
        - source_url: str - The tender URL
        - is_useful: bool - True if marked useful, False if useless
        - feedback_reason: str or None - Optional explanation
        - feedback_time: datetime - When feedback was given

    Raises:
        TypeError: If `since` is not a datetime object
    """
    # Input validation
    if not isinstance(since, datetime):
        raise TypeError(f"since must be datetime, got {type(since)}")

    if not SDK_AVAILABLE:
        logger.warning("SDK not available for reading feedback")
        return []

    try:
        client = DingTalkClient()
        token = client.get_access_token()

        # Set request headers
        headers = notable_models.GetRecordsHeaders()
        headers.x_acs_dingtalk_access_token = token

        # Build request
        request = notable_models.GetRecordsRequest(
            operator_id=client.operator_id
        )

        # Call API to get all records
        response = client._sdk_client.get_records_with_options(
            client.base_id,
            client.sheet_id,
            request,
            headers,
            util_models.RuntimeOptions()
        )

        # Parse response
        if not response or not response.records:
            return []

        all_records = response.records
        feedback_records = []

        for record in all_records:
            fields = record.fields if hasattr(record, 'fields') else {}

            # Check if feedback exists
            feedback_field = fields.get(FIELD_USEFULNESS, {})
            feedback_value = feedback_field.text if hasattr(feedback_field, 'text') else str(feedback_field)

            if feedback_value not in [FEEDBACK_USEFUL, FEEDBACK_NOT_USEFUL]:
                logger.debug(f"Skipping record: feedback not rated (value: {feedback_value})")
                continue  # Skip records without feedback

            # Get feedback time
            feedback_time_field = fields.get(FIELD_FEEDBACK_TIME, {})
            feedback_time_str = feedback_time_field.text if hasattr(feedback_time_field, 'text') else ""

            if not feedback_time_str:
                logger.debug("Skipping record: missing feedback time")
                continue

            # Parse feedback time
            try:
                feedback_time = datetime.strptime(feedback_time_str, DINGTALK_DATETIME_FORMAT)
            except ValueError as e:
                logger.debug(f"Skipping record: invalid feedback time format '{feedback_time_str}': {e}")
                continue

            # Filter by time
            if feedback_time <= since:
                logger.debug(f"Skipping record: feedback time {feedback_time} is before {since}")
                continue

            # Get source URL
            url_field = fields.get(FIELD_SOURCE_URL, {})
            source_url = url_field.text if hasattr(url_field, 'text') else ""

            if not source_url:
                logger.debug("Skipping record: missing source URL")
                continue

            # Get feedback reason
            reason_field = fields.get(FIELD_FEEDBACK_REASON, {})
            feedback_reason = reason_field.text if hasattr(reason_field, 'text') else None

            feedback_records.append({
                "source_url": source_url,
                "is_useful": feedback_value == FEEDBACK_USEFUL,
                "feedback_reason": feedback_reason,
                "feedback_time": feedback_time
            })

        return feedback_records

    except Exception as e:
        logger.error(f"Failed to fetch feedback from DingTalk: {e}", exc_info=True)
        return []
