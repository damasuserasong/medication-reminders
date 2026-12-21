import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { authedFetch } from '@/api/authed-fetch'
import { SCHEDULE_QUERY_KEY } from '@/api/hooks/use-schedule'

export interface Course {
  id: string
  medicine_name: string
  dose_amount: string
  times_of_day: string[]
  start_date: string
  end_date: string | null
  notes: string
  created_at: string
  updated_at: string
}

export interface CourseInput {
  medicine_name: string
  dose_amount: string
  times_of_day: string[]
  start_date: string
  end_date: string | null
  notes?: string
}

interface PaginatedCourses {
  count: number
  next: string | null
  previous: string | null
  results: Course[]
}

export const COURSES_QUERY_KEY = ['courses'] as const

export function useCourses() {
  return useQuery({
    queryKey: COURSES_QUERY_KEY,
    queryFn: async () => {
      const data = await authedFetch<PaginatedCourses | Course[]>('/api/courses/')
      return Array.isArray(data) ? data : data.results
    },
  })
}

export function useCreateCourse() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CourseInput) =>
      authedFetch<Course>('/api/courses/', {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: COURSES_QUERY_KEY })
      queryClient.invalidateQueries({ queryKey: SCHEDULE_QUERY_KEY })
    },
  })
}

export function useUpdateCourse() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: Partial<CourseInput> }) =>
      authedFetch<Course>(`/api/courses/${id}/`, {
        method: 'PATCH',
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: COURSES_QUERY_KEY })
      queryClient.invalidateQueries({ queryKey: SCHEDULE_QUERY_KEY })
    },
  })
}

export function useDeleteCourse() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) =>
      authedFetch<void>(`/api/courses/${id}/`, {
        method: 'DELETE',
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: COURSES_QUERY_KEY })
      queryClient.invalidateQueries({ queryKey: SCHEDULE_QUERY_KEY })
    },
  })
}
