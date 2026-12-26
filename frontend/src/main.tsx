import { useContext, useEffect, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider, useQuery, useQueryClient } from '@tanstack/react-query'
import { BrowserRouter, Link, NavLink, Route, Routes, useNavigate } from 'react-router-dom'
import { ArrowRight, BarChart3, BookOpen, BriefcaseBusiness, ClipboardCheck, Compass, DownloadCloud, House,
  Languages, LogOut, Menu, MessageCircle, MoveUpRight, Sprout, X } from 'lucide-react'
import { ApiError, request } from './api'
import { Market, Schemes, useAction } from './Discover'
import { Founder } from './Founder'
import { Finance } from './Finance'
import { Launch, Roadmap } from './Launch'
import { Locale, type Lang, useText } from './i18n'
import { activeOwner, removeSnapshot, setOwner, snapshots, type Snapshot } from './offline'
import type { Flow, Profile, User, Venture, Workspace } from './types'
import { Button, Card, ErrorNote, Field, Heading, Speak, Voice } from './ui'
import './styles.css'

const queries = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: 20_000 } } })

function Language({ value, onChange }: { value: Lang; onChange: (lang: Lang) => void }) {
  const t = useText()
  return <label className="language"><Languages size={17} aria-hidden />
    <span className="sr-only">{t('Language', 'भाषा', 'भाषा')}</span>
    <select value={value} onChange={e => onChange(e.target.value as Lang)}>
      <option value="en">English</option><option value="hi">हिन्दी</option><option value="mr">मराठी</option>
    </select>
  </label>
}

function Brand() {
  return <Link className="brand" to="/"><span className="brand-mark"><Sprout size={24} strokeWidth={2} aria-hidden /></span>
    <span>UdyamSetu <em>AI</em></span></Link>
}

