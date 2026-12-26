import { useContext, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Search, ShieldCheck } from 'lucide-react'
import { request } from './api'
import { Locale, useText } from './i18n'
import type { Assessment, Flow, Scheme, Workspace } from './types'
import { Button, Card, ErrorNote, External, Field, Heading } from './ui'

export type ModuleProps = { workspace: Workspace; flows: Flow[]; refresh: () => Promise<void> }

export function useAction() {
  const [error, setError] = useState<unknown>()
  const [busy, setBusy] = useState(false)
  async function action(run: () => Promise<void>) {
    setError(null); setBusy(true)
    try { await run() } catch (err) { setError(err) } finally { setBusy(false) }
  }
  return { error, busy, action }
}

export function Market({ workspace, flows, refresh }: ModuleProps) {
  const t = useText()
  const language = useContext(Locale)
  const { error, busy, action } = useAction()
  const latest = workspace.experiments[0]
  const result = flows.find(flow => flow.workflow === 'market' && flow.result?.experiments?.some?.((one: { id: string }) => one.id === latest?.id))?.result
  const [observation, record] = useState('')
  const [experiment, setExperiment] = useState('')
  const [criterion, setCriterion] = useState('')
  const path = '/ventures/' + workspace.venture.id
  const categories = [
    [t('Customer segments', 'ग्राहक समूह', 'ग्राहक गट'), result?.customers],
    [t('Customer needs', 'ग्राहक की ज़रूरतें', 'ग्राहकांच्या गरजा'), result?.customer_needs],
    [t('Pricing assumptions', 'मूल्य मान्यताएँ', 'किंमतीची गृहीतके'), result?.pricing_assumptions],
    [t('Distribution assumptions', 'वितरण मान्यताएँ', 'वितरणाची गृहीतके'), result?.distribution_assumptions],
    [t('Operational risks', 'संचालन जोखिम', 'कामकाजातील जोखीम'), result?.risks],
    [t('Competition questions', 'प्रतिस्पर्धा के प्रश्न', 'स्पर्धेविषयी प्रश्न'), result?.competitive_questions],
  ] as const
  return <>
    <Heading title={t('Market Reality Check', 'बाज़ार की वास्तविकता जाँच', 'बाजार वास्तव तपासणी')}
      subtitle={t('Turn assumptions about customers into experiments you can run.', 'ग्राहक मान्यताओं को ऐसे प्रयोगों में बदलें जिन्हें आप चला सकें।', 'ग्राहकांविषयीच्या गृहीतकांचे प्रत्यक्ष प्रयोगांत रूपांतर करा.')}
      ><Button disabled={busy} onClick={() => void action(async () => {
        await request('/workflows', 'POST', { intent: 'market', venture_id: workspace.venture.id, language, synthetic: true })
        await refresh()
      })}>{t('Generate validation plan', 'सत्यापन योजना तैयार करें', 'पडताळणी योजना तयार करा')}</Button></Heading>
    <ErrorNote error={error} />
    <div className="notice">{t('AI hypotheses require testing. Founder observations are recorded separately. Independent market evidence is currently unknown.', 'AI परिकल्पनाओं की जाँच करें। संस्थापक के अवलोकन अलग दर्ज होते हैं। स्वतंत्र बाज़ार प्रमाण अभी अज्ञात है।', 'AI गृहीतके तपासणे आवश्यक आहे. संस्थापकाची निरीक्षणे स्वतंत्र नोंदवली जातात. स्वतंत्र बाजार पुरावा अद्याप अज्ञात आहे.')}</div>
    {result && <div className="tiles">{categories.map(([label, values]) => <Card key={label}>
      <h2>{label}</h2><ul>{values?.map((value, i) => <li key={i}>{value}</li>)}</ul>
    </Card>)}</div>}
    <div className="two-col">
      <section className="stack"><h2>{t('Validation experiments', 'सत्यापन प्रयोग', 'पडताळणी प्रयोग')}</h2>
        {workspace.experiments.length === 0 && <Card><p>{t('Generate a plan to see experiments for this venture.', 'इस व्यवसाय के प्रयोग देखने के लिए योजना तैयार करें।', 'या व्यवसायाचे प्रयोग पाहण्यासाठी योजना तयार करा.')}</p></Card>}
        {workspace.experiments.map(item => <Card key={item.id}>
          <span className="pill">{t('AI hypothesis', 'AI परिकल्पना', 'AI गृहीतक')}</span><h3>{item.hypothesis}</h3><p>{item.experiment}</p>
          <dl><dt>{t('Success criterion', 'सफलता का मापदंड', 'यशाचे निकष')}</dt><dd>{item.success_criterion}</dd>
            <dt>{t('Resources and duration', 'संसाधन और अवधि', 'साधने आणि कालावधी')}</dt><dd>{item.resources} · {item.days} {t('days', 'दिन', 'दिवस')}</dd>
            <dt>{t('Expected learning', 'अपेक्षित सीख', 'अपेक्षित शिकवण')}</dt><dd>{item.expected_learning}</dd></dl>
          <Button kind="quiet" onClick={() => setExperiment(item.id)}>{t('Select for observation', 'अवलोकन के लिए चुनें', 'निरीक्षणासाठी निवडा')}</Button>
        </Card>)}
      </section>
      <section className="stack"><h2>{t('Founder observations', 'संस्थापक के अवलोकन', 'संस्थापकाची निरीक्षणे')}</h2><Card>
        <form className="stack" onSubmit={e => { e.preventDefault(); void action(async () => {
          await request(path + '/observations', 'POST', { result: observation, experiment_id: experiment || null,
            reached_criterion: criterion === '' ? null : criterion === 'yes', synthetic: true })
          record(''); await refresh()
        }) }}>
          <Field label={t('Linked experiment', 'संबंधित प्रयोग', 'जोडलेला प्रयोग')}><select value={experiment} onChange={e => setExperiment(e.target.value)}>
            <option value="">{t('General observation', 'सामान्य अवलोकन', 'सामान्य निरीक्षण')}</option>
            {workspace.experiments.map(item => <option key={item.id} value={item.id}>{item.hypothesis}</option>)}
          </select></Field>
          <Field label={t('Experiment result or observation', 'प्रयोग का परिणाम या अवलोकन', 'प्रयोगाचा निकाल किंवा निरीक्षण')}><textarea
            value={observation} onChange={e => record(e.target.value)} maxLength={1500} required rows={4} /></Field>
          <Field label={t('Success criterion met?', 'सफलता मापदंड पूरा?', 'यशाचा निकष पूर्ण?')}><select value={criterion} onChange={e => setCriterion(e.target.value)}>
            <option value="">{t('Unknown', 'अज्ञात', 'अज्ञात')}</option><option value="yes">{t('Yes', 'हाँ', 'होय')}</option>
            <option value="no">{t('No', 'नहीं', 'नाही')}</option></select></Field>
          <Button type="submit" disabled={busy}>{t('Save observation', 'अवलोकन सहेजें', 'निरीक्षण जतन करा')}</Button>
        </form>
      </Card>{workspace.observations.map(item => <Card key={item.id}><p>{item.result}</p><small>{new Date(item.created_at).toLocaleDateString()}</small></Card>)}</section>
    </div>
  </>
}

