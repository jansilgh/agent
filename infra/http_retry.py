import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Callable, TypeVar

import requests

ResponseT = TypeVar('ResponseT')

def _parse_retry_after(value: str | None) -> float | None:
    """Parse Retry-After as seconds or an HTTP date."""
    if not value:
        return None

    try:
        return max(0.0, float(value))
    except ValueError:
        pass

    try:
        retry_at = parsedate_to_datetime(value)

        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)

        now = datetime.now(timezone.utc)
        return max(0.0, (retry_at - now).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return None

def request_with_retry(
    request: Callable[[], ResponseT],
    *,
    max_attempts: int = 5,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
) -> ResponseT:
    """Retry transient HTTP failures with bounded exponential backoff."""
    if base_delay < 0 or max_delay < 0:
        raise ValueError('Retry delays must be non-negative floats.')

    for attempt in range(max_attempts):
        try:
            response = request()
        except (requests.Timeout, requests.ConnectionError):
            if attempt == max_attempts - 1:
                raise

            delay_cap = min(
                max_delay,
                base_delay * (2 ** attempt),
            )
            time.sleep(random.uniform(0.0, delay_cap))
            continue

        status = response.status_code

        if status != 429 and not 500 <= status <= 599:
            return response

        if attempt == max_attempts - 1:
            return response

        delay_cap = min(
            max_delay,
            base_delay * (2 ** attempt),
        )
        delay = random.uniform(0.0, delay_cap)

        retry_after = _parse_retry_after(
            response.headers.get('Retry-After')
        )

        if retry_after is not None:
            delay = max(delay, retry_after)

        time.sleep(delay)

    raise RuntimeError('Retry loop exited unexpectedly.')
