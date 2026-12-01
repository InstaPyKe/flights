#!/usr/bin/env python3
"""ALMAI PREDICTOR — Scheduled Static Football Data Collection & Publication Script.

Executes inside GitHub Actions (or locally with Python 3.10+) using ONLY standard library.
- Fetches permitted OpenFootball CC0 datasets with retries, timeouts, and rate limits.
- Normalizes, converts kickoff dates to UTC, deduplicates, and validates match statuses.
- Permanently preserves all historical completed results in public/data/results.json.
- Generates transparent historical Poisson predictions & walk-forward backtest metrics.
- Validates every output file BEFORE atomically publishing to public/data/.
- Never overwrites the last known good dataset if collection or validation fails.
"""

from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import shutil
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple
import urllib.error
import urllib.request

# Support running either as `python -m scripts.collect_football_data` or `python scripts/collect_football_data.py`
SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.config import (
    CompetitionDataset,
    MAX_RETRIES,
    OPENFOOTBALL_DATASETS,
    RATE_LIMIT_DELAY_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    RETRY_BACKOFF_SECONDS,
    SCHEMA_VERSION,
    SOURCE_LICENSE,
    SOURCE_NAME,
    SOURCE_URL,
    USER_AGENT,
)
from scripts.normalizer import (
    deduplicate_records,
    parse_openfootball_payload,
    slugify,
    to_result_record,
)
from scripts.predictions import generate_predictions_document
from scripts.validator import validate_dataset_bundle

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
logger = logging.getLogger("almai_pipeline")


