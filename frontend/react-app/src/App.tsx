import { useCallback, useState, type FormEvent } from 'react'
import { Trends, PipelineAnalyzer, Runbooks, ServiceHealth } from './Operations'
import { api, ApiError, json, downloadJson } from './api'
import './App.css'

type Page = 'Overview' | 'Kubernetes' |
  'AI Assistant' | 'Incidents' | 'History' | 'AWS Cloud' | 'Pipeline' | 'Runbooks' | 'Service Health'

type User = {
  username: string
  role: string
}

type Section<T> = {
  status: string
  data?: T
}

type Diagnostics = {
  cpu?: Section<{ cpu_usage_percent: number }>
  memory?: Section<{ ram_usage_percent: number }>
  disk?: Section<{ usage_percent: number }[]>
  health_analysis?: { overall_health: string; assessment_complete: boolean; findings: { resource: string; status: string; device?: string }[] }
  system?: Section<{ hostname: string; operating_system: string; architecture: string }>
  uptime?: Section<{ uptime: string }>
  processes?: Section<{ pid: number; name: string; memory_percent: number; status: string }[]>
  network?: Section<{ bytes_sent: number; bytes_received: number; interfaces: { interface: string; is_up: boolean | null }[] }>
  timestamp?: string
  [key: string]: unknown
}

type Integrations = { aws: string; kubernetes: string; llm_enabled: boolean; rag_enabled: boolean; database: string }

type KubernetesReport = {
  truncated: boolean
  deployments: { name: string; desired_replicas: number; ready_replicas: number; available_replicas: number; health_status: string }[]
  events: { resource: string; type: string; reason: string; count: number }[]
  namespace: string
  summary: {
    total_pods: number
    normal_pods: number
    warning_pods: number
    critical_pods: number
  }
  pods: {
    name: string
    phase: string
    health_status: string
    ready: boolean
    containers: {restart_count: number}[]
    findings: { reason: string; severity: string; recommendation: string }[]
  }[]
}

type Incident = {
  id: number
  incident_number: string
  title: string
  severity: string
  status: string
}

type History = {
  id: number
  created_at: string
  overall_health: string
}

type AIResponse = {
  answer: string
  mode: string
  llm_explanation?: string
  retrieval_method?: string
  llm_status?: string
}

const pages: Page[] = [
  'Overview', 'Service Health', 'Kubernetes', 'AWS Cloud', 'Incidents',
  'History', 'AI Assistant', 'Pipeline', 'Runbooks',
]

function Metric({ title, value }: {
  title: string
  value?: number
}) {
  const valid = typeof value === 'number' && Number.isFinite(value)

  return (
    <div className="panel metric-card">
      <span>{title}</span>
      <h2>{valid ? `${value.toFixed(1)}%` : 'Unavailable'}</h2>
      <progress className={valid && value >= 90 ? "critical" : valid && value >= (title === "CPU usage" ? 70 : 80) ? "warning" : ""}
        aria-label={title}
        max={100}
        value={valid ? Math.min(100, Math.max(0, value)) : 0}
      />
    </div>
  )
}

function RawData({ data }: { data: unknown }) {
  return <pre>{JSON.stringify(data, null, 2)}</pre>
}

type AWSReport = {
  mode: string
  region: string
  capped: boolean
  summary: Record<string, number>
  limitations: string[]
  instances: {
    instance_id: string
    instance_type: string
    state: string
    cpu_usage_percent: number | null
    health_status: string
  }[]
}

