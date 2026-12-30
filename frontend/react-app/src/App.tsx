import { useState, type FormEvent } from 'react'
import { api, ApiError, json, downloadJson } from './api'
import './App.css'

type Page = 'Overview' | 'Kubernetes' |
  'AI Assistant' | 'Incidents' | 'History' | 'AWS Cloud'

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
  health_analysis?: { overall_health: string }
  [key: string]: unknown
}

type KubernetesReport = {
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
  knowledge?: unknown[]
}

const pages: Page[] = [
  'Overview',
  'Kubernetes',
  'AI Assistant',
  'Incidents',
  'History',
  'AWS Cloud',
]

function Metric({ title, value }: {
  title: string
  value?: number
}) {
  const valid = typeof value === 'number' && Number.isFinite(value)

  return (
    <div className="panel">
      <span>{title}</span>
      <h2>{valid ? `${value.toFixed(1)}%` : 'Unavailable'}</h2>
      <progress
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

  function logout() {
    setToken('')
    setUser(null)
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
    setCloudReport(null)
    setCloudArchive(null)
    setPage('Overview')
  }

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

      setDiagnostics(await api<Diagnostics>(
        '/api/v1/diagnostics',
        result.access_token,
      ))
    })
  }

  async function loadPage(next: Page) {
    setPage(next)

    await run(async () => {
      if (next === 'Overview') {
        setDiagnostics(await api<Diagnostics>(
          '/api/v1/diagnostics', token,
        ))
      }

      if (next === 'Kubernetes') {
        setKubernetes(await api<KubernetesReport>(
          '/api/v1/kubernetes/report', token,
        ))
      }

      if (next === 'Incidents') {
        setIncidents(await api<Incident[]>(
          '/api/v1/incidents/?limit=20&offset=0', token,
        ))
      }

      if (next === 'History') {
        setHistory(await api<History[]>(
          '/api/v1/history?limit=20&offset=0', token,
        ))
      }
      if (next === 'AWS Cloud') {
  setCloudReport(null)
  setCloudArchive(null)

  setCloudReport(await api<AWSReport>(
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
          <h1>OpsPilot AI</h1>
          <p>Sign in to your operations workspace</p>

          {error && <div className="error">{error}</div>}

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
  const diskUsage = disks?.length
    ? Math.max(...disks.map(d => d.usage_percent))
    : undefined

  return (
    <div className="workspace">
      <aside className="sidebar">
        <h2>OpsPilot AI</h2>
        <small>Version 1.0.0</small>

        <nav>
          {pages.map(item => (
            <button
              key={item}
              className={page === item ? 'active' : ''}
              onClick={() => loadPage(item)}
              disabled={busy}
            >
              {item}
            </button>
          ))}
        </nav>

        <div className="account">
          <strong>{user.username}</strong>
          <small>{user.role}</small>
          <button disabled={busy} onClick={logout}>Sign out</button>
        </div>
      </aside>

      <main>
        <header>
          <div>
            <h1>{page}</h1>
            <span>Operations workspace</span>
          </div>

          <button disabled={busy} onClick={() => loadPage(page)}>
            Refresh
          </button>
        </header>

        {busy && <div className="notice">Processing request...</div>}
        {error && <div className="error">{error}</div>}

        {page === 'Overview' && (
          <>
            <div className="metrics">
              <Metric title="CPU usage"
                value={diagnostics?.cpu?.data?.cpu_usage_percent} />
              <Metric title="Memory usage"
                value={diagnostics?.memory?.data?.ram_usage_percent} />
              <Metric title="Highest disk usage" value={diskUsage} />
            </div>

            <section className="panel">
              <h2>System health</h2>
              <span className="status">
                {diagnostics?.health_analysis?.overall_health ?? 'UNKNOWN'}
              </span>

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
                    setPage('History')
                    setHistory(await api<History[]>(
                      '/api/v1/history?limit=20&offset=0', token,
                    ))
                  })}>Save diagnostic snapshot</button>
                )}
              </div>

              <details>
                <summary>Full diagnostic data</summary>
                <RawData data={diagnostics} />
              </details>
            </section>
          </>
        )}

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
              <h2>Namespace: {kubernetes.namespace}</h2>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Pod</th>
                      <th>Phase</th>
                      <th>Health</th>
                    </tr>
                  </thead>
                  <tbody>
                    {kubernetes.pods.map(pod => (
                      <tr key={pod.name}>
                        <td>{pod.name}</td>
                        <td>{pod.phase}</td>
                        <td>{pod.health_status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <details>
                <summary>Full Kubernetes report</summary>
                <RawData data={kubernetes} />
              </details>
            </section>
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
                  <option value="kubernetes">Kubernetes</option>
                </select>
              </label>

              <label>AI provider
                <select value={provider}
                  onChange={e => setProvider(e.target.value)}>
                  <option value="rules">Rule-based</option>
                  <option value="local_llm">Local LLM</option>
                </select>
              </label>

              <label>Retrieval
                <select value={retrieval}
                  onChange={e => setRetrieval(e.target.value)}>
                  <option value="keyword">Keyword</option>
                  <option value="semantic">Semantic RAG</option>
                </select>
              </label>

              <textarea
                value={question}
                onChange={e => setQuestion(e.target.value)}
                placeholder="Why is my Kubernetes pod failing?"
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
                  <input name="title" placeholder="Incident title"
                    required />

                  <textarea name="description"
                    placeholder="Incident description" required />

                  <select name="severity">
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
              <h2>Incident records</h2>

              {!incidents.length && <p>No incidents recorded.</p>}

              {incidents.map(incident => (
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
                <td>{instance.health_status}</td>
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