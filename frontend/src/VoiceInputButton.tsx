import { Mic } from 'lucide-react'
import { useTranslation } from 'react-i18next'

type SpeechResult = { results: ArrayLike<ArrayLike<{ transcript: string }>> }
type SpeechRecognizer = { lang: string; onresult: ((event: SpeechResult) => void) | null; onerror: (() => void) | null; start: () => void }
type SpeechWindow = Window & { SpeechRecognition?: new () => SpeechRecognizer; webkitSpeechRecognition?: new () => SpeechRecognizer }

export default function VoiceInputButton({ language, onTranscript }: { language: string; onTranscript: (value: string) => void }) {
  const { t } = useTranslation()
  const Recognition = (window as SpeechWindow).SpeechRecognition ?? (window as SpeechWindow).webkitSpeechRecognition
  if (!Recognition) return null
  const listen = () => {
    const recognition = new Recognition()
    recognition.lang = language === 'kn' ? 'kn-IN' : language === 'hi' ? 'hi-IN' : 'en-IN'
    recognition.onresult = (event) => onTranscript(event.results[0]?.[0]?.transcript ?? '')
    recognition.onerror = () => undefined
    recognition.start()
  }
  return <button className="voice-button" type="button" onClick={listen} aria-label={t('common.voice')} title={t('common.voice')}><Mic size={16} /></button>
}
