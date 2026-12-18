# Sample test fixtures

These fixtures are fabricated and labeled `SAMPLE`. They are for exercising request shapes, UI states, and deterministic weather rules only; they are not real farm records, live forecasts, image-grounded diagnoses, or agronomic advice.

- `crop_profiles.json`: four crop-profile and chat-intake examples across the supported languages.
- `weather_scenarios.json`: synthetic hours with expected deterministic `Optimal`, `Caution`, and `Avoid` classifications.
- `scan_mock_cases.json`: mock scanner response objects for UI states. No leaf images are included; do not treat these as diagnosis ground truth.

Chemical active-ingredient lists are intentionally empty. Test the real scanner using real, appropriately labeled leaf images and agronomist-reviewed ground truth.
