import { Icon, type IconProps } from '@chakra-ui/react'

/**
 * Erasong Technologies — Medication Reminders brand mark (clock & capsule emblem).
 * Drawn in `currentColor` so it adapts to light and dark themes.
 */
export function BrandMark(props: IconProps) {
  return (
    <Icon asChild {...props}>
      <svg viewBox="0 0 64 64" fill="none" aria-hidden="true">
        <rect x="6" y="6" width="52" height="52" rx="14" fill="currentColor" />
        <circle cx="32" cy="32" r="15" stroke="var(--chakra-colors-bg, #ffffff)" strokeWidth="4" />
        <path
          d="M32 23V32L38 36"
          stroke="var(--chakra-colors-bg, #ffffff)"
          strokeWidth="4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </Icon>
  )
}
