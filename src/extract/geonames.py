"""Source 2 (file): the GeoNames dump of Lebanese places, LB.zip."""
import logging
import zipfile
from datetime import datetime, timezone

from src.extract.http import get_with_retry
from src.settings import GEONAMES_RAW_DIR

log = logging.getLogger(__name__)

URL = "https://download.geonames.org/export/dump/LB.zip"


def extract_geonames():
    """Download LB.zip and save it untouched. Returns one manifest row."""
    resp = get_with_retry(URL)
    GEONAMES_RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = GEONAMES_RAW_DIR / "LB.zip"
    path.write_bytes(resp.content)          # overwritten on each run: never duplicated

    with zipfile.ZipFile(path) as z, z.open("LB.txt") as f:
        records = sum(1 for _ in f)          # one place per line

    log.info("GeoNames: %d places saved to %s", records, path.name)
    return [{
        "source": "geonames",
        "url": URL,
        "file": str(path.relative_to(GEONAMES_RAW_DIR.parents[1])),
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "records": records,
    }]
