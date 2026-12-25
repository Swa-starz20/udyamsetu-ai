import { useContext, useState } from 'react'
import { Download, NotebookPen, Printer } from 'lucide-react'
import { request } from './api'
import { useAction, type ModuleProps } from './Discover'
import { Locale, useMoney, useText } from './i18n'
import { saveSnapshot } from './offline'
import type { Artifact, Flow, User } from './types'
import { Button, Card, ErrorNote, Field, Heading } from './ui'

export function Launch({ workspace, refresh, user }: ModuleProps & { user: User }) {
  const lang = useContext(Locale), t = useText(), money = useMoney()
  const path = '/ventures/' + workspace.venture.id
  const [kind, setKind] = useState('business_plan')
  const [selected, select] = useState(workspace.artifacts[0]?.id)
  const [draft, edit] = useState<string[] | null>(null)
  const [saved, setSaved] = useState(false)
  const { error, busy, action } = useAction()
  const artifact = workspace.artifacts.find(item => item.id === selected) ?? workspace.artifacts[0]
  const options = {
    business_plan: t('Business plan', 'व्यवसाय योजना', 'व्यवसाय योजना'), funding_proposal: t('Funding proposal', 'फंडिंग प्रस्ताव', 'निधी प्रस्ताव'),
    compliance: t('Compliance checklist', 'अनुपालन सूची', 'अनुपालन यादी'), product_description: t('Product description', 'उत्पाद विवरण', 'उत्पादन वर्णन'),
    catalog: t('Catalog', 'कैटलॉग', 'उत्पादन सूची'), promotion: t('Promotional text', 'प्रचार पाठ', 'प्रचार मजकूर'),
  }
  const projections: Record<string, string> = { revenue: t('Monthly revenue', 'मासिक आय', 'मासिक महसूल'),
    operating_profit: t('Monthly operating profit', 'मासिक परिचालन लाभ', 'मासिक परिचालन नफा'),
    closing_cash: t('Forecast closing cash', 'अनुमानित अंतिम नकदी', 'अंदाजित अखेरची रोकड') }
  const projectionText = artifact?.projection ? Object.entries(artifact.projection).map(([key, value]) => `${projections[key]}  ${money(value)}`) : []
  return <>
    <Heading title={t('Venture Launch Studio', 'व्यवसाय लॉन्च स्टूडियो', 'व्यवसाय लाँच स्टुडिओ')}
      subtitle={t('Build editable launch documents with your venture context.', 'व्यवसाय संदर्भ के साथ संपादन योग्य दस्तावेज़ बनाएँ।', 'व्यवसायाच्या संदर्भावर आधारित संपादनयोग्य कागदपत्रे तयार करा.')} />
    <ErrorNote error={error} />
    <Card><form className="actions align-end" onSubmit={e => { e.preventDefault(); void action(async () => {
      const result = await request<{ result: Artifact }>('/workflows', 'POST', {
        intent: 'artifact', language: lang, synthetic: true, venture_id: workspace.venture.id, artifact_kind: kind,
      })
      select(result.result.id); edit(null); setSaved(false); await refresh()
    }) }}>
      <Field label={t('Document type', 'दस्तावेज़ प्रकार', 'कागदपत्राचा प्रकार')}><select value={kind} onChange={e => setKind(e.target.value)}>
        {Object.entries(options).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></Field>
      <Button type="submit" disabled={busy}><NotebookPen size={16} aria-hidden />{t('Generate document', 'दस्तावेज़ तैयार करें', 'कागदपत्र तयार करा')}</Button>
    </form></Card>
    {artifact && <>
      <Card className="print-controls"><Field label={t('Saved document', 'सहेजा दस्तावेज़', 'जतन केलेले कागदपत्र')}><select
        value={artifact.id} onChange={e => { select(e.target.value); edit(null); setSaved(false) }}>
        {workspace.artifacts.map(item => <option value={item.id} key={item.id}>{item.title}</option>)}</select></Field></Card>
      <Card className="print-content">
        <h2>{artifact.title}</h2><p className="muted">{artifact.origin === 'founder_edited' ? t('Edited by founder', 'संस्थापक द्वारा संपादित', 'संस्थापकाने संपादित केलेले') : t('AI draft · review before using', 'AI मसौदा · उपयोग से पहले समीक्षा करें', 'AI मसुदा · वापरण्यापूर्वी तपासा')}</p>
        {draft ? <form className="stack" onSubmit={e => { e.preventDefault(); void action(async () => {
          await request(path + '/artifacts/' + artifact.id, 'PUT', { sections: draft }); edit(null); await refresh()
        }) }}>{draft.map((value, i) => <Field key={i} label={t('Section', 'खंड', 'विभाग') + ' ' + (i + 1)}>
          <textarea value={value} maxLength={1500} required rows={4} onChange={e => edit(draft.map((other, j) => i === j ? e.target.value : other))} />
        </Field>)}<div className="actions"><Button type="submit" disabled={busy}>{t('Save edits', 'बदलाव सहेजें', 'बदल जतन करा')}</Button>
          <Button type="button" kind="quiet" onClick={() => edit(null)}>{t('Cancel', 'रद्द करें', 'रद्द करा')}</Button></div></form>
          : artifact.sections.map((section, i) => <p className="preserve" key={i}>{section}</p>)}
        {projectionText.length > 0 && <div className="notice"><strong>{t('Saved financial scenario', 'सहेजा वित्तीय परिदृश्य', 'जतन केलेली आर्थिक परिस्थिती')}</strong>
          <ul>{projectionText.map(line => <li key={line}>{line}</li>)}</ul></div>}
      </Card>
      <div className="actions print-controls">
        <Button type="button" kind="outline" onClick={() => edit(artifact.sections)}>{t('Edit document', 'दस्तावेज़ संपादित करें', 'कागदपत्र संपादित करा')}</Button>
        <Button asChild kind="outline"><a href={`/api/v1${path}/artifacts/${artifact.id}/export`}><Download size={16} aria-hidden />{t('Download text', 'पाठ डाउनलोड करें', 'मजकूर डाउनलोड करा')}</a></Button>
        <Button type="button" kind="outline" onClick={() => window.print()}><Printer size={16} aria-hidden />{t('Print / save as PDF', 'प्रिंट / PDF सहेजें', 'छापा / PDF जतन करा')}</Button>
        <Button type="button" kind="quiet" onClick={() => void action(async () => {
          await saveSnapshot(user.id, 'artifact-' + artifact.id, artifact.title, [...artifact.sections, ...projectionText].join('\n\n')); setSaved(true)
        })}>{t('Save offline copy', 'ऑफ़लाइन प्रति सहेजें', 'ऑफलाइन प्रत जतन करा')}</Button>
        {saved && <span role="status">{t('Offline copy saved.', 'ऑफ़लाइन प्रति सहेजी गई।', 'ऑफलाइन प्रत जतन झाली.')}</span>}
      </div>
    </>}
  </>
}

export function Roadmap({ workspace, flows, refresh, user }: ModuleProps & { user: User }) {
  const t = useText(), money = useMoney(), language = useContext(Locale)
  const { error, busy, action } = useAction()
  const active = workspace.roadmaps[0]
  const pending = flows.find(item => item.workflow === 'adapt' && item.status === 'pending_confirmation' &&
    item.result?.previous_roadmap_id === active?.id)
  const path = '/ventures/' + workspace.venture.id
  const completed = active?.tasks.filter(task => task.completed).length ?? 0
  const [label, setLabel] = useState('')
  const [amount, setAmount] = useState('')
  const [kind, setKind] = useState('sale')
  const [saved, setSaved] = useState(false)
  return <>
    <Heading title={t('My 30-day roadmap', 'मेरी 30-दिन की योजना', 'माझा ३० दिवसांचा मार्ग')}
      subtitle={t('Complete tasks, record business activity and adapt your plan.', 'काम पूरे करें, गतिविधि दर्ज करें और योजना बदलें।', 'कामे पूर्ण करा, व्यावसायिक घडामोडी नोंदवा आणि योजना बदला.')} />
    <ErrorNote error={error} />
    <Card><div className="split"><div><h2>{t('Launch progress', 'लॉन्च प्रगति', 'लाँचची प्रगती')}</h2>
      {active && <><label className="progress-label" htmlFor="launch-progress">{completed} / {active.tasks.length} {t('tasks complete', 'काम पूरे', 'कामे पूर्ण')}</label>
        <progress id="launch-progress" value={completed} max={active.tasks.length} /></>}</div>
      <Button disabled={busy || Boolean(pending)} onClick={() => void action(async () => {
        await request<Flow>('/workflows', 'POST', { intent: active ? 'adapt' : 'roadmap', language,
          venture_id: workspace.venture.id, synthetic: true }); await refresh()
      })}>{active ? t('Propose changes', 'बदलाव सुझाएँ', 'बदल सुचवा') : t('Generate roadmap', 'योजना तैयार करें', 'योजना तयार करा')}</Button></div>
      {active && <><p>{active.change_summary}</p><Button kind="outline" disabled={busy} onClick={() => void action(async () => {
        await saveSnapshot(user.id, 'roadmap-' + active.id, workspace.venture.name + ' · ' + t('Roadmap', 'योजना', 'मार्ग'),
          active.tasks.map(task => `${task.day} · ${task.completed ? '✓ ' : ''}${task.title}\n${task.action}`).join('\n\n')); setSaved(true)
      })}>{t('Save offline copy', 'ऑफ़लाइन प्रति सहेजें', 'ऑफलाइन प्रत जतन करा')}</Button>
        {saved && <p role="status">{t('Offline copy saved.', 'ऑफ़लाइन प्रति सहेजी गई।', 'ऑफलाइन प्रत जतन झाली.')}</p>}</>}
    </Card>
    {pending && <Card><h2>{t('Review proposed changes', 'प्रस्तावित बदलावों की समीक्षा', 'सुचवलेले बदल तपासा')}</h2>
      <p>{pending.result.change_summary}</p><ul>{pending.result.tasks?.map((task, i) => <li key={i}>{task.day} · {task.title}</li>)}</ul>
      <div className="actions">{[true, false].map(approved => <Button key={String(approved)} kind={approved ? 'primary' : 'outline'} disabled={busy}
        onClick={() => void action(async () => { await request('/workflows/' + pending.id + '/confirmation', 'POST', { approved }); await refresh() })}>
        {approved ? t('Confirm replacement', 'बदलाव की पुष्टि करें', 'बदलाची पुष्टी करा') : t('Keep current plan', 'मौजूदा योजना रखें', 'सध्याची योजना ठेवा')}</Button>)}</div>
    </Card>}
    <div className="two-col">
      <section className="stack"><h2>{t('Launch tasks', 'लॉन्च कार्य', 'लाँचची कामे')}</h2>
        {active?.tasks.map(task => <Card key={task.id} className="task">
          <div className="actions"><span className="pill">{t('Day', 'दिन', 'दिवस')} {task.day}</span>
            {task.milestone && <span className="pill warning">{t('Milestone', 'मील का पत्थर', 'महत्त्वाचा टप्पा')}</span>}</div>
          <h3>{task.title}</h3><p>{task.action}</p>
          <label className="check"><input type="checkbox" checked={task.completed} disabled={busy}
            onChange={e => { const checked = e.target.checked; void action(async () => {
              await request(path + '/roadmaps/' + active.id + '/tasks/' + task.id, 'PATCH', { completed: checked }); await refresh()
            }) }} />{t('Mark complete', 'पूर्ण करें', 'पूर्ण म्हणून चिन्हांकित करा')}</label>
        </Card>)}
        {workspace.roadmaps.length > 1 && <Card><details><summary>{t('Roadmap history', 'योजना इतिहास', 'योजनेचा इतिहास')}</summary>
          {workspace.roadmaps.slice(1).map(item => <section key={item.id}><h3>{new Date(item.created_at).toLocaleDateString()}</h3><p>{item.change_summary}</p>
            <ul>{item.tasks.map(task => <li key={task.id}>{task.completed && '✓ '}{task.title}</li>)}</ul></section>)}
        </details></Card>}
      </section>
      <section className="stack"><h2>{t('Actual business activity', 'वास्तविक व्यवसाय गतिविधि', 'प्रत्यक्ष व्यावसायिक घडामोडी')}</h2>
        <Card><dl className="profile-grid">
          <div><dt>{t('Sales', 'बिक्री', 'विक्री')}</dt><dd>{money(workspace.totals.sales)}</dd></div>
          <div><dt>{t('Expenses', 'खर्च', 'खर्च')}</dt><dd>{money(workspace.totals.expenses)}</dd></div>
        </dl><form className="stack" onSubmit={e => { e.preventDefault(); void action(async () => {
          await request(path + '/transactions', 'POST', { kind, amount, label }); setAmount(''); setLabel(''); await refresh()
        }) }}>
          <Field label={t('Activity type', 'गतिविधि प्रकार', 'घडामोडीचा प्रकार')}><select value={kind} onChange={e => setKind(e.target.value)}>
            <option value="sale">{t('Sale', 'बिक्री', 'विक्री')}</option><option value="expense">{t('Expense', 'खर्च', 'खर्च')}</option>
          </select></Field>
          <Field label={t('Description', 'विवरण', 'वर्णन')}><input value={label} onChange={e => setLabel(e.target.value)} required maxLength={160} /></Field>
          <Field label={t('Amount (₹)', 'राशि (₹)', 'रक्कम (₹)')}><input type="number" min=".01" step=".01" value={amount} onChange={e => setAmount(e.target.value)} required /></Field>
          <Button disabled={busy} type="submit">{t('Record activity', 'गतिविधि दर्ज करें', 'घडामोड नोंदवा')}</Button>
        </form></Card>
        {workspace.transactions.length > 0 && <Card>
          <ul>{workspace.transactions.map(row => <li key={row.id}>{row.label} · {row.kind === 'sale' ? '+' : '−'}{money(row.amount)}</li>)}</ul>
          <Button asChild kind="outline"><a href={`/api/v1${path}/transactions/export`}><Download size={16} aria-hidden />{t('Export transactions', 'लेनदेन निर्यात करें', 'व्यवहार निर्यात करा')}</a></Button>
        </Card>}
      </section>
    </div>
  </>
}