export default function App() {
  const [token, setToken] = useState('')
  const [user, setUser] = useState<User | null>(null)
  const [page, setPage] = useState<Page>('Overview')
  const [busy, setBusy] = useState(false)
  const [integrations, setIntegrations] = useState<Integrations | null>(null)
  const [menuOpen, setMenuOpen] = useState(false)
  const [refreshKey, setRefreshKey] = useState(0)
  const [incidentFilter, setIncidentFilter] = useState('All')
  const [podSearch, setPodSearch] = useState('')
  const [error, setError] = useState('')

  const [diagnostics, setDiagnostics] =
    useState<Diagnostics | null>(null)

  const [kubernetes, setKubernetes] =
    useState<KubernetesReport | null>(null)

  const [incidents, setIncidents] = useState<Incident[]>([])
  const [history, setHistory] = useState<History[]>([])
  const [selected, setSelected] = useState<Incident | null>(null)
  const [detail, setDetail] = useState<unknown>(null)
  const [timeline, setTimeline] = useState<unknown>(null)
  const [historyDetail, setHistoryDetail] = useState<unknown>(null)

  const [question, setQuestion] = useState('')
  const [source, setSource] = useState('knowledge')
  const [provider, setProvider] = useState('rules')
  const [retrieval, setRetrieval] = useState('keyword')
  const [cloudReport, setCloudReport] = useState<AWSReport | null>(null)

  const [cloudArchive, setCloudArchive] = useState<unknown>(null)
  const [answer, setAnswer] = useState<AIResponse | null>(null)

  const canWrite = user?.role === 'admin' || user?.role === 'operator'

  const logout = useCallback(() => {
    setToken('')
    setUser(null)
    setIntegrations(null)
    setMenuOpen(false)
    setDiagnostics(null)
    setKubernetes(null)
    setIncidents([])
    setHistory([])
    setSelected(null)
    setDetail(null)
    setTimeline(null)
    setHistoryDetail(null)
    setAnswer(null)
    setQuestion('')
    setSource('knowledge')
    setProvider('rules')
    setRetrieval('keyword')
    setCloudReport(null)
    setCloudArchive(null)
    setPage('Overview')
    setIncidentFilter('All')
    setPodSearch('')
    setError('')
  }, [])

  async function run(action: () => Promise<void>) {
    setBusy(true)
    setError('')

    try {
      await action()
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        logout()
      }

      setError(err instanceof Error ? err.message : 'Request failed')
    } finally {
      setBusy(false)
    }
  }

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const form = new FormData(event.currentTarget)

    await run(async () => {
      const result = await api<{ access_token: string }>(
        '/api/v1/auth/login',
        '',
        {
          method: 'POST',
          body: new URLSearchParams({
            username: String(form.get('username')),
            password: String(form.get('password')),
          }),
        },
      )

      const currentUser = await api<User>(
        '/api/v1/auth/me',
        result.access_token,
      )

      setToken(result.access_token)
      setUser(currentUser)

      const [report, config] = await Promise.all([
        api<Diagnostics>('/api/v1/diagnostics', result.access_token),
        api<Integrations>('/api/v1/operations/integrations', result.access_token),
      ])
      setDiagnostics(report)
      setIntegrations(config)
    })
  }

  async function loadPage(next: Page) {
    setPage(next)
    setMenuOpen(false)
    setRefreshKey(key => key + 1)

    await run(async () => {
      const config = await api<Integrations>('/api/v1/operations/integrations', token)
      setIntegrations(config)
      if (next === 'Overview') {
        setDiagnostics(null)
        setDiagnostics(await api<Diagnostics>(
          '/api/v1/diagnostics', token,
        ))
      }

      if (next === 'Kubernetes') {
        setKubernetes(null)
        if (['local', 'incluster'].includes(config.kubernetes)) setKubernetes(await api<KubernetesReport>(
          '/api/v1/kubernetes/report', token,
        ))
      }

      if (next === 'Incidents') {
        setSelected(null)
        setDetail(null)
        setTimeline(null)
        setIncidents(await api<Incident[]>(
          '/api/v1/incidents/?limit=20&offset=0', token,
        ))
      }

      if (next === 'History') {
        setHistoryDetail(null)
        setHistory(await api<History[]>(
          '/api/v1/history?limit=20&offset=0', token,
        ))
      }
      if (next === 'AWS Cloud') {
  setCloudReport(null)
  setCloudArchive(null)

  if (['demo', 'live'].includes(config.aws)) setCloudReport(await api<AWSReport>(
    '/api/v1/aws/report',
    token,
  ))
}
    })
  }

  async function askAI(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    await run(async () => {
      setAnswer(null)

      setAnswer(await api<AIResponse>(
        '/api/v1/ai/chat',
        token,
        json('POST', { question, source, provider, retrieval }),
      ))
    })
  }

  async function createIncident(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const formElement = event.currentTarget
    const form = new FormData(formElement)

    await run(async () => {
      await api(
        '/api/v1/incidents/',
        token,
        json('POST', {
          title: String(form.get('title')),
          description: String(form.get('description')),
          severity: String(form.get('severity')),
        }),
      )

      setIncidents(await api<Incident[]>(
        '/api/v1/incidents/?limit=20&offset=0', token,
      ))

      formElement.reset()
    })
  }

  async function inspectIncident(incident: Incident) {
    await run(async () => {
      setSelected(incident)
      setDetail(null)
      setTimeline(null)

      setDetail(await api(
        `/api/v1/incidents/${incident.id}`, token,
      ))

      setTimeline(await api(
        `/api/v1/incidents/${incident.id}/timeline`, token,
      ))
    })
  }

  async function updateIncident(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!selected) return

    const form = new FormData(event.currentTarget)

    await run(async () => {
      await api(
        `/api/v1/incidents/${selected.id}/status`,
        token,
        json('PATCH', {
          status: String(form.get('status')),
          note: String(form.get('note')),
          root_cause: form.get('root_cause') || undefined,
          resolution_summary: form.get('resolution_summary') || undefined,
        }),
      )

      const updated = await api<Incident[]>(
        '/api/v1/incidents/?limit=20&offset=0', token,
      )

      setIncidents(updated)
      setSelected(updated.find(x => x.id === selected.id) || null)

      setDetail(await api(
        `/api/v1/incidents/${selected.id}`, token,
      ))

      setTimeline(await api(
        `/api/v1/incidents/${selected.id}/timeline`, token,
      ))
    })
  }

  if (!user) {
    return (
      <div className="login-screen">
        <form className="login-card" onSubmit={login}>
          <div className="brand-mark">OP</div><h1>OpsPilot AI</h1>
          <p>Sign in to your operations workspace</p>

          {error && <div className="error" role="alert">{error}</div>}

          <label>Username
            <input name="username" autoComplete="username" required />
          </label>

          <label>Password
            <input
              name="password"
              type="password"
              autoComplete="current-password"
              required
            />
          </label>

          <button disabled={busy}>
            {busy ? 'Signing in...' : 'Sign in'}
          </button>
        </form>
      </div>
    )
  }

  const disks = diagnostics?.disk?.data
  const diskValues = disks?.map(d => d.usage_percent).filter(Number.isFinite) ?? []
  const diskUsage = diskValues.length ? Math.max(...diskValues) : undefined

  return (
    <div className="workspace">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">OP</span><div><h2>OpsPilot AI</h2><small>Infrastructure console</small></div></div>

        <button className="mobile-toggle secondary" aria-expanded={menuOpen} onClick={() => setMenuOpen(v => !v)}>Navigation {menuOpen ? "−" : "+"}</button>
        <nav className={menuOpen ? "open" : ""}>
          {pages.map(item => (
            <button
              key={item}
              className={page === item ? 'active' : ''}
              aria-current={page === item ? "page" : undefined}
              onClick={() => loadPage(item)}
              disabled={busy}
            >
              {({Overview:'◉', 'Service Health':'∿', Kubernetes:'⬡', 'AI Assistant':'✦', Incidents:'△', History:'◷', 'AWS Cloud':'☁', Pipeline:'⇄', Runbooks:'▤'}[item])} <span>{item}</span>
            </button>
          ))}
        </nav>

        <div className="account">
          <strong>{user.username}</strong>
          <small className="role-label">{user.role} · authenticated</small>
          <button disabled={busy} onClick={logout}>Sign out</button>
        </div>
      </aside>

      <main>
        <header>
          <div>
            <h1>{page}</h1>
            <span>{({Overview:"Host health and operational evidence", "Service Health":"API reliability and request telemetry", Kubernetes:"Namespace workload health", "AWS Cloud":"EC2 and CloudWatch observations", Incidents:"Investigation, resolution and RCA", History:"Persistent diagnostic snapshots", "AI Assistant":"Evidence-based troubleshooting", Pipeline:"CI/CD failure investigation", Runbooks:"Operational knowledge base"})[page]}</span>
          </div>

          <button disabled={busy} onClick={() => loadPage(page)}>
            ↻ Refresh
          </button>
        </header>

        {busy && <div className="notice" role="status">Processing request…</div>}
        {error && <div className="error" role="alert">{error}</div>}

        {page === 'Overview' && (
          <>
            <div className="overview-banner"><div><small className="eyebrow">MONITORED ENVIRONMENT</small><h2>{diagnostics?.system?.data?.hostname ?? "Host diagnostics"}</h2><p>{diagnostics?.system?.data?.operating_system ?? "Unknown OS"} · {diagnostics?.system?.data?.architecture ?? "Unknown architecture"} · Uptime {diagnostics?.uptime?.data?.uptime ?? "unavailable"}</p></div><div><span className={`status ${diagnostics?.health_analysis?.overall_health?.toLowerCase() ?? ""}`}>{diagnostics?.health_analysis?.overall_health ?? "UNKNOWN"}</span><p className="muted">{diagnostics?.timestamp ? new Date(diagnostics.timestamp).toLocaleString() : "Awaiting first collection"}</p></div></div>
            <div className="metrics">
              <Metric title="CPU usage"
                value={diagnostics?.cpu?.data?.cpu_usage_percent} />
              <Metric title="Memory usage"
                value={diagnostics?.memory?.data?.ram_usage_percent} />
              <Metric title="Highest disk usage" value={diskUsage} />
            </div>

            <section className="integration-strip" aria-label="Integration configuration">
              {[
                {name:"AWS", value:integrations?.aws, target:"AWS Cloud" as Page},
                {name:"Kubernetes", value:integrations?.kubernetes, target:"Kubernetes" as Page},
                {name:"AI provider", value:integrations?.llm_enabled ? "Local LLM" : "Offline rules", target:"AI Assistant" as Page},
                {name:"Storage", value:integrations?.database, target:"History" as Page},
              ].map(item => <button key={item.name} className="integration-item" onClick={() => loadPage(item.target)} disabled={busy}><span>{item.name}</span><strong>{item.value ?? "Unknown"}</strong><span className="integration-arrow">→</span></button>)}
            </section>
            <section className="panel">
              <div className="panel-heading"><div><h2>Health assessment</h2><p>{diagnostics?.health_analysis?.assessment_complete ? "CPU, memory and disk assessment complete" : "Some resource measurements may be unavailable"}</p></div></div>
              {diagnostics?.health_analysis?.findings?.length ? diagnostics.health_analysis.findings.map((finding, i) => <div className="finding compact" key={i}><strong>{finding.resource}{finding.device ? ` · ${finding.device}` : ""}</strong><span className={`status ${finding.status.toLowerCase()}`}>{finding.status}</span></div>) : <p className="muted">{diagnostics?.health_analysis?.overall_health === "NORMAL" ? "No resource threshold violations detected." : "No confirmed findings available."}</p>}

              <div className="actions">
                <button
                  disabled={!diagnostics}
                  onClick={() => downloadJson('diagnostics.json', diagnostics)}
                >
                  Download JSON
                </button>

                {canWrite && (
                  <button disabled={busy} onClick={() => run(async () => {
                    await api('/api/v1/history', token, { method: 'POST' })
                    setRefreshKey(key => key + 1)
                    setPage('History')
                    setHistory(await api<History[]>(
                      '/api/v1/history?limit=20&offset=0', token,
                    ))
                  })}>Save diagnostic snapshot</button>
                )}
                {canWrite && ['WARNING', 'CRITICAL'].includes(diagnostics?.health_analysis?.overall_health ?? '') && <button className="secondary" disabled={busy} onClick={() => run(async () => {
                  await api('/api/v1/incidents/from-diagnostics', token, json('POST', { source: 'system' }))
                  setIncidents(await api<Incident[]>('/api/v1/incidents/?limit=20&offset=0', token))
                  setPage('Incidents')
                })}>Create incident from diagnostics</button>}
              </div>

              <details>
                <summary>Full diagnostic data</summary>
                <RawData data={diagnostics} />
              </details>
            </section>
            <Trends token={token} refreshKey={refreshKey} onExpired={logout} />
            <div className="two-column">
              <section className="panel"><h2>Top processes by memory</h2>{diagnostics?.processes?.data?.length ? <div className="table-wrap"><table><thead><tr><th>Process</th><th>PID</th><th>Memory</th></tr></thead><tbody>{diagnostics.processes.data.map(p => <tr key={p.pid}><td>{p.name}</td><td>{p.pid}</td><td>{p.memory_percent.toFixed(2)}%</td></tr>)}</tbody></table></div> : <p className="muted">Process data unavailable.</p>}</section>
              <section className="panel"><h2>Network interfaces</h2>{diagnostics?.network?.data ? <><p className="muted">Cumulative since boot · sent {(diagnostics.network.data.bytes_sent / 1048576).toFixed(1)} MB · received {(diagnostics.network.data.bytes_received / 1048576).toFixed(1)} MB</p><div className="table-wrap"><table><thead><tr><th>Interface</th><th>Link</th></tr></thead><tbody>{diagnostics.network.data.interfaces.map(n => <tr key={n.interface}><td>{n.interface}</td><td><span className={`status ${n.is_up ? "normal" : "unknown"}`}>{n.is_up === null ? "UNKNOWN" : n.is_up ? "UP" : "DOWN"}</span></td></tr>)}</tbody></table></div></> : <p className="muted">Network data unavailable.</p>}</section>
            </div>
          </>
        )}

        {page === 'Service Health' && <ServiceHealth token={token} refreshKey={refreshKey} onExpired={logout} />}
        {page === 'Pipeline' && <PipelineAnalyzer token={token} onExpired={logout} />}
        {page === 'Runbooks' && <Runbooks token={token} refreshKey={refreshKey} onExpired={logout} />}

        {page === 'Kubernetes' && !kubernetes && !busy && <section className="panel"><h2>Connect a Kubernetes cluster</h2><p className="muted">Kubernetes monitoring is disabled or unavailable. Use the Helm deployment for namespace-scoped access, or configure a trusted local kubeconfig. See Setup.txt.</p></section>}
        {page === 'Kubernetes' && kubernetes && (
          <>
            <div className="metrics">
              {Object.entries(kubernetes.summary).map(([key, value]) => (
                <div className="panel" key={key}>
                  <span>{key.replaceAll('_', ' ')}</span>
                  <h2>{value}</h2>
                </div>
              ))}
            </div>

            <section className="panel">
              <div className="panel-heading"><h2>Namespace: {kubernetes.namespace}</h2><input aria-label="Filter pods" placeholder="Filter pods…" value={podSearch} onChange={e => setPodSearch(e.target.value)} /></div>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Pod</th>
                      <th>Phase</th>
                      <th>Ready</th><th>Restarts</th><th>Health</th>
                    </tr>
                  </thead>
                  <tbody>
                    {kubernetes.pods.filter(p => `${p.name} ${p.phase} ${p.health_status}`.toLowerCase().includes(podSearch.toLowerCase())).map(pod => (
                      <tr key={pod.name}>
                        <td>{pod.name}</td>
                        <td>{pod.phase}</td>
                        <td>{pod.ready ? "Yes" : "No"}</td><td>{pod.containers.reduce((n,c) => n+c.restart_count, 0)}</td><td><span className={`status ${pod.health_status.toLowerCase()}`}>{pod.health_status}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {kubernetes.truncated && <p className="notice">Collection capped at 100 objects per resource type.</p>}
              <details>
                <summary>Full Kubernetes report</summary>
                <RawData data={kubernetes} />
              </details>
            </section>
            <div className="two-column">
              <section className="panel"><h2>Deployments</h2>{kubernetes.deployments.length ? <div className="table-wrap"><table><thead><tr><th>Name</th><th>Ready / desired</th><th>Health</th></tr></thead><tbody>{kubernetes.deployments.map(d => <tr key={d.name}><td>{d.name}</td><td>{d.ready_replicas} / {d.desired_replicas}</td><td><span className={`status ${d.health_status.toLowerCase()}`}>{d.health_status}</span></td></tr>)}</tbody></table></div> : <p className="muted">No deployments in namespace.</p>}</section>
              <section className="panel"><h2>Pod findings</h2>{kubernetes.pods.some(p => p.findings.length) ? kubernetes.pods.flatMap(p => p.findings.map((f,i) => <article className="finding" key={p.name+i}><span className={`status ${f.severity.toLowerCase()}`}>{f.reason}</span><h3>{p.name}</h3><p>{f.recommendation}</p></article>)) : <p className="muted">No pod health findings returned.</p>}</section>
            </div>
            <section className="panel"><h2>Namespace events</h2>{kubernetes.events.length ? <div className="table-wrap"><table><thead><tr><th>Resource</th><th>Type</th><th>Reason</th><th>Count</th></tr></thead><tbody>{kubernetes.events.map((e,i) => <tr key={i}><td>{e.resource ?? "Unknown"}</td><td>{e.type}</td><td>{e.reason}</td><td>{e.count ?? "—"}</td></tr>)}</tbody></table></div> : <p className="muted">No recent events returned.</p>}</section>
          </>
        )}

        {page === 'AI Assistant' && (
          <section className="panel">
            <h2>Ask OpsPilot</h2>

            <form onSubmit={askAI}>
              <label>Data source
                <select value={source}
                  onChange={e => setSource(e.target.value)}>
                  <option value="knowledge">Knowledge base</option>
                  <option value="system">System diagnostics</option>
                  <option value="kubernetes" disabled={integrations?.kubernetes === "disabled"}>Kubernetes</option>
                </select>
              </label>

              <label>AI provider
                <select value={provider}
                  onChange={e => setProvider(e.target.value)}>
                  <option value="rules">Rule-based</option>
                  <option value="local_llm" disabled={!integrations?.llm_enabled}>Local LLM</option>
                </select>
              </label>

              <label>Retrieval
                <select value={retrieval}
                  onChange={e => setRetrieval(e.target.value)}>
                  <option value="keyword">Keyword</option>
                  <option value="semantic" disabled={!integrations?.rag_enabled}>Semantic RAG</option>
                </select>
              </label>

              <textarea
                value={question}
                onChange={e => setQuestion(e.target.value)}
                aria-label="Troubleshooting question"
                maxLength={500}
                placeholder="Why is CPU utilization high?"
                required
                rows={4}
              />

              <button disabled={busy}>Analyze</button>
            </form>

            {answer && (
              <div className="answer">
                <h3>Analysis</h3>
                <small>
                  {answer.mode} | {answer.retrieval_method || 'Default retrieval'}
                </small>
                <p>{answer.answer}</p>

                {answer.llm_status && (
                  <p>LLM status: {answer.llm_status}</p>
                )}

                {answer.llm_explanation && (
                  <>
                    <h3>Local AI explanation</h3>
                    <p>{answer.llm_explanation}</p>
                  </>
                )}

                <details>
                  <summary>Retrieved knowledge and evidence</summary>
                  <RawData data={answer} />
                </details>
              </div>
            )}
          </section>
        )}

        {page === 'Incidents' && (
          <>
            {canWrite && (
              <section className="panel">
                <h2>Create incident</h2>

                <form onSubmit={createIncident}>
                  <input aria-label="Incident title" name="title" placeholder="Incident title" minLength={5} maxLength={200}
                    required />

                  <textarea aria-label="Incident description" name="description"
                    placeholder="Incident description" minLength={10} maxLength={2000} required />

                  <select aria-label="Severity" name="severity">
                    <option>LOW</option>
                    <option>MEDIUM</option>
                    <option>HIGH</option>
                    <option>CRITICAL</option>
                  </select>

                  <button disabled={busy}>Create incident</button>
                </form>
              </section>
            )}

            <section className="panel">
              <div className="panel-heading"><h2>Incident records</h2><select aria-label="Filter incident status" value={incidentFilter} onChange={e => setIncidentFilter(e.target.value)}>{['All', 'OPEN', 'INVESTIGATING', 'RESOLVED', 'CLOSED'].map(status => <option key={status}>{status}</option>)}</select></div>

              {!incidents.length && <p>No incidents recorded.</p>}

              {incidents.filter(i => incidentFilter === "All" || i.status === incidentFilter).map(incident => (
                <button
                  className="record"
                  key={incident.id}
                  disabled={busy}
                  onClick={() => inspectIncident(incident)}
                >
                  {incident.incident_number} — {incident.title}
                  <small>{incident.severity} | {incident.status}</small>
                </button>
              ))}
            </section>

            {selected && (
              <section className="panel">
                <h2>{selected.title}</h2>
                <RawData data={detail} />

                <h3>Incident timeline</h3>
                <RawData data={timeline} />

                {canWrite && selected.status !== 'CLOSED' && (
                  <form onSubmit={updateIncident}>
                    <label>Next status
                      <select name="status">
                        {selected.status === 'OPEN' &&
                          <option>INVESTIGATING</option>}

                        {selected.status === 'INVESTIGATING' &&
                          <option>RESOLVED</option>}

                        {selected.status === 'RESOLVED' &&
                          <option>CLOSED</option>}
                      </select>
                    </label>

                    <textarea name="note" placeholder="Investigation note"
                      required />

                    {selected.status === 'INVESTIGATING' && (
                      <>
                        <textarea name="root_cause"
                          placeholder="Root cause assessment" required />
                        <textarea name="resolution_summary"
                          placeholder="Resolution summary" required />
                      </>
                    )}

                    <button disabled={busy}>Update status</button>
                  </form>
                )}

                <button disabled={busy} onClick={() => run(async () => {
                  const report = await api(
                    `/api/v1/incidents/${selected.id}/rca`, token,
                  )

                  downloadJson(`${selected.incident_number}-rca.json`, report)
                })}>
                  Download RCA report
                </button>
              </section>
            )}
          </>
        )}

        {page === 'History' && <Trends token={token} refreshKey={refreshKey} onExpired={logout} />}
        {page === 'History' && (
          <section className="panel">
            <h2>Diagnostic history</h2>

            {!history.length && <p>No diagnostic snapshots saved.</p>}

            {history.map(item => (
              <button
                className="record"
                key={item.id}
                disabled={busy}
                onClick={() => run(async () => {
                  setHistoryDetail(await api(
                    `/api/v1/history/${item.id}`, token,
                  ))
                })}
              >
                Report #{item.id} — {item.created_at}
                <small>{item.overall_health}</small>
              </button>
            ))}

            {historyDetail !== null && (
              <>
                <RawData data={historyDetail} />
                <button onClick={() =>
                  downloadJson('history-report.json', historyDetail)
                }>Download report</button>
              </>
            )}
          </section>
        )}

        {page === 'AWS Cloud' && !cloudReport && !busy && <section className="panel"><h2>AWS integration unavailable</h2><p className="muted">Set OPSPILOT_AWS_MODE=demo for sample EC2 data or live with an authorized AWS identity, then restart the backend.</p></section>}
        {page === 'AWS Cloud' && cloudReport && (
  <>
    <section className="panel">
      <h2>AWS Cloud Monitoring</h2>

      <p>Region: {cloudReport.region}</p>

      <p>Data mode: {cloudReport.mode.toUpperCase()}</p>

      {cloudReport.mode === 'demo' && (
        <div className="notice">
          Demonstration data. No live AWS resources.
        </div>
      )}

      {cloudReport.capped && (
        <p>Report reached its configured collection limit.</p>
      )}
    </section>

    <div className="metrics">
      {Object.entries(cloudReport.summary).map(
        ([key, value]) => (
          <div className="panel" key={key}>
            <span>{key.replaceAll('_', ' ')}</span>
            <h2>{value}</h2>
          </div>
        )
      )}
    </div>

    <section className="panel">
      <h2>EC2 Instances</h2>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Instance ID</th>
              <th>Type</th>
              <th>State</th>
              <th>CPU</th>
              <th>Health</th>
            </tr>
          </thead>

          <tbody>
            {cloudReport.instances.map(instance => (
              <tr key={instance.instance_id}>
                <td>{instance.instance_id}</td>
                <td>{instance.instance_type}</td>
                <td>{instance.state}</td>
                <td>
                  {instance.cpu_usage_percent === null
                    ? 'N/A'
                    : `${instance.cpu_usage_percent}%`}
                </td>
                <td><span className={`status ${instance.health_status.toLowerCase()}`}>{instance.health_status}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {cloudReport.instances.length === 0 && (
        <p>No matching EC2 instances found.</p>
      )}

      <div className="actions">
        <button onClick={() =>
          downloadJson('aws-report.json', cloudReport)
        }>
          Download report
        </button>

        {canWrite && cloudReport.mode === 'live' && (
          <button
            disabled={busy}
            onClick={() => run(async () => {
              setCloudArchive(null)

              setCloudArchive(await api(
                '/api/v1/aws/reports',
                token,
                { method: 'POST' },
              ))
            })}
          >
            Archive summary to S3
          </button>
        )}
      </div>

      {cloudArchive !== null && (
        <RawData data={cloudArchive} />
      )}

      <h3>Report limitations</h3>

      <ul>
        {cloudReport.limitations.map(item => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  </>
)}

      </main>
    </div>
  )
}