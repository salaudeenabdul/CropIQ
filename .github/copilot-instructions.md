# CropIQ - Copilot Project Instructions

## Stack and Security
- Frontend: React with Vite and TypeScript, mobile-first single-page application.
- Backend: Python 3.11+ FastAPI, Pydantic, httpx, python-dotenv, and the official `google-genai` SDK.
- Keep `GEMINI_API_KEY` only in `backend/.env`. Never add it to React or `VITE_*` variables.
- Use Open-Meteo for geocoding and seven-day hourly forecasts with `Africa/Lagos` timezone.

## Architecture
- Backend endpoints: `GET /api/health`, `GET /api/weather`, `POST /api/chat`, `POST /api/scan`.
- Editable `CropProfile` is the shared source of truth for chat, health, scan, weather, and WhatsApp.
- Compress client leaf images to a maximum side of approximately 1024 px and JPEG quality approximately 0.8.
- Compute every weather spray status deterministically in Python. Gemini may explain but must not invent weather classifications.

## UI
- Use black `#0C0C0C`, white `#FFFFFF`, off-white `#F4F4F2`, border `#E6E6E3`, and green `#0ABA6E`.
- Use Cormorant Garamond for display, DM Sans for interface text, and JetBrains Mono for labels.
- Keep the 70 px frosted navbar and the EN/PCM/YO switcher visible on mobile.
- Put all UI strings in `frontend/src/lib/i18n.ts`.
- Use only honest capability labels. Never invent accuracy, user counts, or traction.

## Agricultural Safety
- Keep conversations agricultural-only.
- Never invent pesticide dosage numbers or spray intervals.
- Give cultural, organic, and active-ingredient-only chemical guidance.
- Include label-rate, PPE, and pre-harvest interval warnings.
- Escalate when scan severity is `high` or confidence is `low`.
- Label estimates as `"AI Estimate"` and fallbacks as `"Cached run"`.
