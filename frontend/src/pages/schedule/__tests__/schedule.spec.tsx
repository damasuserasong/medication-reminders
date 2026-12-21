import { screen } from '@testing-library/react'
import { renderWithProviders } from '@/__tests__/test-utils'
import type { Course } from '@/api/hooks/use-courses'
import type { ScheduleResponse } from '@/api/hooks/use-schedule'
import SchedulePage from '../schedule'

const mockUseCourses = vi.fn()
const mockUseSchedule = vi.fn()

vi.mock('@/features/auth/hooks/use-auth', () => ({
  useAuth: () => ({
    user: {
      id: '1',
      email: 'ada@example.com',
      firstName: 'Ada',
      lastName: '',
      displayName: 'Ada',
      timezone: 'Europe/London',
      photoURL: null,
      emailVerified: true,
      providerId: 'password',
    },
    isLoading: false,
    isAuthenticated: true,
  }),
}))

vi.mock('@/api/hooks/use-courses', () => ({
  useCourses: () => mockUseCourses(),
}))

vi.mock('@/api/hooks/use-schedule', () => ({
  useSchedule: (opts: unknown) => mockUseSchedule(opts),
}))

const sampleCourse: Course = {
  id: 'course-1',
  medicine_name: 'Amoxicillin',
  dose_amount: '1 capsule',
  times_of_day: ['08:00'],
  start_date: '2026-10-24',
  end_date: '2026-10-26',
  notes: 'Take with food',
  created_at: '2026-10-20T00:00:00Z',
  updated_at: '2026-10-20T00:00:00Z',
}

describe('SchedulePage', () => {
  beforeEach(() => {
    mockUseCourses.mockReturnValue({ data: [sampleCourse], isLoading: false, error: null })
  })

  it('lists doses across a DST transition weekend at local wall-clock time without raw offsets', () => {
    const schedule: ScheduleResponse = {
      timezone: 'Europe/London',
      start_date: '2026-10-24',
      end_date: '2026-10-25',
      doses: [
        {
          course_id: 'course-1',
          medicine_name: 'Amoxicillin',
          dose_amount: '1 capsule',
          notes: 'Take with food',
          local_date: '2026-10-24',
          scheduled_time: '08:00',
          local_time: '08:00',
          scheduled_at_utc: '2026-10-24T07:00:00Z',
          dst_adjustment: 'none',
        },
        {
          course_id: 'course-1',
          medicine_name: 'Amoxicillin',
          dose_amount: '1 capsule',
          notes: 'Take with food',
          local_date: '2026-10-25',
          scheduled_time: '08:00',
          local_time: '08:00',
          scheduled_at_utc: '2026-10-25T08:00:00Z',
          dst_adjustment: 'none',
        },
      ],
    }
    mockUseSchedule.mockReturnValue({ data: schedule, isLoading: false, error: null })

    const { container } = renderWithProviders(<SchedulePage />, {
      routerEntries: ['/schedule?start=2026-10-24&end=2026-10-25'],
    })

    expect(screen.getByText(/London, Europe/)).toBeInTheDocument()
    expect(screen.getByText('Saturday, 24 Oct 2026')).toBeInTheDocument()
    expect(screen.getByText('Sunday, 25 Oct 2026')).toBeInTheDocument()
    expect(screen.getAllByText('08:00')).toHaveLength(2)
    expect(container.textContent).not.toMatch(/[+-]\d{2}:\d{2}/)
    expect(container.textContent).not.toContain('UTC+')
  })

  it('explains DST adjustments in plain language for shifted and ambiguous times', () => {
    const schedule: ScheduleResponse = {
      timezone: 'Europe/London',
      start_date: '2026-03-29',
      end_date: '2026-10-25',
      doses: [
        {
          course_id: 'course-1',
          medicine_name: 'NightMed',
          dose_amount: '1 tablet',
          notes: '',
          local_date: '2026-03-29',
          scheduled_time: '01:30',
          local_time: '02:00',
          scheduled_at_utc: '2026-03-29T01:00:00Z',
          dst_adjustment: 'shifted_forward',
        },
        {
          course_id: 'course-2',
          medicine_name: 'AutumnMed',
          dose_amount: '1 tablet',
          notes: '',
          local_date: '2026-10-25',
          scheduled_time: '01:30',
          local_time: '01:30',
          scheduled_at_utc: '2026-10-25T00:30:00Z',
          dst_adjustment: 'ambiguous_first_occurrence',
        },
      ],
    }
    mockUseSchedule.mockReturnValue({ data: schedule, isLoading: false, error: null })

    renderWithProviders(<SchedulePage />)

    expect(
      screen.getByText(/Clocks moved forward — 01:30 did not occur on this day, moved to 02:00\./)
    ).toBeInTheDocument()
    expect(
      screen.getByText(/Clocks went back — listed once at the first 01:30\./)
    ).toBeInTheDocument()
  })

  it('shows an empty state with a link back to medicine courses when there are no doses', () => {
    mockUseSchedule.mockReturnValue({
      data: {
        timezone: 'Europe/London',
        start_date: '2026-11-20',
        end_date: '2026-11-26',
        doses: [],
      },
      isLoading: false,
      error: null,
    })

    renderWithProviders(<SchedulePage />)

    expect(screen.getByText('No doses scheduled in this window')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /go to medicine courses/i })).toHaveAttribute(
      'href',
      '/dashboard'
    )
  })
})