export function Schemes({ workspace, refresh }: { workspace: Workspace; refresh: () => Promise<void> }) {
  const t = useText()
  const lang = useContext(Locale)
  const [input, setInput] = useState('')
  const [query, runQuery] = useState('')
  const [state, setState] = useState('')
  const [category, setCategory] = useState('')
  const [status, setStatus] = useState('')
  const result = useQuery({
    queryKey: ['schemes', query, state, category, status],
    queryFn: () => request<{ results: Scheme[]; mode: string }>('/schemes?' + new URLSearchParams({
      q: query, ...(state && { geography: state }), ...(category && { category }), ...(status && { availability: status }),
    })), retry: false,
  })
  return <>
    <Heading title={t('Government Scheme Navigator', 'सरकारी योजना खोज', 'शासकीय योजना शोध')}
      subtitle={t('Explore reviewed programmes and check the conditions relevant to your venture.', 'समीक्षा किए गए कार्यक्रम देखें और अपने व्यवसाय के लिए शर्तें जाँचें।', 'पडताळलेल्या योजना शोधा आणि तुमच्या व्यवसायासाठी अटी तपासा.')} />
    <Card><form className="scheme-search" onSubmit={e => { e.preventDefault(); runQuery(input.trim()) }}>
      <Field label={t('Search scheme names or topics', 'योजना नाम या विषय खोजें', 'योजना नाव किंवा विषय शोधा')}><input value={input} onChange={e => setInput(e.target.value)} maxLength={180} /></Field>
      <Button type="submit"><Search size={17} aria-hidden />{t('Search', 'खोजें', 'शोधा')}</Button>
    </form>
    <div className="form-grid">
      <Field label={t('Geography', 'क्षेत्र', 'प्रदेश')}><select value={state} onChange={e => setState(e.target.value)}>
        <option value="">{t('All regions', 'सभी क्षेत्र', 'सर्व प्रदेश')}</option><option value="India">{t('National', 'राष्ट्रीय', 'राष्ट्रीय')}</option><option value="Maharashtra">Maharashtra</option>
      </select></Field>
      <Field label={t('Category', 'श्रेणी', 'प्रकार')}><select value={category} onChange={e => setCategory(e.target.value)}>
        <option value="">{t('All categories', 'सभी श्रेणियाँ', 'सर्व प्रकार')}</option>
        {Object.entries({ credit: t('Credit', 'ऋण', 'कर्ज'), training: t('Training', 'प्रशिक्षण', 'प्रशिक्षण'),
          market: t('Market access', 'बाज़ार पहुँच', 'बाजार प्रवेश'), livelihood: t('Livelihoods', 'आजीविका', 'उपजीविका'),
          registration: t('Registration', 'पंजीकरण', 'नोंदणी'), incubation: t('Incubation', 'इनक्यूबेशन', 'उष्मायन'),
        }).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></Field>
      <Field label={t('Application availability', 'आवेदन उपलब्धता', 'अर्ज उपलब्धता')}><select value={status} onChange={e => setStatus(e.target.value)}>
        <option value="">{t('All statuses', 'सभी स्थितियाँ', 'सर्व स्थिती')}</option>
        {['ONGOING_CHANNEL', 'CLOSED', 'UNKNOWN'].map(key => <option key={key} value={key}>{statusText(t, key)}</option>)}
      </select></Field>
    </div></Card>
    <ErrorNote error={result.error} />
    {result.isFetching && <p role="status">{t('Searching reviewed evidence…', 'समीक्षा किए गए प्रमाण खोज रहे हैं…', 'पडताळलेले पुरावे शोधत आहे…')}</p>}
    {result.data && <p className="muted" role="status">{result.data.results.length} {t('results', 'परिणाम', 'निकाल')} · {
      result.data.mode === 'hybrid' ? t('Keyword + semantic retrieval', 'शब्द + अर्थ खोज', 'शब्द + अर्थ शोध') :
        result.data.mode === 'lexical_only' ? t('Keyword retrieval', 'शब्द खोज', 'शब्द शोध') : t('Reviewed directory', 'समीक्षा की गई सूची', 'पडताळलेली सूची')
    }</p>}
    <div className="two-col">{result.data?.results.map(item => <SchemeCard key={item.id} item={item} lang={lang}
      ventureId={workspace.venture.id} assessment={workspace.assessments.find(a => a.scheme_id === item.id)} refresh={refresh} />)}</div>
  </>
}

function statusText(t: ReturnType<typeof useText>, status: string) {
  const statuses: Record<string, string> = {
    CLOSED: t('Application closed', 'आवेदन बंद', 'अर्ज बंद'),
    OPEN: t('Application open', 'आवेदन चालू', 'अर्ज सुरू'),
    ONGOING_CHANNEL: t('Ongoing channel', 'स्थायी माध्यम', 'नियमित मार्ग'),
    UNKNOWN: t('Availability unconfirmed', 'उपलब्धता अपुष्ट', 'उपलब्धता अपुष्ट'),
    MAINTENANCE: t('Maintenance', 'रखरखाव', 'देखभाल'),
    NOT_APPLICABLE: t('No application', 'आवेदन लागू नहीं', 'अर्ज लागू नाही'),
    application_unavailable: t('Application unavailable', 'आवेदन उपलब्ध नहीं', 'अर्ज उपलब्ध नाही'),
    potentially_eligible: t('Potentially eligible', 'संभावित रूप से पात्र', 'संभाव्यतः पात्र'),
    more_information_required: t('More information required', 'अधिक जानकारी आवश्यक', 'अधिक माहिती आवश्यक'),
    does_not_meet_verified_conditions: t('Verified requirements not met', 'सत्यापित शर्तें पूरी नहीं हैं', 'पडताळलेल्या अटी पूर्ण नाहीत'),
    manual_verification_required: t('Manual verification required', 'स्वयं सत्यापन आवश्यक', 'स्वतः पडताळणी आवश्यक'),
    PASS: t('Pass', 'पूरी', 'पूर्ण'), FAIL: t('Fail', 'अधूरी', 'अपूर्ण'),
  }
  return statuses[status] ?? status
}

function SchemeCard({ item, lang, ventureId, assessment, refresh }: {
  item: Scheme; lang: 'en' | 'hi' | 'mr'; ventureId: string; assessment?: Assessment; refresh: () => Promise<void>;
}) {
  const t = useText()
  const [values, setValues] = useState<Record<string, string>>({})
  const { error, busy, action } = useAction()
  const fields = [...new Set(item.rules.map(rule => rule.field))]
  const channelVerified = item.application_url && ['OPEN', 'ONGOING_CHANNEL'].includes(item.availability)
  return <Card className="scheme-card">
    <div className="actions"><span className={`pill ${item.availability === 'CLOSED' ? 'warning' : ''}`}>
      <ShieldCheck size={14} aria-hidden />{statusText(t, item.availability)}</span><small className="muted">{item.geography}</small></div>
    <h2>{lang === 'en' ? item.name : item.aliases[lang][0]}</h2>
    <p className="muted">{item.authority}</p><p>{item.benefit}</p>
    <details><summary>{t('Evidence and application channel', 'प्रमाण और आवेदन माध्यम', 'पुरावे आणि अर्ज मार्ग')}</summary>
      <p>{item.procedure}</p>
      <p>{t('Last reviewed', 'अंतिम समीक्षा', 'शेवटची पडताळणी')} {item.verified_on} · {item.operational}</p>
      {item.documents.length > 0 && <ul>{item.documents.map(doc => <li key={doc}>{doc}</li>)}</ul>}
      {item.documents.length === 0 && <p>{t('Document requirements have not been verified. Check the official source.', 'दस्तावेज़ों की सूची सत्यापित नहीं है। आधिकारिक स्रोत देखें।', 'कागदपत्रांची यादी पडताळलेली नाही. अधिकृत स्रोत पाहा.')}</p>}
      {item.evidence.map(evidence => <div className="evidence" key={evidence.id}>
        <p>{evidence.summary}</p><External href={evidence.url}>{t('Official source', 'आधिकारिक स्रोत', 'अधिकृत स्रोत')} · {evidence.id}</External>
      </div>)}
      {channelVerified && item.application_url
        ? <External href={item.application_url}>{t('Official channel', 'आधिकारिक माध्यम', 'अधिकृत मार्ग')}</External>
        : <p>{t('No verified application link is available here.', 'यहाँ सत्यापित आवेदन लिंक उपलब्ध नहीं है।', 'येथे पडताळलेला अर्ज दुवा उपलब्ध नाही.')}</p>}
    </details>
    <details><summary>{t('Check known conditions', 'ज्ञात शर्तें जाँचें', 'ज्ञात अटी तपासा')}</summary>
      <form className="stack" onSubmit={e => { e.preventDefault(); void action(async () => {
        const data = Object.fromEntries(Object.entries(values).filter(([, value]) => value !== '').map(([key, value]) =>
          [key, value === 'yes' ? true : value === 'no' ? false : key === 'years_incorporated' ? Number(value) : value]))
        await request(`/ventures/${ventureId}/schemes/${item.id}/assess`, 'POST', data); await refresh()
      }) }}>
        {fields.map(field => <Field key={field} label={item.rules.find(rule => rule.field === field)?.explanation ?? field}>
          {['state', 'setting'].includes(field) ? <select value={values[field] ?? ''} onChange={e => setValues({ ...values, [field]: e.target.value })}>
            <option value="">{t('Unknown', 'अज्ञात', 'अज्ञात')}</option>
            {(field === 'state' ? ['Maharashtra', 'Other'] : ['rural', 'urban', 'semi_urban']).map(choice => <option key={choice}>{choice}</option>)}
          </select> : field === 'years_incorporated' ? <input type="number" min="0" max="100" value={values[field] ?? ''}
            onChange={e => setValues({ ...values, [field]: e.target.value })} /> :
            <select value={values[field] ?? ''} onChange={e => setValues({ ...values, [field]: e.target.value })}>
              <option value="">{t('Unknown', 'अज्ञात', 'अज्ञात')}</option><option value="yes">{t('Yes', 'हाँ', 'होय')}</option>
              <option value="no">{t('No', 'नहीं', 'नाही')}</option>
            </select>}
        </Field>)}
        <Button type="submit" disabled={busy} kind="outline">{t('Save eligibility check', 'पात्रता जाँच सहेजें', 'पात्रता तपासणी जतन करा')}</Button>
      </form><ErrorNote error={error} />
      {assessment && <div className="notice"><strong>{statusText(t, assessment.status)}</strong>
        <ul>{assessment.conditions.map(rule => <li key={rule.field}>{statusText(t, rule.outcome)} · {rule.explanation} · {rule.evidence_id}</li>)}</ul>
      </div>}
    </details>
  </Card>
}
