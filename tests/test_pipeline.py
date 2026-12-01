"""Comprehensive unit & integration tests for ALMAI PREDICTOR static data pipeline."""

from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest

from scripts.collect_football_data import build_static_bundle
from scripts.config import CompetitionDataset
from scripts.normalizer import (
    classify_match_status,
    deduplicate_records,
    extract_verified_score,
    parse_kickoff_utc,
    parse_openfootball_payload,
)
from scripts.predictions import generate_predictions_document
from scripts.validator import validate_dataset_bundle


SAMPLE_DATASET = CompetitionDataset(
    code="en.1",
    name="Premier League",
    country="England",
    season="2025-26",
    url="https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/en.1.json",
)


class FootballPipelineTests(unittest.TestCase):
    def test_utc_conversion_and_time_known_flag(self):
        iso, date_str, known = parse_kickoff_utc("2026-12-05", "15:30")
        self.assertEqual(iso, "2026-12-05T15:30:00Z")
        self.assertEqual(date_str, "2026-12-05")
        self.assertTrue(known)

        iso2, date2, known2 = parse_kickoff_utc("2026-12-05", None)
        self.assertEqual(iso2, "2026-12-05T00:00:00Z")
        self.assertEqual(date2, "2026-12-05")
        self.assertFalse(known2)

    def test_never_fabricates_zero_zero_or_live_status(self):
        self.assertIsNone(extract_verified_score(None))
        self.assertIsNone(extract_verified_score({}))
        self.assertIsNone(extract_verified_score({"ft": [None, None]}))
        self.assertIsNone(extract_verified_score({"ft": [-1, 0]}))

        now_utc = datetime(2026, 12, 1, 18, 0, tzinfo=timezone.utc)
        # Past kickoff without verified score MUST be DATA_UNAVAILABLE, never LIVE or FINISHED
        status, note = classify_match_status(None, None, "2026-12-01T15:00:00Z", now_utc)
        self.assertEqual(status, "DATA_UNAVAILABLE")
        self.assertIsNotNone(note)

        # Future kickoff -> UPCOMING
        status_up, _ = classify_match_status(None, None, "2026-12-02T15:00:00Z", now_utc)
        self.assertEqual(status_up, "UPCOMING")

        # Verified score -> FINISHED
        score = extract_verified_score({"ft": [2, 1], "ht": [1, 0]})
        status_fin, _ = classify_match_status(None, score, "2026-11-30T15:00:00Z", now_utc)
        self.assertEqual(status_fin, "FINISHED")

    def test_duplicate_detection_prefers_finished(self):
        now_utc = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
        payload = {
            "name": "Premier League 2025/26",
            "matches": [
                {
                    "round": "Matchday 1",
                    "date": "2026-11-20",
                    "time": "15:00",
                    "team1": "Arsenal FC",
                    "team2": "Chelsea FC",
                },
                {
                    "round": "Matchday 1",
                    "date": "2026-11-20",
                    "time": "15:00",
                    "team1": "Arsenal",
                    "team2": "Chelsea",
                    "score": {"ft": [2, 1]},
                },
            ],
        }
        parsed = parse_openfootball_payload(payload, SAMPLE_DATASET, now_utc)
        unique, dups = deduplicate_records(parsed)
        self.assertEqual(len(unique), 1)
        self.assertEqual(dups, 1)
        self.assertEqual(unique[0]["status"], "FINISHED")
        self.assertEqual(unique[0]["score"]["home"], 2)

    def test_predictions_sum_to_100_and_handle_sparse_samples(self):
        now_iso = "2026-12-01T12:00:00Z"
        fixtures = [
            {
                "id": "fx_test_1",
                "competitionId": "en_1_2025_26",
                "competitionCode": "en.1",
                "competitionName": "Premier League",
                "kickoffUtc": "2026-12-05T15:00:00Z",
                "status": "UPCOMING",
                "homeTeam": {"id": "tm_arsenal", "name": "Arsenal", "code": "ARS"},
                "awayTeam": {"id": "tm_chelsea", "name": "Chelsea", "code": "CHE"},
            }
        ]
        # Only 1 result -> insufficient sample for Over/Under & BTTS (must be null, not invented!)
        results_sparse = [
            {
                "id": "fx_old_1",
                "fingerprint": "fp_old_1",
                "competitionId": "en_1_2025_26",
                "competitionCode": "en.1",
                "competitionName": "Premier League",
                "kickoffUtc": "2026-11-01T15:00:00Z",
                "status": "FINISHED",
                "homeTeam": {"id": "tm_arsenal", "name": "Arsenal", "code": "ARS"},
                "awayTeam": {"id": "tm_chelsea", "name": "Chelsea", "code": "CHE"},
                "score": {"home": 2, "away": 1, "isVerified": True},
                "outcome": "HOME_WIN",
            }
        ]
        pred_doc = generate_predictions_document(fixtures, results_sparse, now_iso)
        self.assertEqual(pred_doc["count"], 1)
        p = pred_doc["predictions"][0]
        probs = p["probabilities"]
        self.assertAlmostEqual(probs["homeWin"] + probs["draw"] + probs["awayWin"], 100.0, places=1)
        self.assertIsNone(p["overUnder25"])
        self.assertIsNone(p["btts"])
        self.assertTrue(p["isEstimate"])

    def test_end_to_end_publish_preserves_historical_results_and_validates(self):
        now_utc = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
        mock_payload = {
            "name": "Premier League 2025/26",
            "matches": [
                {
                    "round": "Matchday 1",
                    "date": "2026-11-01",
                    "time": "15:00",
                    "team1": "Arsenal FC",
                    "team2": "Liverpool FC",
                    "score": {"ft": [2, 1], "ht": [1, 0]},
                },
                {
                    "round": "Matchday 2",
                    "date": "2026-12-08",
                    "time": "17:30",
                    "team1": "Liverpool FC",
                    "team2": "Arsenal FC",
                },
            ],
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            # Pre-seed an older historical result to verify permanent preservation
            pre_existing_result = {
                "id": "fx_hist_preserved",
                "fingerprint": "preserved_fp_0001",
                "competitionId": "en_1_2024_25",
                "competitionCode": "en.1",
                "competitionName": "Premier League",
                "country": "England",
                "season": "2024-25",
                "round": "Matchday 38",
                "kickoffUtc": "2025-05-25T15:00:00Z",
                "dateUtc": "2025-05-25",
                "status": "FINISHED",
                "homeTeam": {"id": "tm_chelsea", "name": "Chelsea", "code": "CHE"},
                "awayTeam": {"id": "tm_everton", "name": "Everton", "code": "EVE"},
                "score": {"home": 3, "away": 0, "halfTimeHome": 1, "halfTimeAway": 0, "isVerified": True},
                "outcome": "HOME_WIN",
                "totalGoals": 3,
                "btts": False,
                "over25": True,
                "sourceName": "OpenFootball (football.json)",
                "completedAtUtc": "2025-05-25T15:00:00Z",
            }
            (out_dir / "results.json").write_text(
                json.dumps({
                    "schemaVersion": "1.0.0",
                    "generatedAtUtc": "2026-11-30T00:00:00Z",
                    "count": 1,
                    "preservedHistoricalCount": 1,
                    "results": [pre_existing_result],
                }),
                encoding="utf-8",
            )

            summary = build_static_bundle(
                (SAMPLE_DATASET,),
                out_dir,
                now_utc=now_utc,
                fetcher=lambda _url: (mock_payload, None),
                rate_limit_delay=0.0,
            )
            self.assertTrue(summary["changed"])
            self.assertEqual(summary["fixturesCount"], 1)
            # 1 new finished + 1 preserved historical result = 2
            self.assertEqual(summary["resultsCount"], 2)

            # Re-run with identical data -> change detection skips overwrite
            summary2 = build_static_bundle(
                (SAMPLE_DATASET,),
                out_dir,
                now_utc=now_utc,
                fetcher=lambda _url: (mock_payload, None),
                rate_limit_delay=0.0,
            )
            self.assertFalse(summary2["changed"])

            # Verify validation passes on published files
            docs = {
                name: json.loads((out_dir / f"{name}.json").read_text(encoding="utf-8"))
                for name in ("competitions", "fixtures", "live", "results", "predictions", "metadata")
            }
            errs = validate_dataset_bundle(
                competitions_doc=docs["competitions"],
                fixtures_doc=docs["fixtures"],
                live_doc=docs["live"],
                results_doc=docs["results"],
                predictions_doc=docs["predictions"],
                metadata_doc=docs["metadata"],
                previous_results=[pre_existing_result],
            )
            self.assertEqual(errs, [])


if __name__ == "__main__":
    unittest.main()
