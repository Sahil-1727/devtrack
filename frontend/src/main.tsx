import React, { lazy, Suspense } from 'react'
import { createRoot } from 'react-dom/client'
import { Layout } from './components/Layout'
import type { Bootstrap } from './types'
import './styles.css'

const Dashboard = lazy(() => import('./pages/Dashboard').then(module => ({ default: module.Dashboard })))
const ApplicationFormPage = lazy(() => import('./pages/FormsPages').then(module => ({ default: module.ApplicationFormPage })))
const ProfilePage = lazy(() => import('./pages/FormsPages').then(module => ({ default: module.ProfilePage })))
const Auth = lazy(() => import('./pages/PublicPages').then(module => ({ default: module.Auth })))
const ErrorPage = lazy(() => import('./pages/PublicPages').then(module => ({ default: module.ErrorPage })))
const Home = lazy(() => import('./pages/PublicPages').then(module => ({ default: module.Home })))

const source = document.getElementById('devtrack-bootstrap')
const root = document.getElementById('root')
if (!source?.textContent || !root) throw new Error('DevTrack page data is missing')
const boot = JSON.parse(source.textContent) as Bootstrap
const pages = {
  home: <Home boot={boot}/>, login: <Auth boot={boot}/>, register: <Auth boot={boot}/>,
  dashboard: <Dashboard boot={boot}/>, application: <ApplicationFormPage boot={boot}/>,
  profile: <ProfilePage boot={boot}/>, error: <ErrorPage boot={boot}/>,
}
createRoot(root).render(<React.StrictMode><Layout boot={boot}><Suspense fallback={<div className="page-loading" role="status">Loading…</div>}>{pages[boot.page]}</Suspense></Layout></React.StrictMode>)
