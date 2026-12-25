import type { PropsRuntime } from '@deepseek-ai/dsh-client-ui-slots'
import type {} from '@deepseek-ai/dsh-client-ui-conversation/client'
import type {} from '@deepseek-ai/dsh-client-ui-sidebar/client'
import { SUNBIRD_LOGO_DATA_URI } from './sunbirdLogoData.ts'

/** Render the circular Sunbird Agent brand mark in the sidebar header and collapsed rail. */
export function SunbirdBrandMark({ size }: PropsRuntime<'sidebar.brand.mark'>) {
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
        flexShrink: 0,
      }}
    />
  )
}

/** Render the Sunbird Agent brand wordmark beside the sidebar mark. */
export function SunbirdBrandName() {
  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 6,
        lineHeight: 1,
        whiteSpace: 'nowrap',
      }}
    >
      <span
        style={{
          fontSize: 15,
          fontWeight: 650,
          letterSpacing: '-0.02em',
          color: 'var(--dsw-alias-label-primary)',
        }}
      >
        Sunbird
      </span>
      <span
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          padding: '2px 5px',
          borderRadius: 4,
          background: 'var(--dsw-alias-label-primary)',
          color: 'var(--dsw-alias-label-primary-inverted, #ffffff)',
          fontSize: 9,
          fontWeight: 700,
          letterSpacing: '0.07em',
          lineHeight: 1,
          textTransform: 'uppercase',
        }}
      >
        Agent
      </span>
    </span>
  )
}

/** Render the circular Sunbird Agent brand mark in the blank-session hero header. */
export function SunbirdHeroBrandMark({ size, className }: PropsRuntime<'conversation.hero.brand.mark'>) {
  return (
    <img
      src={SUNBIRD_LOGO_DATA_URI}
      alt=""
      aria-hidden="true"
      className={className}
      width={size}
      height={size}
      draggable={false}
      style={{
        width: size,
        height: size,
        borderRadius: '50%',
        objectFit: 'cover',
        display: 'block',
        flexShrink: 0,
        boxShadow: '0 2px 10px rgba(15, 102, 245, 0.22)',
      }}
    />
  )
}
