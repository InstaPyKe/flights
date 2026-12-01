"""Transparent, zero-backend statistical football prediction & backtesting engine.

Uses ONLY verified historical results (recent form, home/away goals scored & conceded,
head-to-head history, and competition context) with a calibrated bivariate Poisson model.
- Three-outcome 1X2 probabilities always sum strictly to 100.0%.
- Over/Under 2.5 and BTTS estimates are only emitted when sufficient historical data exists.
- Never invents missing statistics or claims unverified accuracy rates.
"""

from collections import defaultdict
import math
from typing import Any, Dict, List, Optional, Tuple

from .config import MODEL_NAME, MODEL_VERSION

DISCLAIMER = (
    "Statistical estimate computed transparently from verified historical OpenFootball results. "
    "Not a guaranteed outcome."
)

MIN_TEAM_MATCHES_FOR_TOTALS = 3
PRIOR_WEIGHT = 4.0  # Empirical Bayes shrinkage toward competition mean


def _poisson_pmf(k: int, lam: float) -> float:
    if lam <= 0:
        return 1.0 if k == 0 else 0.0
    return math.exp(-lam) * (lam ** k) / math.factorial(k)


def _normalize_three_probs(p_home: float, p_draw: float, p_away: float) -> Tuple[float, float, float]:
    total = p_home + p_draw + p_away
    if total <= 0:
        return 33.4, 33.3, 33.3
    h = round((p_home / total) * 100.0, 1)
    d = round((p_draw / total) * 100.0, 1)
    a = round(100.0 - h - d, 1)
    # Guard against floating point drift or negative rounding edge case
    if a < 0:
        a = 0.0
        d = round(100.0 - h, 1)
    return h, d, a


