/**
 * Application Routes
 *
 * Assembles route objects exported from each page/feature.
 * Each page owns its own routes — this file just composes them.
 *
 */

import { Outlet, type RouteObject } from 'react-router-dom'
import { AuthGuard } from '@/router/auth-guard'
import { MainLayout } from '@/router/layouts/main-layout'
import { AuthLayoutWrapper } from '@/router/layouts/auth-layout'
import { RouteErrorBoundary } from '@/router/error-boundary'
import NotFoundPage from '@/shared/components/not-found-page'
import { homeRoutes } from '@/pages/home'
import { dashboardRoutes } from '@/pages/dashboard'
import { scheduleRoutes } from '@/pages/schedule'
import { accountRoutes } from '@/pages/account'
import { legalRoutes } from '@/pages/legal'
import { supportRoutes } from '@/pages/support'
import { authRoutes } from '@/features/auth'

/**
 * Public routes — accessible without authentication.
 */
const publicRoutes: RouteObject[] = [
  ...homeRoutes,
  ...legalRoutes,
  ...supportRoutes,
]

/**
 * Private routes — wrapped in AuthGuard, requires authentication.
 * Add your authenticated routes here.
 */
const privateRoutes: RouteObject[] = [
  ...dashboardRoutes,
  ...scheduleRoutes,
  ...accountRoutes,
]

export const routes: RouteObject[] = [
  // Auth pages (login, register, etc.)
  {
    element: <AuthLayoutWrapper />,
    errorElement: <RouteErrorBoundary />,
    children: authRoutes,
  },

  // App pages
  {
    element: <MainLayout />,
    errorElement: <RouteErrorBoundary />,
    children: [
      ...publicRoutes,
      {
        element: (
          <AuthGuard>
            <Outlet />
          </AuthGuard>
        ),
        children: privateRoutes,
      },
    ],
  },

  // Catch-all 404
  { path: '*', element: <NotFoundPage /> },
]