function Login({ onLogin }: { onLogin: (user: User) => void }) {
  const t = useText()
  const [register, setRegister] = useState(false)
  const [handle, setHandle] = useState('')
  const [password, setPassword] = useState('')
  const [code, setCode] = useState('')
  const [accepted, setAccepted] = useState(false)
  const { error, busy, action } = useAction()

  function submit(event: FormEvent) {
    event.preventDefault()
    void action(async () => {
      setOwner(null)
      const user = await request<User>('/auth/' + (register ? 'register' : 'login'), 'POST', {
        handle, password, ...(register && { access_code: code, adult: accepted, synthetic: accepted }),
      })
      onLogin(user)
    })
  }
  return <main id="main" className="access">
    <section className="access-message"><span className="access-emblem"><Sprout size={41} aria-hidden /></span>
      <h1>{t('Turn a business idea into a plan you can test', 'व्यावसायिक विचार को ऐसी योजना में बदलें जिसे आप परख सकें', 'व्यवसाय कल्पनेला पडताळता येईल अशा योजनेत बदला')}</h1>
      <p>{t('Plan your finances, find reviewed government programmes and track your first 30 days.', 'वित्तीय योजना बनाएँ, समीक्षा किए गए सरकारी कार्यक्रम खोजें और पहले 30 दिनों की प्रगति देखें।', 'आर्थिक नियोजन करा, पडताळलेल्या शासकीय योजना शोधा आणि पहिल्या ३० दिवसांची प्रगती नोंदवा.')}</p>
    </section>
    <Card className="access-form"><h2>{register ? t('Create a demo account', 'डेमो खाता बनाएँ', 'डेमो खाते तयार करा') : t('Sign in', 'साइन इन करें', 'साइन इन करा')}</h2>
      <ErrorNote error={error} />
      <form className="stack" onSubmit={submit}>
        <Field label={t('Pseudonymous username', 'छद्म उपयोगकर्ता नाम', 'टोपण वापरकर्तानाव')}><input autoComplete="username" required
          minLength={3} maxLength={32} pattern={'[a-z0-9][a-z0-9_\\-]+'} value={handle} onChange={e => setHandle(e.target.value)} /></Field>
        <Field label={t('Password', 'पासवर्ड', 'पासवर्ड')}><input type="password" required minLength={12} maxLength={128}
          autoComplete={register ? 'new-password' : 'current-password'} value={password} onChange={e => setPassword(e.target.value)} /></Field>
        {register && <>
          <Field label={t('Demo access code', 'डेमो प्रवेश कोड', 'डेमो प्रवेश कोड')}><input type="password" autoComplete="off" required
            maxLength={128} value={code} onChange={e => setCode(e.target.value)} /></Field>
          <label className="check"><input type="checkbox" required checked={accepted} onChange={e => setAccepted(e.target.checked)} />
            {t('I am 18 or older and will use only synthetic, non-confidential business details.', 'मेरी उम्र 18 वर्ष या अधिक है और मैं केवल काल्पनिक, गैर-गोपनीय व्यावसायिक जानकारी इस्तेमाल करूँगा।', 'मी १८ वर्षे किंवा त्याहून मोठा आहे आणि फक्त काल्पनिक, गोपनीय नसलेली व्यावसायिक माहिती वापरेन.')}</label>
        </>}
        <Button type="submit" disabled={busy}>{register ? t('Create account', 'खाता बनाएँ', 'खाते तयार करा') : t('Sign in', 'साइन इन करें', 'साइन इन करा')}<ArrowRight size={17} aria-hidden /></Button>
      </form>
      <Button type="button" kind="quiet" onClick={() => setRegister(!register)}>
        {register ? t('Back to sign in', 'साइन इन पर लौटें', 'साइन इनकडे परत जा') : t('Register with a demo code', 'डेमो कोड से पंजीकरण करें', 'डेमो कोडने नोंदणी करा')}
      </Button>
      <p className="muted">{t('Gemini Free tier may process synthetic inputs externally and use them to improve its services.', 'Gemini Free tier काल्पनिक जानकारी बाहर संसाधित कर सकता है और अपनी सेवाएँ सुधारने के लिए उसका उपयोग कर सकता है।', 'Gemini Free tier काल्पनिक माहिती बाहेर प्रक्रिया करू शकतो व सेवांच्या सुधारणेसाठी वापरू शकतो.')}</p>
    </Card>
  </main>
}

function SavedCopies({ owner, offline }: { owner: string | null; offline: boolean }) {
  const t = useText()
  const { error, busy, action } = useAction()
  const [listed, list] = useState<Snapshot[]>([])
  useEffect(() => {
    let active = true
    if (!owner) { list([]); return }
    snapshots(owner).then(items => { if (active) list(items) }).catch(() => { if (active) list([]) })
    return () => { active = false }
  }, [owner])
  return <div className="stack offline-page"><Heading title={t('Saved offline copies', 'सहेजी ऑफ़लाइन प्रतियाँ', 'जतन केलेल्या ऑफलाइन प्रती')}
    subtitle={t('Read documents saved on this browser. Return online to make changes or use Gemini.', 'इस ब्राउज़र में सहेजे दस्तावेज़ पढ़ें। बदलाव या Gemini के लिए ऑनलाइन जाएँ।', 'या ब्राउझरमध्ये जतन केलेली कागदपत्रे वाचा. बदल किंवा Gemini साठी ऑनलाइन व्हा.')} />
    <ErrorNote error={error} />
    <div className="notice">{t('Copies stay on this browser. Delete them before sharing this device.', 'प्रतियाँ इस ब्राउज़र पर रहती हैं। साझा डिवाइस पर उन्हें हटा दें।', 'प्रती या ब्राउझरमध्ये राहतात. उपकरण इतरांना देण्यापूर्वी त्या हटवा.')}</div>
    {listed.length === 0 && <Card><p>{t('No saved copies for this session.', 'इस सत्र के लिए कोई सहेजी प्रति नहीं है।', 'या सत्रासाठी जतन केलेली प्रत नाही.')}</p></Card>}
    {owner && listed.map(item => <Card key={item.id}><h2>{item.title}</h2><time dateTime={item.savedAt}>{new Date(item.savedAt).toLocaleString()}</time>
      <p className="preserve">{item.text}</p><Button kind="outline" disabled={busy} onClick={() => void action(async () => {
        await removeSnapshot(owner, item.id); list(await snapshots(owner))
      })}>{t('Delete copy', 'प्रति हटाएँ', 'प्रत हटवा')}</Button></Card>)}
    {!offline && listed.length > 0 && <Button kind="quiet" disabled={busy} onClick={() => void action(async () => {
      if (owner) { await Promise.all(listed.map(item => removeSnapshot(owner, item.id))); list([]) }
    })}>{t('Delete all my offline copies', 'मेरी सभी ऑफ़लाइन प्रतियाँ हटाएँ', 'माझ्या सर्व ऑफलाइन प्रती हटवा')}</Button>}
  </div>
}

