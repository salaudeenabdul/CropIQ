import json
from pathlib import Path

from app.weather_service import classify_hour


def test_clear_optimal_hour():
    assert classify_hour({
        "wind_speed_10m": 8,
        "rain_probability_3h": 10,
        "precipitation": 0,
        "temperature_2m": 27,
    }) == "Optimal"


def test_rainy_hour_is_avoid():
    assert classify_hour({
        "wind_speed_10m": 8,
        "rain_probability_3h": 60,
        "precipitation": 0,
        "temperature_2m": 26,
    }) == "Avoid"


def test_windy_hour_is_avoid():
    assert classify_hour({
        "wind_speed_10m": 16,
        "rain_probability_3h": 10,
        "precipitation": 0,
        "temperature_2m": 26,
    }) == "Avoid"


def test_caution_ranges():
    assert classify_hour({
        "wind_speed_10m": 12,
        "rain_probability_3h": 20,
        "precipitation": 0,
        "temperature_2m": 29,
    }) == "Caution"


def test_synthetic_weather_fixtures_match_expected_classifications():
    fixture_path = Path(__file__).parent / "fixtures" / "weather_scenarios.json"
    data = json.loads(fixture_path.read_text(encoding="utf-8"))

    assert data["dataset_status"].startswith("SAMPLE")
    for scenario in data["scenarios"]:
        for hour in scenario["hours"]:
            assert classify_hour(hour) == hour["expected_classification"]
