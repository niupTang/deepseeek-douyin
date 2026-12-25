import type { Context as ClientContext } from '@deepseek-ai/cordis'
import type { MainPanelId } from '@deepseek-ai/dsh-client-ui-layout/client'
import type {} from '@deepseek-ai/dsh-client-locale/client'
import type {} from '@deepseek-ai/dsh-client-ui-conversation/client'
import type {} from '@deepseek-ai/dsh-client-ui-sidebar/client'
import type {} from '@deepseek-ai/dsh-client-ui-renderer/client'
import type {} from '@deepseek-ai/dsh-client-ui-slots'
import { SunbirdBrandMark, SunbirdBrandName, SunbirdHeroBrandMark } from './SunbirdBrand.tsx'
import { SunbirdIcon } from './SunbirdIcon.tsx'
import { SunbirdWorkbench } from './SunbirdWorkbench.tsx'
import { en, zh, type SunbirdLocaleKey } from './locales.ts'

const PANEL_ID = 'sunbird-workbench' as MainPanelId
declare module '@deepseek-ai/dsh-client-ui-slots' {
  interface LocaleNamespaceMap { 'sunbird.workbench': SunbirdLocaleKey }
}

export const inject = ['slots', 'locale']

/** Register the Sunbird Agent brand slots, full-page workbench, and sidebar entry. */
export function apply(ctx: ClientContext): void {
  ctx.effect(() => ctx.locale.register('sunbird.workbench', { zh, en }), 'ui-sunbird-workbench: dictionaries')
  const t = ctx.locale.bind('sunbird.workbench')
  ctx.effect(function* () {
    yield ctx.slots.inject('sidebar.brand.mark', () => ctx.slots.register({ name: 'sidebar.brand.mark' }, SunbirdBrandMark))
    yield ctx.slots.inject('sidebar.brand.name', () => ctx.slots.register({ name: 'sidebar.brand.name' }, SunbirdBrandName))
    yield ctx.slots.inject('conversation.hero.brand.mark', () => ctx.slots.register({ name: 'conversation.hero.brand.mark' }, SunbirdHeroBrandMark))
    yield ctx.slots.inject('main', () => ctx.slots.register({ name: 'main', key: PANEL_ID, locale: 'sunbird.workbench' }, SunbirdWorkbench))
    yield ctx.slots.inject('sidebar.panellist', () => ctx.slots.register({ name: 'sidebar.panellist', id: PANEL_ID, order: 15, locale: 'sunbird.workbench', label: () => t('panel') }, SunbirdIcon))
  })
}
