"""Normalization, UTC conversion, deduplication, and strict lifecycle classification.

Critical honesty rules enforced here:
- Never assume a match is LIVE simply because kickoff time has passed.
- Never fabricate a score.
- Never convert missing scores into 0-0.
- Clearly distinguish DATA_UNAVAILABLE from real match statuses.
"""

from datetime import datetime, timezone
import hashlib
import re
from typing import Any, Dict, List, Optional, Tuple

from .config import ALLOWED_STATUSES, CompetitionDataset, SOURCE_NAME

# Canonical team aliases for cross-season consistency
TEAM_ALIASES: Dict[str, str] = {
    "arsenal fc": "Arsenal",
    "aston villa fc": "Aston Villa",
    "afc bournemouth": "AFC Bournemouth",
    "brentford fc": "Brentford",
    "brighton & hove albion fc": "Brighton & Hove Albion",
    "chelsea fc": "Chelsea",
    "crystal palace fc": "Crystal Palace",
    "everton fc": "Everton",
    "fulham fc": "Fulham",
    "ipswich town fc": "Ipswich Town",
    "leicester city fc": "Leicester City",
    "liverpool fc": "Liverpool",
    "manchester city fc": "Manchester City",
    "manchester united fc": "Manchester United",
    "newcastle united fc": "Newcastle United",
    "nottingham forest fc": "Nottingham Forest",
    "southampton fc": "Southampton",
    "tottenham hotspur fc": "Tottenham Hotspur",
    "west ham united fc": "West Ham United",
    "wolverhampton wanderers fc": "Wolverhampton Wanderers",
    "fc barcelona": "Barcelona",
    "real madrid cf": "Real Madrid",
    "club atletico de madrid": "Atletico Madrid",
    "atletico de madrid": "Atletico Madrid",
    "fc bayern munchen": "Bayern Munich",
    "fc bayern muenchen": "Bayern Munich",
    "borussia dortmund": "Borussia Dortmund",
    "fc internazionale milano": "Inter Milan",
    "juventus fc": "Juventus",
    "ac milan": "AC Milan",
    "ssc napoli": "Napoli",
    "paris saint-germain fc": "Paris Saint-Germain",
}


def slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")
    return cleaned or "unknown"


def normalize_team_name(raw_name: str) -> str:
    cleaned = re.sub(r"\s+", " ", (raw_name or "").strip())
    if not cleaned:
        return "TBD"
    lowered = cleaned.lower()
    if lowered in TEAM_ALIASES:
        return TEAM_ALIASES[lowered]
    # Remove redundant trailing club suffixes only when unambiguous
    return cleaned


def generate_team_code(team_name: str) -> str:
    tokens = [t for t in re.split(r"[^A-Za-z0-9]+", team_name) if t and t.upper() not in {"FC", "CF", "SC", "AC", "AFC"}]
    if not tokens:
        return "TBD"
    if len(tokens) == 1:
        return tokens[0][:3].upper().ljust(3, "X")
    if len(tokens) == 2:
        return (tokens[0][:2] + tokens[1][:1]).upper()
    return (tokens[0][0] + tokens[1][0] + tokens[2][0]).upper()