class HistoricalStatsIndex:
    """Indexes verified historical results for fast, leak-free statistical estimation."""

    def __init__(self, results: List[Dict[str, Any]]) -> None:
        self.comp_home_goals: Dict[str, List[int]] = defaultdict(list)
        self.comp_away_goals: Dict[str, List[int]] = defaultdict(list)
        self.team_home_gf: Dict[str, List[int]] = defaultdict(list)
        self.team_home_ga: Dict[str, List[int]] = defaultdict(list)
        self.team_away_gf: Dict[str, List[int]] = defaultdict(list)
        self.team_away_ga: Dict[str, List[int]] = defaultdict(list)
        self.team_recent_points: Dict[str, List[int]] = defaultdict(list)
        self.h2h_records: Dict[Tuple[str, str], List[Tuple[int, int]]] = defaultdict(list)
        self.global_home_goals: List[int] = []
        self.global_away_goals: List[int] = []

        # Chronological order so recent form lists end with most recent matches
        ordered = sorted(results, key=lambda r: r.get("kickoffUtc", ""))
        for r in ordered:
            self.add_result(r)

    def add_result(self, r: Dict[str, Any]) -> None:
        score = r.get("score")
        if not score or not score.get("isVerified"):
            return
        hg = int(score["home"])
        ag = int(score["away"])
        comp_code = r.get("competitionCode") or r.get("competitionName") or "default"
        hid = r["homeTeam"]["id"]
        aid = r["awayTeam"]["id"]

        self.global_home_goals.append(hg)
        self.global_away_goals.append(ag)
        self.comp_home_goals[comp_code].append(hg)
        self.comp_away_goals[comp_code].append(ag)

        self.team_home_gf[hid].append(hg)
        self.team_home_ga[hid].append(ag)
        self.team_away_gf[aid].append(ag)
        self.team_away_ga[aid].append(hg)

        if hg > ag:
            self.team_recent_points[hid].append(3)
            self.team_recent_points[aid].append(0)
        elif hg == ag:
            self.team_recent_points[hid].append(1)
            self.team_recent_points[aid].append(1)
        else:
            self.team_recent_points[hid].append(0)
            self.team_recent_points[aid].append(3)

        self.h2h_records[(hid, aid)].append((hg, ag))

    def _comp_averages(self, comp_code: str) -> Tuple[float, float]:
        h_list = self.comp_home_goals.get(comp_code) or self.global_home_goals
        a_list = self.comp_away_goals.get(comp_code) or self.global_away_goals
        avg_h = (sum(h_list) / len(h_list)) if h_list else 1.48
        avg_a = (sum(a_list) / len(a_list)) if a_list else 1.18
        return max(0.6, avg_h), max(0.5, avg_a)

    def _shrunk_rate(self, values: List[int], prior_mean: float) -> float:
        n = len(values)
        return (sum(values) + PRIOR_WEIGHT * prior_mean) / (n + PRIOR_WEIGHT)

    def predict_fixture(self, fixture: Dict[str, Any]) -> Dict[str, Any]:
        comp_code = fixture.get("competitionCode") or fixture.get("competitionName") or "default"
        hid = fixture["homeTeam"]["id"]
        aid = fixture["awayTeam"]["id"]

        avg_h, avg_a = self._comp_averages(comp_code)

        h_gf_list = self.team_home_gf.get(hid, [])
        h_ga_list = self.team_home_ga.get(hid, [])
        a_gf_list = self.team_away_gf.get(aid, [])
        a_ga_list = self.team_away_ga.get(aid, [])

        home_attack = self._shrunk_rate(h_gf_list, avg_h) / avg_h
        home_defense = self._shrunk_rate(h_ga_list, avg_a) / avg_a
        away_attack = self._shrunk_rate(a_gf_list, avg_a) / avg_a
        away_defense = self._shrunk_rate(a_ga_list, avg_h) / avg_h

        # Recent 5-match form modifier (bounded gently so historical goals remain primary)
        h_recent = self.team_recent_points.get(hid, [])[-5:]
        a_recent = self.team_recent_points.get(aid, [])[-5:]
        h_form_ppg = (sum(h_recent) / len(h_recent)) if h_recent else None
        a_form_ppg = (sum(a_recent) / len(a_recent)) if a_recent else None

        form_mult_h = 1.0 + (((h_form_ppg - 1.35) * 0.05) if h_form_ppg is not None else 0.0)
        form_mult_a = 1.0 + (((a_form_ppg - 1.35) * 0.05) if a_form_ppg is not None else 0.0)

        # Head-to-head small modifier when verified H2H history exists
        h2h = self.h2h_records.get((hid, aid), []) + [(b, a) for (a, b) in self.h2h_records.get((aid, hid), [])]
        h2h_mult_h = 1.0
        h2h_mult_a = 1.0
        if h2h:
            h2h_avg_h = sum(x[0] for x in h2h) / len(h2h)
            h2h_avg_a = sum(x[1] for x in h2h) / len(h2h)
            h2h_mult_h = max(0.88, min(1.12, 0.85 + 0.15 * (h2h_avg_h / max(0.5, avg_h))))
            h2h_mult_a = max(0.88, min(1.12, 0.85 + 0.15 * (h2h_avg_a / max(0.5, avg_a))))

        lam_home = max(0.25, min(3.8, avg_h * home_attack * away_defense * form_mult_h * h2h_mult_h))
        lam_away = max(0.20, min(3.5, avg_a * away_attack * home_defense * form_mult_a * h2h_mult_a))

        # Evaluate 0..8 goal scoreline matrix with mild Dixon-Coles low-score correlation (rho = -0.06)
        rho = -0.06
        p_home = 0.0
        p_draw = 0.0
        p_away = 0.0
        p_over25 = 0.0
        p_btts = 0.0

        for hg in range(9):
            ph = _poisson_pmf(hg, lam_home)
            for ag in range(9):
                pa = _poisson_pmf(ag, lam_away)
                tau = 1.0
                if hg == 0 and ag == 0:
                    tau = max(0.1, 1.0 - lam_home * lam_away * rho)
                elif hg == 0 and ag == 1:
                    tau = max(0.1, 1.0 + lam_home * rho)
                elif hg == 1 and ag == 0:
                    tau = max(0.1, 1.0 + lam_away * rho)
                elif hg == 1 and ag == 1:
                    tau = max(0.1, 1.0 - rho)

                prob = ph * pa * tau
                if hg > ag:
                    p_home += prob
                elif hg == ag:
                    p_draw += prob
                else:
                    p_away += prob

                if hg + ag >= 3:
                    p_over25 += prob
                if hg > 0 and ag > 0:
                    p_btts += prob

        home_pct, draw_pct, away_pct = _normalize_three_probs(p_home, p_draw, p_away)
        total_raw = p_home + p_draw + p_away
        norm_over25 = round(((p_over25 / total_raw) * 100.0), 1) if total_raw > 0 else 50.0
        norm_btts = round(((p_btts / total_raw) * 100.0), 1) if total_raw > 0 else 50.0

        home_total_matches = len(self.team_recent_points.get(hid, []))
        away_total_matches = len(self.team_recent_points.get(aid, []))
        sufficient_for_totals = (
            home_total_matches >= MIN_TEAM_MATCHES_FOR_TOTALS
            and away_total_matches >= MIN_TEAM_MATCHES_FOR_TOTALS
        )

        # Recommend highest-probability 1X2 outcome clearly labeled as estimate
        if home_pct >= draw_pct and home_pct >= away_pct:
            rec_sel, rec_prob = "1", home_pct
        elif away_pct >= home_pct and away_pct >= draw_pct:
            rec_sel, rec_prob = "2", away_pct
        else:
            rec_sel, rec_prob = "X", draw_pct

        return {
            "fixtureId": fixture["id"],
            "competitionId": fixture["competitionId"],
            "competitionName": fixture["competitionName"],
            "kickoffUtc": fixture["kickoffUtc"],
            "homeTeamName": fixture["homeTeam"]["name"],
            "awayTeamName": fixture["awayTeam"]["name"],
            "probabilities": {
                "homeWin": home_pct,
                "draw": draw_pct,
                "awayWin": away_pct,
            },
            "expectedGoals": {
                "home": round(lam_home, 2),
                "away": round(lam_away, 2),
            },
            "overUnder25": (
                {
                    "over25": norm_over25,
                    "under25": round(100.0 - norm_over25, 1),
                }
                if sufficient_for_totals
                else None
            ),
            "btts": (
                {
                    "yes": norm_btts,
                    "no": round(100.0 - norm_btts, 1),
                }
                if sufficient_for_totals
                else None
            ),
            "recommendedEstimate": {
                "market": "1X2 Full Time",
                "selection": rec_sel,
                "estimatedProbability": rec_prob,
            },
            "inputsSummary": {
                "homeHistoricalMatches": home_total_matches,
                "awayHistoricalMatches": away_total_matches,
                "homeRecentPpg": round(h_form_ppg, 2) if h_form_ppg is not None else None,
                "awayRecentPpg": round(a_form_ppg, 2) if a_form_ppg is not None else None,
                "headToHeadMatches": len(h2h),
                "competitionAvgHomeGoals": round(avg_h, 2),
                "competitionAvgAwayGoals": round(avg_a, 2),
            },
            "sampleSize": {
                "sufficientForTotalsAndBtts": sufficient_for_totals,
                "minimumMatchesRequired": MIN_TEAM_MATCHES_FOR_TOTALS,
            },
            "isEstimate": True,
            "disclaimer": DISCLAIMER,
        }


