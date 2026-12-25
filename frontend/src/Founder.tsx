import { useContext, useState, type FormEvent } from 'react'
import { ArrowRight, Compass, Sprout } from 'lucide-react'
import { request } from './api'
import { Locale, useText } from './i18n'
import type { Flow, Profile, Venture } from './types'
import { Button, Card, ErrorNote, Field, Heading, Speak, Voice } from './ui'

const blank: Profile = { language: 'en', region: '', setting: 'rural', skills: '', experience: '',
  capital: '', interests: '', resources: '', weekly_hours: 10, constraints: '' }

export function Founder({ profile, flows, onChange, onVenture }: {
  profile?: Profile; flows: Flow[]; onChange: () => Promise<void>; onVenture: (venture: Venture) => void;
}) {
  const lang = useContext(Locale)
  const t = useText()
  const waiting = flows.find(f => f.workflow === 'onboarding' && ['pending_confirmation', 'follow_up'].includes(f.status))
  const [conversation, setConversation] = useState<Flow | undefined>(waiting)
  const [opportunities, setOpportunities] = useState<Flow | undefined>(flows.find(f => f.workflow === 'opportunities' && f.status === 'complete'))
  const [message, setMessage] = useState('')
  const [name, setName] = useState('')
  const [manual, setManual] = useState(false)
  const [data, setData] = useState<Profile>(profile ?? { ...blank, language: lang })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<unknown>(null)
  const confirmed = Boolean(profile)
  const proposal = conversation?.status === 'pending_confirmation' ? conversation.result?.profile : undefined

  async function action(fn: () => Promise<void>) {
    setError(null); setBusy(true)
    try { await fn(); await onChange() } catch (err) { setError(err) } finally { setBusy(false) }
  }
  const fields = [
    ['region', t('State or broad region', 'राज्य या व्यापक क्षेत्र', 'राज्य किंवा व्यापक प्रदेश')],
    ['skills', t('Skills', 'कौशल', 'कौशल्ये')], ['experience', t('Experience', 'अनुभव', 'अनुभव')],
    ['interests', t('Business interests', 'व्यावसायिक रुचि', 'व्यवसायाची आवड')],
    ['resources', t('Available resources', 'उपलब्ध संसाधन', 'उपलब्ध साधने')],
    ['constraints', t('Constraints', 'सीमाएँ', 'मर्यादा')],
  ] as const

  function submitConversation(e: FormEvent) {
    e.preventDefault()
    void action(async () => {
      const response = await request<Flow>('/workflows', 'POST', {
        intent: 'onboarding', language: lang, question: message, synthetic: true,
        previous_thread: conversation?.status === 'follow_up' ? conversation.id : undefined,
      })
      setConversation(response); setMessage('')
    })
  }

  return <>
    <Heading title={t('Founder profile', 'संस्थापक प्रोफ़ाइल', 'संस्थापक प्रोफाइल')}
      subtitle={t('Start with the skills, time and resources you have today.', 'अपने मौजूदा कौशल, समय और संसाधनों से शुरुआत करें।', 'आज उपलब्ध असलेल्या कौशल्य, वेळ आणि साधनांपासून सुरुवात करा.')} />
    <ErrorNote error={error} />
    {!confirmed && !manual && <Card>
      <h2>{t('Tell us about your business idea', 'अपने व्यावसायिक विचार के बारे में बताएँ', 'तुमच्या व्यवसाय कल्पनेविषयी सांगा')}</h2>
      <p>{t('Share a synthetic founder’s state, skills, experience, capital, interests, resources, weekly time and constraints.', 'काल्पनिक संस्थापक का राज्य, कौशल, अनुभव, पूँजी, रुचि, संसाधन, साप्ताहिक समय और सीमाएँ बताएँ।', 'काल्पनिक संस्थापकाचे राज्य, कौशल्य, अनुभव, भांडवल, आवड, साधने, साप्ताहिक वेळ आणि मर्यादा सांगा.')}</p>
      {conversation?.status === 'follow_up' && conversation.result?.question && <div className="notice">{conversation.result.question}<Speak value={conversation.result.question} /></div>}
      {proposal ? <div className="stack">
        <h3>{t('Review the extracted profile', 'प्राप्त प्रोफ़ाइल की समीक्षा करें', 'सुचवलेली प्रोफाइल तपासा')}</h3>
        <dl className="profile-grid">{fields.map(([key, label]) => <div key={key}><dt>{label}</dt><dd>{proposal[key]}</dd></div>)}
          <div><dt>{t('Starting capital', 'प्रारंभिक पूँजी', 'सुरुवातीचे भांडवल')}</dt><dd>₹{proposal.capital}</dd></div>
          <div><dt>{t('Weekly hours', 'साप्ताहिक घंटे', 'साप्ताहिक तास')}</dt><dd>{proposal.weekly_hours}</dd></div>
          <div><dt>{t('Area type', 'क्षेत्र का प्रकार', 'भागाचा प्रकार')}</dt><dd>{proposal.setting}</dd></div>
        </dl>
        <div className="actions"><Button disabled={busy} onClick={() => void action(async () => {
          await request('/workflows/' + conversation!.id + '/confirmation', 'POST', { approved: true })
          setConversation(undefined)
        })}>{t('Confirm and save profile', 'प्रोफ़ाइल की पुष्टि करके सहेजें', 'प्रोफाइलची पुष्टी करून जतन करा')}</Button>
          <Button kind="outline" disabled={busy} onClick={() => void action(async () => {
            await request('/workflows/' + conversation!.id + '/confirmation', 'POST', { approved: false })
            setConversation(undefined); setData(proposal); setManual(true)
          })}>{t('Edit details', 'जानकारी बदलें', 'माहिती बदला')}</Button></div>
      </div> : <form className="stack" onSubmit={submitConversation}>
        <Field label={t('Synthetic founder description', 'काल्पनिक संस्थापक का विवरण', 'काल्पनिक संस्थापकाची माहिती')}>
          <textarea value={message} onChange={e => setMessage(e.target.value)} required maxLength={1500} rows={5} />
        </Field>
        <Voice onTranscript={setMessage} />
        <div className="actions"><Button type="submit" disabled={busy}>{t('Continue with Gemini', 'Gemini के साथ आगे बढ़ें', 'Gemini सोबत पुढे जा')}</Button>
          <Button type="button" kind="quiet" disabled={busy} onClick={() => setManual(true)}>{t('Enter details manually', 'जानकारी स्वयं भरें', 'माहिती स्वतः भरा')}</Button></div>
      </form>}
    </Card>}
    {manual && <Card><form onSubmit={e => { e.preventDefault(); void action(async () => {
      await request('/founder', 'PUT', { profile: { ...data, language: lang }, confirmed: true })
      setManual(false)
    }) }} className="stack">
      <div className="form-grid">{fields.map(([key, label]) => <Field label={label} key={key}>
        <input value={data[key]} required maxLength={160} onChange={e => setData({ ...data, [key]: e.target.value })} />
      </Field>)}
        <Field label={t('Starting capital (₹)', 'प्रारंभिक पूँजी (₹)', 'सुरुवातीचे भांडवल (₹)')}>
          <input type="number" min="0" step=".01" required value={data.capital} onChange={e => setData({ ...data, capital: e.target.value })} />
        </Field>
        <Field label={t('Weekly hours', 'साप्ताहिक घंटे', 'साप्ताहिक तास')}>
          <input type="number" min="1" max="100" required value={data.weekly_hours} onChange={e => setData({ ...data, weekly_hours: Number(e.target.value) })} />
        </Field>
        <Field label={t('Area type', 'क्षेत्र का प्रकार', 'भागाचा प्रकार')}><select value={data.setting} onChange={e => setData({ ...data, setting: e.target.value })}>
          <option value="rural">{t('Rural', 'ग्रामीण', 'ग्रामीण')}</option><option value="urban">{t('Urban', 'शहरी', 'शहरी')}</option>
          <option value="semi_urban">{t('Semi-urban', 'अर्धशहरी', 'निमशहरी')}</option></select>
        </Field>
      </div><div className="actions"><Button type="submit" disabled={busy}>{t('Confirm and save profile', 'प्रोफ़ाइल की पुष्टि करके सहेजें', 'प्रोफाइलची पुष्टी करून जतन करा')}</Button>
        {confirmed && <Button type="button" kind="quiet" onClick={() => setManual(false)}>{t('Cancel', 'रद्द करें', 'रद्द करा')}</Button>}</div>
    </form></Card>}
    {confirmed && !manual && <>
      <Card><div className="split"><div><span className="pill"><Sprout size={14} aria-hidden />{t('Confirmed profile', 'पुष्टि की गई प्रोफ़ाइल', 'पुष्टी झालेली प्रोफाइल')}</span>
        <h2>{profile?.interests}</h2><p>{profile?.region} · {profile?.skills}</p></div>
        <Button kind="outline" onClick={() => { setData(profile!); setManual(true) }}>{t('Edit profile', 'प्रोफ़ाइल बदलें', 'प्रोफाइल बदला')}</Button></div>
      </Card>
      <Card><div className="split"><div><h2>{t('Explore business opportunities', 'व्यावसायिक अवसर तलाशें', 'व्यवसाय संधी शोधा')}</h2>
        <p>{t('Compare three ideas tailored to your confirmed profile.', 'अपनी पुष्टि की गई प्रोफ़ाइल के अनुरूप तीन विचारों की तुलना करें।', 'तुमच्या पुष्टी केलेल्या प्रोफाइलनुसार तीन कल्पनांची तुलना करा.')}</p></div>
        <Button disabled={busy} onClick={() => void action(async () => setOpportunities(await request<Flow>('/workflows', 'POST', {
          intent: 'opportunities', language: lang, synthetic: true,
        })))}><Compass size={17} aria-hidden />{t('Generate ideas', 'विचार तैयार करें', 'कल्पना तयार करा')}</Button></div>
      </Card>
      {opportunities?.result?.items && <div className="tiles">{opportunities.result.items.map((item, index) => <Card key={item.name}>
        <h3>{item.name}</h3><p>{item.fit}</p>
        <details><summary>{t('Assumptions, resources and risks', 'मान्यताएँ, संसाधन और जोखिम', 'गृहीतके, साधने आणि जोखीम')}</summary>
          <ul>{[...item.assumptions, ...item.resources, ...item.risks].map((value, i) => <li key={i}>{value}</li>)}</ul></details>
        <p><strong>{t('Validate next', 'अगली जाँच', 'पुढील पडताळणी')}</strong> {item.next_step}</p>
        <Button disabled={busy} onClick={() => void action(async () => onVenture(await request<Venture>('/ventures', 'POST', {
          opportunity_thread: opportunities.id, opportunity_index: index,
        })))}>{t('Create venture', 'व्यवसाय बनाएँ', 'व्यवसाय तयार करा')}<ArrowRight size={16} aria-hidden /></Button>
      </Card>)}</div>}
      <Card><form className="actions align-end" onSubmit={e => { e.preventDefault(); void action(async () => {
        const venture = await request<Venture>('/ventures', 'POST', { name }); setName(''); onVenture(venture)
      }) }}>
        <Field label={t('Start with your own venture name', 'अपने व्यवसाय के नाम से शुरू करें', 'तुमच्या व्यवसायाच्या नावाने सुरुवात करा')}>
          <input required minLength={2} maxLength={120} value={name} onChange={e => setName(e.target.value)} />
        </Field><Button kind="outline" type="submit" disabled={busy}>{t('Create venture', 'व्यवसाय बनाएँ', 'व्यवसाय तयार करा')}</Button>
      </form></Card>
    </>}
    {busy && <p role="status">{t('Working on your request…', 'आपके अनुरोध पर काम हो रहा है…', 'तुमच्या विनंतीवर काम सुरू आहे…')}</p>}
  </>
}