function Home({ profile, venture }: { profile?: Profile; venture?: Venture }) {
  const t = useText()
  const modules = [
    ['/finance', BarChart3, t('Finance', 'वित्त', 'अर्थकारण'), t('Compare your costs, revenue and cash flow.', 'लागत, आय और नकदी की तुलना करें।', 'खर्च, महसूल आणि रोकड तुलना करा.')],
    ['/market', ClipboardCheck, t('Market Check', 'बाज़ार जाँच', 'बाजार तपासणी'), t('Test what customers will pay for.', 'परखें कि ग्राहक किसके लिए भुगतान करेंगे।', 'ग्राहक कशासाठी पैसे देतील ते तपासा.')],
    ['/schemes', Compass, t('Schemes', 'योजनाएँ', 'योजना'), t('Find reviewed support and eligibility criteria.', 'समीक्षा किया गया समर्थन और पात्रता शर्तें खोजें।', 'पडताळलेले सहाय्य आणि पात्रता अटी शोधा.')],
    ['/launch', BookOpen, t('Launch Studio', 'लॉन्च स्टूडियो', 'लाँच स्टुडिओ'), t('Draft business plans and launch documents.', 'व्यवसाय योजना और लॉन्च दस्तावेज़ तैयार करें।', 'व्यवसाय योजना आणि लाँचची कागदपत्रे तयार करा.')],
    ['/roadmap', ClipboardCheck, t('My Roadmap', 'मेरी योजना', 'माझी योजना'), t('Track tasks and actual business activity.', 'कार्य और वास्तविक व्यावसायिक गतिविधि दर्ज करें।', 'कामे आणि प्रत्यक्ष व्यावसायिक घडामोडी नोंदवा.')],
  ] as const
  return <><section className="hero"><div className="hero-content">
    <p className="hero-label">{t('Your founder workspace', 'आपका संस्थापक कार्यक्षेत्र', 'तुमचे संस्थापक कार्यक्षेत्र')}</p>
    <h1>{venture?.name ?? t('Build a business from where you are', 'जहाँ हैं, वहीं से व्यवसाय शुरू करें', 'जिथे आहात तिथून व्यवसाय सुरू करा')}</h1>
    <p>{venture?.context.next_step ?? t('Start with a founder profile, choose a venture, and work through your first launch decisions.', 'प्रोफ़ाइल बनाएँ, व्यवसाय चुनें और लॉन्च के शुरुआती फैसले लें।', 'प्रोफाइल तयार करा, व्यवसाय निवडा आणि लाँचचे पहिले निर्णय घ्या.')}</p>
    <Button asChild><Link to={venture ? '/roadmap' : '/business'}>{venture ? t('Open roadmap', 'योजना खोलें', 'योजना उघडा') :
      profile ? t('Choose a venture', 'व्यवसाय चुनें', 'व्यवसाय निवडा') : t('Create founder profile', 'संस्थापक प्रोफ़ाइल बनाएँ', 'संस्थापक प्रोफाइल तयार करा')}<ArrowRight size={18} aria-hidden /></Link></Button>
  </div><div className="hero-mark" aria-hidden="true"><Sprout size={150} strokeWidth={0.75} /></div></section>
  <div className="tiles home-tiles">{modules.map(([path, Icon, title, detail]) => <Link to={path} key={path} className="home-tile">
    <Icon className="tile-icon" size={24} aria-hidden /><MoveUpRight className="tile-arrow" size={17} aria-hidden />
    <h2>{title}</h2><p>{detail}</p>
  </Link>)}</div></>
}

