# CropIQ Build Progress

Last updated: 18 December 2026

## Completed
- [x] React + Vite + TypeScript frontend scaffold
- [x] FastAPI backend scaffold and health endpoint
- [x] Editable Crop Profile persisted in `localStorage`
- [x] English, Nigerian Pidgin, and Yoruba language switch
- [x] Gemini chat and scan integration boundaries
- [x] Cached-run fallback behavior
- [x] Client image compression
- [x] Open-Meteo geocoding and seven-day forecast
- [x] Deterministic weather window classification
- [x] Weather unit tests
- [x] WhatsApp `wa.me` sharing
- [x] Repository Copilot instruction file
- [x] Weather load button verified in the live browser
- [x] Weather default location set to Ilorin
- [x] Weather failures display an actionable localized error
- [x] Exact editorial hero with AI-powered agriculture eyebrow
- [x] Four-cell honest capability strip
- [x] Exact 34 px node-network brand mark
- [x] Drag-and-drop leaf upload surface
- [x] Severity-ring diagnosis card
- [x] Seven-day weather timeline
- [x] Handoff-compatible response fields

## In Progress
- [x] Weather load now enabled with the default Ilorin location
- [x] Weather failures display an actionable localized error
- [ ] Final 4/3 scanner preview sizing and native file drop styling
- [ ] Localized Gemini schedule pass
- [ ] Native-speaker UI QA
- [ ] Complete no-hard-coded-UI-string pass

## Validation
- Frontend production build: passing on latest check
- Backend tests: 15 passing; pytest reports four legacy return-value warnings
- Live health endpoint: passing; Gemini 3.5 Flash-Lite primary and Gemini 3.6 Flash fallback
- Live weather endpoint: passing; 168 hourly windows returned for Ilorin and seven forecast cards rendered in the browser
- Gemini key: configured in local `.env`; a minimal request succeeded once, but provider requests are currently intermittent
- Gemini chat: structured browser response validated once; Google returned 503 high-demand on a later request
- Current model configuration: Gemini 3.5 Flash-Lite primary with Gemini 3.6 Flash fallback; structured CropIQ chat succeeded in 4.2 s, the live local `/api/chat` also succeeded, while a direct 3.6 Flash test returned HTTP 504
- Latest browser advisory check: a new cassava chat returned a live structured response with safe initial checks, label/PPE/pre-harvest reminders, and a follow-up question; no UI API alert appeared
- Gemini scan: scanner UI and API fallback tests pass; one user-provided maize photo returned a live pest/possible fall-armyworm result marked high severity/confidence and escalated; diagnostic accuracy is not validated
- API fallback and sample fixture tests are included in the 15 passing backend tests

## Sample App Check
- Browser-tested `cassava-yellowing-en` profile and chat.
- Chat returned a structured advisory and score once, but the browser API round trip took about 196 seconds.
- A later request failed because the model rejected `MINIMAL` thinking; changed to `LOW`.
- Added a 12 s chat / 20 s scan timeout, disabled SDK retries, and enabled one failover to verified `gemini-3.6-flash`; a browser request still received provider 504/503, but finished in about 28 s instead of hanging for 196 s.
- Local Vite page load: DOMContentLoaded about 0.85 s; load event about 0.87 s.
- Browser weather request: about 0.74 s and displayed forecast windows.
- Synthetic weather classifications and mock scan response schemas pass tests. One live scan of a user-provided photo completed; no labeled image benchmark is available, so accuracy and generalization remain unverified.

## Demo Workspace Update
- Landing page is `/`; the CTA opens `/workspace`.
- Workspace sidebar switches between Crop Advisory & Chat, Disease Scanner, and Weather Plan.
- New chats, messages, profile snapshots, and latest chat results persist in browser `localStorage`; no account or backend chat database was added.
- Browser verified landing navigation, section switching, New chat creation, history reopening after refresh, and live weather loading.
- Frontend production build passes; latest backend suite has 15 passing tests.

## Weather Layout Refinement
- Weather controls now sit in a compact header above the forecast, with responsive 7-day, 4-column, and 2-column layouts.
- Removed the fixed-height weather panel so forecast cards determine its height; corrected mobile workspace sizing to keep content within the viewport.
- Increased the desktop weather panel minimum height slightly while preserving the content-sized mobile layout.
- Verified the weather panel in the browser at desktop and mobile widths; frontend production build passes.

## Verification still required
- [ ] Gemini live RPM/RPD limits
- [ ] Weather threshold review by an agronomist
- [ ] Open-Meteo commercial-use terms
- [ ] Native-speaker review of Pidgin and Yoruba copy
