import type { PropsLocale, PropsRuntime } from '@deepseek-ai/dsh-client-ui-slots'
import type {} from '@deepseek-ai/dsh-client-ui-layout/client'
import css from './SunbirdWorkbench.module.css'

type Props = PropsRuntime<'main'> & PropsLocale<'sunbird.workbench'>

/** Embed the separately licensed Sunbird interface without copying its source or credentials. */
export function SunbirdWorkbench({ t }: Props) {
  const source = 'http://127.0.0.1:5173/'
  return <main className={css.page}>
    <header className={css.header}>
      <h1>{t('title')}</h1>
      <a href={source} target="_blank" rel="noreferrer">{t('open')}</a>
    </header>
    <iframe className={css.frame} src={source} title={t('title')} />
    <noscript>{t('unavailable')}</noscript>
  </main>
}
