import { useState, type FormEvent } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Download, Plus, Trash2 } from 'lucide-react'
import { request } from './api'
import { useMoney, useText } from './i18n'
import { cases, type Case, type CaseName, type Finance as FinanceResult, type FinanceInput, type Workspace } from './types'
import { Button, Card, ErrorNote, Field, Heading } from './ui'

const example = (units: number): Case => ({ units, price: '0', per_unit: '0', fixed: '0', origin: 'user_assumption' })

export function Finance({ workspace, refresh }: { workspace: Workspace; refresh: () => Promise<void> }) {
  const t = useText(), money = useMoney()
  const [data, setData] = useState<FinanceInput>(workspace.finance[0]?.inputs ?? {
    startup: [], capital: '0', financing: '0', monthly_debt_payment: '0', months: 3, origin: 'user_assumption',
    realistic: example(0), pessimistic: example(0), optimistic: example(0),
  })
  const [result, setResult] = useState<FinanceResult | undefined>(workspace.finance[0])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<unknown>()
  const [view, setView] = useState<CaseName>('realistic')
  const names = { pessimistic: t('Pessimistic', 'निराशावादी', 'प्रतिकूल'), realistic: t('Realistic', 'यथार्थवादी', 'वास्तववादी'),
    optimistic: t('Optimistic', 'आशावादी', 'अनुकूल') }
  const scenario = result?.results.scenarios[view]
  const label = t('Input provenance', 'जानकारी का स्रोत', 'गृहीतकाचा स्रोत')
  const origin = (value: string, change: (value: string) => void) => <Field label={label}>
    <select value={value} onChange={e => change(e.target.value)}>
      <option value="user_assumption">{t('Founder assumption', 'संस्थापक की मान्यता', 'संस्थापकाचे गृहीतक')}</option>
      <option value="ai_estimate">{t('AI estimate · needs review', 'AI अनुमान · समीक्षा आवश्यक', 'AI अंदाज · पडताळणी आवश्यक')}</option>
      <option value="actual">{t('Actual recorded figure', 'वास्तविक दर्ज आँकड़ा', 'प्रत्यक्ष नोंदलेला आकडा')}</option>
    </select></Field>
  function field(labelText: string, value: string | number, change: (value: string) => void, integer = false, min = 0) {
    return <Field label={labelText}><input type="number" min={min} step={integer ? '1' : '.01'} required value={value} onChange={e => change(e.target.value)} /></Field>
  }
  function run(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const save = (e.nativeEvent as SubmitEvent).submitter?.getAttribute('value') === 'save'
    const path = '/ventures/' + workspace.venture.id + '/finance'
    setBusy(true); setError(null)
    void request<FinanceResult>(path + '?save=' + save, 'POST', data).then(async value => {
      setResult(value); if (save) await refresh()
    }).catch(setError).finally(() => setBusy(false))
  }
  return <>
    <Heading title={t('Business Digital Twin', 'व्यवसाय डिजिटल ट्विन', 'व्यवसाय डिजिटल ट्विन')}
      subtitle={t('Compare cash flow and break-even for three scenarios.', 'तीन परिदृश्यों की नकदी और ब्रेक-ईवन की तुलना करें।', 'तीन परिस्थितींतील रोकड आणि ना-नफा ना-तोटा बिंदू तुलना करा.')} />
    <ErrorNote error={error} />
    <form className="stack" onSubmit={run}>
      <Card><h2>{t('Opening assumptions', 'प्रारंभिक मान्यताएँ', 'सुरुवातीची गृहीतके')}</h2>
        <div className="form-grid">
          {field(t('Available capital (₹)', 'उपलब्ध पूँजी (₹)', 'उपलब्ध भांडवल (₹)'), data.capital, capital => setData({ ...data, capital }))}
          {field(t('Financing received (₹)', 'मिला वित्तपोषण (₹)', 'मिळालेला निधी (₹)'), data.financing, financing => setData({ ...data, financing }))}
          {field(t('Monthly debt payment (₹)', 'मासिक ऋण भुगतान (₹)', 'मासिक कर्जफेड (₹)'), data.monthly_debt_payment, monthly_debt_payment => setData({ ...data, monthly_debt_payment }))}
          {field(t('Forecast months', 'पूर्वानुमान माह', 'अंदाजाचे महिने'), data.months, months => setData({ ...data, months: Number(months) }), true, 1)}
          {origin(data.origin, value => setData({ ...data, origin: value }))}
        </div>
        <h3>{t('Startup cost items', 'शुरुआती लागत मदें', 'सुरुवातीच्या खर्चाच्या बाबी')}</h3>
        {data.startup.map((item, i) => <div className="actions align-end" key={i}>
          <Field label={t('Item', 'मद', 'बाब')}><input required maxLength={80} value={item.label}
            onChange={e => setData({ ...data, startup: data.startup.map((row, j) => j === i ? { ...row, label: e.target.value } : row) })} /></Field>
          {field(t('Amount (₹)', 'राशि (₹)', 'रक्कम (₹)'), item.amount, amount => setData({
            ...data, startup: data.startup.map((row, j) => j === i ? { ...row, amount } : row),
          }))}
          <Button type="button" kind="quiet" onClick={() => setData({ ...data, startup: data.startup.filter((_, j) => j !== i) })}>
            <Trash2 size={16} aria-hidden />{t('Remove cost', 'लागत हटाएँ', 'खर्च काढा')}</Button>
        </div>)}
        <Button type="button" kind="outline" disabled={data.startup.length === 30}
          onClick={() => setData({ ...data, startup: [...data.startup, { label: '', amount: '0' }] })}>
          <Plus size={16} aria-hidden />{t('Add startup cost', 'शुरुआती लागत जोड़ें', 'सुरुवातीचा खर्च जोडा')}</Button>
      </Card>
      <div className="tiles">{cases.map(name => <Card key={name}><h2>{names[name]}</h2>
        {field(t('Monthly units', 'मासिक इकाइयाँ', 'मासिक युनिट्स'), data[name].units, value => setData({ ...data, [name]: { ...data[name], units: Number(value) } }), true)}
        {field(t('Selling price (₹)', 'बिक्री मूल्य (₹)', 'विक्री किंमत (₹)'), data[name].price, price => setData({ ...data, [name]: { ...data[name], price } }))}
        {field(t('Cost per unit (₹)', 'प्रति इकाई लागत (₹)', 'प्रति युनिट खर्च (₹)'), data[name].per_unit, per_unit => setData({ ...data, [name]: { ...data[name], per_unit } }))}
        {field(t('Monthly fixed costs (₹)', 'मासिक तय लागत (₹)', 'मासिक स्थिर खर्च (₹)'), data[name].fixed, fixed => setData({ ...data, [name]: { ...data[name], fixed } }))}
        {origin(data[name].origin, value => setData({ ...data, [name]: { ...data[name], origin: value } }))}
      </Card>)}</div>
      <div className="actions"><Button type="submit" disabled={busy}>{t('Calculate scenarios', 'परिदृश्य की गणना करें', 'परिस्थितींची गणना करा')}</Button>
        <Button type="submit" kind="outline" value="save" disabled={busy}>{t('Calculate and save', 'गणना करके सहेजें', 'गणना करून जतन करा')}</Button></div>
    </form>
    {result && scenario && <Card className="results"><div className="split">
      <h2>{t('Financial results', 'वित्तीय नतीजे', 'आर्थिक निकाल')}</h2>
      <Field label={t('Scenario', 'परिदृश्य', 'परिस्थिती')}><select value={view} onChange={e => setView(e.target.value as CaseName)}>
        {cases.map(name => <option key={name} value={name}>{names[name]}</option>)}</select></Field></div>
      <dl className="profile-grid">
        {[
          [t('Revenue', 'आय', 'महसूल'), money(scenario.revenue)],
          [t('Variable cost', 'परिवर्तनीय लागत', 'बदलता खर्च'), money(scenario.variable_cost)],
          [t('Contribution per unit', 'प्रति इकाई योगदान', 'प्रति युनिट योगदान'), money(scenario.contribution_per_unit)],
          [t('Operating profit', 'परिचालन लाभ', 'परिचालन नफा'), money(scenario.operating_profit)],
          [t('Break-even units', 'ब्रेक-ईवन इकाइयाँ', 'ना नफा ना तोटा युनिट्स'), scenario.break_even_units ?? t('Unavailable at this margin', 'इस मार्जिन पर संभव नहीं', 'या मार्जिनवर शक्य नाही')],
          [t('Closing cash', 'अंतिम नकदी', 'अखेरची रोकड'), money(scenario.closing_cash)],
          [t('Startup requirement', 'शुरुआती आवश्यकता', 'सुरुवातीची गरज'), money(result.results.startup_requirement)],
          [t('Unfunded startup costs', 'बाकी शुरुआती लागत', 'निधी नसलेला सुरुवातीचा खर्च'), money(result.results.unfunded_startup)],
        ].map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
      </dl>
      <h3>{t('Monthly closing cash (₹)', 'मासिक अंतिम नकदी (₹)', 'मासिक अखेरची रोकड (₹)')}</h3>
      <div className="chart"><ResponsiveContainer width="100%" height={210}><BarChart data={scenario.cash_forecast.map(row => ({ ...row, closing: Number(row.closing) }))}>
        <CartesianGrid strokeDasharray="4 4" vertical={false} /><XAxis dataKey="month" /><YAxis /><Tooltip formatter={amount => money(Number(amount))} />
        <Bar dataKey="closing" fill="#155c4a" radius={[5, 5, 0, 0]} />
      </BarChart></ResponsiveContainer></div>
      <details><summary>{t('Forecast values', 'पूर्वानुमान के आँकड़े', 'अंदाजाची मूल्ये')}</summary>
        <ul>{scenario.cash_forecast.map(row => <li key={row.month}>{row.month} · {money(row.closing)}</li>)}</ul>
      </details>
      {result.id && <Button asChild kind="outline"><a href={`/api/v1/ventures/${workspace.venture.id}/finance/${result.id}/export`}><Download size={16} aria-hidden />{t('Export CSV', 'CSV डाउनलोड करें', 'CSV डाउनलोड करा')}</a></Button>}
    </Card>}
  </>
}
