import type { Context as ClientContext } from '@deepseek-ai/cordis'
import type { MainPanelId } from '@deepseek-ai/dsh-client-ui-layout/client'
import type {} from '@deepseek-ai/dsh-client-locale/client'
import type {} from '@deepseek-ai/dsh-client-ui-sidebar/client'
import type {} from '@deepseek-ai/dsh-client-ui-renderer/client'
import type {} from '@deepseek-ai/dsh-client-ui-slots'
import { SunbirdIcon } from './SunbirdIcon.tsx'
import { SunbirdWorkbench } from './SunbirdWorkbench.tsx'
import { en, zh, type SunbirdLocaleKey } from './locales.ts'

const PANEL_ID = 'sunbird-workbench' as MainPanelId
declare module '@deepseek-ai/dsh-client-ui-slots' {
  interface LocaleNamespaceMap { 'sunbird.workbench': SunbirdLocaleKey }
}

export const inject = ['slots', 'locale']

/** Register the Sunbird full-page workbench and its sidebar entry. */
export function apply(ctx: ClientContext): void {
  ctx.effect(() => ctx.locale.register('sunbird.workbench', { zh, en }), 'ui-sunbird-workbench: dictionaries')
  const t = ctx.locale.bind('sunbird.workbench')
  ctx.effect(function* () {
    yield ctx.slots.inject('main', () => ctx.slots.register({ name: 'main', key: PANEL_ID, locale: 'sunbird.workbench' }, SunbirdWorkbench))
    yield ctx.slots.inject('sidebar.panellist', () => ctx.slots.register({ name: 'sidebar.panellist', id: PANEL_ID, order: 15, locale: 'sunbird.workbench', label: () => t('panel') }, SunbirdIcon))
  })
}
