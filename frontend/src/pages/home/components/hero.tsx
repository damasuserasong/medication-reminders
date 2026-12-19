import { Link } from 'react-router-dom'
import { Badge, Button, Heading, Stack, Text } from '@chakra-ui/react'
import { ArrowRight } from 'lucide-react'
import { useAuth } from '@/features/auth/hooks/use-auth'
import { Path } from '@/router/paths'
import { SITE } from '@/shared/utils/site-config'

export function Hero() {
  const { isAuthenticated } = useAuth()

  return (
    <Stack gap="6" align="center" textAlign="center" pt={{ base: '12', md: '20' }} pb="4">
      <Badge variant="outline" size="lg" px="3" color="fg.muted">
        {SITE.company}
      </Badge>

      <Heading
        as="h1"
        fontSize={{ base: '4xl', md: '6xl' }}
        fontWeight="semibold"
        letterSpacing="display"
        lineHeight="1.05"
        maxW="3xl"
      >
        Every dose on your own local clock.
      </Heading>

      <Text fontSize={{ base: 'lg', md: 'xl' }} color="fg.muted" maxW="2xl">
        Write down what you take, the amount, the times of day, and how long the course runs. Get
        reminded at your local hour — even on the days the clocks change.
      </Text>

      <Stack direction={{ base: 'column', sm: 'row' }} gap="3" pt="2">
        <Button asChild size="lg" px="6">
          <Link to={isAuthenticated ? Path.Dashboard : Path.Register}>
            {isAuthenticated ? 'View your courses' : 'Create an account'}
            <ArrowRight />
          </Link>
        </Button>
        {!isAuthenticated && (
          <Button asChild size="lg" px="6" variant="outline">
            <Link to={Path.Login}>Sign in</Link>
          </Button>
        )}
      </Stack>
    </Stack>
  )
}