function Assistant({ venture }: { venture: Venture }) {
  const lang = useContext(Locale), t = useText()
  const [open, setOpen] = useState(false)
  const [question, ask] = useState('')
  const [answer, setAnswer] = useState('')
  const { error, busy, action } = useAction()
  return <aside className="assistant" aria-label={t('Venture assistant', 'व्यवसाय सहायक', 'व्यवसाय सहाय्यक')}>
    {open && <Card className="assistant-panel">
      <div className="split"><h2>{t('Ask about your venture', 'अपने व्यवसाय के बारे में पूछें', 'तुमच्या व्यवसायाविषयी विचारा')}</h2>
        <Button kind="quiet" type="button" aria-label={t('Close assistant', 'सहायक बंद करें', 'सहाय्यक बंद करा')} onClick={() => setOpen(false)}><X size={16} aria-hidden /></Button></div>
      <ErrorNote error={error} />
      {answer && <div className="notice"><p>{answer}</p><Speak value={answer} /></div>}
      <form className="stack" onSubmit={e => { e.preventDefault(); void action(async () => {
        const flow = await request<Flow>('/workflows', 'POST', { intent: 'assistant', venture_id: venture.id, language: lang, synthetic: true, question })
        setAnswer(flow.result.answer ?? ''); ask('')
      }) }}>
        <Field label={t('Your question', 'आपका प्रश्न', 'तुमचा प्रश्न')}><textarea required value={question} onChange={e => ask(e.target.value)} maxLength={1500} rows={3} /></Field>
        <Voice onTranscript={ask} /><Button type="submit" disabled={busy}>{t('Send synthetic question', 'काल्पनिक प्रश्न भेजें', 'काल्पनिक प्रश्न पाठवा')}</Button>
      </form>
    </Card>}
    <Button aria-expanded={open} onClick={() => setOpen(!open)}><MessageCircle size={18} aria-hidden />{t('Venture assistant', 'व्यवसाय सहायक', 'व्यवसाय सहाय्यक')}</Button>
  </aside>
}

