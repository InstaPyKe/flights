"""Strict schema & domain invariant validator for all six ALMAI static JSON files."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from .config import ALLOWED_STATUSES


def _is_valid_utc_iso(value: Any) -> bool:
    if not isinstance(value, str) or not value.endswith("Z"):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        return True
    except ValueError:
        return False


def validate_dataset_bundle(
    *,
    competitions_doc: Dict[str, Any],
    fixtures_doc: Dict[str, Any],
    live_doc: Dict[str, Any],
    results_doc: Dict[str, Any],
    predictions_doc: Dict[str, Any],
    metadata_doc: Dict[str, Any],
    previous_results: Optional[List[Dict[str, Any]]] = None,
) -> List[str]:
    """Returns a list of validation error messages (empty list means 100% valid)."""
    errors: List[str] = []

    # 1. competitions.json
    for key in ("schemaVersion", "generatedAtUtc", "count", "competitions"):
        if key not in competitions_doc:
            errors.append(f"competitions.json missing key: {key}")
    comps = competitions_doc.get("competitions", [])
    if not isinstance(comps, list) or competitions_doc.get("count") != len(comps):
        errors.append("competitions.json count mismatch or invalid list")

    # 2. fixtures.json
    for key in ("schemaVersion", "generatedAtUtc", "count", "fixtures"):
        if key not in fixtures_doc:
            errors.append(f"fixtures.json missing key: {key}")
    fixtures = fixtures_doc.get("fixtures", [])
    if not isinstance(fixtures, list) or fixtures_doc.get("count") != len(fixtures):
        errors.append("fixtures.json count mismatch or invalid list")

    seen_fx_fp = set()
    for i, fx in enumerate(fixtures):
        fp = fx.get("fingerprint")
        if not fp or fp in seen_fx_fp:
            errors.append(f"fixtures.json[{i}] missing or duplicate fingerprint: {fp}")
        else:
            seen_fx_fp.add(fp)

        status = fx.get("status")
        if status not in ALLOWED_STATUSES:
            errors.append(f"fixtures.json[{i}] invalid status: {status}")

        if not _is_valid_utc_iso(fx.get("kickoffUtc")):
            errors.append(f"fixtures.json[{i}] invalid kickoffUtc: {fx.get('kickoffUtc')}")

        # Rule: never convert missing scores to 0-0 for UPCOMING / DATA_UNAVAILABLE
        if status in {"UPCOMING", "DATA_UNAVAILABLE", "POSTPONED", "CANCELLED"} and fx.get("score") is not None:
            errors.append(f"fixtures.json[{i}] non-played status {status} must not contain fabricated score")

        if status == "FINISHED" and fx.get("score") is None:
            errors.append(f"fixtures.json[{i}] FINISHED fixture missing verified score")

    # 3. live.json
    for key in ("schemaVersion", "generatedAtUtc", "liveCoverageAvailable", "status", "notice", "count", "matches"):
        if key not in live_doc:
            errors.append(f"live.json missing key: {key}")
    live_matches = live_doc.get("matches", [])
    if not isinstance(live_matches, list) or live_doc.get("count") != len(live_matches):
        errors.append("live.json count mismatch")
    if live_doc.get("liveCoverageAvailable") is False and len(live_matches) > 0:
        errors.append("live.json claims liveCoverageAvailable=false but contains matches")

    # 4. results.json
    for key in ("schemaVersion", "generatedAtUtc", "count", "preservedHistoricalCount", "results"):
        if key not in results_doc:
            errors.append(f"results.json missing key: {key}")
    results = results_doc.get("results", [])
    if not isinstance(results, list) or results_doc.get("count") != len(results):
        errors.append("results.json count mismatch or invalid list")

    seen_res_fp = set()
    for i, res in enumerate(results):
        fp = res.get("fingerprint")
        if not fp or fp in seen_res_fp:
            errors.append(f"results.json[{i}] missing or duplicate fingerprint: {fp}")
        else:
            seen_res_fp.add(fp)

        if res.get("status") != "FINISHED":
            errors.append(f"results.json[{i}] status must be FINISHED, got {res.get('status')}")

        score = res.get("score")
        if not isinstance(score, dict) or not isinstance(score.get("home"), int) or not isinstance(score.get("away"), int):
            errors.append(f"results.json[{i}] missing verified integer score")

        if not _is_valid_utc_iso(res.get("kickoffUtc")):
            errors.append(f"results.json[{i}] invalid kickoffUtc: {res.get('kickoffUtc')}")

    # Permanent historical result preservation invariant
    if previous_results:
        prev_fps = {r.get("fingerprint") for r in previous_results if r.get("fingerprint")}
        missing = prev_fps - seen_res_fp
        if missing:
            errors.append(
                f"results.json dropped {len(missing)} previously preserved historical result(s)"
            )

    # 5. predictions.json
    for key in ("schemaVersion", "generatedAtUtc", "modelName", "modelVersion", "disclaimer", "backtest", "count", "predictions"):
        if key not in predictions_doc:
            errors.append(f"predictions.json missing key: {key}")
    preds = predictions_doc.get("predictions", [])
    if not isinstance(preds, list) or predictions_doc.get("count") != len(preds):
        errors.append("predictions.json count mismatch or invalid list")

    for i, p in enumerate(preds):
        probs = p.get("probabilities", {})
        try:
            total = round(float(probs["homeWin"]) + float(probs["draw"]) + float(probs["awayWin"]), 1)
            if abs(total - 100.0) > 0.05:
                errors.append(f"predictions.json[{i}] 1X2 probabilities sum to {total}, expected 100.0")
        except (KeyError, TypeError, ValueError):
            errors.append(f"predictions.json[{i}] missing or invalid 1X2 probabilities")

        if p.get("isEstimate") is not True:
            errors.append(f"predictions.json[{i}] must set isEstimate=true")

    # 6. metadata.json
    for key in (
        "schemaVersion",
        "version",
        "contentHash",
        "generatedAtUtc",
        "lastSuccessfulUpdateUtc",
        "sourceName",
        "sourceUrl",
        "sourceLicense",
        "datasetCoverage",
        "dataFreshness",
        "lastSyncStatus",
        "liveData",
        "files",
    ):
        if key not in metadata_doc:
            errors.append(f"metadata.json missing key: {key}")

    if not _is_valid_utc_iso(metadata_doc.get("generatedAtUtc")):
        errors.append("metadata.json generatedAtUtc must be valid UTC ISO-8601")

    return errors
