import { useEffect, useRef, useState, type FormEvent } from 'react'
import ReactMarkdown from 'react-markdown'
import { ArrowRight, BriefcaseBusiness, MessageSquareText, Plus, Search, Sparkles } from 'lucide-react'
import { Button, SectionLabel } from '../components/ui'
import type { Application, Bootstrap, Pagination, Stats } from '../types'

const prompts = [
  ['Pipeline review', 'Review my application pipeline and suggest my next steps.'],
  ['Interview prep', 'How should I prepare for my upcoming internship interviews?'],
  ['Skill gaps', 'Which skills should I develop for software internships based on my profile?'],
]
type Message = { role: 'user' | 'assistant'; content: string }

function Chat({ boot }: { boot: Bootstrap }) {
  const [question, setQuestion] = useState('')
  const [consent, setConsent] = useState(false)
  const [messages, setMessages] = useState<Message[]>([])
  const [history, setHistory] = useState<Message[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const input = useRef<HTMLTextAreaElement>(null)
  const conversation = useRef<HTMLDivElement>(null)
  useEffect(() => { if (conversation.current) conversation.current.scrollTop = conversation.current.scrollHeight }, [messages])
  async function ask(event: FormEvent) {
    event.preventDefault()
    const text = question.trim()
    if (!text || !consent || busy) return
    setError(''); setBusy(true)
    try {
      const response = await fetch('/assistant/ask', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': boot.csrf }, body: JSON.stringify({ question: text, consent: true, history: history.slice(-6) }) })
      const data = await response.json() as { answer?: string; error?: string; used_model?: boolean }
      if (!response.ok || !data.answer) throw new Error(data.error || 'Could not get an answer. Please try again.')
      const exchange: Message[] = [{ role: 'user', content: text }, { role: 'assistant', content: data.answer }]
      setMessages(previous => [...previous, ...exchange])
      if (data.used_model) setHistory(previous => [...previous, ...exchange])
      setQuestion('')
    } catch (failure) { setError(failure instanceof Error ? failure.message : 'Could not get an answer. Please try again.') }
    finally { setBusy(false); input.current?.focus() }
  }
  return <section className="chat-workspace" aria-labelledby="chat-title"><div className="chat-sidebar"><span className="chat-monogram"><Sparkles size={24}/></span><SectionLabel>YOUR CAREER COPILOT</SectionLabel><h2 id="chat-title">Ask DevTrack AI</h2><p>Guidance for your applications, interviews, and internship search.</p>{boot.data.assistant_enabled && <><span className="chat-side-rule"/><strong>START WITH A QUESTION</strong><div className="prompt-list">{prompts.map(([label, value]) => <button key={label} type="button" onClick={() => { setQuestion(value); input.current?.focus() }}>{label} <ArrowRight size={15}/></button>)}</div><small>Career topics only</small></>}</div><div className="chat-main"><div className="chat-header"><MessageSquareText size={18}/><span>Conversation</span></div>{boot.data.assistant_enabled ? <><div className="chat-feed" ref={conversation} role="log" aria-live="polite" aria-label="AI conversation">{messages.length === 0 ? <div className="chat-empty"><Sparkles size={26}/><h3>What’s on your mind?</h3><p>Ask a specific question about your applications, interviews, or career plans.</p></div> : messages.map((message,index) => <div key={index} className={'message message-' + message.role}><span className="message-role">{message.role === 'user' ? 'YOU' : 'DEVTRACK AI'}</span>{message.role === 'assistant' ? <div className="message-content"><ReactMarkdown>{message.content}</ReactMarkdown></div> : <p>{message.content}</p>}</div>)}</div><form className="chat-composer" onSubmit={ask}><label className="sr-only" htmlFor="career-question">Your career question</label><textarea id="career-question" ref={input} value={question} onChange={event => setQuestion(event.target.value)} maxLength={600} placeholder="Ask a specific career question..." rows={3} required/><div className="composer-bottom"><label><input type="checkbox" checked={consent} onChange={event => setConsent(event.target.checked)} required/> Share my profile and applications with Groq for this answer.</label><Button type="submit" disabled={busy}>{busy ? 'Thinking…' : 'Ask AI'} <ArrowRight size={16}/></Button></div>{error && <p className="chat-error" role="alert">{error}</p>}</form></> : <div className="chat-unavailable">AI guidance will be available once the site owner adds a Groq API key.</div>}</div></section>
}

function ApplicationList({ boot }: { boot: Bootstrap }) {
  const data = boot.data
  const apps = data.applications as Application[]
  const page = data.pagination as Pagination
  const status = data.status_filter || 'All'
  const search = data.search || ''
  const href = (values: Record<string, string | number>) => '/dashboard?' + new URLSearchParams(Object.entries(values).map(([key,value]) => [key,String(value)])).toString()
  return <section className="application-section" aria-labelledby="applications-title"><div className="section-heading"><div><SectionLabel>YOUR OPPORTUNITIES</SectionLabel><h2 id="applications-title">Applications <span>{page.total}</span></h2></div></div><div className="application-toolbar"><form method="get" action="/dashboard" className="application-search"><Search size={18}/><label className="sr-only" htmlFor="application-search">Search applications by company or role</label><input id="application-search" name="search" defaultValue={search} placeholder="Search by company or role"/><input type="hidden" name="status" value={status}/><button type="submit">Search</button>{search && <a href={href({status})}>Clear</a>}</form><nav className="status-filter" aria-label="Filter applications by status">{['All','Applied','Interview','Offer','Rejected'].map(item => <a key={item} className={status === item ? 'selected' : ''} aria-current={status === item ? 'page' : undefined} href={href({ ...(item !== 'All' ? { status: item } : {}), search })}>{item}</a>)}</nav></div>{search && <p className="search-summary">Showing results for “{search}” — {page.total} found</p>}<div className="application-list">{apps.length > 0 ? apps.map(app => <article className="application-row" key={app.id}><div className="application-identity"><span className="company-letter" aria-hidden="true">{app.company[0]?.toUpperCase()}</span><div><h3>{app.company}</h3><p>{app.role}</p></div></div><div className="application-details"><span>{app.date_applied}</span>{app.location && <span>Location · {app.location}</span>}{app.salary != null && <span>Pay · ₹{app.salary}/month</span>}{app.source && <span>Source · {app.source}</span>}{app.notes && <p>{app.notes}</p>}</div><div className="application-actions"><span className={'status status-' + app.status.toLowerCase()}>{app.status}</span><a href={'/application/edit/' + app.id}>Edit</a><form method="post" action={'/application/delete/' + app.id} onSubmit={event => { if (!window.confirm('Delete this application?')) event.preventDefault() }}><input type="hidden" name="csrf_token" value={boot.csrf}/><button type="submit">Delete</button></form></div></article>) : <div className="application-empty"><BriefcaseBusiness size={25}/><h3>{search ? 'No matching applications' : status !== 'All' ? `No ${status.toLowerCase()} applications yet` : 'Your first opportunity starts here'}</h3><p>{search ? 'Try another company or role, or clear your search.' : status !== 'All' ? 'Applications in this stage will appear here.' : 'Add an application to see your progress take shape.'}</p><Button asChild variant="secondary"><a href={search ? href({status}) : status !== 'All' ? '/dashboard' : '/application/new'}>{search ? 'Clear search' : status !== 'All' ? 'View all applications' : 'Add your first application'}</a></Button></div>}</div>{page.pages > 1 && <nav className="pagination" aria-label="Application pages">{page.has_prev && <a href={href({page:page.prev_num!,status,search})}>← Previous</a>}{page.page_numbers.map((number,index) => number ? <a key={index} aria-current={number === page.page ? 'page' : undefined} href={href({page:number,status,search})}>{number}</a> : <span key={index}>…</span>)}{page.has_next && <a href={href({page:page.next_num!,status,search})}>Next →</a>}<small>Page {page.page} of {page.pages}</small></nav>}</section>
}

export function Dashboard({ boot }: { boot: Bootstrap }) {
  const stats = boot.data.stats as Stats
  return <div className="dashboard-page"><header className="dashboard-heading"><div><SectionLabel>WORKSPACE / OVERVIEW</SectionLabel><h1>Welcome back, {boot.user?.username}</h1><p>Here’s the latest on your applications.</p></div><Button asChild><a href="/application/new"><Plus size={17}/> Add application</a></Button></header><section className="pipeline" aria-label="Application totals">{[['Total',stats.total],['Applied',stats.applied],['Interviews',stats.interviews],['Offers',stats.offers],['Rejected',stats.rejected]].map(([label,value]) => <div key={label}><strong>{value}</strong><span>{label}</span></div>)}</section><Chat boot={boot}/><div className="dashboard-main"><ApplicationList boot={boot}/><aside className="dashboard-context"><div className="context-panel"><SectionLabel>BUILD YOUR PROFILE</SectionLabel><h2>Give every opportunity your best shot.</h2><p>Add your academic and skills details for advice that fits your goals.</p><div className="progress-track" role="progressbar" aria-label="Profile completeness" aria-valuemin={0} aria-valuemax={5} aria-valuenow={boot.data.profile_complete}><span style={{width:`${(boot.data.profile_complete || 0)*20}%`}}/></div><div className="progress-caption"><strong>{boot.data.profile_complete} of 5 details added</strong><a href="/profile">Edit profile <ArrowRight size={14}/></a></div></div></aside></div></div>
}
