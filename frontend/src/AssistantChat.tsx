import { useRef, useState } from 'react'
import { MessageCircle, Mic, Send, ThumbsDown, ThumbsUp, Volume2, X } from 'lucide-react'
import { useTranslation } from 'react-i18next'

const API = import.meta.env.VITE_API_BASE_URL || '/api/v1'
type Card = { type: string; title: string; data: Record<string, unknown> }
type ChatMessage = { role: 'user' | 'assistant'; content: string; cards?: Card[]; question?: string }
type Recognition = { lang: string; onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null; start: () => void }
type SpeechWindow = Window & { SpeechRecognition?: new () => Recognition; webkitSpeechRecognition?: new () => Recognition }

function getSessionId() {
  let value = localStorage.getItem('bussathi-chat-session')
  if (!value) {
    value = globalThis.crypto?.randomUUID?.() ?? `guest-${Date.now()}-${Math.random().toString(36).slice(2)}`
    localStorage.setItem('bussathi-chat-session', value)
  }
  return value
}

export default function AssistantChat({ language, onOpenCard }: { language: string; onOpenCard: (card: Card) => void }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState(false)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const endRef = useRef<HTMLDivElement>(null)
  const sessionId = getSessionId()
  const canSpeak = typeof window !== 'undefined' && 'speechSynthesis' in window
  const Recognition = (window as SpeechWindow).SpeechRecognition ?? (window as SpeechWindow).webkitSpeechRecognition

  const updateAssistant = (id: number, update: (message: ChatMessage) => ChatMessage) => setMessages((items) => items.map((item, index) => index === id ? update(item) : item))
  const send = async (value: string) => {
    const question = value.trim().slice(0, 1000)
    if (!question || busy) return
    const userMessage: ChatMessage = { role: 'user', content: question }
    const history = [...messages, userMessage].slice(-10)
    const assistantIndex = history.length
    setMessages([...history, { role: 'assistant', content: '', cards: [], question }])
    setDraft('')
    setBusy(true)
    try {
      const response = await fetch(`${API}/assistant/chat`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ session_id: sessionId, language, messages: history.map(({ role, content }) => ({ role, content })) }) })
      if (!response.ok || !response.body) throw new Error('Assistant unavailable')
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let eventType = ''
      let current = { content: '', cards: [] as Card[] }
      const processEvent = (block: string) => {
        const lines = block.split('\n')
        eventType = lines.find((line) => line.startsWith('event:'))?.slice(6).trim() ?? ''
        const data = lines.filter((line) => line.startsWith('data:')).map((line) => line.slice(5).trim()).join('\n')
        if (!data) return
        const parsed = JSON.parse(data) as { text?: string } & Card
        if (eventType === 'token') current.content += parsed.text ?? ''
        if (eventType === 'card') current.cards.push(parsed)
        updateAssistant(assistantIndex, (message) => ({ ...message, content: current.content, cards: [...current.cards] }))
      }
      while (true) {
        const { value: chunk, done } = await reader.read()
        buffer += decoder.decode(chunk, { stream: !done })
        const blocks = buffer.split('\n\n')
        buffer = blocks.pop() ?? ''
        blocks.forEach(processEvent)
        if (done) break
      }
      if (buffer.trim()) processEvent(buffer)
      if (!current.content) updateAssistant(assistantIndex, (message) => ({ ...message, content: t('assistant.noData') }))
    } catch {
      updateAssistant(assistantIndex, (message) => ({ ...message, content: t('assistant.networkError') }))
    } finally {
      setBusy(false)
      requestAnimationFrame(() => endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }))
    }
  }

  const vote = async (message: ChatMessage, helpful: boolean) => {
    await fetch(`${API}/assistant/feedback`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ session_id: sessionId, question: message.question ?? '', helpful }) }).catch(() => undefined)
  }
  const clearHistory = async () => {
    await fetch(`${API}/assistant/history/${sessionId}`, { method: 'DELETE' }).catch(() => undefined)
    setMessages([])
  }
  const speak = (text: string) => {
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = language === 'kn' ? 'kn-IN' : language === 'hi' ? 'hi-IN' : 'en-IN'
    window.speechSynthesis.speak(utterance)
  }
  const listen = () => {
    if (!Recognition) return
    const recognition = new Recognition()
    recognition.lang = language === 'kn' ? 'kn-IN' : language === 'hi' ? 'hi-IN' : 'en-IN'
    recognition.onresult = (event) => setDraft(event.results[0]?.[0]?.transcript ?? '')
    recognition.start()
  }

  return <>
    <button className="assistant-fab" aria-label={t('common.assistant')} onClick={() => setOpen(true)}><MessageCircle size={21} /><span>{t('common.assistant')}</span></button>
    {open && <section className="assistant-sheet" role="dialog" aria-modal="true" aria-label={t('assistant.title')}>
      <header className="assistant-head"><div><b>{t('assistant.title')}</b><small>{t('assistant.hint')}</small></div><button aria-label={t('common.close')} onClick={() => setOpen(false)}><X size={18} /></button></header>
      <div className="assistant-messages" aria-live="polite">
        {!messages.length && <div className="assistant-starters"><p>{t('assistant.hint')}</p>{(['starter1', 'starter2', 'starter3'] as const).map((key) => <button key={key} onClick={() => void send(t(`assistant.${key}`))}>{t(`assistant.${key}`)}</button>)}</div>}
        {messages.map((message, index) => <article key={`${index}-${message.role}`} className={`chat-message ${message.role}`}><p>{message.content || (busy && index === messages.length - 1 ? t('common.loading') : '')}</p>{message.cards?.map((card, cardIndex) => <button className="assistant-card" key={`${card.type}-${cardIndex}`} onClick={() => onOpenCard(card)}><b>{card.title}</b><small>{card.type === 'trip' ? `${(card.data.options as Array<{ route: string }> | undefined)?.length ?? 0} ${t('assistant.trip')}` : card.type === 'fare' ? `₹${String(card.data.amount ?? '')}` : card.type === 'crowd' ? `${String(card.data.crowd_level ?? '')} · ${t('common.estimated')}` : card.title}</small></button>)}{message.role === 'assistant' && message.content && <div className="assistant-actions"><button onClick={() => void vote(message, true)} aria-label={t('assistant.helpful')}><ThumbsUp size={14} /></button><button onClick={() => void vote(message, false)} aria-label={t('assistant.notHelpful')}><ThumbsDown size={14} /></button>{canSpeak && <button onClick={() => speak(message.content)} aria-label={t('assistant.speak')}><Volume2 size={14} /></button>}</div>}</article>)}
        <div ref={endRef} />
      </div>
      <div className="assistant-tools"><button className="clear-chat" onClick={() => void clearHistory()}>{t('assistant.clear')}</button></div>
      <form className="assistant-compose" onSubmit={(event) => { event.preventDefault(); void send(draft) }}><input value={draft} maxLength={1000} placeholder={t('assistant.input')} onChange={(event) => setDraft(event.target.value)} /><button type="button" aria-label={t('common.voice')} onClick={listen} hidden={!Recognition}><Mic size={17} /></button><button type="submit" aria-label={t('common.send')} disabled={busy || !draft.trim()}><Send size={17} /></button></form>
    </section>}
  </>
}