def fetch_json_with_retries(url: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Fetches a remote JSON URL with timeout, exponential backoff, and structured error reporting."""
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
                status = getattr(resp, "status", 200)
                if status == 200:
                    raw = resp.read().decode("utf-8")
                    return json.loads(raw), None
                last_error = f"HTTP {status} from {url}"
        except urllib.error.HTTPError as e:
            last_error = f"HTTP {e.code} ({e.reason}) for {url}"
            if e.code == 404:
                # Dataset for season may not exist yet — do not retry 404s aggressively
                logger.warning("Dataset not found (404): %s", url)
                return None, last_error
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as e:
            last_error = f"{type(e).__name__}: {e}"

        if attempt < MAX_RETRIES:
            sleep_sec = RETRY_BACKOFF_SECONDS * (2 ** (attempt - 1))
            logger.warning(
                "Attempt %d/%d failed for %s (%s). Retrying in %.1fs...",
                attempt,
                MAX_RETRIES,
                url,
                last_error,
                sleep_sec,
            )
            time.sleep(sleep_sec)

    logger.error("Failed after %d attempts for %s: %s", MAX_RETRIES, url, last_error)
    return None, last_error


def load_json_if_exists(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        logger.warning("Could not read existing file %s: %s", path, e)
        return None


def compute_content_hash(
    competitions: List[Dict[str, Any]],
    fixtures: List[Dict[str, Any]],
    results: List[Dict[str, Any]],
    predictions: List[Dict[str, Any]],
) -> str:
    """Computes deterministic SHA-256 over core football data (ignoring volatile sync timestamps)."""
    def strip_volatile(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        cleaned = []
        for item in items:
            copy = dict(item)
            copy.pop("lastVerifiedUtc", None)
            cleaned.append(copy)
        return cleaned

    canonical = json.dumps(
        {
            "competitions": competitions,
            "fixtures": strip_volatile(fixtures),
            "results": strip_volatile(results),
            "predictions": predictions,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def build_static_bundle(
    datasets: Tuple[CompetitionDataset, ...],
    output_dir: Path,
    now_utc: Optional[datetime] = None,
    fetcher=fetch_json_with_retries,
    rate_limit_delay: float = RATE_LIMIT_DELAY_SECONDS,
) -> Dict[str, Any]:
    """Runs the full collect -> normalize -> merge -> predict -> validate -> atomic publish workflow."""
    now_utc = now_utc or datetime.now(timezone.utc)
    generated_at = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Load previously published data for permanent historical preservation & change detection
    prev_results_doc = load_json_if_exists(output_dir / "results.json") or {}
    prev_results: List[Dict[str, Any]] = prev_results_doc.get("results", []) if isinstance(prev_results_doc.get("results"), list) else []
    prev_metadata = load_json_if_exists(output_dir / "metadata.json") or {}
    prev_hash = prev_metadata.get("contentHash")

    all_parsed: List[Dict[str, Any]] = []
    fetch_errors: List[str] = []
    successful_sources = 0

    # 2. Fetch all permitted OpenFootball CC0 datasets with polite rate limiting
    for idx, ds in enumerate(datasets):
        if idx > 0 and rate_limit_delay > 0:
            time.sleep(rate_limit_delay)
        logger.info("Fetching %s (%s)...", ds.name, ds.season)
        payload, err = fetcher(ds.url)
        if payload is None:
            if err:
                fetch_errors.append(f"{ds.name} {ds.season}: {err}")
            continue

        records = parse_openfootball_payload(payload, ds, now_utc)
        logger.info("Parsed %d records for %s (%s)", len(records), ds.name, ds.season)
        all_parsed.extend(records)
        successful_sources += 1

    if successful_sources == 0 or not all_parsed:
        raise RuntimeError(
            "All remote OpenFootball fetches failed or yielded zero matches. "
            f"Preserving last known good dataset untouched. Errors: {fetch_errors}"
        )

    # 3. Deduplicate newly collected records
    unique_records, duplicates_removed = deduplicate_records(all_parsed)
    logger.info("Deduplicated records: %d unique (%d duplicates skipped)", len(unique_records), duplicates_removed)

    # 4. Separate active/upcoming fixtures from completed historical results
    active_fixtures = [r for r in unique_records if r["status"] != "FINISHED"]
    active_fixtures.sort(key=lambda r: r["kickoffUtc"])

    new_finished = [to_result_record(r) for r in unique_records if r["status"] == "FINISHED"]

    # 5. Permanently preserve ALL previous historical results (never drop prior FINISHED matches)
    merged_results_by_fp: Dict[str, Dict[str, Any]] = {}
    for prev in prev_results:
        fp = prev.get("fingerprint")
        if fp:
            merged_results_by_fp[fp] = prev
    preserved_before = len(merged_results_by_fp)

    for res in new_finished:
        merged_results_by_fp[res["fingerprint"]] = res

    all_results = sorted(
        merged_results_by_fp.values(),
        key=lambda r: r.get("kickoffUtc", ""),
        reverse=True,
    )

    # 6. Build competitions summary
    comp_map: Dict[str, Dict[str, Any]] = {}
    for ds in datasets:
        cid = f"{slugify(ds.code)}_{slugify(ds.season)}"
        fx_count = sum(1 for f in active_fixtures if f["competitionId"] == cid)
        res_count = sum(1 for r in all_results if r["competitionId"] == cid)
        if fx_count == 0 and res_count == 0:
            continue
        comp_map[cid] = {
            "id": cid,
            "code": ds.code,
            "name": ds.name,
            "country": ds.country,
            "season": ds.season,
            "sourceName": SOURCE_NAME,
            "sourceUrl": ds.url,
            "sourceLicense": SOURCE_LICENSE,
            "fixtureCount": fx_count,
            "resultCount": res_count,
        }
    competitions_list = sorted(comp_map.values(), key=lambda c: (c["season"], c["name"]), reverse=True)

    # 7. Generate transparent statistical predictions & walk-forward backtest
    predictions_doc = generate_predictions_document(active_fixtures, all_results, generated_at)

    # 8. Build live.json honestly (OpenFootball CC0 does not provide live in-play feeds)
    live_doc = {
        "schemaVersion": SCHEMA_VERSION,
        "generatedAtUtc": generated_at,
        "liveCoverageAvailable": False,
        "status": "DATA_UNAVAILABLE",
        "notice": (
            "Real-time live scores are currently unavailable. OpenFootball (CC0 1.0 Public Domain) "
            "provides verified fixture schedules and completed historical results, not real-time in-play feeds."
        ),
        "count": 0,
        "matches": [],
    }

    competitions_doc = {
        "schemaVersion": SCHEMA_VERSION,
        "generatedAtUtc": generated_at,
        "count": len(competitions_list),
        "competitions": competitions_list,
    }

    fixtures_doc = {
        "schemaVersion": SCHEMA_VERSION,
        "generatedAtUtc": generated_at,
        "count": len(active_fixtures),
        "fixtures": active_fixtures,
    }

    results_doc = {
        "schemaVersion": SCHEMA_VERSION,
        "generatedAtUtc": generated_at,
        "count": len(all_results),
        "preservedHistoricalCount": preserved_before,
        "results": all_results,
    }

    # 9. Change detection via content hash
    content_hash = compute_content_hash(
        competitions_list,
        active_fixtures,
        all_results,
        predictions_doc["predictions"],
    )
    data_changed = content_hash != prev_hash

    metadata_doc = {
        "schemaVersion": SCHEMA_VERSION,
        "version": f"{SCHEMA_VERSION}+{content_hash}",
        "contentHash": content_hash,
        "generatedAtUtc": generated_at,
        "lastSuccessfulUpdateUtc": generated_at,
        "sourceName": SOURCE_NAME,
        "sourceUrl": SOURCE_URL,
        "sourceLicense": SOURCE_LICENSE,
        "datasetCoverage": {
            "competitionsCount": len(competitions_list),
            "competitions": sorted({c["name"] for c in competitions_list}),
            "seasons": sorted({c["season"] for c in competitions_list}, reverse=True),
            "upcomingFixtures": sum(1 for f in active_fixtures if f["status"] == "UPCOMING"),
            "unavailableStatusFixtures": sum(1 for f in active_fixtures if f["status"] == "DATA_UNAVAILABLE"),
            "historicalResults": len(all_results),
            "predictionsCount": predictions_doc["count"],
        },
        "dataFreshness": {
            "status": "FRESH" if not fetch_errors else "PARTIAL_SYNC",
            "schedule": "Automated via GitHub Actions every 6 hours",
            "isStale": False,
        },
        "lastSyncStatus": {
            "status": "SUCCESS" if not fetch_errors else "SUCCESS_WITH_WARNINGS",
            "successfulDatasets": successful_sources,
            "totalDatasets": len(datasets),
            "duplicatesRemoved": duplicates_removed,
            "dataChanged": data_changed,
            "errors": fetch_errors,
        },
        "liveData": {
            "available": False,
            "status": "DATA_UNAVAILABLE",
            "reason": "OpenFootball (CC0 1.0) does not provide real-time live score feeds.",
        },
        "backtest": predictions_doc["backtest"],
        "files": {
            "competitions": "/data/competitions.json",
            "fixtures": "/data/fixtures.json",
            "live": "/data/live.json",
            "results": "/data/results.json",
            "predictions": "/data/predictions.json",
            "metadata": "/data/metadata.json",
        },
    }

    # 10. Validate ALL generated files BEFORE publishing!
    validation_errors = validate_dataset_bundle(
        competitions_doc=competitions_doc,
        fixtures_doc=fixtures_doc,
        live_doc=live_doc,
        results_doc=results_doc,
        predictions_doc=predictions_doc,
        metadata_doc=metadata_doc,
        previous_results=prev_results,
    )
    if validation_errors:
        raise ValueError(
            "Validation failed — refusing to overwrite existing public/data/: "
            + "; ".join(validation_errors[:10])
        )

    # 11. Skip file writes if football data has not changed AND all files already exist
    required_files = [
        "competitions.json",
        "fixtures.json",
        "live.json",
        "results.json",
        "predictions.json",
        "metadata.json",
    ]
    all_exist = all((output_dir / name).exists() for name in required_files)
    if not data_changed and all_exist:
        logger.info(
            "No football data changes detected (contentHash=%s). Skipping unnecessary overwrite.",
            content_hash,
        )
        return {
            "changed": False,
            "contentHash": content_hash,
            "fixturesCount": len(active_fixtures),
            "resultsCount": len(all_results),
            "predictionsCount": predictions_doc["count"],
            "errors": fetch_errors,
        }

    # 12. Atomic staged write into temporary directory, then replace into output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    docs = {
        "competitions.json": competitions_doc,
        "fixtures.json": fixtures_doc,
        "live.json": live_doc,
        "results.json": results_doc,
        "predictions.json": predictions_doc,
        "metadata.json": metadata_doc,
    }

    with tempfile.TemporaryDirectory(prefix="almai_stage_") as tmp:
        stage_dir = Path(tmp)
        for filename, doc in docs.items():
            target = stage_dir / filename
            target.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            # Double-check serialized JSON parses cleanly
            json.loads(target.read_text(encoding="utf-8"))

        for filename in docs:
            shutil.copy2(stage_dir / filename, output_dir / filename)

    logger.info(
        "Published static data successfully: %d competitions, %d fixtures, %d historical results, %d predictions (hash=%s).",
        len(competitions_list),
        len(active_fixtures),
        len(all_results),
        predictions_doc["count"],
        content_hash,
    )
    return {
        "changed": True,
        "contentHash": content_hash,
        "fixturesCount": len(active_fixtures),
        "resultsCount": len(all_results),
        "predictionsCount": predictions_doc["count"],
        "errors": fetch_errors,
    }


def main() -> int:
    output_dir = REPO_ROOT / "public" / "data"
    try:
        summary = build_static_bundle(OPENFOOTBALL_DATASETS, output_dir)
        print(json.dumps(summary, indent=2))
        return 0
    except Exception as exc:
        logger.error("Pipeline aborted cleanly (last known good dataset preserved): %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
