import type { PropsRuntime } from '@deepseek-ai/dsh-client-ui-slots'
import type {} from '@deepseek-ai/dsh-client-ui-sidebar/client'

/** Render the sidebar's compact Sunbird monogram. */
export function SunbirdIcon({ size }: PropsRuntime<'sidebar.panellist'>) {
  return <span aria-hidden style={{ width: size, height: size, display: 'grid', placeItems: 'center', fontSize: Math.max(12, size * 0.55), fontWeight: 500 }}>S</span>
}
