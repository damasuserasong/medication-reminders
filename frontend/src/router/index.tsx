/**
 * Router Setup
 *
 * Creates the browser router from the route configuration.
 */

import { createBrowserRouter } from 'react-router-dom'
import { routes } from './routes'

export { Path, buildPath } from './paths'
export const router = createBrowserRouter(routes)
