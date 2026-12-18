import { useEffect, useRef, useState, type CSSProperties, type FormEvent } from 'react'
import './App.css'
import { i18n, type Language } from './lib/i18n'
import {
  getWeather,
  scanLeaf,
  sendChat,
  translateTexts,
  type ChatResult,
  type HealthScore,
  type Profile,
  type ScanResult,
  type WeatherForecast,
} from './lib/api'
import { compressImage } from './lib/imageCompress'

type Section = 'chat' | 'scanner' | 'weather'
type Message = { role: 'user' | 'assistant'; content: string }
type SpeechRecognitionResultLike = { 0: { transcript: string } }
type SpeechRecognitionEventLike = {
  resultIndex: number
  results: ArrayLike<SpeechRecognitionResultLike>
}
type SpeechRecognitionLike = {
  lang: string
  continuous: boolean
  interimResults: boolean
  onresult: ((event: SpeechRecognitionEventLike) => void) | null
  onerror: ((event: { error: string }) => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
}
type SpeechRecognitionConstructor = new () => SpeechRecognitionLike
type Conversation = {
  id: string
  title: string
  updatedAt: number
  profile: Profile
  messages: Message[]
  result: ChatResult | null
}
type ScoreTextRefs = {
  label?: number
  assessment?: number
  status?: number
  rubric?: number
  prioritizedActions?: Array<number | undefined>
  actions?: Array<number | undefined>
  riskWarnings?: Array<number | undefined>
  risks?: Array<number | undefined>
}

const emptyProfile: Profile = {
  crop: '', variety: '', age: '', growth_stage: '', soil_type: '',
  irrigation: '', location: 'Ilorin', symptoms: '', language: 'en',
}

const speechLocales: Record<Language, string> = {
  en: 'en-NG',
  pcm: 'en-NG',
  yo: 'yo-NG',
  ha: 'ha-NG',
}

function readProfile(language: Language): Profile {
  try {
    const saved = localStorage.getItem('cropiq-profile')
    if (!saved) return { ...emptyProfile, language }
    const parsed = JSON.parse(saved) as Partial<Profile>
    return {
      ...emptyProfile,
      ...parsed,
      location: parsed.location?.trim() || 'Ilorin',
      language,
    }
  } catch {
    return { ...emptyProfile, language }
  }
}

function readConversations(): Conversation[] {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem('cropiq-conversations') || '[]')
    if (!Array.isArray(parsed)) return []
    return parsed.filter((item): item is Conversation =>
      typeof item?.id === 'string'
      && typeof item?.title === 'string'
      && typeof item?.updatedAt === 'number'
      && Array.isArray(item?.messages)
      && typeof item?.profile === 'object'
    )
  } catch {
    return []
  }
}

function makeChatTitle(messages: Message[], fallback: string) {
  const firstUserMessage = messages.find(message => message.role === 'user')?.content
  return firstUserMessage ? firstUserMessage.slice(0, 38) : fallback
}

function Logo({ onHome }: { onHome: () => void }) {
  return (
    <a className="brand" href="/" aria-label="CropIQ home" onClick={event => {
      event.preventDefault()
      onHome()
    }}>
      <svg className="brand-mark" viewBox="0 0 34 34" aria-hidden="true">
        <circle cx="17" cy="4" r="2.4" fill="#0ABA6E"/>
        <circle cx="29" cy="11" r="1.9" fill="#0C0C0C"/>
        <circle cx="29" cy="24" r="1.9" fill="#0C0C0C"/>
        <circle cx="17" cy="31" r="2.4" fill="#0ABA6E"/>
        <circle cx="5" cy="24" r="1.9" fill="#0C0C0C"/>
        <circle cx="5" cy="11" r="1.9" fill="#0C0C0C"/>
        <circle cx="17" cy="17" r="3.2" fill="#0C0C0C"/>
        <path d="M17 4 29 11 29 24 17 31 5 24 5 11ZM17 4V17L29 11M29 24 17 17 17 31M5 24 17 17 5 11"
          fill="none" stroke="#0C0C0C" strokeWidth=".9"/>
      </svg>
      <span className="brand-name">CropIQ<small>CROP INTELLIGENCE</small></span>
    </a>
  )
}

function LanguageSwitch({ language, onChange, disabled }: {
  language: Language
  onChange: (value: Language) => void
  disabled?: boolean
}) {
  return (
    <div className="language-switch" aria-label="Language">
      {(['en', 'pcm', 'yo', 'ha'] as Language[]).map(code =>
        <button key={code} className={language === code ? 'active' : ''}
          onClick={() => onChange(code)} disabled={disabled}>
          {code.toUpperCase()}
        </button>)}
    </div>
  )
}

