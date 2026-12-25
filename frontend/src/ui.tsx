import { useRef, useState, useContext, type ComponentProps, type ReactNode } from 'react'
import { Slot } from '@radix-ui/react-slot'
import { ArrowUpRight, CircleAlert, Mic, Square, Volume2 } from 'lucide-react'
import { ApiError } from './api'
import { Locale, locales, useText } from './i18n'

export function Button({ asChild = false, kind = 'primary', className = '', ...props }:
  ComponentProps<'button'> & { asChild?: boolean; kind?: 'primary' | 'quiet' | 'outline' }) {
  const Element = asChild ? Slot : 'button'
  return <Element className={`button ${kind} ${className}`} {...props} />
}

export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return <label className="field"><span>{label}</span>{children}{hint && <small>{hint}</small>}</label>
}

export function Heading({ title, subtitle, children }: { title: string; subtitle: string; children?: ReactNode }) {
  return <header className="page-title"><div><h1>{title}</h1><p>{subtitle}</p></div>{children}</header>
}

export function Card({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <section className={`card ${className}`}>{children}</section>
}

export function ErrorNote({ error }: { error: unknown }) {
  const text = useText()
  if (!error) return null
  const code = error instanceof ApiError ? error.code : ''
  const content: Record<string, string> = {
    ai_unavailable: text('Gemini is currently unavailable. Saved work and local tools are still available.', 'Gemini अभी उपलब्ध नहीं है। सहेजा गया काम और स्थानीय उपकरण उपलब्ध हैं।', 'Gemini सध्या उपलब्ध नाही. जतन केलेले काम आणि स्थानिक साधने उपलब्ध आहेत.'),
    ai_quota_reached: text('The AI usage limit was reached. Try again later.', 'AI उपयोग सीमा पूरी हो गई है। बाद में फिर प्रयास करें।', 'AI वापर मर्यादा पूर्ण झाली आहे. नंतर पुन्हा प्रयत्न करा.'),
    invalid_credentials: text('The username or password did not match.', 'उपयोगकर्ता नाम या पासवर्ड मेल नहीं खाता।', 'वापरकर्तानाव किंवा पासवर्ड जुळला नाही.'),
    registration_unavailable: text('Registration could not be completed. Check the access code and username.', 'पंजीकरण नहीं हो सका। प्रवेश कोड और उपयोगकर्ता नाम जाँचें।', 'नोंदणी पूर्ण झाली नाही. प्रवेश कोड आणि वापरकर्तानाव तपासा.'),
    invalid_input: text('Check the highlighted information and try again.', 'दी गई जानकारी जाँचकर फिर प्रयास करें।', 'दिलेली माहिती तपासून पुन्हा प्रयत्न करा.'),
    reformulate_synthetic_input: text('Use only synthetic business details. Remove personal information, links and credentials.', 'केवल काल्पनिक व्यावसायिक जानकारी दें। निजी जानकारी, लिंक और पासवर्ड हटाएँ।', 'फक्त काल्पनिक व्यावसायिक माहिती द्या. वैयक्तिक माहिती, दुवे आणि पासवर्ड काढा.'),
    evidence_unavailable: text('No reviewed evidence matched this search.', 'इस खोज से कोई समीक्षा किया गया प्रमाण नहीं मिला।', 'या शोधासाठी पडताळलेला पुरावा सापडला नाही.'),
  }
  return <div className="notice error" role="alert"><CircleAlert size={18} aria-hidden />
    <span>{content[code] ?? text('This request could not be completed. Try again.', 'अनुरोध पूरा नहीं हो सका। फिर प्रयास करें।', 'विनंती पूर्ण झाली नाही. पुन्हा प्रयत्न करा.')}
      {error instanceof ApiError && Boolean(error.issues.length) && <small>{error.issues.join(', ')}</small>}
    </span></div>
}

export function External({ href, children }: { href: string; children: ReactNode }) {
  return <a className="source-link" href={href} target="_blank" rel="noopener noreferrer">{children}<ArrowUpRight size={15} aria-hidden /></a>
}

type Recognition = {
  lang: string; interimResults: boolean; start(): void; stop(): void;
  onend: null | (() => void); onerror: null | (() => void);
  onresult: null | ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void)
}
type SpeechWindow = Window & { SpeechRecognition?: new () => Recognition; webkitSpeechRecognition?: new () => Recognition }

export function Voice({ onTranscript }: { onTranscript: (value: string) => void }) {
  const locale = useContext(Locale)
  const text = useText()
  const ref = useRef<Recognition | null>(null)
  const [listening, setListening] = useState(false)
  const [failed, setFailed] = useState(false)
  const win = window as SpeechWindow
  const RecognitionClass = win.SpeechRecognition || win.webkitSpeechRecognition
  if (!RecognitionClass || !window.isSecureContext) return <small className="muted">{text('Voice input is unavailable here. You can type your answer.', 'यहाँ आवाज़ से लिखना उपलब्ध नहीं है। आप टाइप कर सकते हैं।', 'येथे आवाजाद्वारे मजकूर उपलब्ध नाही. तुम्ही टाइप करू शकता.')}</small>
  function toggle() {
    if (listening) { ref.current?.stop(); return }
    if (!RecognitionClass) return
    const recognition = new RecognitionClass()
    ref.current = recognition
    recognition.lang = locales[locale]
    recognition.interimResults = false
    recognition.onresult = event => onTranscript(Array.from(event.results).map(result => result[0].transcript).join(' '))
    recognition.onend = () => setListening(false)
    recognition.onerror = () => { setFailed(true); setListening(false) }
    setFailed(false)
    try { recognition.start(); setListening(true) } catch { setFailed(true) }
  }
  return <div className="voice"><Button type="button" kind="outline" onClick={toggle} aria-pressed={listening}>
    {listening ? <Square size={16} aria-hidden /> : <Mic size={16} aria-hidden />}
    {listening ? text('Stop listening', 'सुनना रोकें', 'ऐकणे थांबवा') : text('Use microphone', 'माइक्रोफ़ोन इस्तेमाल करें', 'मायक्रोफोन वापरा')}
  </Button><small role="status">{failed ? text('Microphone unavailable. Please type.', 'माइक्रोफ़ोन उपलब्ध नहीं है। टाइप करें।', 'मायक्रोफोन उपलब्ध नाही. टाइप करा.') : text('Your browser may process speech online. Review the transcript before sending.', 'ब्राउज़र आवाज़ को ऑनलाइन संसाधित कर सकता है। भेजने से पहले पाठ जाँचें।', 'ब्राउझर आवाजावर ऑनलाइन प्रक्रिया करू शकतो. पाठवण्यापूर्वी मजकूर तपासा.')}</small></div>
}

export function Speak({ value }: { value: string }) {
  const locale = useContext(Locale)
  const text = useText()
  if (!('speechSynthesis' in window)) return null
  return <Button type="button" kind="quiet" onClick={() => {
    const message = new SpeechSynthesisUtterance(value)
    message.lang = locales[locale]
    window.speechSynthesis.cancel()
    window.speechSynthesis.speak(message)
  }}><Volume2 size={16} aria-hidden />{text('Read aloud', 'सुनें', 'ऐका')}</Button>
}
