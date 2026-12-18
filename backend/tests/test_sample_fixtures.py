import json
from pathlib import Path

from app.schemas import CropProfile, ScanResult


FIXTURES = Path(__file__).parent / "fixtures"


def test_sample_crop_profiles_match_request_schema():
    dataset = json.loads((FIXTURES / "crop_profiles.json").read_text(encoding="utf-8"))

    assert dataset["dataset_status"].startswith("SAMPLE")
    assert len(dataset["profiles"]) >= 3
    for case in dataset["profiles"]:
        CropProfile.model_validate(case["profile"])


def test_mock_scan_cases_match_response_schema():
    dataset = json.loads((FIXTURES / "scan_mock_cases.json").read_text(encoding="utf-8"))

    assert dataset["dataset_status"].startswith("SAMPLE")
    assert all(not case["image_included"] for case in dataset["cases"])
    for case in dataset["cases"]:
        ScanResult.model_validate(case["mock_result"])