def parse_kickoff_utc(date_str: Optional[str], time_str: Optional[str]) -> Tuple[Optional[str], Optional[str], bool]:
    """Parses OpenFootball date + optional time into strict UTC ISO-8601 (`...Z`).

    Returns (kickoff_utc_iso, date_utc_yyyy_mm_dd, time_known).
    """
    if not date_str or not isinstance(date_str, str):
        return None, None, False

    raw_date = date_str.strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", raw_date):
        return None, None, False

    time_known = False
    hh, mm = 0, 0
    if time_str and isinstance(time_str, str):
        m = re.match(r"^(\d{1,2}):(\d{2})$", time_str.strip())
        if m:
            h_val, m_val = int(m.group(1)), int(m.group(2))
            if 0 <= h_val <= 23 and 0 <= m_val <= 59:
                hh, mm = h_val, m_val
                time_known = True

    try:
        dt = datetime.strptime(f"{raw_date} {hh:02d}:{mm:02d}", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    except ValueError:
        return None, None, False

    return dt.strftime("%Y-%m-%dT%H:%M:%SZ"), raw_date, time_known


def extract_verified_score(raw_score: Any) -> Optional[Dict[str, Any]]:
    """Extracts verified integer score without ever fabricating 0-0 for missing data."""
    if raw_score is None:
        return None

    ft_pair = None
    ht_pair = None

    if isinstance(raw_score, dict):
        ft = raw_score.get("ft")
        ht = raw_score.get("ht")
        if isinstance(ft, list) and len(ft) >= 2:
            ft_pair = ft
        if isinstance(ht, list) and len(ht) >= 2:
            ht_pair = ht
    elif isinstance(raw_score, list) and len(raw_score) >= 2:
        ft_pair = raw_score

    if ft_pair is None:
        return None

    try:
        home_raw, away_raw = ft_pair[0], ft_pair[1]
        if home_raw is None or away_raw is None:
            return None
        if isinstance(home_raw, bool) or isinstance(away_raw, bool):
            return None
        home_goals = int(home_raw)
        away_goals = int(away_raw)
        if home_goals < 0 or away_goals < 0:
            return None
    except (TypeError, ValueError):
        return None

    score_obj: Dict[str, Any] = {
        "home": home_goals,
        "away": away_goals,
        "halfTimeHome": None,
        "halfTimeAway": None,
        "isVerified": True,
    }

    if ht_pair is not None:
        try:
            if ht_pair[0] is not None and ht_pair[1] is not None:
                ht_h, ht_a = int(ht_pair[0]), int(ht_pair[1])
                if ht_h >= 0 and ht_a >= 0:
                    score_obj["halfTimeHome"] = ht_h
                    score_obj["halfTimeAway"] = ht_a
        except (TypeError, ValueError):
            pass

    return score_obj


def classify_match_status(
    raw_status: Optional[str],
    score: Optional[Dict[str, Any]],
    kickoff_utc_iso: str,
    now_utc: datetime,
) -> Tuple[str, Optional[str]]:
    """Strictly classifies match lifecycle status without assumptions or fabrication."""
    if raw_status and isinstance(raw_status, str):
        norm = raw_status.strip().upper().replace(" ", "_")
        if norm in {"POSTPONED", "CANCELLED", "CANCELED", "ABANDONED", "SUSPENDED"}:
            return ("CANCELLED" if norm == "CANCELED" else norm), None
        if norm == "FINISHED" and score is not None:
            return "FINISHED", None

    if score is not None and score.get("isVerified") is True:
        return "FINISHED", None

    kickoff_dt = datetime.strptime(kickoff_utc_iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if kickoff_dt > now_utc:
        return "UPCOMING", None

    # Kickoff has passed and OpenFootball does not have a verified full-time score yet.
    # Rule: Never assume LIVE, never fabricate 0-0 -> mark DATA_UNAVAILABLE clearly.
    return (
        "DATA_UNAVAILABLE",
        "Scheduled kickoff has passed, but verified match status/score is not yet published by the source.",
    )


def build_fixture_fingerprint(competition_id: str, home_id: str, away_id: str, date_utc: str) -> str:
    raw = f"{competition_id}|{home_id}|{away_id}|{date_utc}".lower()
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def parse_openfootball_payload(
    payload: Dict[str, Any],
    dataset: CompetitionDataset,
    now_utc: datetime,
) -> List[Dict[str, Any]]:
    """Parses OpenFootball JSON (supports both flat `matches` and legacy `rounds`)."""
    raw_matches: List[Dict[str, Any]] = []
    if isinstance(payload.get("matches"), list):
        raw_matches = [m for m in payload["matches"] if isinstance(m, dict)]
    elif isinstance(payload.get("rounds"), list):
        for rnd in payload["rounds"]:
            if not isinstance(rnd, dict):
                continue
            round_name = rnd.get("name")
            for m in rnd.get("matches", []):
                if isinstance(m, dict):
                    merged = dict(m)
                    if round_name and not merged.get("round"):
                        merged["round"] = round_name
                    raw_matches.append(merged)

    comp_id = f"{slugify(dataset.code)}_{slugify(dataset.season)}"
    parsed: List[Dict[str, Any]] = []
    verified_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    for m in raw_matches:
        home_raw = m.get("team1") or m.get("home")
        away_raw = m.get("team2") or m.get("away")
        if not home_raw or not away_raw:
            continue

        kickoff_utc, date_utc, time_known = parse_kickoff_utc(m.get("date"), m.get("time"))
        if not kickoff_utc or not date_utc:
            continue

        home_name = normalize_team_name(str(home_raw))
        away_name = normalize_team_name(str(away_raw))
        home_id = f"tm_{slugify(home_name)}"
        away_id = f"tm_{slugify(away_name)}"

        score = extract_verified_score(m.get("score"))
        status, availability_note = classify_match_status(
            m.get("status"), score, kickoff_utc, now_utc
        )
        if status not in ALLOWED_STATUSES:
            status = "DATA_UNAVAILABLE"

        fingerprint = build_fixture_fingerprint(comp_id, home_id, away_id, date_utc)
        record: Dict[str, Any] = {
            "id": f"fx_{fingerprint}",
            "fingerprint": fingerprint,
            "competitionId": comp_id,
            "competitionCode": dataset.code,
            "competitionName": dataset.name,
            "country": dataset.country,
            "season": dataset.season,
            "round": str(m.get("round") or "Regular Season"),
            "kickoffUtc": kickoff_utc,
            "dateUtc": date_utc,
            "timeKnown": time_known,
            "status": status,
            "dataAvailabilityNote": availability_note,
            "homeTeam": {
                "id": home_id,
                "name": home_name,
                "code": generate_team_code(home_name),
            },
            "awayTeam": {
                "id": away_id,
                "name": away_name,
                "code": generate_team_code(away_name),
            },
            "score": score,
            "sourceName": SOURCE_NAME,
            "lastVerifiedUtc": verified_iso,
        }
        parsed.append(record)

    return parsed


def deduplicate_records(records: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], int]:
    """Deduplicates matches by fingerprint, preferring verified FINISHED records over unplayed duplicates."""
    by_fp: Dict[str, Dict[str, Any]] = {}
    duplicates = 0

    for rec in records:
        fp = rec["fingerprint"]
        if fp not in by_fp:
            by_fp[fp] = rec
            continue

        duplicates += 1
        existing = by_fp[fp]
        # Never overwrite a verified FINISHED match with an unverified/unplayed one
        if existing.get("status") == "FINISHED" and rec.get("status") != "FINISHED":
            continue
        if rec.get("status") == "FINISHED" and existing.get("status") != "FINISHED":
            by_fp[fp] = rec
        elif rec.get("timeKnown") and not existing.get("timeKnown"):
            by_fp[fp] = rec

    return list(by_fp.values()), duplicates


def to_result_record(record: Dict[str, Any]) -> Dict[str, Any]:
    """Transforms a verified FINISHED fixture into a permanent historical result record."""
    score = record["score"]
    h = int(score["home"])
    a = int(score["away"])
    outcome = "HOME_WIN" if h > a else ("AWAY_WIN" if a > h else "DRAW")
    total_goals = h + a
    return {
        "id": record["id"],
        "fingerprint": record["fingerprint"],
        "competitionId": record["competitionId"],
        "competitionCode": record.get("competitionCode", ""),
        "competitionName": record["competitionName"],
        "country": record["country"],
        "season": record["season"],
        "round": record["round"],
        "kickoffUtc": record["kickoffUtc"],
        "dateUtc": record["dateUtc"],
        "status": "FINISHED",
        "homeTeam": record["homeTeam"],
        "awayTeam": record["awayTeam"],
        "score": score,
        "outcome": outcome,
        "totalGoals": total_goals,
        "btts": h > 0 and a > 0,
        "over25": total_goals >= 3,
        "sourceName": record.get("sourceName", SOURCE_NAME),
        "completedAtUtc": record["kickoffUtc"],
    }