function WorkspaceShell({ user, onLogout, languages }: { user: User; onLogout: () => void; languages: React.ReactNode }) {
  const t = useText()
  const client = useQueryClient()
  const navigate = useNavigate()
  const [chosen, choose] = useState<string>()
  const [menu, setMenu] = useState(false)
  const profile = useQuery({ queryKey: ['profile', user.id], queryFn: () => request<{ attributes: Profile } | null>('/founder') })
  const ventures = useQuery({ queryKey: ['ventures', user.id], queryFn: () => request<Venture[]>('/ventures') })
  const flows = useQuery({ queryKey: ['flows', user.id], queryFn: () => request<Flow[]>('/workflows') })
  const venture = ventures.data?.find(item => item.id === chosen) ?? ventures.data?.[0]
  const workspace = useQuery({ queryKey: ['workspace', user.id, venture?.id], queryFn: () => request<Workspace>(
    '/ventures/' + venture?.id + '/workspace'), enabled: Boolean(venture?.id) })
  const action = useAction()
  const routes = [
    ['/', House, t('Home', 'होम', 'मुख्यपृष्ठ')],
    ['/business', BriefcaseBusiness, t('My Business', 'मेरा व्यवसाय', 'माझा व्यवसाय')],
    ['/finance', BarChart3, t('Finance', 'वित्त', 'अर्थकारण')],
    ['/market', ClipboardCheck, t('Market Check', 'बाज़ार जाँच', 'बाजार तपासणी')],
    ['/schemes', Compass, t('Schemes', 'योजनाएँ', 'योजना')],
    ['/launch', BookOpen, t('Launch Studio', 'लॉन्च स्टूडियो', 'लाँच स्टुडिओ')],
    ['/roadmap', ClipboardCheck, t('My Roadmap', 'मेरी योजना', 'माझी योजना')],
    ['/offline', DownloadCloud, t('Offline copies', 'ऑफ़लाइन प्रतियाँ', 'ऑफलाइन प्रती')],
  ] as const
  async function refresh() {
    await Promise.all([profile.refetch(), ventures.refetch(), flows.refetch(), client.invalidateQueries({ queryKey: ['workspace', user.id] })])
  }
  function module(render: (model: Workspace) => React.ReactNode) {
    if (workspace.data) return <div className="stack" key={workspace.data.venture.id}>{render(workspace.data)}</div>
    if (ventures.isPending || workspace.isFetching) return <p role="status">{t('Loading venture…', 'व्यवसाय लोड हो रहा है…', 'व्यवसाय लोड होत आहे…')}</p>
    return <Card><h1>{t('Choose a venture first', 'पहले व्यवसाय चुनें', 'आधी व्यवसाय निवडा')}</h1>
      <Button asChild><Link to="/business">{t('Open My Business', 'मेरा व्यवसाय खोलें', 'माझा व्यवसाय उघडा')}</Link></Button></Card>
  }
  return <div className="shell">
    <a href="#main" className="skip">{t('Skip to main content', 'मुख्य सामग्री पर जाएँ', 'मुख्य मजकुराकडे जा')}</a>
    <aside className={`sidebar ${menu ? 'visible' : ''}`} aria-label={t('Workspace sidebar', 'कार्यस्थान का पार्श्व भाग', 'कार्यक्षेत्राची बाजूपट्टी')}><Brand />
      <nav aria-label={t('Workspace navigation', 'कार्यक्षेत्र नेविगेशन', 'कार्यक्षेत्र मार्गदर्शन')}>
        {routes.map(([to, Icon, title]) => <NavLink key={to} end={to === '/'} to={to} onClick={() => setMenu(false)}>
          <Icon size={19} aria-hidden />{title}</NavLink>)}
      </nav>
      <div className="account"><span>{user.handle}</span><Button kind="quiet" disabled={action.busy} onClick={() => void action.action(async () => {
        await request('/auth/logout', 'POST'); onLogout(); navigate('/')
      })}><LogOut size={17} aria-hidden />{t('Sign out', 'साइन आउट करें', 'साइन आउट करा')}</Button></div>
    </aside>
    <div className="shell-body">
      <header className="topbar"><Button className="mobile-menu" kind="quiet" aria-expanded={menu}
        aria-label={t('Toggle navigation', 'नेविगेशन टॉगल करें', 'मार्गदर्शन उघडा किंवा बंद करा')} onClick={() => setMenu(!menu)}>
        {menu ? <X size={21} aria-hidden /> : <Menu size={21} aria-hidden />}
      </Button>
      <div className="venture-picker">{venture ? <label><span className="sr-only">{t('Current venture', 'वर्तमान व्यवसाय', 'सध्याचा व्यवसाय')}</span>
        <select value={venture.id} onChange={e => choose(e.target.value)}>
          {ventures.data?.map(item => <option value={item.id} key={item.id}>{item.name}</option>)}
        </select></label> : <span>{t('Founder workspace', 'संस्थापक कार्यक्षेत्र', 'संस्थापक कार्यक्षेत्र')}</span>}</div>{languages}</header>
      <main className="main stack" id="main">
        <ErrorNote error={action.error || profile.error || ventures.error || workspace.error} />
        <Routes>
          <Route path="/" element={<Home profile={profile.data?.attributes} venture={venture} />} />
          <Route path="/business" element={<Founder profile={profile.data?.attributes} flows={flows.data ?? []} onChange={refresh} onVenture={item => { choose(item.id); navigate('/') }} />} />
          <Route path="/finance" element={module(model => <Finance workspace={model} refresh={refresh} />)} />
          <Route path="/market" element={module(model => <Market workspace={model} flows={flows.data ?? []} refresh={refresh} />)} />
          <Route path="/schemes" element={module(model => <Schemes workspace={model} refresh={refresh} />)} />
          <Route path="/launch" element={module(model => <Launch workspace={model} flows={flows.data ?? []} refresh={refresh} user={user} />)} />
          <Route path="/roadmap" element={module(model => <Roadmap workspace={model} flows={flows.data ?? []} refresh={refresh} user={user} />)} />
          <Route path="/offline" element={<SavedCopies owner={user.id} offline={false} />} />
          <Route path="*" element={<Card><h1>{t('Page not found', 'पृष्ठ नहीं मिला', 'पृष्ठ सापडले नाही')}</h1><Link to="/">{t('Return home', 'होम पर जाएँ', 'मुख्यपृष्ठावर जा')}</Link></Card>} />
        </Routes>
      </main>
    </div>{venture && <Assistant key={venture.id} venture={venture} />}
  </div>
}

