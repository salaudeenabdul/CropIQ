export type Profile = {
  crop: string; variety: string; age: string; growth_stage: string
  soil_type: string; irrigation: string; location: string
  symptoms: string; language: 'en' | 'pcm' | 'yo' | 'ha'
}

export type ProfilePatch = {
  crop?: string | null; variety?: string | null; age?: string | null
  growth_stage?: string | null; soil_type?: string | null; irrigation?: string | null
  location?: string | null; symptoms?: string | null
}

export type HealthScore = {
  score: number; label: string; assessment: string
  status?: string
  breakdown?: Record<string, number>
  rubric_breakdown?: Record<string, number>
  prioritized_actions?: string[]
  actions?: string[]
  risk_warnings?: string[]
  risks?: string[]
  rubric?: string
}

export type ChatResult = {
  reply: string; profile_patch: ProfilePatch; next_question: string
  ui_action: 'none' | 'open_scanner' | 'show_weather' | 'share' | 'request_photo' | 'show_score_card' | 'show_weather_plan'
  health_score?: HealthScore
  health_advisory?: HealthScore
  source: 'live' | 'cached' | 'unavailable'
}

export type ScanResult = {
  identified_issue: string
  category: 'fungal' | 'bacterial' | 'viral' | 'pest' | 'nutrient' | 'abiotic' | 'healthy' | 'unclear'
  confidence: 'low' | 'medium' | 'high'; severity: 'low' | 'med' | 'high'
  visible_evidence: string[]
  treatment: { cultural: string[]; organic: string[]; chemical_active_ingredients: string[]; label_note: string }
  prevention: string[]; escalate: boolean; retake_hint: string; source: 'live' | 'cached' | 'unavailable'
  escalate_reason?: string | null
}

export type WeatherHour = {
  time: string
  classification: 'Optimal' | 'Caution' | 'Avoid'
  temperature_2m: number
  wind_speed_10m: number
  relative_humidity_2m: number
}

export type WeatherForecast = {
  resolved_location: string
  timezone: string
  earliest_optimal: WeatherHour | null
  windows: WeatherHour[]
}

type TranslationResponse = { translations: string[] }

function isTranslationResponse(value: unknown): value is TranslationResponse {
  if (typeof value !== 'object' || value === null || !('translations' in value)) return false
  return Array.isArray(value.translations)
    && value.translations.every((text: unknown) => typeof text === 'string')
}

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export async function sendChat(message: string, profile: Profile, history: { role: string; content: string }[]) {
  const response = await fetch(`${BASE_URL}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, profile, history }),
  })
  if (!response.ok) throw new Error('Chat request failed')
  return response.json() as Promise<ChatResult>
}

export async function translateTexts(texts: string[], language: Profile['language']): Promise<string[]> {
  const response = await fetch(`${BASE_URL}/api/translate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ texts, language }),
  })
  if (!response.ok) throw new Error('Generated text translation failed')
  const data: unknown = await response.json()
  if (!isTranslationResponse(data) || data.translations.length !== texts.length) {
    throw new Error('Invalid generated text translation response')
  }
  return data.translations
}

export async function scanLeaf(file: File, profile: Profile) {
  const form = new FormData()
  form.append('image', file)
  form.append('profile', JSON.stringify(profile))
  form.append('language', profile.language)
  const response = await fetch(`${BASE_URL}/api/scan`, { method: 'POST', body: form })
  if (!response.ok) throw new Error('Scan request failed')
  return response.json() as Promise<ScanResult>
}

export async function getWeather(location: string): Promise<WeatherForecast> {
  const response = await fetch(`${BASE_URL}/api/weather?location=${encodeURIComponent(location)}`)
  if (!response.ok) throw new Error('Weather request failed')
  return response.json() as Promise<WeatherForecast>
}
