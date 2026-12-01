"""Configuration for ALMAI PREDICTOR Static Football Data Pipeline.

All configured sources use OpenFootball (CC0 1.0 Universal Public Domain Dedication),
permitting free non-commercial use and static redistribution without API keys.
"""

from dataclasses import dataclass
from typing import Tuple

SCHEMA_VERSION = "1.0.0"
MODEL_NAME = "ALMAI Poisson Historical Estimator"
MODEL_VERSION = "1.0.0"

SOURCE_NAME = "OpenFootball (football.json)"
SOURCE_URL = "https://github.com/openfootball/football.json"
SOURCE_LICENSE = "CC0 1.0 Universal (Public Domain Dedication)"
USER_AGENT = "ALMAI-Predictor-StaticPipeline/1.0 (+https://github.com/openfootball/football.json)"

# HTTP & polite rate-limiting controls
REQUEST_TIMEOUT_SECONDS = 15
MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = 1.5
RATE_LIMIT_DELAY_SECONDS = 0.6

ALLOWED_STATUSES = frozenset({
    "UPCOMING",
    "LIVE",
    "HALF_TIME",
    "SECOND_HALF",
    "EXTRA_TIME",
    "PENALTIES",
    "FINISHED",
    "POSTPONED",
    "CANCELLED",
    "ABANDONED",
    "SUSPENDED",
    "DATA_UNAVAILABLE",
})


@dataclass(frozen=True)
class CompetitionDataset:
    code: str
    name: str
    country: str
    season: str
    url: str


OPENFOOTBALL_DATASETS: Tuple[CompetitionDataset, ...] = (
    # Active / Latest Season (2025-26)
    CompetitionDataset(
        code="en.1",
        name="Premier League",
        country="England",
        season="2025-26",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/en.1.json",
    ),
    CompetitionDataset(
        code="es.1",
        name="La Liga",
        country="Spain",
        season="2025-26",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/es.1.json",
    ),
    CompetitionDataset(
        code="it.1",
        name="Serie A",
        country="Italy",
        season="2025-26",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/it.1.json",
    ),
    CompetitionDataset(
        code="de.1",
        name="Bundesliga",
        country="Germany",
        season="2025-26",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/de.1.json",
    ),
    CompetitionDataset(
        code="fr.1",
        name="Ligue 1",
        country="France",
        season="2025-26",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/fr.1.json",
    ),
    CompetitionDataset(
        code="cl",
        name="UEFA Champions League",
        country="Europe",
        season="2025-26",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/cl.json",
    ),
    # Historical Season (2024-25) for verified historical results & statistical model calibration
    CompetitionDataset(
        code="en.1",
        name="Premier League",
        country="England",
        season="2024-25",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2024-25/en.1.json",
    ),
    CompetitionDataset(
        code="es.1",
        name="La Liga",
        country="Spain",
        season="2024-25",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2024-25/es.1.json",
    ),
    CompetitionDataset(
        code="it.1",
        name="Serie A",
        country="Italy",
        season="2024-25",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2024-25/it.1.json",
    ),
    CompetitionDataset(
        code="de.1",
        name="Bundesliga",
        country="Germany",
        season="2024-25",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2024-25/de.1.json",
    ),
    CompetitionDataset(
        code="fr.1",
        name="Ligue 1",
        country="France",
        season="2024-25",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2024-25/fr.1.json",
    ),
    CompetitionDataset(
        code="cl",
        name="UEFA Champions League",
        country="Europe",
        season="2024-25",
        url="https://raw.githubusercontent.com/openfootball/football.json/master/2024-25/cl.json",
    ),
)
