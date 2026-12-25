import type { PropsRuntime } from '@deepseek-ai/dsh-client-ui-slots'
import type {} from '@deepseek-ai/dsh-client-ui-sidebar/client'
import { SUNBIRD_LOGO_DATA_URI } from './sunbirdLogoData.ts'

/** Render the sidebar's compact Sunbird panel icon. */
export function SunbirdIcon({ size }: PropsRuntime<'sidebar.panellist'>) {
  return (
    <img
      src={SUNBIRD_LOGO_DATA_URI}
      alt=""
      aria-hidden="true"
      width={size}
      height={size}
      draggable={false}
      style={{
        width: size,
        height: size,
        borderRadius: '50%',
        objectFit: 'cover',
        display: 'block',
      }}
    />
  )
}
