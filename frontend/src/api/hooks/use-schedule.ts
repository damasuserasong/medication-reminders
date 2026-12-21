import { useQuery } from '@tanstack/react-query'
import { authedFetch } from '@/api/authed-fetch'

export type DstAdjustment =
  | 'none'
  | 'shifted_forward'
  | 'ambiguous_first_occurrence'

export interface ScheduledDose {
  course_id: string
  medicine_name: string
  dose_amount: string
  notes: string
  local_date: string
  scheduled_time: string
  local_time: string
  scheduled_at_utc: string
  dst_adjustment: DstAdjustment
}

export interface ScheduleResponse {
  timezone: string
  start_date: string
  end_date: string
  doses: ScheduledDose[]
}

export const SCHEDULE_QUERY_KEY = ['schedule'] as const

interface UseScheduleOptions {
  courseId?: string | null
  start?: string
  end?: string
}

export function useSchedule({ courseId, start, end }: UseScheduleOptions = {}) {
  return useQuery({
    queryKey: [...SCHEDULE_QUERY_KEY, courseId ?? 'all', start ?? '', end ?? ''],
    queryFn: () => {
      const basePath = courseId
        ? `/api/courses/${courseId}/schedule/`
        : '/api/courses/schedule/'
      const params = new URLSearchParams()
      if (start) params.set('start', start)
      if (end) params.set('end', end)
      const query = params.toString()
      return authedFetch<ScheduleResponse>(query ? `${basePath}?${query}` : basePath)
    },
  })
}
