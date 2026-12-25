import { createContext, useContext } from 'react'

export type Lang = 'en' | 'hi' | 'mr'
export const locales = { en: 'en-IN', hi: 'hi-IN', mr: 'mr-IN' }
export const Locale = createContext<Lang>('en')

export function useText() {
  const lang = useContext(Locale)
  return (en: string, hi: string, mr: string) => ({ en, hi, mr })[lang]
}

export function useMoney() {
  const lang = useContext(Locale)
  return (value: string | number) => new Intl.NumberFormat(locales[lang], {
    style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 2,
  }).format(value as number)
}
