import { useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  Badge,
  Box,
  Button,
  Card,
  Field,
  HStack,
  Input,
  NativeSelect,
  Separator,
  Stack,
  Text,
} from '@chakra-ui/react'
import { CalendarClock, Clock, Info } from 'lucide-react'
import { useCourses } from '@/api/hooks/use-courses'
import { useSchedule, type ScheduledDose } from '@/api/hooks/use-schedule'
import { useAuth } from '@/features/auth/hooks/use-auth'
import { Path } from '@/router/paths'
import { LoadingSpinner } from '@/shared/components/loading-spinner'
import { PageHeader } from '@/shared/components/page-header'
import { StatusAlert } from '@/shared/components/status-alert'
import { RouterLink } from '@/shared/components/ui/router-link'
import { formatTimezoneDisplay } from '@/shared/utils/timezones'

function formatDayHeading(isoDate: string): string {
  const parts = isoDate.split('-').map(Number)
  const year = parts[0]
  const month = parts[1]
  const day = parts[2]
  if (!year || !month || !day) return isoDate
  return new Intl.DateTimeFormat('en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(Date.UTC(year, month - 1, day)))
}

function addDaysToIsoDate(isoDate: string, days: number): string {
  const parts = isoDate.split('-').map(Number)
  const year = parts[0]
  const month = parts[1]
  const day = parts[2]
  if (!year || !month || !day) return isoDate
  const shifted = new Date(Date.UTC(year, month - 1, day + days))
  const nextYear = shifted.getUTCFullYear()
  const nextMonth = String(shifted.getUTCMonth() + 1).padStart(2, '0')
  const nextDay = String(shifted.getUTCDate()).padStart(2, '0')
  return `${nextYear}-${nextMonth}-${nextDay}`
}

function groupDosesByDate(doses: ScheduledDose[]): Array<[string, ScheduledDose[]]> {
  const grouped = new Map<string, ScheduledDose[]>()
  for (const dose of doses) {
    const bucket = grouped.get(dose.local_date)
    if (bucket) {
      bucket.push(dose)
    } else {
      grouped.set(dose.local_date, [dose])
    }
  }
  return Array.from(grouped.entries())
}

function dstNoticeForDose(dose: ScheduledDose): string | null {
  if (dose.dst_adjustment === 'shifted_forward') {
    return `Clocks moved forward — ${dose.scheduled_time} did not occur on this day, moved to ${dose.local_time}.`
  }
  if (dose.dst_adjustment === 'ambiguous_first_occurrence') {
    return `Clocks went back — listed once at the first ${dose.local_time}.`
  }
  return null
}

const QUICK_RANGES = [7, 14, 30] as const

export default function SchedulePage() {
  const { user } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const courseId = searchParams.get('course') || ''
  const startParam = searchParams.get('start') || ''
  const endParam = searchParams.get('end') || ''

  const { data: courses = [] } = useCourses()
  const {
    data: schedule,
    isLoading,
    error,
  } = useSchedule({
    courseId: courseId || null,
    start: startParam || undefined,
    end: endParam || undefined,
  })

  const activeStart = startParam || schedule?.start_date || ''
  const activeEnd = endParam || schedule?.end_date || ''
  const displayTimezone = formatTimezoneDisplay(schedule?.timezone || user?.timezone)

  const groupedDays = useMemo(
    () => groupDosesByDate(schedule?.doses ?? []),
    [schedule?.doses]
  )

  const updateParams = (updates: Record<string, string>) => {
    const next = new URLSearchParams(searchParams)
    for (const [key, value] of Object.entries(updates)) {
      if (value) {
        next.set(key, value)
      } else {
        next.delete(key)
      }
    }
    setSearchParams(next, { replace: true })
  }

  const handleQuickRange = (days: number) => {
    if (!activeStart) return
    updateParams({
      start: activeStart,
      end: addDaysToIsoDate(activeStart, days - 1),
    })
  }

  return (
    <Stack gap="6">
      <HStack justify="space-between" align="end" wrap="wrap" gap="4">
        <PageHeader
          title="Dose plan"
          description={
            displayTimezone
              ? `Every dose shown on your local clock (${displayTimezone}).`
              : 'Every dose shown on your local clock.'
          }
        />
        <Button asChild variant="outline" size="sm">
          <RouterLink to={Path.Dashboard}>Manage courses</RouterLink>
        </Button>
      </HStack>

      <Text textStyle="sm" color="fg.muted">
        Times stay at the hour you wrote down, including across clock changes.{' '}
        <RouterLink to={Path.Account} color="fg" fontWeight="medium">
          Change time zone
        </RouterLink>
      </Text>

      <Separator />

      <Card.Root>
        <Card.Body>
          <Stack gap="4">
            <Stack direction={{ base: 'column', md: 'row' }} gap="4" align={{ md: 'end' }}>
              <Field.Root>
                <Field.Label htmlFor="schedule-course-filter">Course</Field.Label>
                <NativeSelect.Root>
                  <NativeSelect.Field
                    id="schedule-course-filter"
                    value={courseId}
                    onChange={(e) => updateParams({ course: e.target.value })}
                  >
                    <option value="">All courses</option>
                    {courses.map((course) => (
                      <option key={course.id} value={course.id}>
                        {course.medicine_name} ({course.dose_amount})
                      </option>
                    ))}
                  </NativeSelect.Field>
                  <NativeSelect.Indicator />
                </NativeSelect.Root>
              </Field.Root>

              <Field.Root>
                <Field.Label htmlFor="schedule-start-date">From</Field.Label>
                <Input
                  id="schedule-start-date"
                  type="date"
                  value={activeStart}
                  onChange={(e) => updateParams({ start: e.target.value })}
                />
              </Field.Root>

              <Field.Root>
                <Field.Label htmlFor="schedule-end-date">To</Field.Label>
                <Input
                  id="schedule-end-date"
                  type="date"
                  value={activeEnd}
                  min={activeStart || undefined}
                  onChange={(e) => updateParams({ end: e.target.value })}
                />
              </Field.Root>
            </Stack>

            <HStack gap="2" wrap="wrap">
              <Text textStyle="xs" color="fg.muted">
                Quick range:
              </Text>
              {QUICK_RANGES.map((days) => (
                <Button
                  key={days}
                  type="button"
                  size="xs"
                  variant="outline"
                  disabled={!activeStart}
                  onClick={() => handleQuickRange(days)}
                >
                  {days} days
                </Button>
              ))}
            </HStack>
          </Stack>
        </Card.Body>
      </Card.Root>

      {error && (
        <StatusAlert
          status="error"
          title="Could not load dose plan"
          message={error instanceof Error ? error.message : 'Please check your date range and try again.'}
        />
      )}

      {isLoading ? (
        <LoadingSpinner size="md" minH="30vh" />
      ) : groupedDays.length === 0 ? (
        <Stack
          gap="3"
          align="start"
          p="6"
          borderWidth="1px"
          borderRadius="lg"
          borderStyle="dashed"
        >
          <HStack gap="2">
            <CalendarClock size={18} />
            <Text fontWeight="medium">No doses scheduled in this window</Text>
          </HStack>
          <Text textStyle="sm" color="fg.muted">
            Adjust the date range above or add a medicine course to see upcoming doses.
          </Text>
          <Button asChild size="sm">
            <RouterLink to={Path.Dashboard}>Go to medicine courses</RouterLink>
          </Button>
        </Stack>
      ) : (
        <Stack gap="6">
          {groupedDays.map(([localDate, doses]) => (
            <Stack key={localDate} gap="3">
              <HStack justify="space-between" align="center">
                <Text textStyle="md" fontWeight="semibold">
                  {formatDayHeading(localDate)}
                </Text>
                <Badge variant="outline" size="sm">
                  {doses.length} {doses.length === 1 ? 'dose' : 'doses'}
                </Badge>
              </HStack>

              <Stack gap="3">
                {doses.map((dose) => {
                  const dstNotice = dstNoticeForDose(dose)
                  const doseKey = `${dose.course_id}-${dose.local_date}-${dose.scheduled_time}`
                  return (
                    <Card.Root key={doseKey} variant="outline">
                      <Card.Body py="4">
                        <Stack gap="2">
                          <HStack justify="space-between" align="start" wrap="wrap" gap="3">
                            <HStack gap="3" align="center" wrap="wrap">
                              <Badge size="lg" variant="subtle">
                                <Clock size={14} />
                                {dose.local_time}
                              </Badge>
                              <Stack gap="0">
                                <Text fontWeight="semibold">{dose.medicine_name}</Text>
                                <Text textStyle="sm" color="fg.muted">
                                  {dose.dose_amount}
                                </Text>
                              </Stack>
                            </HStack>
                          </HStack>

                          {dose.notes && (
                            <Text textStyle="sm" color="fg.muted">
                              {dose.notes}
                            </Text>
                          )}

                          {dstNotice && (
                            <Box
                              p="2.5"
                              borderRadius="md"
                              bg="bg.muted"
                            >
                              <HStack gap="2" align="start" textStyle="xs" color="fg.muted">
                                <Info size={14} />
                                <Text>{dstNotice}</Text>
                              </HStack>
                            </Box>
                          )}
                        </Stack>
                      </Card.Body>
                    </Card.Root>
                  )
                })}
              </Stack>
            </Stack>
          ))}
        </Stack>
      )}
    </Stack>
  )
}
