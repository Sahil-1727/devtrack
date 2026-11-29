import { ArrowUpRight, LayoutDashboard, LogOut, UserRound } from 'lucide-react'
import { motion, useReducedMotion } from 'motion/react'
import type { ReactNode } from 'react'
import type { Bootstrap } from '../types'

export function Layout({ boot, children }: { boot: Bootstrap; children: ReactNode }) {
  const reduceMotion = useReducedMotion()
  return <><a className="skip-link" href="#main-content">Skip to content</a><div className="site-frame">
    <header className="topbar"><a className="wordmark" href="/home" aria-label="DevTrack home"><span className="wordmark-mark">D<span className="wordmark-dot" /></span><span>DevTrack</span></a><span className="topbar-context">YOUR CAREER WORKSPACE</span><nav aria-label="Main navigation" className="topbar-links">{boot.authenticated ? <><a className={boot.page === 'dashboard' ? 'active' : ''} href="/dashboard"><LayoutDashboard size={17} /> Dashboard</a><a className={boot.page === 'profile' ? 'active' : ''} href="/profile"><UserRound size={17} /> Profile</a><a href="/auth/logout"><LogOut size={17} /> Log out</a></> : <><a href="/auth/login">Log in</a><a className="topbar-action" href="/auth/register">Get started <ArrowUpRight size={16}/></a></>}</nav></header>
    {boot.flashes.length > 0 && <div className="flash-stack" role="status" aria-live="polite">{boot.flashes.map((flash, index) => <div className={'flash flash-' + flash.category} key={index}>{flash.message}</div>)}</div>}
    <motion.main id="main-content" initial={reduceMotion ? false : { opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: reduceMotion ? 0 : .2 }}>{children}</motion.main>
    <footer className="footer"><span>DevTrack</span><span>Keep every opportunity in sight.</span></footer>
  </div></>
}
