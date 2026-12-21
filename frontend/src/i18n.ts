import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

type LocaleFile = { reviewed: boolean; translation: Record<string, unknown> }
const localeFiles = import.meta.glob<LocaleFile>('./locales/*.json', { eager: true, import: 'default' })
const resources = Object.fromEntries(Object.entries(localeFiles).map(([path, value]) => {
  const code = path.split('/').at(-1)?.replace('.json', '') ?? 'en'
  return [code, { translation: value.translation }]
}))
export const availableLanguages = Object.keys(resources)
const saved = localStorage.getItem('bussathi-language')
const savedCode = saved === 'English' ? 'en' : saved === 'ಕನ್ನಡ' ? 'kn' : saved === 'हिन्दी' ? 'hi' : saved
const deviceCode = navigator.language.toLowerCase().startsWith('kn') ? 'kn' : navigator.language.toLowerCase().startsWith('hi') ? 'hi' : 'en'
const supported = Object.keys(resources)
const initialLanguage = savedCode && supported.includes(savedCode) ? savedCode : supported.includes(deviceCode) ? deviceCode : 'en'

void i18n.use(initReactI18next).init({
  resources,
  lng: initialLanguage,
  fallbackLng: 'en',
  supportedLngs: supported,
  interpolation: { escapeValue: false, prefix: '{', suffix: '}' },
  returnNull: false,
})

export default i18n
