import fs from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { loadEnvFile } from 'node:process'
import { chromium } from '@playwright/test'

const root = fileURLToPath(new URL('../../', import.meta.url))
loadEnvFile(path.join(root, '.env.live-eval'))
const origin = 'http://localhost:8080'
const account = { handle: process.env.LIVE_HANDLE, password: process.env.LIVE_PASSWORD }
const out = path.join(root, 'submission', 'screenshots')
const staging = path.join(root, '.venv', 'media', 'recording')
const video = process.argv.includes('--record')
const from = process.argv.find(arg => arg.startsWith('--from='))?.slice(7)
const clip = from ? 'walkthrough-' + from : 'walkthrough'
const browser = await chromium.launch({ channel: process.env.UDYAM_BROWSER_CHANNEL || 'chrome' })
await fs.mkdir(out, { recursive: true })
const viewport = { width: 1440, height: 900 }
const ctx = await browser.newContext({
  baseURL: origin, viewport,
  ...(video && { recordVideo: { dir: staging, size: viewport } }),
})
const signIn = await ctx.request.post('/api/v1/auth/login', { data: account, headers: { Origin: origin } })
if (!signIn.ok()) {
  await browser.close()
  throw Error('The synthetic recording account could not sign in')
}
const page = await ctx.newPage()
const chapters = [
  ['/', 'home', 'UdyamSetu AI · Local prototype', 'A synthetic millet-snack founder tests a venture in this local workspace.', 17],
  ['/business', 'founder', '1 · Founder Intelligence', 'The Marathi conversation extracted a structured profile. The founder confirmed it before saving and selected one of three ideas.', 25],
  ['/finance', 'finance', '2 · Business Digital Twin', 'The saved models compare three editable scenarios. Python Decimal calculates revenue, break-even and cash flow.', 31],
  ['/market', 'market', '3 · Market Reality Check', 'Gemini proposed a measurable validation experiment. The founder recorded a synthetic observation against it.', 26],
  ['/schemes', 'schemes', '4 · Government Scheme Navigator', 'Search joins keyword results with Gemini embeddings in pgvector. Evidence links and application status come from reviewed records.', 32],
  ['/launch', 'launch', '5 · Venture Launch Studio', 'This business plan is a live Gemini draft. Its financial figures come from the saved deterministic scenario.', 25],
  ['/roadmap', 'roadmap', '6 · Adaptive Execution Engine', 'The founder recorded a pilot sale and completed a task. The updated roadmap used this history and required confirmation.', 27],
  ['/offline', 'offline', 'Saved documents offline', 'An explicit snapshot can reopen without internet. New Gemini work requires a connection.', 20],
]
async function caption(title, body) {
  await page.evaluate(({ title, body }) => {
    document.getElementById('recording-caption')?.remove()
    const banner = document.createElement('aside')
    banner.id = 'recording-caption'
    banner.style.cssText = 'position:fixed;left:248px;right:28px;bottom:18px;z-index:100;background:#143c32;color:#fffdf6;border:2px solid #eacf8f;border-radius:12px;padding:12px 20px;font:19px Segoe UI,sans-serif;pointer-events:none'
    const heading = document.createElement('strong')
    heading.textContent = title
    const description = document.createElement('div')
    description.textContent = body
    banner.append(heading, description)
    document.body.append(banner)
  }, { title, body })
}
try {
  const start = from ? chapters.findIndex(([, key]) => key === from) : 0
  for (const [url, file, title, summary, seconds] of chapters.slice(start)) {
    if (!video && file === 'offline') continue
    await page.goto(url)
    await page.waitForSelector('.topbar select')
    await page.locator('main h1').waitFor()
    await page.waitForLoadState('networkidle')
    if (file === 'schemes') {
      await page.getByLabel('Search scheme names or topics').fill('Udyam')
      await page.getByRole('button', { name: 'Search', exact: true }).click()
      const scheme = page.getByRole('heading', { name: 'Udyam Registration', exact: true }).locator('..')
      await scheme.getByText('Evidence and application channel').click()
      await scheme.scrollIntoViewIfNeeded()
    }
    if (file === 'finance') await page.getByRole('heading', { name: 'Financial results' }).scrollIntoViewIfNeeded()
    if (file === 'market') await page.getByRole('heading', { name: 'Validation experiments' }).scrollIntoViewIfNeeded()
    if (file === 'roadmap' && video) await page.getByRole('button', { name: 'Save offline copy' }).click()
    if (file === 'launch') {
      const saved = page.getByLabel('Saved document')
      await saved.waitFor()
      const options = await saved.locator('option').allTextContents()
      const plan = options.at(-1)
      if (plan) await saved.selectOption({ label: plan })
      await page.getByRole('button', { name: 'Save offline copy' }).click()
    }
    if (file === 'offline') {
      await ctx.setOffline(true)
      await page.reload()
      await page.getByText('You are offline.').waitFor()
    }
    if (file !== 'offline') await page.screenshot({ path: path.join(out, file + '.png'), animations: 'disabled' })
    if (video) {
      await caption(title, summary)
      const pause = seconds * 1000
      await new Promise(resolve => setTimeout(resolve, Math.round(pause * .55)))
      await page.evaluate(() => window.scrollBy({ top: Math.min(390, document.body.scrollHeight - window.innerHeight), behavior: 'smooth' }))
      await new Promise(resolve => setTimeout(resolve, Math.round(pause * .45)))
    }
    console.log('Captured ' + file)
  }
} finally {
  const recording = page.video()
  await ctx.close()
  if (recording) await recording.saveAs(path.join(staging, clip + '.webm'))
  await browser.close()
}