def evaluate_historical_backtest(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Chronological walk-forward backtest using strictly prior verified results."""
    ordered = sorted(results, key=lambda r: r.get("kickoffUtc", ""))
    index = HistoricalStatsIndex([])
    brier_sum = 0.0
    log_loss_sum = 0.0
    evaluated = 0
    top_pick_hits = 0

    for res in ordered:
        hid = res["homeTeam"]["id"]
        aid = res["awayTeam"]["id"]
        # Only evaluate once both teams have at least 3 prior verified matches
        if (
            len(index.team_recent_points.get(hid, [])) >= MIN_TEAM_MATCHES_FOR_TOTALS
            and len(index.team_recent_points.get(aid, [])) >= MIN_TEAM_MATCHES_FOR_TOTALS
        ):
            pred = index.predict_fixture(res)
            probs = pred["probabilities"]
            p_h = max(1e-6, probs["homeWin"] / 100.0)
            p_d = max(1e-6, probs["draw"] / 100.0)
            p_a = max(1e-6, probs["awayWin"] / 100.0)

            outcome = res["outcome"]
            y_h = 1.0 if outcome == "HOME_WIN" else 0.0
            y_d = 1.0 if outcome == "DRAW" else 0.0
            y_a = 1.0 if outcome == "AWAY_WIN" else 0.0

            brier_sum += (p_h - y_h) ** 2 + (p_d - y_d) ** 2 + (p_a - y_a) ** 2
            actual_p = p_h if outcome == "HOME_WIN" else (p_d if outcome == "DRAW" else p_a)
            log_loss_sum += -math.log(actual_p)

            rec = pred["recommendedEstimate"]["selection"]
            if (rec == "1" and outcome == "HOME_WIN") or (rec == "X" and outcome == "DRAW") or (rec == "2" and outcome == "AWAY_WIN"):
                top_pick_hits += 1

            evaluated += 1

        # Add match to index AFTER evaluating it (strictly leak-free)
        index.add_result(res)

    if evaluated == 0:
        return {
            "evaluatedMatches": 0,
            "brierScore": None,
            "logLoss": None,
            "topOutcomeHitRatePercent": None,
            "note": "Insufficient chronological history to run walk-forward backtesting.",
        }

    return {
        "evaluatedMatches": evaluated,
        "brierScore": round(brier_sum / evaluated, 4),
        "logLoss": round(log_loss_sum / evaluated, 4),
        "topOutcomeHitRatePercent": round((top_pick_hits / evaluated) * 100.0, 1),
        "note": (
            f"Leak-free chronological walk-forward backtest across {evaluated} verified OpenFootball results "
            "(lower Brier score is better; random 3-way baseline is 0.6667)."
        ),
    }


def generate_predictions_document(
    fixtures: List[Dict[str, Any]],
    results: List[Dict[str, Any]],
    generated_at_utc: str,
) -> Dict[str, Any]:
    index = HistoricalStatsIndex(results)
    backtest = evaluate_historical_backtest(results)

    predictions: List[Dict[str, Any]] = []
    for fx in fixtures:
        if fx.get("status") in {"UPCOMING", "DATA_UNAVAILABLE"}:
            predictions.append(index.predict_fixture(fx))

    return {
        "schemaVersion": "1.0.0",
        "generatedAtUtc": generated_at_utc,
        "modelName": MODEL_NAME,
        "modelVersion": MODEL_VERSION,
        "disclaimer": DISCLAIMER,
        "backtest": backtest,
        "count": len(predictions),
        "predictions": predictions,
    }