function App() {
  const [language, setLanguage] = useState<Language>(() =>
    (localStorage.getItem('cropiq-language') as Language) || 'en')
  const [conversations, setConversations] = useState<Conversation[]>(readConversations)
  const [activeChatId, setActiveChatId] = useState(() => {
    const savedId = localStorage.getItem('cropiq-active-chat') || ''
    return readConversations().some(chat => chat.id === savedId)
      ? savedId
      : readConversations()[0]?.id || ''
  })
  const activeConversation = conversations.find(chat => chat.id === activeChatId)
  const [profile, setProfile] = useState<Profile>(() => activeConversation?.profile ?? readProfile(language))
  const [messages, setMessages] = useState<Message[]>(() => activeConversation?.messages ?? [])
  const [chatResult, setChatResult] = useState<ChatResult | null>(() => activeConversation?.result ?? null)
  const [pendingDelete, setPendingDelete] = useState<Conversation | null>(null)
  const [section, setSection] = useState<Section>('chat')
  const [path, setPath] = useState(() => window.location.pathname)
  const [chatInput, setChatInput] = useState('')
  const [isListening, setIsListening] = useState(false)
  const [speakingMessage, setSpeakingMessage] = useState<number | null>(null)
  const [speechStatus, setSpeechStatus] = useState('')
  const [chatBusy, setChatBusy] = useState(false)
  const [scanBusy, setScanBusy] = useState(false)
  const [translationBusy, setTranslationBusy] = useState(false)
  const [translationError, setTranslationError] = useState(false)
  const [scanResult, setScanResult] = useState<ScanResult | null>(null)
  const [weather, setWeather] = useState<WeatherForecast | null>(null)
  const [weatherBusy, setWeatherBusy] = useState(false)
  const [weatherError, setWeatherError] = useState('')
  const [selectedPreview, setSelectedPreview] = useState('')
  const fileRef = useRef<HTMLInputElement>(null)
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)
  const deleteTriggerRef = useRef<HTMLButtonElement | null>(null)
  const cancelDeleteRef = useRef<HTMLButtonElement | null>(null)
  const confirmDeleteRef = useRef<HTMLButtonElement | null>(null)
  const t = i18n[language]
  const healthAdvisory = chatResult?.health_advisory || chatResult?.health_score
  const isWorkspace = path === '/workspace'

  const navigate = (nextPath: string) => {
    if (window.location.pathname !== nextPath) window.history.pushState({}, '', nextPath)
    setPath(nextPath)
    window.scrollTo(0, 0)
  }

  useEffect(() => {
    const handlePopState = () => setPath(window.location.pathname)
    window.addEventListener('popstate', handlePopState)
    return () => window.removeEventListener('popstate', handlePopState)
  }, [])

  useEffect(() => {
    if (!pendingDelete) {
      if (deleteTriggerRef.current?.isConnected) deleteTriggerRef.current.focus()
      deleteTriggerRef.current = null
      return
    }

    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    cancelDeleteRef.current?.focus()
    const handleDialogKeys = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault()
        setPendingDelete(null)
      } else if (event.key === 'Tab') {
        if (event.shiftKey && document.activeElement === cancelDeleteRef.current) {
          event.preventDefault()
          confirmDeleteRef.current?.focus()
        } else if (!event.shiftKey && document.activeElement === confirmDeleteRef.current) {
          event.preventDefault()
          cancelDeleteRef.current?.focus()
        }
      }
    }
    window.addEventListener('keydown', handleDialogKeys)
    return () => {
      document.body.style.overflow = previousOverflow
      window.removeEventListener('keydown', handleDialogKeys)
    }
  }, [pendingDelete])

  useEffect(() => {
    localStorage.setItem('cropiq-language', language)
    setProfile(current => ({ ...current, language }))
  }, [language])

  useEffect(() => () => {
    const recognition = recognitionRef.current
    if (recognition) {
      recognition.onend = null
      recognition.onerror = null
      recognition.onresult = null
      recognition.stop()
    }
    window.speechSynthesis?.cancel()
  }, [])

  useEffect(() => {
    localStorage.setItem('cropiq-profile', JSON.stringify(profile))
  }, [profile])

  useEffect(() => {
    localStorage.setItem('cropiq-conversations', JSON.stringify(conversations))
  }, [conversations])

  useEffect(() => {
    if (activeChatId) localStorage.setItem('cropiq-active-chat', activeChatId)
    else localStorage.removeItem('cropiq-active-chat')
  }, [activeChatId])

  useEffect(() => {
    if (!activeChatId) return
    setConversations(current => current.map(chat => chat.id === activeChatId
      ? {
          ...chat,
          title: makeChatTitle(messages, t.newChat),
          updatedAt: Date.now(),
          profile,
          messages,
          result: chatResult,
        }
      : chat))
  }, [activeChatId, chatResult, messages, profile, t.newChat])

  const createConversation = () => {
    const chat: Conversation = {
      id: crypto.randomUUID(),
      title: t.newChat,
      updatedAt: Date.now(),
      profile: { ...profile, language },
      messages: [],
      result: null,
    }
    setConversations(current => [chat, ...current])
    setActiveChatId(chat.id)
    setProfile({ ...profile, language })
    setMessages([])
    setChatResult(null)
    setChatInput('')
    setSection('chat')
  }

  const openConversation = (chat: Conversation) => {
    if (chatBusy) return
    setActiveChatId(chat.id)
    setProfile({ ...chat.profile, language })
    setMessages(chat.messages)
    setChatResult(chat.result)
    setWeather(null)
    setChatInput('')
    setSection('chat')
  }

  const confirmDeleteConversation = () => {
    if (!pendingDelete || chatBusy || translationBusy) return
    const chat = pendingDelete
    setPendingDelete(null)
    const remaining = conversations.filter(item => item.id !== chat.id)
    setConversations(remaining)
    if (activeChatId !== chat.id) return

    const nextChat = remaining.sort((a, b) => b.updatedAt - a.updatedAt)[0]
    if (nextChat) {
      openConversation(nextChat)
      return
    }

    setActiveChatId('')
    setProfile(readProfile(language))
    setMessages([])
    setChatResult(null)
    setChatInput('')
    setWeather(null)
    setSection('chat')
  }

  const updateProfile = (key: keyof Profile, value: string) =>
    setProfile(current => ({ ...current, [key]: value }))

  const toggleVoiceInput = () => {
    if (isListening) {
      recognitionRef.current?.stop()
      return
    }

    const speechWindow = window as Window & {
      SpeechRecognition?: SpeechRecognitionConstructor
      webkitSpeechRecognition?: SpeechRecognitionConstructor
    }
    const Recognition = speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition
    if (!Recognition) {
      setSpeechStatus(t.speechInputUnsupported)
      return
    }

    window.speechSynthesis?.cancel()
    setSpeakingMessage(null)
    setSpeechStatus('')
    const recognition = new Recognition()
    let encounteredError = false
    recognition.lang = speechLocales[language]
    recognition.continuous = true
    recognition.interimResults = false
    recognition.onresult = event => {
      const transcript = Array.from(
        { length: event.results.length - event.resultIndex },
        (_, index) => event.results[event.resultIndex + index][0].transcript,
      ).join(' ').trim()
      if (transcript) {
        setChatInput(current => [current.trim(), transcript].filter(Boolean).join(' '))
      }
    }
    recognition.onerror = event => {
      encounteredError = true
      const errorMessage = {
        'not-allowed': t.speechPermissionDenied,
        'service-not-allowed': t.speechPermissionDenied,
        'audio-capture': t.speechNoMicrophone,
        'no-speech': t.speechNoSpeech,
        network: t.speechNetworkError,
        'language-not-supported': t.speechLanguageUnsupported,
      }[event.error] || t.speechInputError
      setSpeechStatus(errorMessage)
    }
    recognition.onend = () => {
      setIsListening(false)
      if (recognitionRef.current === recognition) recognitionRef.current = null
      if (!encounteredError) setSpeechStatus('')
    }
    recognitionRef.current = recognition
    try {
      recognition.start()
      setIsListening(true)
      setSpeechStatus(t.listening)
    } catch {
      recognitionRef.current = null
      setIsListening(false)
      setSpeechStatus(t.speechInputError)
    }
  }

  const toggleSpokenReply = (text: string, index: number) => {
    if (speakingMessage === index) {
      window.speechSynthesis?.cancel()
      setSpeakingMessage(null)
      setSpeechStatus('')
      return
    }
    if (typeof window.speechSynthesis === 'undefined'
      || typeof SpeechSynthesisUtterance === 'undefined') {
      setSpeechStatus(t.speechOutputUnsupported)
      return
    }

    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = speechLocales[language]
    utterance.onend = () => setSpeakingMessage(null)
    utterance.onerror = () => {
      setSpeakingMessage(null)
      setSpeechStatus(t.speechOutputError)
    }
    setSpeechStatus('')
    setSpeakingMessage(index)
    try {
      window.speechSynthesis.speak(utterance)
    } catch {
      setSpeakingMessage(null)
      setSpeechStatus(t.speechOutputError)
    }
  }

  const changeLanguage = async (nextLanguage: Language) => {
    if (nextLanguage === language || chatBusy || scanBusy || translationBusy) return
    recognitionRef.current?.stop()
    recognitionRef.current = null
    setIsListening(false)
    window.speechSynthesis?.cancel()
    setSpeakingMessage(null)
    setSpeechStatus('')

    const texts: string[] = []
    const addText = (value: string | undefined) => {
      if (!value) return undefined
      texts.push(value)
      return texts.length - 1
    }
    const addList = (values: string[] | undefined) => values?.map(addText)
    const addScore = (score?: HealthScore): ScoreTextRefs | undefined => score && ({
      label: addText(score.label),
      assessment: addText(score.assessment),
      status: addText(score.status),
      rubric: addText(score.rubric),
      prioritizedActions: addList(score.prioritized_actions),
      actions: addList(score.actions),
      riskWarnings: addList(score.risk_warnings),
      risks: addList(score.risks),
    })

    const messageRefs = messages.map(message =>
      message.role === 'assistant' ? addText(message.content) : undefined)
    const chatRefs = chatResult ? {
      reply: addText(chatResult.reply),
      nextQuestion: addText(chatResult.next_question),
      healthScore: addScore(chatResult.health_score),
      healthAdvisory: addScore(chatResult.health_advisory),
    } : undefined
    const scanRefs = scanResult ? {
      identifiedIssue: addText(scanResult.identified_issue),
      visibleEvidence: addList(scanResult.visible_evidence),
      treatment: {
        cultural: addList(scanResult.treatment.cultural),
        organic: addList(scanResult.treatment.organic),
        labelNote: addText(scanResult.treatment.label_note),
      },
      prevention: addList(scanResult.prevention),
      retakeHint: addText(scanResult.retake_hint),
      escalateReason: addText(scanResult.escalate_reason ?? undefined),
    } : undefined

    setLanguage(nextLanguage)
    setProfile(current => ({ ...current, language: nextLanguage }))
    setTranslationError(false)
    if (texts.length === 0) return
    if (texts.length > 80) {
      setTranslationError(true)
      return
    }

    setTranslationBusy(true)
    try {
      const translated = await translateTexts(texts, nextLanguage)
      const translatedText = (value: string, index: number | undefined) =>
        index === undefined ? value : translated[index] ?? value
      const translatedOptional = (value: string | undefined, index: number | undefined) =>
        value === undefined ? undefined : translatedText(value, index)
      const translatedList = (
        values: string[] | undefined,
        refs: Array<number | undefined> | undefined,
      ) => values?.map((value, index) => translatedText(value, refs?.[index]))
      const translatedScore = (
        score: HealthScore | undefined,
        refs: ScoreTextRefs | undefined,
      ): HealthScore | undefined => score && refs ? {
        ...score,
        label: translatedText(score.label, refs.label),
        assessment: translatedText(score.assessment, refs.assessment),
        status: translatedOptional(score.status, refs.status),
        rubric: translatedOptional(score.rubric, refs.rubric),
        prioritized_actions: translatedList(score.prioritized_actions, refs.prioritizedActions),
        actions: translatedList(score.actions, refs.actions),
        risk_warnings: translatedList(score.risk_warnings, refs.riskWarnings),
        risks: translatedList(score.risks, refs.risks),
      } : score

      setMessages(messages.map((message, index) => message.role === 'assistant'
        ? { ...message, content: translatedText(message.content, messageRefs[index]) }
        : message))
      if (chatResult && chatRefs) {
        setChatResult({
          ...chatResult,
          reply: translatedText(chatResult.reply, chatRefs.reply),
          next_question: translatedText(chatResult.next_question, chatRefs.nextQuestion),
          health_score: translatedScore(chatResult.health_score, chatRefs.healthScore),
          health_advisory: translatedScore(chatResult.health_advisory, chatRefs.healthAdvisory),
        })
      }
      if (scanResult && scanRefs) {
        setScanResult({
          ...scanResult,
          identified_issue: translatedText(scanResult.identified_issue, scanRefs.identifiedIssue),
          visible_evidence: translatedList(scanResult.visible_evidence, scanRefs.visibleEvidence) || [],
          treatment: {
            ...scanResult.treatment,
            cultural: translatedList(scanResult.treatment.cultural, scanRefs.treatment.cultural) || [],
            organic: translatedList(scanResult.treatment.organic, scanRefs.treatment.organic) || [],
            label_note: translatedText(scanResult.treatment.label_note, scanRefs.treatment.labelNote),
          },
          prevention: translatedList(scanResult.prevention, scanRefs.prevention) || [],
          retake_hint: translatedText(scanResult.retake_hint, scanRefs.retakeHint),
          escalate_reason: translatedOptional(scanResult.escalate_reason ?? undefined, scanRefs.escalateReason),
        })
      }
    } catch {
      setTranslationError(true)
    } finally {
      setTranslationBusy(false)
    }
  }

  const submitChat = async (event: FormEvent) => {
    event.preventDefault()
    const text = chatInput.trim()
    if (!text || chatBusy || translationBusy) return

    let targetChatId = activeChatId
    if (!targetChatId) {
      const newChat: Conversation = {
        id: crypto.randomUUID(),
        title: t.newChat,
        updatedAt: Date.now(),
        profile: { ...profile, language },
        messages: [],
        result: null,
      }
      targetChatId = newChat.id
      setConversations(current => [newChat, ...current])
      setActiveChatId(targetChatId)
    }

    const history = messages
    const pendingMessages = [...history, { role: 'user' as const, content: text }]
    setMessages(pendingMessages)
    setChatInput('')
    setChatResult(null)
    setChatBusy(true)
    try {
      const result = await sendChat(text, profile, history)
      setChatResult(result)
      setMessages([...pendingMessages, { role: 'assistant', content: result.reply }])
      const patch: Partial<Profile> = {}
      for (const key of [
        'crop', 'variety', 'age', 'growth_stage', 'soil_type', 'irrigation', 'location', 'symptoms',
      ] as const) {
        const value = result.profile_patch[key]
        if (typeof value === 'string' && value.trim()) patch[key] = value
      }
      if (Object.keys(patch).length) setProfile(current => ({ ...current, ...patch, language }))
    } catch {
      setChatResult({
        reply: t.aiUnavailable,
        profile_patch: {},
        next_question: '',
        ui_action: 'none',
        source: 'unavailable',
      })
      setMessages([...pendingMessages, { role: 'assistant', content: t.aiUnavailable }])
    } finally {
      setChatBusy(false)
    }
  }

  const handleFile = (file?: File) => {
    if (!file) return
    setSelectedPreview(URL.createObjectURL(file))
  }

  const runScan = async () => {
    const source = fileRef.current?.files?.[0]
    if (!source || scanBusy || translationBusy) return
    setScanBusy(true)
    setScanResult(null)
    try {
      const compressed = await compressImage(source)
      setScanResult(await scanLeaf(compressed, profile))
    } catch {
      setScanResult({
        identified_issue: 'Image analysis unavailable',
        category: 'unclear', confidence: 'low', severity: 'med',
        visible_evidence: ['The live Gemini scan could not be completed'],
        treatment: { cultural: [], organic: [], chemical_active_ingredients: [],
          label_note: 'Follow the product label rate; use PPE and observe the pre-harvest interval' },
        prevention: ['Retake a clear photo of one leaf in daylight'],
        escalate: true, retake_hint: 'Single leaf, daylight, fill the frame',
        source: 'unavailable',
      })
    } finally {
      setScanBusy(false)
    }
  }

  const loadWeather = async () => {
    if (!profile.location.trim() || weatherBusy) return
    setWeatherBusy(true)
    setWeatherError('')
    try {
      setWeather(await getWeather(profile.location))
    } catch {
      setWeatherError(t.weatherError)
    } finally {
      setWeatherBusy(false)
    }
  }

  const shareWhatsApp = () => {
    const earliest = weather?.earliest_optimal?.time
    const text = [
      'CropIQ Crop Report',
      `Crop: ${profile.crop || 'Not specified'}`,
      `Location: ${profile.location || 'Not specified'}`,
      `Symptoms: ${profile.symptoms || 'Not specified'}`,
      healthAdvisory ? `Health score (AI Estimate): ${healthAdvisory.score}/100` : '',
      scanResult ? `Leaf result: ${scanResult.identified_issue} (${scanResult.severity} severity)` : '',
      earliest ? `Earliest Optimal window: ${earliest}` : '',
      'AI-generated advisory — consult a local extension officer for serious symptoms.',
    ].filter(Boolean).join('\n')
    window.open(`https://wa.me/?text=${encodeURIComponent(text)}`, '_blank', 'noopener,noreferrer')
  }

  const fieldRows: [keyof Profile, string][] = [
    ['crop', t.crop], ['variety', t.variety], ['age', t.age],
    ['growth_stage', t.stage], ['soil_type', t.soil], ['irrigation', t.irrigation],
    ['location', t.location], ['symptoms', t.symptoms],
  ]
  const sortedChats = [...conversations].sort((a, b) => b.updatedAt - a.updatedAt)
  const dates = weather ? Array.from(new Set(weather.windows.map(hour => hour.time.slice(0, 10)))) : []
  const dailyWindows = dates.map(date =>
    weather?.windows.find(hour => hour.time.startsWith(date) && hour.classification === 'Optimal')
    || weather?.windows.find(hour => hour.time.startsWith(date)))
    .filter((hour): hour is NonNullable<typeof hour> => Boolean(hour))

  if (!isWorkspace) {
    return (
      <div id="top" className="landing-page">
        <nav className="navbar">
          <Logo onHome={() => navigate('/')} />
          <div className="nav-actions">
            <LanguageSwitch language={language} onChange={changeLanguage}
              disabled={chatBusy || scanBusy || translationBusy} />
            <button className="primary landing-nav-cta" onClick={() => navigate('/workspace')}>{t.openWorkspace}</button>
          </div>
        </nav>
        {translationBusy && <p className="translation-status" role="status">{t.translating}</p>}
        {translationError && <p className="service-error translation-error" role="alert">{t.translationError}</p>}
        <main>
          <section className="hero landing-hero">
            <div className="hero-copy">
              <p className="eyebrow"><span /> {t.eyebrow}</p>
              <h1>{t.titleBefore} <em>{t.titleAccent}</em> {t.titleAfter}</h1>
              <p className="hero-intro">{t.intro}</p>
              <button className="primary landing-cta" onClick={() => navigate('/workspace')}>
                {t.startDemo} <span aria-hidden="true">↗</span>
              </button>
            </div>
            <div className="hero-orbit" aria-hidden="true">
              <div className="orbit orbit-a"><i /></div>
              <div className="orbit orbit-b"><i /></div>
              <div className="orbit-core">IQ</div>
            </div>
          </section>
          <div className="capability-strip">
            <span>01 <b>{t.capability1}</b></span>
            <span>02 <b>{t.capability2}</b></span>
            <span>03 <b>{t.capability3}</b></span>
            <span>04 <b>{t.capability4}</b></span>
          </div>
          <section className="landing-features">
            <div><small>01</small><h2>{t.section1}</h2><p>{t.landingChatDescription}</p></div>
            <div><small>02</small><h2>{t.section2}</h2><p>{t.landingScanDescription}</p></div>
            <div><small>03</small><h2>{t.weather}</h2><p>{t.landingWeatherDescription}</p></div>
          </section>
        </main>
        <footer className="landing-footer">
          <Logo onHome={() => navigate('/')} />
          <p>{t.disclaimer}</p>
        </footer>
      </div>
    )
  }

  const sectionName: Record<Section, string> = {
    chat: t.section1,
    scanner: t.section2,
    weather: t.weather,
  }

  return (
    <div className="workspace-shell">
      <aside className="workspace-sidebar">
        <Logo onHome={() => navigate('/')} />
        <button className="new-chat-button" onClick={createConversation}
          disabled={chatBusy || translationBusy}>
          <span aria-hidden="true">＋</span> {t.newChat}
        </button>
        <p className="sidebar-label">{t.workspace}</p>
        <div className="chat-history">
          <p className="sidebar-label">{t.chatHistory}</p>
          {sortedChats.length === 0
            ? <p className="history-empty">{t.historyEmpty}</p>
            : sortedChats.slice(0, 12).map(chat =>
                <div key={chat.id} className="history-row">
                  <button className={`history-item ${activeChatId === chat.id ? 'selected' : ''}`}
                    onClick={() => openConversation(chat)} disabled={chatBusy || translationBusy}>
                    {chat.title || t.newChat}
                  </button>
                  <button type="button" className="history-delete"
                    aria-label={`${t.deleteChat}: ${chat.title || t.newChat}`}
                    title={t.deleteChat}
                    onClick={event => {
                      deleteTriggerRef.current = event.currentTarget
                      setPendingDelete(chat)
                    }}
                    disabled={chatBusy || translationBusy}>
                    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                      <path d="M4 7h16M10 11v6m4-6v6M6 7l1 14h10l1-14M9 7V4h6v3" />
                    </svg>
                  </button>
                </div>)}
        </div>
        <div className="sidebar-bottom">
          <LanguageSwitch language={language} onChange={changeLanguage}
            disabled={chatBusy || scanBusy || translationBusy} />
          <button className="back-home" onClick={() => navigate('/')}>← {t.backHome}</button>
        </div>
      </aside>

      <div className="workspace-body">
        <header className="workspace-topbar">
          <div>
            <p className="eyebrow">{t.workspace}</p>
            <h1>{sectionName[section]}</h1>
          </div>
          <div className="workspace-top-actions">
            {section === 'chat' && <button className="share-button" onClick={shareWhatsApp}>{t.share} ↗</button>}
            <span className="workspace-location">{profile.location}</span>
          </div>
        </header>

        <nav className="workspace-toggle-bar" aria-label={t.workspace}>
          {([
            ['chat', t.cropAdvisory, '01'],
            ['scanner', t.diseaseScanner, '02'],
            ['weather', t.weather, '03'],
          ] as [Section, string, string][]).map(([id, label, number]) =>
            <button key={id} type="button" className={section === id ? 'selected' : ''}
              aria-pressed={section === id}
              onClick={() => setSection(id)} disabled={chatBusy || translationBusy}>
              <span>{number}</span>{label}
            </button>)}
        </nav>

        {translationBusy && <p className="translation-status" role="status">{t.translating}</p>}
        {translationError && <p className="service-error translation-error" role="alert">{t.translationError}</p>}
        <main className="workspace-content">
          {section === 'chat' &&
            <div className="workspace-chat-layout">
              <section className="workspace-chat-panel">
                <div className="workspace-chat-messages chat-messages" aria-live="polite">
                  {messages.length === 0 &&
                    <div className="chat-welcome">
                      <p className="eyebrow">{t.chatWelcomeEyebrow}</p>
                      <h2>{t.chatWelcomeTitle}</h2>
                      <p>{t.chatWelcomeText}</p>
                    </div>}
                  {messages.map((message, index) =>
                    <div key={`${activeChatId}-${index}`} className={`message ${message.role}`}>
                      <span>{message.content}</span>
                      {message.role === 'assistant' &&
                        <button type="button" className="message-speak"
                          aria-label={speakingMessage === index ? t.stopReading : t.readAloud}
                          title={speakingMessage === index ? t.stopReading : t.readAloud}
                          onClick={() => toggleSpokenReply(message.content, index)}>
                          {speakingMessage === index
                            ? <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                                <rect x="7" y="7" width="10" height="10" rx="1.5" />
                              </svg>
                            : <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                                <path d="M11 5 6 9H3v6h3l5 4V5Z" />
                                <path d="M15.5 8.5a5 5 0 0 1 0 7m3-10a9 9 0 0 1 0 13" />
                              </svg>}
                        </button>}
                    </div>)}
                  {chatBusy && <div className="message assistant">{t.thinking}</div>}
                </div>
                {chatResult?.source === 'unavailable' &&
                  <p className="service-error" role="alert">{t.aiUnavailable}</p>}
                {healthAdvisory &&
                  <div className="health-score workspace-health-score">
                    <div className="score-ring" style={{ '--score': `${healthAdvisory.score * 3.6}deg` } as CSSProperties}>
                      <strong>{healthAdvisory.score}</strong><small>/100</small>
                    </div>
                    <div><small>{t.health}</small><b>{healthAdvisory.label || 'AI Estimate'}</b>
                      <p>{healthAdvisory.assessment}</p></div>
                  </div>}
                {chatResult?.next_question &&
                  <p className="next-question"><b>{t.next}</b> {chatResult.next_question}</p>}
                <form className="chat-compose workspace-compose" onSubmit={submitChat}>
                  <textarea value={chatInput} onChange={event => setChatInput(event.target.value)}
                    placeholder={t.placeholder} disabled={chatBusy || translationBusy} rows={2} />
                  <button type="button" className={`voice-input${isListening ? ' listening' : ''}`}
                    onClick={toggleVoiceInput}
                    aria-label={isListening ? t.stopListening : t.startListening}
                    title={isListening ? t.stopListening : t.startListening}>
                    {isListening
                      ? <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                          <rect x="7" y="7" width="10" height="10" rx="1.5" />
                        </svg>
                      : <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                          <rect x="9" y="3" width="6" height="12" rx="3" />
                          <path d="M5 11a7 7 0 0 0 14 0m-7 7v3m-4 0h8" />
                        </svg>}
                  </button>
                  <button type="submit" disabled={chatBusy || translationBusy || !chatInput.trim()} aria-label={t.send}>↗</button>
                </form>
                {speechStatus && <p className="speech-status" role="status">{speechStatus}</p>}
                <p className="chat-storage-note">{t.localStorageNote}</p>
              </section>

              <aside className="profile-card workspace-profile-card">
                <div className="card-heading">
                  <div><small>{t.profile}</small><strong>{t.edit}</strong></div>
                  <span className="live-dot">LIVE</span>
                </div>
                <div className="profile-fields">
                  {fieldRows.map(([key, label]) =>
                    <label key={key}>
                      <span>{label}</span>
                      {key === 'symptoms'
                        ? <textarea value={profile[key]} onChange={event => updateProfile(key, event.target.value)} />
                        : <input value={profile[key]} onChange={event => updateProfile(key, event.target.value)} />}
                    </label>)}
                </div>
              </aside>
            </div>}

          {section === 'scanner' &&
            <section className="workspace-section">
              <div className="workspace-section-intro">
                <p>{t.scannerIntro}</p>
              </div>
              <div className="scanner-grid">
                <div className="scanner-upload"
                  onDragOver={event => event.preventDefault()}
                  onDrop={event => {
                    event.preventDefault()
                    const file = event.dataTransfer.files?.[0]
                    if (file && fileRef.current) {
                      const transfer = new DataTransfer()
                      transfer.items.add(file)
                      fileRef.current.files = transfer.files
                      handleFile(file)
                    }
                  }}>
                  {selectedPreview
                    ? <img src={selectedPreview} alt={t.selectedLeaf} />
                    : <button type="button" className="leaf-placeholder" aria-label={t.choose}
                        onClick={() => fileRef.current?.click()}>
                        <span className="leaf-placeholder-icon" aria-hidden="true">＋</span>
                        <span className="leaf-placeholder-copy">{t.scannerIntro}</span>
                      </button>}
                  <input ref={fileRef} type="file" accept="image/*"
                    onChange={event => handleFile(event.target.files?.[0])} />
                  <button type="button" className="secondary" onClick={() => fileRef.current?.click()}>{t.choose}</button>
                  <button type="button" className="primary" onClick={runScan}
                    disabled={!selectedPreview || scanBusy || translationBusy}>
                    {scanBusy ? t.thinking : t.analyze}
                  </button>
                </div>
                <div className="scan-report">
                  {!scanResult
                    ? <div className="report-empty"><span>02</span><p>{t.scannerIntro}</p></div>
                    : <>
                        {scanResult.source === 'cached' && <div className="status-line">{t.fallback}</div>}
                        {scanResult.source === 'unavailable' && <div className="service-error" role="alert">{t.aiUnavailable}</div>}
                        {scanResult.escalate && <div className="escalation">⚠ {t.escalation}</div>}
                        <div className="diagnosis-head">
                          <div><small>{t.identifiedIssue}</small><h3>{scanResult.identified_issue}</h3></div>
                          <div className={`severity-ring ${scanResult.severity}`} aria-label={`${scanResult.severity} severity`}>
                            <b>{scanResult.severity}</b><small>{t.severity}</small>
                          </div>
                        </div>
                        <div className="scan-meta">
                          <span><small>{t.category}</small><b>{scanResult.category}</b></span>
                          <span><small>{t.confidence}</small><b>{scanResult.confidence}</b></span>
                        </div>
                        {scanResult.visible_evidence.length > 0 &&
                          <div className="report-block"><small>{t.visibleEvidence}</small>
                            <ul>{scanResult.visible_evidence.map((item, index) => <li key={index}>{item}</li>)}</ul>
                          </div>}
                        <div className="report-block"><small>{t.treatment}</small>
                          {scanResult.treatment.cultural.length > 0 && <p>{t.cultural}: {scanResult.treatment.cultural.join('; ')}</p>}
                          {scanResult.treatment.organic.length > 0 && <p>{t.organic}: {scanResult.treatment.organic.join('; ')}</p>}
                          {scanResult.treatment.chemical_active_ingredients.length > 0 &&
                            <p>{t.activeIngredients}: {scanResult.treatment.chemical_active_ingredients.join(', ')}</p>}
                          <p>{scanResult.treatment.label_note}</p>
                        </div>
                        {scanResult.retake_hint && scanResult.category === 'unclear' &&
                          <button className="secondary" onClick={() => fileRef.current?.click()}>{t.retake}</button>}
                      </>}
                </div>
              </div>
            </section>}

          {section === 'weather' &&
            <section className="workspace-section weather-section workspace-weather">
              <div className="weather-grid">
                <div className="weather-controls">
                  <p>{t.weatherIntro}</p>
                  <button className="primary" onClick={loadWeather} disabled={weatherBusy || !profile.location}>
                    {weatherBusy ? t.thinking : t.loadWeather}
                  </button>
                  <small>{profile.location}</small>
                  {weatherError && <p className="weather-error" role="alert">{weatherError}</p>}
                </div>
                <div className="weather-timeline">
                  {!weather
                    ? <div className="report-empty"><span>03</span><p>{t.weatherEmpty}</p></div>
                    : dailyWindows.map(hour =>
                        <div className="weather-window" key={hour.time}>
                          <span className={hour.classification.toLowerCase()}>{hour.classification}</span>
                          <b>{new Date(hour.time).toLocaleString([], { weekday: 'short', hour: '2-digit', minute: '2-digit' })}</b>
                          <small>{hour.temperature_2m}°C · {hour.wind_speed_10m} km/h</small>
                          <small>{t.relativeHumidity}: {hour.relative_humidity_2m}%</small>
                        </div>)}
                </div>
              </div>
              {weather && <p className="weather-source-note">{t.liveWeatherNote} · {weather.timezone}</p>}
            </section>}
        </main>
      </div>
      {pendingDelete &&
        <div className="dialog-backdrop" onClick={event => {
          if (event.target === event.currentTarget) setPendingDelete(null)
        }}>
          <section className="delete-dialog" role="alertdialog" aria-modal="true"
            aria-labelledby="delete-dialog-title" aria-describedby="delete-dialog-description">
            <div className="delete-dialog-icon" aria-hidden="true">
              <svg viewBox="0 0 24 24">
                <path d="M4 7h16M10 11v6m4-6v6M6 7l1 14h10l1-14M9 7V4h6v3" />
              </svg>
            </div>
            <h2 id="delete-dialog-title">{t.deleteChatTitle}</h2>
            <p id="delete-dialog-description">{t.deleteChatMessage}</p>
            <div className="delete-dialog-actions">
              <button ref={cancelDeleteRef} type="button" className="delete-cancel"
                onClick={() => setPendingDelete(null)}>{t.cancel}</button>
              <button ref={confirmDeleteRef} type="button" className="delete-confirm"
                onClick={confirmDeleteConversation}>{t.deleteChat}</button>
            </div>
          </section>
        </div>}
    </div>
  )
}

export default App
