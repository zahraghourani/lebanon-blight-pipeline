"""One polite GET with retries, used by both extractors."""
import logging
import time

import requests

from src.settings import USER_AGENT

log = logging.getLogger(__name__)

RETRY_STATUS = {429, 500, 502, 503, 504}


def get_with_retry(url, params=None, retries=4, timeout=60):
    """GET a URL. Retries on rate limits (429), server errors and network errors,
    waiting 2, 4, 8... seconds between tries. Other errors (e.g. 400) fail at once."""
    headers = {"User-Agent": USER_AGENT}
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=timeout)
        except requests.RequestException as err:
            if attempt == retries:
                raise
            log.warning("network error (%s), retry %d/%d", err, attempt, retries)
        else:
            if resp.status_code not in RETRY_STATUS:
                resp.raise_for_status()
                return resp
            if attempt == retries:
                resp.raise_for_status()
            log.warning("HTTP %d from %s, retry %d/%d", resp.status_code, url, attempt, retries)
        time.sleep(2 ** attempt)