function Application() {
  const [lang, setLang] = useState<Lang>(() => {
    const value = localStorage.getItem('udyam-language')
    return value === 'hi' || value === 'mr' ? value : 'en'
  })
  useEffect(() => { document.documentElement.lang = lang; localStorage.setItem('udyam-language', lang) }, [lang])
  return <Locale.Provider value={lang}><Session languages={<Language value={lang} onChange={setLang} />} /></Locale.Provider>
}

function Session({ languages }: { languages: React.ReactNode }) {
  const t = useText()
  const [online, setOnline] = useState(navigator.onLine)
  const [owner, updateOwner] = useState(activeOwner)
  const client = useQueryClient()
  const me = useQuery({ queryKey: ['me'], queryFn: () => request<User>('/auth/me'), enabled: online })
  useEffect(() => {
    const status = () => { setOnline(navigator.onLine); updateOwner(activeOwner()) }
    window.addEventListener('online', status); window.addEventListener('offline', status)
    window.addEventListener('storage', status)
    return () => {
      window.removeEventListener('online', status); window.removeEventListener('offline', status)
      window.removeEventListener('storage', status)
    }
  }, [])
  useEffect(() => {
    if (me.data) { setOwner(me.data.id); updateOwner(me.data.id) }
    else if (me.error instanceof ApiError && me.error.status === 401) { setOwner(null); updateOwner(null) }
  }, [me.data, me.error])
  if (online && me.data && owner === me.data.id) return <WorkspaceShell user={me.data} languages={languages} onLogout={() => {
    setOwner(null); updateOwner(null); client.clear()
  }} key={me.data.id} />
  return <><header className="public-bar"><Brand />{languages}</header>
    {!online ? <main id="main" className="main"><div className="notice">{t('You are offline.', 'आप ऑफ़लाइन हैं।', 'तुम्ही ऑफलाइन आहात.')}</div>
      <SavedCopies owner={owner} offline /></main>
      : me.isPending || me.data ? <main className="main"><p role="status">{t('Checking your session…', 'सत्र की जाँच हो रही है…', 'सत्र तपासत आहे…')}</p></main>
        : <Login onLogin={user => { client.clear(); setOwner(user.id); updateOwner(user.id); client.setQueryData(['me'], user) }} />}
  </>
}

createRoot(document.getElementById('root')!).render(<QueryClientProvider client={queries}>
  <BrowserRouter><Application /></BrowserRouter>
</QueryClientProvider>)

if (import.meta.env.PROD && 'serviceWorker' in navigator && window.isSecureContext) {
  void navigator.serviceWorker.register('/sw.js').catch(() => undefined)
}
