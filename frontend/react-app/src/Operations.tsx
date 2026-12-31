import { useEffect, useState } from 'react'
import { api, ApiError, json, downloadJson } from './api'

type Point = { id: number; timestamp: string; health: string; cpu: number | null; memory: number | null; disk: number | null }
type Runbook = { id: string; title: string; keywords: string[]; possible_cause: string; checks: string[]; recommendation: string }
type Finding = { id: string; category: string; matches: number; line_numbers: number[]; guidance: string }
type Analysis = { mode: string; line_count: number; findings: Finding[]; summary: string; limitations: string }

const metricSeries = [
  { key: 'cpu' as const, label: 'CPU', color: '#55d6be' },
  { key: 'memory' as const, label: 'Memory', color: '#8fa8ff' },
  { key: 'disk' as const, label: 'Disk', color: '#f8b86b' },
]

export function Trends({ token, refreshKey, onExpired }: { token: string; refreshKey: number; onExpired: () => void }) {
  const [points, setPoints] = useState<Point[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [limit, setLimit] = useState(30)
  useEffect(() => {
    let active = true
    api<{ points: Point[] }>(`/api/v1/operations/trends?limit=${limit}`, token)
      .then(r => { if (active) { setPoints(r.points); setError('') } })
      .catch(e => { if (active) { if (e instanceof ApiError && e.status === 401) onExpired(); else setError(String(e.message)) } })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [token, limit, refreshKey, onExpired])
  const width = 680, height = 205, left = 40, right = 658, top = 12, bottom = 181
  const x = (i: number) => points.length === 1 ? (left + right) / 2 : left + (right - left) * i / Math.max(1, points.length - 1)
  const y = (v: number) => bottom - (bottom - top) * v / 100
  return <section className="panel trend-panel">
    <div className="panel-heading"><div><h2>Resource history</h2><p>Saved diagnostic snapshots · sample intervals may vary</p></div>
      <select aria-label="Snapshot limit" value={limit} onChange={e => { setLoading(true); setLimit(Number(e.target.value)) }}><option value={30}>Last 30</option><option value={100}>Last 100</option></select></div>
    {loading ? <p className="muted">Loading saved samples…</p> : error ? <p className="error" role="alert">{error}</p> : !points.length ? <div className="empty-state">No snapshots yet. Save a diagnostic snapshot to populate this chart.</div> : <>
      <div className="legend">{metricSeries.map(s => <span key={s.key}><i style={{ background: s.color }} />{s.label}</span>)}</div>
      <svg className="trend-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="CPU, memory and disk utilization across saved snapshots">
        {[0, 25, 50, 75, 100].map(v => <g key={v}><line x1={left} y1={y(v)} x2={right} y2={y(v)} stroke="var(--line)" strokeDasharray="4 4"/><text x={left - 8} y={y(v) + 4} textAnchor="end">{v}%</text></g>)}
        {metricSeries.map(s => <g key={s.key}>
          {points.map((p, i) => { const v = p[s.key], prev = points[i - 1]?.[s.key]; return v == null ? null : <g key={p.id}>
            {i > 0 && prev != null && <line x1={x(i - 1)} y1={y(prev)} x2={x(i)} y2={y(v)} stroke={s.color} strokeWidth={2.5} />}
            <circle cx={x(i)} cy={y(v)} r={3.5} fill={s.color}><title>{s.label}: {v}% · {p.timestamp}</title></circle>
          </g> })}
        </g>)}
      </svg>
      <div className="chart-footer"><span>{new Date(points[0].timestamp).toLocaleString()}</span><span>{points.length} samples</span><span>{new Date(points[points.length - 1].timestamp).toLocaleString()}</span></div>
      <button className="secondary" onClick={() => downloadJson('resource-trends.json', points)}>Export samples</button>
    </>}
  </section>
}

export function PipelineAnalyzer({ token, onExpired }: { token: string; onExpired: () => void }) {
  const [log, setLog] = useState('')
  const [result, setResult] = useState<Analysis | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function analyze() {
    setBusy(true); setError(''); setResult(null)
    try { setResult(await api<Analysis>('/api/v1/operations/pipeline/analyze', token, json('POST', { log }))) }
    catch (e) { if (e instanceof ApiError && e.status === 401) onExpired(); else setError(e instanceof Error ? e.message : 'Analysis failed') }
    finally { setBusy(false) }
  }
  return <>
    <section className="panel"><div className="panel-heading"><div><h2>CI/CD failure analyzer</h2><p>Detect common build, deployment, connectivity and configuration failures.</p></div><span className="status">Read-only</span></div>
      <form onSubmit={e => { e.preventDefault(); void analyze() }}>
        <label>Sanitized pipeline logs<textarea rows={12} value={log} onChange={e => setLog(e.target.value)} maxLength={100000} required placeholder="Paste a sanitized build or deployment log…" /></label>
        <p className="muted">Remove credentials and confidential data before pasting. Analysis runs on your OpsPilot backend; original log lines are never included in the output.</p>
        <div className="actions"><button disabled={busy || !log.trim()}>{busy ? 'Analyzing…' : 'Analyze failure'}</button><button className="secondary" type="button" disabled={busy} onClick={() => { setLog('Build started\nERROR: Module not found: example-package\nError: Permission denied\nDeployment failed\n'); setResult(null); setError('') }}>Load sample</button><button className="secondary" type="button" disabled={busy} onClick={() => { setLog(''); setResult(null); setError('') }}>Clear</button></div>
      </form>{error && <div className="error" role="alert">{error}</div>}
    </section>
    {result && <section className="panel"><div className="panel-heading"><div><h2>Investigation results</h2><p>{result.line_count} lines inspected · {result.mode}</p></div><button className="secondary" onClick={() => downloadJson('pipeline-analysis.json', result)}>Export JSON</button></div><p>{result.summary}</p>
      {result.findings.map(f => <article className="finding" key={f.id}><span className="status warning">{f.id} · {f.matches} {f.matches === 1 ? "match" : "matches"}</span><h3>{f.category}</h3><p>{f.guidance}</p><small>Matching line numbers: {f.line_numbers.join(', ')}{f.matches > f.line_numbers.length ? ' (first 20)' : ''}</small></article>)}
      <p className="muted">{result.limitations}</p></section>}
  </>
}

export function Runbooks({ token, refreshKey, onExpired }: { token: string; refreshKey: number; onExpired: () => void }) {
  const [items, setItems] = useState<Runbook[]>([])
  const [query, setQuery] = useState('')
  const [error, setError] = useState('')
  const [loadedKey, setLoadedKey] = useState<number | null>(null)
  const loading = loadedKey !== refreshKey
  useEffect(() => {
    let active = true
    api<Runbook[]>('/api/v1/operations/runbooks', token)
      .then(r => { if (active) { setItems(r); setError('') } })
      .catch(e => { if (active) { if (e instanceof ApiError && e.status === 401) onExpired(); else setError(String(e.message)) } })
      .finally(() => { if (active) setLoadedKey(refreshKey) })
    return () => { active = false }
  }, [token, refreshKey, onExpired])
  const filtered = items.filter(item => [item.id, item.title, ...item.keywords].join(' ').toLowerCase().includes(query.toLowerCase()))
  return <section className="panel"><div className="panel-heading"><div><h2>Operational runbooks</h2><p>Search troubleshooting guidance included in the local knowledge base.</p></div><span className="status">{filtered.length} runbooks</span></div>
    <input aria-label="Search runbooks" placeholder="Search CPU, memory, Kubernetes…" value={query} onChange={e => setQuery(e.target.value)} />
    {loading ? <p className="muted">Loading runbooks…</p> : error ? <p className="error" role="alert">{error}</p> : !filtered.length ? <p className="empty-state">No matching runbooks.</p> : <div className="runbook-grid">{filtered.map(item => <article key={item.id} className="finding"><small className="eyebrow">{item.id}</small><h3>{item.title}</h3><p>{item.possible_cause}</p><ol>{item.checks.map(check => <li key={check}>{check}</li>)}</ol><p className="recommendation">{item.recommendation}</p></article>)}</div>}
  </section>
}

type ServiceRoute = {route: string; requests: number; errors: number; duration_seconds: number; observations: number}
export function ServiceHealth({token, refreshKey, onExpired}: {token: string; refreshKey: number; onExpired: () => void}) {
  const [rows, setRows] = useState<ServiceRoute[]>([])
  const [error, setError] = useState('')
  const [ready, setReady] = useState<string>('Checking')
  const [loaded, setLoaded] = useState(false)
  useEffect(() => {
    let active = true
    Promise.allSettled([api<{routes: ServiceRoute[]}>('/api/v1/operations/service', token), api<{status:string}>('/ready')]).then(([result, readiness]) => {
      if (!active) return
      setReady(readiness.status === 'fulfilled' ? readiness.value.status : 'Unavailable')
      if (result.status === 'fulfilled') { setRows(result.value.routes); setError(''); setLoaded(true) }
      else if (result.reason instanceof ApiError && result.reason.status === 401) onExpired()
      else { setRows([]); setLoaded(false); setError(result.reason instanceof Error ? result.reason.message : 'Service metrics unavailable') }
    })
    return () => { active = false }
  }, [token, refreshKey, onExpired])
  const total = rows.reduce((n,r) => n+r.requests, 0)
  const failed = rows.reduce((n,r) => n+r.errors, 0)
  const latency = rows.reduce((n,r) => n+r.duration_seconds, 0)
  const observations = rows.reduce((n,r) => n+r.observations, 0)
  return <>
    {error && <div className="error" role="alert">{error}</div>}
    <div className="metrics">
      <div className="panel"><span>Database readiness</span><h2><span className={`status ${ready === 'ready' ? 'normal' : 'unknown'}`}>{ready}</span></h2></div>
      <div className="panel"><span>HTTP requests</span><h2>{loaded ? total.toLocaleString() : '—'}</h2></div>
      <div className="panel"><span>HTTP 5xx ratio</span><h2>{total ? (failed/total*100).toFixed(2)+'%' : '—'}</h2></div>
      <div className="panel"><span>Mean latency</span><h2>{observations ? (latency/observations*1000).toFixed(1)+' ms' : '—'}</h2></div>
    </div>
    <section className="panel"><div className="panel-heading"><div><h2>API route telemetry</h2><p>Current API process · counters reset on restart</p></div><button className="secondary" disabled={!loaded} onClick={() => downloadJson('service-metrics.json', rows)}>Export JSON</button></div>
      {rows.length ? <div className="table-wrap"><table><thead><tr><th>Route</th><th>Requests</th><th>5xx</th><th>Mean latency</th></tr></thead><tbody>{rows.map(r => <tr key={r.route}><td className="mono">{r.route}</td><td>{r.requests}</td><td>{r.errors}</td><td>{r.observations ? (r.duration_seconds/r.observations*1000).toFixed(1)+' ms' : '—'}</td></tr>)}</tbody></table></div> : <div className="empty-state">{error ? 'Service metrics unavailable.' : loaded ? 'No completed requests recorded.' : 'Loading service metrics…'}</div>}
    </section>
    <section className="panel"><h2>Time-series monitoring</h2><p className="muted">Prometheus and Grafana are optional local services. Start the monitoring Compose profile using Setup.txt. The provisioned dashboard provides rates, p95 latency, error ratio and scrape availability.</p><div className="actions"><a className="external-link" href="/metrics" target="_blank" rel="noreferrer">Prometheus exposition ↗</a><a className="external-link" href="/docs" target="_blank" rel="noreferrer">API documentation ↗</a></div></section>
  </>
}
