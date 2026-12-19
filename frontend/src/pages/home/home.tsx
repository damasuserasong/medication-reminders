import { Stack } from '@chakra-ui/react'
import { Hero } from './components/hero'
import { FeatureGrid } from './components/feature-grid'

export default function HomePage() {
  return (
    <Stack gap={{ base: '14', md: '20' }} pb="12">
      <Hero />
      <FeatureGrid />
    </Stack>
  )
}
