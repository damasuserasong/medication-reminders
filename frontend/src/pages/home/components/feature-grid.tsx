import { SimpleGrid } from '@chakra-ui/react'
import { CalendarClock, Globe, ShieldCheck } from 'lucide-react'
import { InfoCard } from '@/shared/components/info-card'

export function FeatureGrid() {
  return (
    <SimpleGrid columns={{ base: 1, md: 3 }} gap="4" maxW="5xl" mx="auto" w="full">
      <InfoCard
        icon={<CalendarClock />}
        title="Courses with an end"
        description="Record a medicine, the dose amount, the times of day you take it, a first day, and a last day or ongoing schedule."
      />

      <InfoCard
        icon={<Globe />}
        title="True wall-clock time"
        description="Your account stores an IANA time zone rather than a fixed UTC offset, so an 08:00 dose stays at 08:00 when daylight saving shifts."
      />

      <InfoCard
        icon={<ShieldCheck />}
        title="Safe on shared devices"
        description="HttpOnly cookie sessions and strict no-store headers mean signing out on a borrowed phone leaves no trace behind."
      />
    </SimpleGrid>
  )
}
