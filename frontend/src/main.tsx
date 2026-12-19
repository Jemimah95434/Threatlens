import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, LineChart, Line, CartesianGrid, Legend } from "recharts";
import { Shield, Grid3x3, ArrowLeftRight, Users, AlertTriangle, Search, Layers, CheckCircle2, TrendingUp, Target, Clock, Database, ChartBar, Eye, Gauge } from "lucide-react";

import { StrictMode, useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type HadoopRow = {
  ip: string;
  total_requests: number;
  failed_requests: number;
};

type AnalyticsSummary = {
  total_candidates: number;
  bad_ips: number;
  base_rate: number;
  best_by_auc: string;
  threshold: number;
  type_counts: Record<string, number>;
  train_windows: string[];
  test_windows: string[];
  lambda_global: number;
  lambda_per_type: Record<string, number>;
};

type MetricsEntry = {
  auc?: number;
  "precision@10"?: number;
  "precision@50"?: number;
  "precision@100"?: number;
};

type MetricsData = {
  metrics: Record<string, MetricsEntry>;
  meta?: Record<string, any>;
};

type ScoreRow = {
  ip: string;
  type: string;
  score_no_decay: number;
  score_global_decay: number;
  score_per_type_decay: number;
  score_baseline_last_window: number;
  train_failures: number;
  test_failures: number;
  bad: boolean;
  tier: string;
};

type BenchmarkData = {
  mapreduce_seconds: number;
  aggregation_seconds: number;
  results_identical: boolean;
  ips: number;
  note: string;
};

type CleaningReport = {
  raw_total: number;
  unparsable_dropped: number;
  duplicates_dropped: number;
  clean_total: number;
  bot_requests: number;
  bot_share_pct: number;
};

type DataSummary = {
  status: Record<string, number>;
  top_failing_paths: [string, number][];
  bots: Record<string, number>;
};

const pages = [
  { id: "overview", label: "Overview", icon: "shield" },
  { id: "hadoop", label: "IP Summary", icon: "grid" },
  { id: "suspicious", label: "Suspicious IPs", icon: "alert" },
  { id: "ip-explorer", label: "IP Explorer", icon: "search" },
  { id: "evaluation", label: "Model Evaluation", icon: "check" },
  { id: "bot-human", label: "Bot Traffic", icon: "users" },
  { id: "quality", label: "Data Quality", icon: "database" },
  { id: "charts", label: "Charts", icon: "chart" },
];

function Icon({ name }: { name: string }) {
  const common = { width: 16, height: 16, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.7, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  switch (name) {
    case "shield":
      return <svg {...common}><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" /></svg>;
    case "grid":
      return <svg {...common}><rect x="3" y="3" width="7" height="7" /><rect x="14" y="3" width="7" height="7" /><rect x="14" y="14" width="7" height="7" /><rect x="3" y="14" width="7" height="7" /></svg>;
    case "alert":
      return <svg {...common}><path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" /><line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" /></svg>;
    case "search":
      return <svg {...common}><circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" /></svg>;
    case "check":
      return <svg {...common}><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" /></svg>;
    case "users":
      return <svg {...common}><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M23 21v-2a4 4 0 0 0-3-3.87" /><path d="M16 3.13a4 4 0 0 1 0 7.75" /></svg>;
    case "database":
      return <svg {...common}><ellipse cx="12" cy="5" rx="9" ry="3" /><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3" /><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5" /></svg>;
    case "chart":
      return <svg {...common}><line x1="18" y1="20" x2="18" y2="10" /><line x1="12" y1="20" x2="12" y2="4" /><line x1="6" y1="20" x2="6" y2="14" /></svg>;
    default:
      return <svg {...common}><circle cx="12" cy="12" r="10" /></svg>;
  }
}

function formatNum(n: number | undefined | null) {
  if (n === undefined || n === null) return "0";
  return n.toLocaleString();
}

function pct(a: number, b: number) {
  if (!b) return "0.00";
  return ((a / b) * 100).toFixed(2);
}

function App() {
  const [page, setPage] = useState("overview");
  const [hadoopRows, setHadoopRows] = useState<HadoopRow[]>([]);
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [metrics, setMetrics] = useState<MetricsData | null>(null);
  const [scores, setScores] = useState<ScoreRow[]>([]);
  const [charts, setCharts] = useState<string[]>([]);
  const [benchmark, setBenchmark] = useState<BenchmarkData | null>(null);
  const [cleaning, setCleaning] = useState<CleaningReport | null>(null);
  const [dataSummary, setDataSummary] = useState<DataSummary | null>(null);
  const [ipFilter, setIpFilter] = useState("");
  const [ipQuery, setIpQuery] = useState("");
  const [ipSearched, setIpSearched] = useState("");
  const [suspiciousLimit, setSuspiciousLimit] = useState(10);

  useEffect(() => {
    Promise.all([
      fetch("/api/hadoop/ip-summary?limit=500").then((r) => (r.ok ? r.json() : [])).catch(() => []),
      fetch("/api/analytics/summary").then((r) => (r.ok ? r.json() : null)).catch(() => null),
      fetch("/api/analytics/metrics").then((r) => (r.ok ? r.json() : null)).catch(() => null),
      fetch("/api/analytics/scores?limit=2000").then((r) => (r.ok ? r.json() : [])).catch(() => []),
      fetch("/api/analytics/charts").then((r) => (r.ok ? r.json() : { charts: [] })).catch(() => ({ charts: [] })),
      fetch("/outputs/benchmark.json").then((r) => (r.ok ? r.json() : null)).catch(() => null),
      fetch("/outputs/cleaning_report.json").then((r) => (r.ok ? r.json() : null)).catch(() => null),
      fetch("/outputs/summary.json").then((r) => (r.ok ? r.json() : null)).catch(() => null),
    ]).then(([hr, s, m, sc, ch, bm, cl, ds]) => {
      setHadoopRows(hr || []);
      setSummary(s || null);
      setMetrics(m || null);
      setScores(sc || []);
      setCharts(ch?.charts || []);
      setBenchmark(bm || null);
      setCleaning(cl || null);
      setDataSummary(ds || null);
    });
  }, []);

  const totalHadoopReq = useMemo(() => hadoopRows.reduce((a, b) => a + (b.total_requests || 0), 0), [hadoopRows]);
  const totalHadoopFail = useMemo(() => hadoopRows.reduce((a, b) => a + (b.failed_requests || 0), 0), [hadoopRows]);
  const typeColors: Record<string, string> = { burst: "#f59e0b", constant: "#22d3ee", intermittent: "#a855f7" };

  const sortedScores = useMemo(() => [...scores].sort((a, b) => (b.score_per_type_decay || 0) - (a.score_per_type_decay || 0)), [scores]);

  const ipScore = scores.find((r) => r.ip === ipSearched);
  const ipHadoop = hadoopRows.find((r) => r.ip === ipSearched);

  function handleIpSearch(e: React.FormEvent) {
    e.preventDefault();
    setIpSearched(ipQuery.trim());
  }

  const filteredHadoop = useMemo(() => {
    const q = ipFilter.trim().toLowerCase();
    if (!q) return hadoopRows;
    return hadoopRows.filter((r) => r.ip.toLowerCase().includes(q));
  }, [hadoopRows, ipFilter]);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-logo">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
              <path d="M12 3L4 6V12C4 16.418 7.582 20 12 20C16.418 20 20 16.418 20 12V6L12 3Z" stroke="white" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
              <path d="M12 11V15" stroke="white" strokeWidth="1.6" strokeLinecap="round" />
              <circle cx="12" cy="9" r="1" fill="white" />
            </svg>
          </div>
          <div className="brand-text">
            <span className="brand-title">ThreatLens</span>
            <span className="brand-subtitle">Security Analytics</span>
          </div>
        </div>
        <div>
          <nav className="nav-list">
            {pages.map((p) => (
              <div key={p.id} className={"nav-item" + (page === p.id ? " active" : "")} onClick={() => setPage(p.id)}>
                <span className="nav-item-icon"><Icon name={p.icon} /></span>
                <span className="nav-item-label">{p.label}</span>
              </div>
            ))}
          </nav>
        </div>
        <div className="sidebar-footer">
          <div className="status-pill">
            <span className="status-pulse" />
            <div className="status-text">
              <span className="status-title">Pipeline Online</span>
              <span className="status-subtitle">MongoDB  FastAPI</span>
            </div>
          </div>
        </div>
      </aside>

      <main className="content page-transition" key={page}>
        {page === "overview" && (
          <>
            <section className="hero">
              <div className="hero-grid">
                <div>
                  <div className="hero-kicker">
                    <span className="hero-kicker-line" />
                    <span>Web-Log Threat Scoring</span>
                    <span className="hero-kicker-line" />
                  </div>
                  <h1 className="hero-title">ThreatLens Dashboard</h1>
                  <p className="hero-subtitle">
                    End-to-end Big Data pipeline using MongoDB MapReduce to detect suspicious IPs using behaviour classification, decay-weighted scoring and fair train/test evaluation.
                  </p>
                  <div className="hero-meta">
                    <div className="hero-pill"><Icon name="grid" /><span>MongoDB MapReduce</span></div>
                    <div className="hero-pill"><Icon name="swap" /><span>MongoDB Analytics</span></div>
                    <div className="hero-pill"><Icon name="shield" /><span>Decay Scoring</span></div>
                  </div>
                </div>
                <div className="hero-visual">
                  <div className="hero-visual-card graphic-card">
                    <img src="/threat-overview.png" alt="Threat intelligence graphic" className="hero-graphic" />
                  </div>
                </div>
              </div>
            </section>

            <section className="panel">
              <div className="panel-inner">
                <div className="panel-header">
                  <div className="panel-title-group">
                    <div className="eyebrow"><span className="eyebrow-dot" /><span>Key Metrics</span></div>
                    <h2 className="panel-title">Pipeline Overview</h2>
                    <p className="panel-subtitle">Live data pulled from MongoDB and analytical results generated by the pipeline.</p>
                  </div>
                </div>
                <div className="kpi-grid">
                  <article className="kpi-card">
                    <div className="kpi-label"><Icon name="grid" /><span>IPs Summarized</span></div>
                    <div className="kpi-value">{formatNum(hadoopRows.length)}</div>
                    <p className="kpi-footnote">Distinct IPs from per-IP batch summary</p>
                  </article>
                  <article className="kpi-card">
                    <div className="kpi-label"><Icon name="layers" /><span>MR Candidates</span></div>
                    <div className="kpi-value">{formatNum(summary?.total_candidates)}</div>
                    <p className="kpi-footnote">IPs with failures in training windows</p>
                  </article>
                  <article className="kpi-card danger">
                    <div className="kpi-label"><Icon name="alert" /><span>Bad IPs</span></div>
                    <div className="kpi-value">{formatNum(summary?.bad_ips)}</div>
                    <p className="kpi-footnote">&gt;= {summary?.threshold || 10} failures in held-out test windows</p>
                  </article>
                  <article className="kpi-card">
                    <div className="kpi-label"><Icon name="chart" /><span>Total Requests</span></div>
                    <div className="kpi-value">{formatNum(totalHadoopReq)}</div>
                    <p className="kpi-footnote">Aggregated from per-IP request summary</p>
                  </article>
                  <article className="kpi-card danger">
                    <div className="kpi-label"><Icon name="alert" /><span>Failed Requests</span></div>
                    <div className="kpi-value">{formatNum(totalHadoopFail)}</div>
                    <p className="kpi-footnote">HTTP status &gt;= 400 from request summary</p>
                  </article>
                  <article className="kpi-card">
                    <div className="kpi-label"><Icon name="trend" /><span>Best by AUC</span></div>
                    <div className="kpi-value kpi-value-text">{summary?.best_by_auc?.split(":")[0] || "N/A"}</div>
                    <p className="kpi-footnote">Selected by fair evaluation on test set</p>
                  </article>
                </div>
              </div>
            </section>

            <section className="panel">
              <div className="panel-inner">
                <div className="panel-header">
                  <div className="panel-title-group">
                    <div className="eyebrow"><span className="eyebrow-dot" /><span>Behaviour Classification</span></div>
                    <h2 className="panel-title">Training-Time Behaviour Types</h2>
                    <p className="panel-subtitle">IPs classified as Burst / Constant / Intermittent based on failure distribution across 6-hour training windows.</p>
                  </div>
                </div>
                <div className="behav-grid">
                  {["burst", "constant", "intermittent"].map((t) => (
                    <article key={t} className={"behav-card " + t}>
                      <span className="behav-label" style={{ color: typeColors[t] }}>{t.toUpperCase()}</span>
                      <span className="behav-value" style={{ color: typeColors[t] }}>{formatNum(summary?.type_counts?.[t])}</span>
                      <span className="behav-footnote">IPs classified in training split</span>
                    </article>
                  ))}
                </div>
              </div>
            </section>
          </>
        )}

        {page === "hadoop" && (
          <section className="panel">
            <div className="panel-inner">
              <div className="panel-header">
                <div className="panel-title-group">
                  <div className="eyebrow"><span className="eyebrow-dot" /><span>Request Summary</span></div>
                  <h2 className="panel-title">IP Summary</h2>
                  <p className="panel-subtitle">Per-IP request totals (precomputed batch, stored in MongoDB).</p>
                </div>
                <div className="panel-actions">
                  <input
                    type="text"
                    placeholder="Filter IP..."
                    value={ipFilter}
                    onChange={(e) => setIpFilter(e.target.value)}
                    className="search-input"
                  />
                </div>
              </div>
              <div className="page-graphic fade-in">
                <img src="/threat-hadoop.png" alt="IP summary graphic" className="section-graphic" />
              </div>
              <div className="table-shell">
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>IP Address</th>
                        <th>Total Requests</th>
                        <th>Failed Requests (=400)</th>
                        <th>Failure Rate</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredHadoop.map((row) => (
                        <tr key={row.ip}>
                          <td className="td-ip">{row.ip}</td>
                          <td className="td-mono">{row.total_requests.toLocaleString()}</td>
                          <td className="td-mono td-fail">{row.failed_requests.toLocaleString()}</td>
                          <td className="td-mono">{pct(row.failed_requests, row.total_requests)}%</td>
                        </tr>
                      ))}
                      {filteredHadoop.length === 0 && (
                        <tr><td colSpan={4} className="muted">No matching IPs found.</td></tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </section>
        )}

        {page === "suspicious" && (
          <section className="panel">
            <div className="panel-inner">
              <div className="panel-header">
                <div className="panel-title-group">
                  <div className="eyebrow"><span className="eyebrow-dot" /><span>Threat Ranking</span></div>
                  <h2 className="panel-title">Top Suspicious IPs</h2>
                  <p className="panel-subtitle">Ranked by per-type decay score with behaviour type, train/test failures and risk tier.</p>
                </div>
                <div className="panel-actions">
                  <label className="muted" htmlFor="suspicious-limit">Rows</label>
                  <select
                    id="suspicious-limit"
                    className="select-input"
                    value={suspiciousLimit}
                    onChange={(e) => setSuspiciousLimit(Number(e.target.value))}
                  >
                    {[10, 20, 50, 100, 200].map((n) => (
                      <option key={n} value={n}>{n}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="table-shell">
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Rank</th>
                        <th>IP</th>
                        <th>Behaviour</th>
                        <th>Per-Type Decay Score</th>
                        <th>Train Fails</th>
                        <th>Test Fails</th>
                        <th>Tier</th>
                        <th>Bad</th>
                      </tr>
                    </thead>
                    <tbody>
                      {sortedScores.slice(0, suspiciousLimit).map((row, i) => (
                        <tr key={row.ip}>
                          <td className="td-mono">{i + 1}</td>
                          <td className="td-ip">{row.ip}</td>
                          <td style={{ color: typeColors[row.type] || "#22d3ee" }}>{row.type?.toUpperCase()}</td>
                          <td className="td-mono" style={{ color: "#67e8f9" }}>{row.score_per_type_decay?.toFixed(2)}</td>
                          <td className="td-mono">{row.train_failures}</td>
                          <td className={"td-mono " + (row.test_failures > 0 ? "td-fail" : "")}>{row.test_failures}</td>
                          <td><span className="chip">{row.tier}</span></td>
                          <td>{row.bad ? "?" : "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </section>
        )}

        {page === "ip-explorer" && (
          <section className="panel">
            <div className="panel-inner">
              <div className="panel-header">
                <div className="panel-title-group">
                  <div className="eyebrow"><span className="eyebrow-dot" /><span>IP Explorer</span></div>
                  <h2 className="panel-title">Search IP Details</h2>
                  <p className="panel-subtitle">Enter a full IP address to view its IP summary and threat-scoring details.</p>
                </div>
              </div>
              <form className="search-bar" onSubmit={handleIpSearch}>
                <input
                  type="text"
                  placeholder="e.g. 192.168.1.10"
                  value={ipQuery}
                  onChange={(e) => setIpQuery(e.target.value)}
                  className="search-input"
                />
                <button type="submit" className="btn-primary">Search</button>
              </form>

              {ipSearched && (
                <div className="result-grid">
                  {ipScore || ipHadoop ? (
                    <>
                      <article className="result-card">
                        <div className="result-title">IP Summary</div>
                        {ipHadoop ? (
                          <dl className="result-list">
                            <div><dt>IP</dt><dd className="td-ip">{ipHadoop.ip}</dd></div>
                            <div><dt>Total Requests</dt><dd className="td-mono">{ipHadoop.total_requests.toLocaleString()}</dd></div>
                            <div><dt>Failed Requests</dt><dd className="td-mono td-fail">{ipHadoop.failed_requests.toLocaleString()}</dd></div>
                            <div><dt>Failure Rate</dt><dd className="td-mono">{pct(ipHadoop.failed_requests, ipHadoop.total_requests)}%</dd></div>
                          </dl>
                        ) : (
                          <p className="muted">No IP summary found for this IP.</p>
                        )}
                      </article>
                      <article className="result-card">
                        <div className="result-title">Threat Scoring</div>
                        {ipScore ? (
                          <dl className="result-list">
                            <div><dt>IP</dt><dd className="td-ip">{ipScore.ip}</dd></div>
                            <div><dt>Behaviour</dt><dd style={{ color: typeColors[ipScore.type] || "#22d3ee" }}>{ipScore.type?.toUpperCase()}</dd></div>
                            <div><dt>Per-Type Decay Score</dt><dd className="td-mono">{ipScore.score_per_type_decay?.toFixed(2)}</dd></div>
                            <div><dt>Train Failures</dt><dd className="td-mono">{ipScore.train_failures}</dd></div>
                            <div><dt>Test Failures</dt><dd className={"td-mono " + (ipScore.test_failures > 0 ? "td-fail" : "")}>{ipScore.test_failures}</dd></div>
                            <div><dt>Tier</dt><dd><span className="chip">{ipScore.tier}</span></dd></div>
                            <div><dt>Bad</dt><dd>{ipScore.bad ? "? Yes" : "No"}</dd></div>
                          </dl>
                        ) : (
                          <p className="muted">No threat score found for this IP.</p>
                        )}
                      </article>
                    </>
                  ) : (
                    <p className="muted">No data found for "{ipSearched}".</p>
                  )}
                </div>
              )}
              {!ipSearched && (
                <p className="muted">Search by IP to see detailed results. No bulk data is shown here.</p>
              )}
            </div>
          </section>
        )}

        {page === "evaluation" && (
          <section className="panel">
            <div className="panel-inner">
              <div className="panel-header">
                <div className="panel-title-group">
                  <div className="eyebrow"><span className="eyebrow-dot" /><span>Model Evaluation</span></div>
                  <h2 className="panel-title">Behaviour, Metrics & Decay</h2>
                  <p className="panel-subtitle">Consolidated view of behaviour classification, train/test evaluation, AUC, precision and decay parameters.</p>
                </div>
              </div>

              <div className="subpanel">
                <h3 className="subpanel-title">Behaviour Types</h3>
                <div style={{ width: "100%", height: 220 }}>
                  <ResponsiveContainer>
                    <PieChart>
                      <Pie data={["burst", "constant", "intermittent"].map((t) => ({ name: t, value: summary?.type_counts?.[t] || 0 }))} dataKey="value" outerRadius={80}>
                        {["burst", "constant", "intermittent"].map((t, i) => (
                          <Cell key={t} fill={["#f59e0b", "#22d3ee", "#a855f7"][i]} />
                        ))}
                      </Pie>
                      <Tooltip />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div className="behav-grid">
                  {["burst", "constant", "intermittent"].map((t) => (
                    <article key={t} className={"behav-card " + t}>
                      <span className="behav-label" style={{ color: typeColors[t] }}>{t.toUpperCase()}</span>
                      <span className="behav-value" style={{ color: typeColors[t] }}>{formatNum(summary?.type_counts?.[t])}</span>
                      <span className="behav-footnote">IPs classified in training split</span>
                    </article>
                  ))}
                </div>
              </div>

              <div className="subpanel">
                <h3 className="subpanel-title">Training / Test Evaluation</h3>
                <div className="table-shell">
                  <div className="table-wrap">
                    <table>
                      <thead><tr><th>Metric</th><th>Value</th></tr></thead>
                      <tbody>
                        <tr><td className="td-mono">Total candidates</td><td className="td-mono">{formatNum(summary?.total_candidates)}</td></tr>
                        <tr><td className="td-mono">Bad IPs (test)</td><td className="td-mono">{formatNum(summary?.bad_ips)}</td></tr>
                        <tr><td className="td-mono">Base rate</td><td className="td-mono">{summary?.base_rate?.toFixed(4)}</td></tr>
                        <tr><td className="td-mono">Best by AUC</td><td className="td-mono">{summary?.best_by_auc}</td></tr>
                        <tr><td className="td-mono">Threshold</td><td className="td-mono">{summary?.threshold}</td></tr>
                        <tr><td className="td-mono">Train windows</td><td className="td-mono">{summary?.train_windows?.length}</td></tr>
                        <tr><td className="td-mono">Test windows</td><td className="td-mono">{summary?.test_windows?.length}</td></tr>
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>

              <div className="subpanel">
                <h3 className="subpanel-title">AUC Comparison</h3>
                <div style={{ width: "100%", height: 260 }}>
                  <ResponsiveContainer>
                    <BarChart data={metrics ? Object.entries(metrics.metrics).map(([k, v]) => ({ method: k, auc: v?.auc || 0 })) : []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(56,189,248,0.15)" />
                      <XAxis dataKey="method" stroke="rgba(148,197,255,0.8)" tick={{ fontSize: 11 }} />
                      <YAxis stroke="rgba(148,197,255,0.8)" tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="auc" fill="#22d3ee" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="subpanel">
                <h3 className="subpanel-title">Precision@K</h3>
                <div className="table-shell">
                  <div className="table-wrap">
                    <table>
                      <thead><tr><th>Method</th><th>AUC</th><th>P@10</th><th>P@50</th><th>P@100</th></tr></thead>
                      <tbody>
                        {metrics && Object.entries(metrics.metrics).map(([k, v]) => (
                          <tr key={k}>
                            <td className="td-mono">{k}</td>
                            <td className="td-mono">{v?.auc?.toFixed(3)}</td>
                            <td className="td-mono">{v?.["precision@10"]?.toFixed(3)}</td>
                            <td className="td-mono">{v?.["precision@50"]?.toFixed(3)}</td>
                            <td className="td-mono">{v?.["precision@100"]?.toFixed(3)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>

              <div className="subpanel">
                <h3 className="subpanel-title">Decay Lambdas</h3>
                <div className="table-shell">
                  <div className="table-wrap">
                    <table>
                      <thead><tr><th>Method</th><th>Lambda (?)</th></tr></thead>
                      <tbody>
                        <tr><td className="td-mono">global_decay</td><td className="td-mono">{summary?.lambda_global ?? "—"}</td></tr>
                        {summary && Object.entries(summary.lambda_per_type || {}).map(([k, v]) => (
                          <tr key={k}><td className="td-mono" style={{ color: typeColors[k] }}>{k}_decay</td><td className="td-mono">{v}</td></tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </div>
          </section>
        )}

        {page === "bot-human" && (
          <section className="panel">
            <div className="panel-inner">
              <div className="panel-header">
                <div className="panel-title-group">
                  <div className="eyebrow"><span className="eyebrow-dot" /><span>Bot / Human Traffic</span></div>
                  <h2 className="panel-title">Bot vs Human Requests</h2>
                </div>
              </div>
              {dataSummary && (
                <>
                  <div className="kpi-grid">
                    <article className="kpi-card">
                      <div className="kpi-label"><span>Human Requests</span></div>
                      <div className="kpi-value">{formatNum(dataSummary.bots?.["false"] || 0)}</div>
                    </article>
                    <article className="kpi-card danger">
                      <div className="kpi-label"><span>Bot Requests</span></div>
                      <div className="kpi-value">{formatNum(dataSummary.bots?.["true"] || 0)}</div>
                    </article>
                    <article className="kpi-card">
                      <div className="kpi-label"><span>Bot Share</span></div>
                      <div className="kpi-value kpi-value-text">{pct(dataSummary.bots?.["true"] || 0, (dataSummary.bots?.["true"] || 0) + (dataSummary.bots?.["false"] || 0))}%</div>
                    </article>
                  </div>
                  <div className="subpanel">
                    <h3 className="subpanel-title">Top Failing Paths</h3>
                    <div className="table-shell">
                      <div className="table-wrap">
                        <table>
                          <thead><tr><th>Path</th><th>Failures</th></tr></thead>
                          <tbody>
                            {(dataSummary.top_failing_paths || []).slice(0, 20).map(([p, n]) => (
                              <tr key={p}><td className="td-mono">{p}</td><td className="td-mono td-fail">{n}</td></tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>
                </>
              )}
              {!dataSummary && <p className="muted">No data summary found.</p>}
            </div>
          </section>
        )}

        {page === "quality" && (
          <section className="panel">
            <div className="panel-inner">
              <div className="panel-header">
                <div className="panel-title-group">
                  <div className="eyebrow"><span className="eyebrow-dot" /><span>Data Quality</span></div>
                  <h2 className="panel-title">Cleaning Report & Benchmark</h2>
                </div>
              </div>

              <div className="subpanel">
                <h3 className="subpanel-title">Cleaning Report</h3>
                {cleaning ? (
                  <div className="table-shell">
                    <div className="table-wrap">
                      <table>
                        <thead><tr><th>Metric</th><th>Value</th></tr></thead>
                        <tbody>
                          <tr><td className="td-mono">Raw total</td><td className="td-mono">{cleaning.raw_total.toLocaleString()}</td></tr>
                          <tr><td className="td-mono">Unparsable dropped</td><td className="td-mono">{cleaning.unparsable_dropped}</td></tr>
                          <tr><td className="td-mono">Duplicates dropped</td><td className="td-mono">{cleaning.duplicates_dropped}</td></tr>
                          <tr><td className="td-mono">Clean total</td><td className="td-mono">{cleaning.clean_total.toLocaleString()}</td></tr>
                          <tr><td className="td-mono">Bot requests</td><td className="td-mono">{cleaning.bot_requests.toLocaleString()}</td></tr>
                          <tr><td className="td-mono">Bot share %</td><td className="td-mono">{cleaning.bot_share_pct}</td></tr>
                        </tbody>
                      </table>
                    </div>
                  </div>
                ) : <p className="muted">No cleaning report found.</p>}
              </div>

              <div className="subpanel">
                <h3 className="subpanel-title">MongoDB MapReduce vs Aggregation</h3>
                {benchmark ? (
                  <div className="table-shell">
                    <div className="table-wrap">
                      <table>
                        <thead><tr><th>Metric</th><th>Value</th></tr></thead>
                        <tbody>
                          <tr><td className="td-mono">MapReduce time (s)</td><td className="td-mono">{benchmark.mapreduce_seconds}</td></tr>
                          <tr><td className="td-mono">Aggregation time (s)</td><td className="td-mono">{benchmark.aggregation_seconds}</td></tr>
                          <tr><td className="td-mono">Results identical</td><td className="td-mono">{benchmark.results_identical ? "Yes" : "No"}</td></tr>
                          <tr><td className="td-mono">IPs processed</td><td className="td-mono">{benchmark.ips.toLocaleString()}</td></tr>
                        </tbody>
                      </table>
                      <p className="muted" style={{ marginTop: 10 }}>{benchmark.note}</p>
                    </div>
                  </div>
                ) : <p className="muted">No benchmark data found.</p>}
              </div>

              {dataSummary && (
                <div className="subpanel">
                  <h3 className="subpanel-title">HTTP Status Distribution</h3>
                  <div className="table-shell">
                    <div className="table-wrap">
                      <table>
                        <thead><tr><th>Status</th><th>Count</th></tr></thead>
                        <tbody>
                          {Object.entries(dataSummary.status || {}).map(([k, v]) => (
                            <tr key={k}><td className="td-mono">{k}</td><td className="td-mono">{v.toLocaleString()}</td></tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </section>
        )}

        {page === "charts" && (
          <section className="panel">
            <div className="panel-inner">
              <div className="panel-header">
                <div className="panel-title-group">
                  <div className="eyebrow"><span className="eyebrow-dot" /><span>Visual Analytics</span></div>
                  <h2 className="panel-title">Charts & Visualizations</h2>
                  <p className="panel-subtitle">Generated by the pipeline and served from <code>/outputs/charts/</code>.</p>
                </div>
              </div>
              <div className="chart-grid">
                {charts.length === 0 && (
                  <article className="chart-card full">
                    <div className="chart-card-inner">
                      <div className="chart-header">
                        <div className="chart-title-group">
                          <h3 className="chart-title">No charts found</h3>
                          <p className="chart-subtitle">Ensure <code>outputs/charts/</code> contains generated PNG files.</p>
                        </div>
                      </div>
                    </div>
                  </article>
                )}
                {charts.map((ch, idx) => (
                  <article key={ch} className={charts.length === 1 ? "chart-card full" : "chart-card"}>
                    <div className="chart-card-inner">
                      <div className="chart-header">
                        <div className="chart-title-group">
                          <h3 className="chart-title">Visualization {idx + 1}: {ch.replace(".png", "").replace(/_/g, " ").toUpperCase()}</h3>
                          <p className="chart-subtitle">Rendered from pipeline results</p>
                        </div>
                      </div>
                      <div className="chart-frame">
                        <img src={"/outputs/charts/" + ch} alt={ch} />
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
