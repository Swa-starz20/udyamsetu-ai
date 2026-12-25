import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

const accessCode = () => process.env.UDYAM_BROWSER_CODE ?? ''
const password = () => process.env.UDYAM_BROWSER_PASSWORD ?? ''
const actor = () => 'browser-' + Math.random().toString(36).slice(2, 11)

async function navigate(page: Page, path: string) {
  await page.goto(path)
}
async function register(page: Page, name: string) {
  await navigate(page, '/')
  await page.getByRole('button', { name: 'Register with a demo code' }).click()
  await page.getByLabel('Pseudonymous username').fill(name)
  await page.getByLabel('Password', { exact: true }).fill(password())
  await page.getByLabel('Demo access code').fill(accessCode())
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Build a business')
}

test('manual founder, responsive finance, official scheme sources and local transaction flow', async ({ page }) => {
  await register(page, actor())
  await page.getByRole('link', { name: 'Create founder profile' }).click()
  await page.getByRole('button', { name: 'Enter details manually' }).click()
  for (const [label, value] of [
    ['State or broad region', 'Maharashtra'], ['Skills', 'Food preparation'], ['Experience', 'One year'],
    ['Business interests', 'Millet snacks'], ['Available resources', 'Shared kitchen'], ['Constraints', 'No fridge'],
    ['Starting capital (₹)', '14000'],
  ]) await page.getByLabel(label, { exact: true }).fill(value)
  await page.getByRole('button', { name: 'Confirm and save profile' }).click()
  await page.getByLabel('Start with your own venture name').fill('Synthetic millet co-op')
  await page.getByRole('button', { name: 'Create venture', exact: true }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Synthetic millet co-op')
  await navigate(page, '/finance')
  const realistic = page.getByRole('heading', { name: 'Realistic' }).locator('..')
  await realistic.getByLabel('Monthly units').fill('20')
  await realistic.getByLabel('Selling price (₹)').fill('100')
  await realistic.getByLabel('Cost per unit (₹)').fill('40')
  await realistic.getByLabel('Monthly fixed costs (₹)').fill('600')
  await page.getByRole('button', { name: 'Calculate and save' }).click()
  await expect(page.getByRole('heading', { name: 'Financial results' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Export CSV' })).toBeVisible()
  await navigate(page, '/finance')
  await expect(page.getByRole('heading', { name: 'Financial results' })).toBeVisible()
  const serious = (await new AxeBuilder({ page }).analyze()).violations.filter(item => ['serious', 'critical'].includes(item.impact ?? ''))
  expect(serious.map(item => item.id)).toEqual([])
  await navigate(page, '/schemes')
  await page.getByLabel('Search scheme names or topics').fill('uddyam Udyam')
  await page.getByRole('button', { name: 'Search', exact: true }).click()
  const udyam = page.getByRole('heading', { name: 'Udyam Registration', exact: true }).locator('..')
  await udyam.getByText('Evidence and application channel').click()
  await expect(udyam.getByRole('link', { name: /Official source/ })).toHaveAttribute('href', /udyamregistration\.gov\.in/)
  await navigate(page, '/roadmap')
  await page.getByLabel('Description', { exact: true }).fill('Synthetic test sale')
  await page.getByLabel('Amount (₹)', { exact: true }).fill('250')
  await page.getByRole('button', { name: 'Record activity' }).click()
  await expect(page.getByText('Synthetic test sale ·')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Export transactions' })).toBeVisible()
  await page.getByRole('combobox', { name: 'Language', exact: true }).selectOption('mr')
  await expect(page.locator('html')).toHaveAttribute('lang', 'mr')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('माझा ३० दिवसांचा मार्ग')
})

test('production PWA can reopen an explicitly saved snapshot offline', async ({ page, context }) => {
  await navigate(page, '/')
  await page.getByLabel('Pseudonymous username').fill(process.env.UDYAM_BROWSER_FIXTURE ?? '')
  await page.getByLabel('Password', { exact: true }).fill(password())
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('PWA test venture')
  await navigate(page, '/launch')
  await page.getByRole('button', { name: 'Save offline copy' }).click()
  await expect(page.getByRole('status')).toHaveText('Offline copy saved.')
  await page.waitForFunction(() => Boolean(navigator.serviceWorker.controller), null, { timeout: 15_000 })
  await context.setOffline(true)
  await page.reload()
  await expect(page.getByText('You are offline.')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Offline QA fixture plan' })).toBeVisible()
  await expect(page.getByText('Synthetic test document saved intentionally.')).toBeVisible()
  await page.getByRole('button', { name: 'Delete copy' }).click()
  await expect(page.getByText('No saved copies for this session.')).toBeVisible()
  await context.setOffline(false)
})
