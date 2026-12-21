import type { RouteObject } from 'react-router-dom'
import { Path } from '@/router/paths'
import SchedulePage from './schedule'

export const scheduleRoutes: RouteObject[] = [
  {
    path: Path.Schedule,
    element: <SchedulePage />,
  },
]
