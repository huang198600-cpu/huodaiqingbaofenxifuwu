"""Read feedback from DingTalk spreadsheet."""
import os
from datetime import datetime
from typing import List, Dict, Any
from src.services.dingtalk import DingTalkClient

try:
    from alibabacloud_dingtalk.notable_1_0 import models as notable_models
    from alibabacloud_tea_util import models as util_models
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False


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
    """
    if not SDK_AVAILABLE:
        print("SDK not available for reading feedback")
        return []

    try:
        client = DingTalkClient()
        token = client.get_access_token()

        # Set request headers
        headers = notable_models.GetRecordsHeaders()
        headers.x_acs_dingtalk_access_token = token

        # Build request
        request = notable_models.GetRecordsRequest(
            user_id=client.operator_id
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

            # Check if feedback exists (not "未评价")
            feedback_field = fields.get("有用性", {})
            feedback_value = feedback_field.text if hasattr(feedback_field, 'text') else str(feedback_field)

            if feedback_value not in ["有用", "无用"]:
                continue  # Skip records without feedback

            # Get feedback time
            feedback_time_field = fields.get("反馈时间", {})
            feedback_time_str = feedback_time_field.text if hasattr(feedback_time_field, 'text') else ""

            if not feedback_time_str:
                continue

            # Parse feedback time (DingTalk format: "2026-02-11 14:30")
            try:
                feedback_time = datetime.strptime(feedback_time_str, "%Y-%m-%d %H:%M")
            except ValueError:
                continue

            # Filter by time
            if feedback_time <= since:
                continue

            # Get source URL
            url_field = fields.get("来源URL", {})
            source_url = url_field.text if hasattr(url_field, 'text') else ""

            if not source_url:
                continue

            # Get feedback reason
            reason_field = fields.get("反馈说明", {})
            feedback_reason = reason_field.text if hasattr(reason_field, 'text') else None

            feedback_records.append({
                "source_url": source_url,
                "is_useful": feedback_value == "有用",
                "feedback_reason": feedback_reason,
                "feedback_time": feedback_time
            })

        return feedback_records

    except Exception as e:
        print(f"Error fetching feedback from DingTalk: {e}")
        import traceback
        traceback.print_exc()
        return []
