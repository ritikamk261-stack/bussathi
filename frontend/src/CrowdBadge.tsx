import { useTranslation } from 'react-i18next'

type Crowd = { crowd_level?: string; crowd_confidence?: number; crowd_source?: string; show_crowd?: boolean; crowd_explanation?: string }

export default function CrowdBadge({ crowd }: { crowd?: Crowd }) {
  const { t } = useTranslation()
  if (!crowd?.crowd_level || (crowd.show_crowd === false) || (crowd.crowd_confidence !== undefined && crowd.crowd_confidence < 0.35)) return null
  const level = crowd.crowd_level.toLowerCase()
  const label = level === 'low' ? t('common.low') : level === 'high' ? t('common.high') : t('common.medium')
  const explanation = crowd.crowd_source === 'time-of-day fallback' ? t('common.crowdEstimateFallback') : t('common.crowdEstimate')
  return <span className={`crowd-badge crowd-${level}`} title={crowd.crowd_explanation || explanation} aria-label={`${label}, ${t('common.estimated')}`}><i aria-hidden="true" />{label}<small>{t('common.estimated')}</small></span>
}
