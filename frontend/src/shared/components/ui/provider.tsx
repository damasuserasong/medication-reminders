/**
 * UI Provider
 *
 * Supplies the Chakra UI v3 design system. Color mode is driven by the
 * `dark` class managed in `@/shared/utils/color-mode`.
 */

import type { ReactNode } from 'react'
import { ChakraProvider } from '@chakra-ui/react'
import { system } from '@/theme'

interface ProviderProps {
  children: ReactNode
}

export function Provider({ children }: ProviderProps) {
  return <ChakraProvider value={system}>{children}</ChakraProvider>
}
