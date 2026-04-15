import { useState, useCallback, useMemo } from "react";
import {
  Radar,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import {
  Activity,
  ShieldAlert,
  Cpu,
  Target,
  BarChart3,
  Zap,
  AlertTriangle,
} from "lucide-react";
import "./App.css";

const API_URL = "https://prize-jot-unmasked.ngrok-free.dev";

const DEFAULTS = {
  LIMIT_BAL: 50000,
  SEX: 1,
  EDUCATION: 2,
  MARRIAGE: 1,
  AGE: 35,
  PAY_0: -1,
  PAY_2: -1,
  PAY_3: -1,
  PAY_4: -1,
  PAY_5: -1,
  PAY_6: -1,
  BILL_AMT1: 5000,
  BILL_AMT2: 5000,
  BILL_AMT3: 5000,
  BILL_AMT4: 5000,
  BILL_AMT5: 5000,
  BILL_AMT6: 5000,
  PAY_AMT1: 1000,
  PAY_AMT2: 1000,
  PAY_AMT3: 1000,
  PAY_AMT4: 1000,
  PAY_AMT5: 1000,
  PAY_AMT6: 1000,
};

const PAY_OPTIONS = [
  { v: -2, l: "Inactive" },
  { v: -1, l: "Paid Duly" },
  { v: 0, l: "Revolving Credit" },
  { v: 1, l: "1 Month Delay" },
  { v: 2, l: "2 Months Delay" },
  { v: 3, l: "3 Months Delay" },
  { v: 4, l: "4 Months Delay" },
  { v: 5, l: "5 Months Delay" },
  { v: 6, l: "6 Months Delay" },
  { v: 7, l: "7 Months Delay" },
  { v: 8, l: "8 Months Delay" },
  { v: 9, l: "9+ Months Delay" },
];

const SECTIONS = [
  {
    title: "Demographics",
    fields: [
      {
        name: "LIMIT_BAL",
        label: "Credit Limit (NT$)",
        desc: "Amount of given credit in NT dollars (includes individual and family/supplementary credit)",
      },
      {
        name: "SEX",
        label: "Sex",
        type: "select",
        desc: "Gender (1=male, 2=female)",
        options: [
          { v: 1, l: "Male" },
          { v: 2, l: "Female" },
        ],
      },
      {
        name: "EDUCATION",
        label: "Education",
        type: "select",
        desc: "Education level (1=graduate school, 2=university, 3=high school, 4=others)",
        options: [
          { v: 1, l: "Graduate School" },
          { v: 2, l: "University" },
          { v: 3, l: "High School" },
          { v: 4, l: "Others" },
          { v: 5, l: "Unknown" },
          { v: 6, l: "Unknown 2" },
        ],
      },
      {
        name: "MARRIAGE",
        label: "Marital Status",
        type: "select",
        desc: "Marital status (1=married, 2=single, 3=others)",
        options: [
          { v: 1, l: "Married" },
          { v: 2, l: "Single" },
          { v: 3, l: "Others" },
        ],
      },
      { name: "AGE", label: "Age", desc: "Age in years" },
    ],
  },
  {
    title: "Repayment History",
    fields: [
      {
        name: "PAY_0",
        label: "September Status",
        desc: "Repayment status in September, 2005",
        type: "select",
        options: PAY_OPTIONS,
      },
      {
        name: "PAY_2",
        label: "August Status",
        desc: "Repayment status in August, 2005",
        type: "select",
        options: PAY_OPTIONS,
      },
      {
        name: "PAY_3",
        label: "July Status",
        desc: "Repayment status in July, 2005",
        type: "select",
        options: PAY_OPTIONS,
      },
      {
        name: "PAY_4",
        label: "June Status",
        desc: "Repayment status in June, 2005",
        type: "select",
        options: PAY_OPTIONS,
      },
      {
        name: "PAY_5",
        label: "May Status",
        desc: "Repayment status in May, 2005",
        type: "select",
        options: PAY_OPTIONS,
      },
      {
        name: "PAY_6",
        label: "April Status",
        desc: "Repayment status in April, 2005",
        type: "select",
        options: PAY_OPTIONS,
      },
    ],
  },
  {
    title: "Bill Statements",
    fields: [
      {
        name: "BILL_AMT1",
        label: "September Bill",
        desc: "Amount of bill statement in September, 2005 (NT dollar)",
      },
      {
        name: "BILL_AMT2",
        label: "August Bill",
        desc: "Amount of bill statement in August, 2005 (NT dollar)",
      },
      {
        name: "BILL_AMT3",
        label: "July Bill",
        desc: "Amount of bill statement in July, 2005 (NT dollar)",
      },
      {
        name: "BILL_AMT4",
        label: "June Bill",
        desc: "Amount of bill statement in June, 2005 (NT dollar)",
      },
      {
        name: "BILL_AMT5",
        label: "May Bill",
        desc: "Amount of bill statement in May, 2005 (NT dollar)",
      },
      {
        name: "BILL_AMT6",
        label: "April Bill",
        desc: "Amount of bill statement in April, 2005 (NT dollar)",
      },
    ],
  },
  {
    title: "Prior Payments",
    fields: [
      {
        name: "PAY_AMT1",
        label: "September Payment",
        desc: "Amount of previous payment in September, 2005 (NT dollar)",
      },
      {
        name: "PAY_AMT2",
        label: "August Payment",
        desc: "Amount of previous payment in August, 2005 (NT dollar)",
      },
      {
        name: "PAY_AMT3",
        label: "July Payment",
        desc: "Amount of previous payment in July, 2005 (NT dollar)",
      },
      {
        name: "PAY_AMT4",
        label: "June Payment",
        desc: "Amount of previous payment in June, 2005 (NT dollar)",
      },
      {
        name: "PAY_AMT5",
        label: "May Payment",
        desc: "Amount of previous payment in May, 2005 (NT dollar)",
      },
      {
        name: "PAY_AMT6",
        label: "April Payment",
        desc: "Amount of previous payment in April, 2005 (NT dollar)",
      },
    ],
  },
];

const HUMAN_LABELS = {
  LIMIT_BAL: "Credit Limit",
  SEX: "Sex",
  EDUCATION: "Education",
  MARRIAGE: "Marital Status",
  AGE: "Age",
  PAY_0: "September Repayment",
  PAY_2: "August Repayment",
  PAY_3: "July Repayment",
  PAY_4: "June Repayment",
  PAY_5: "May Repayment",
  PAY_6: "April Repayment",
  BILL_AMT1: "September Bill",
  BILL_AMT2: "August Bill",
  BILL_AMT3: "July Bill",
  BILL_AMT4: "June Bill",
  BILL_AMT5: "May Bill",
  BILL_AMT6: "April Bill",
  PAY_AMT1: "September Payment",
  PAY_AMT2: "August Payment",
  PAY_AMT3: "July Payment",
  PAY_AMT4: "June Payment",
  PAY_AMT5: "May Payment",
  PAY_AMT6: "April Payment",
};

const PALETTE = [
  "#e8b746",
  "#c47d4b",
  "#a65147",
  "#468f7d",
  "#b19177",
  "#8b6952",
  "#5f4b40",
  "#cfb4a0",
  "#909871",
  "#422a22",
];

/* ═══ Components ═══ */

function Field({ field, value, onChange, isRisky }) {
  const cn = `field ${isRisky ? "risky" : ""}`;
  const tooltip = field.desc || field.label;
  if (field.type === "select") {
    return (
      <div className={cn} title={tooltip}>
        <label htmlFor={field.name}>{field.label}</label>
        <select
          id={field.name}
          name={field.name}
          value={value}
          onChange={onChange}
        >
          {field.options.map((o) => (
            <option key={o.v} value={o.v}>
              {o.l}
            </option>
          ))}
        </select>
      </div>
    );
  }
  return (
    <div className={cn} title={tooltip}>
      <label htmlFor={field.name}>{field.label}</label>
      <input
        id={field.name}
        type="number"
        name={field.name}
        value={value}
        onChange={onChange}
        autoComplete="off"
      />
    </div>
  );
}

function ModelRow({ entry, color }) {
  return (
    <div className="model-row">
      <div className="model-name">
        <span className="model-dot" style={{ background: color }} />
        {entry.model_name}
      </div>
      <div className="model-bar-cell">
        <div
          className="model-bar-fill"
          style={{ width: `${entry.pct}%`, background: color }}
        />
      </div>
      <div className="model-pct">{entry.pct}%</div>
    </div>
  );
}

/* ═══ App ═══ */

export default function App() {
  const [form, setForm] = useState(DEFAULTS);
  const [results, setResults] = useState([]);
  const [riskFlags, setRiskFlags] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const onChange = useCallback((e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: parseFloat(value) || 0 }));
  }, []);

  const predict = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_URL}/predict`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      if (!res.ok) throw new Error(`Server error ${res.status}`);
      const data = await res.json();
      setResults(
        data.results
          .map((r) => ({ ...r, pct: +(r.probability * 100).toFixed(1) }))
          .sort((a, b) => b.pct - a.pct),
      );
      setRiskFlags(data.risk_flags || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [form]);

  const stats = useMemo(() => {
    if (!results.length) return null;
    const avg = +(
      results.reduce((s, r) => s + r.pct, 0) / results.length
    ).toFixed(1);
    const top = results[0];
    const riskLabel =
      avg > 60 ? "High Risk" : avg > 35 ? "Moderate" : "Low Risk";
    const riskVariant = "gold"; // Uniform elegant highlight
    return { avg, top, riskLabel, riskVariant };
  }, [results]);

  // Which fields has the AI flagged as increasing risk?
  const flaggedParams = new Set(riskFlags.map((f) => f.param));

  return (
    <div className="app">
      <header className="app-header">
        <Activity size={28} className="icon" strokeWidth={2.5} />
        <h1>Credence</h1>
        <span className="header-meta">
          {results.length ? "Analysis Complete" : "Intelligence Engine"}
        </span>
      </header>

      <div className="main-grid">
        {/* ═══ Form ═══ */}
        <div className="card form-panel">
          <div className="card-title">
            <Cpu size={16} className="icon" />
            Profile Data
          </div>

          {SECTIONS.map((sec) => (
            <div className="form-section" key={sec.title}>
              <span className="section-label">{sec.title}</span>
              <div className="field-grid">
                {sec.fields.map((f) => (
                  <Field
                    key={f.name}
                    field={f}
                    value={form[f.name]}
                    onChange={onChange}
                    isRisky={flaggedParams.has(f.name)}
                  />
                ))}
              </div>
            </div>
          ))}

          <button className="btn-predict" onClick={predict} disabled={loading}>
            {loading ? (
              <>
                <Activity size={16} className="spinner" /> Synthesizing
              </>
            ) : (
              <>
                <Zap size={16} /> Run Analysis
              </>
            )}
          </button>
          {error && <p className="error-msg">{error}</p>}
        </div>

        {/* ═══ Results ═══ */}
        <div className="results-panel">
          {stats ? (
            <>
              {/* Stats Tiles */}
              <div className="stats-grid">
                <div className="stat-card">
                  <div className="stat-label">Consensus</div>
                  <div className={`stat-value text-${stats.riskVariant}`}>
                    {stats.avg}%
                  </div>
                  <div className="stat-sub">{stats.riskLabel}</div>
                </div>
                <div className="stat-card">
                  <div className="stat-label">Peak Identifier</div>
                  <div className="stat-value text-gold">{stats.top.pct}%</div>
                  <div className="stat-sub">{stats.top.model_name}</div>
                </div>
                <div className="stat-card">
                  <div className="stat-label">Extracted Risks</div>
                  <div className="stat-value text-gold">{riskFlags.length}</div>
                  <div className="stat-sub">Found by ensemble</div>
                </div>
              </div>

              {/* XAI Risk Factor Tiles */}
              {riskFlags.length > 0 && (
                <div className="risk-section">
                  <div className="risk-section-header">
                    <div className="risk-section-title">
                      <AlertTriangle size={16} className="icon" />
                      Risk Driver Intelligence
                    </div>
                  </div>
                  <div className="risk-tiles-grid">
                    {riskFlags.map((flag, i) => (
                      <div key={`${flag.param}-${i}`} className="risk-tile">
                        <div className="rt-header">
                          <span className="rt-param">
                            {HUMAN_LABELS[flag.param] || flag.param}
                          </span>
                          <span className="rt-score">
                            +{(flag.score * 100).toFixed(1)}%
                          </span>
                        </div>
                        <div className="rt-reason">
                          <p style={{ marginBottom: "0.5rem" }}>
                            AI ensemble identified this feature as a systemic
                            risk driver.
                          </p>
                          {flag.max_model && (
                            <div
                              style={{
                                fontSize: "0.8rem",
                                color: "var(--accent-gold)",
                              }}
                            >
                              <strong>Peak Detector:</strong> {flag.max_model}{" "}
                              <i>
                                (+{(flag.max_model_score * 100).toFixed(1)}%)
                              </i>
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Charts */}
              <div className="charts-row">
                <div className="chart-card">
                  <div className="chart-title">
                    <Target size={16} className="icon" /> Inference Radar
                  </div>
                  <div className="chart-body">
                    <ResponsiveContainer width="100%" height="100%">
                      <RadarChart
                        data={results}
                        cx="50%"
                        cy="50%"
                        outerRadius="65%"
                      >
                        <PolarGrid stroke="#332722" strokeDasharray="3 3" />
                        <PolarAngleAxis
                          dataKey="model_name"
                          tick={{
                            fill: "#8b7a6f",
                            fontSize: 9.5,
                            fontWeight: 500,
                          }}
                        />
                        <PolarRadiusAxis
                          angle={30}
                          domain={[0, 100]}
                          tick={{ fill: "#aba098", fontSize: 8 }}
                          axisLine={false}
                        />
                        <Radar
                          dataKey="pct"
                          stroke="#e8b746"
                          strokeWidth={2}
                          fill="#e8b746"
                          fillOpacity={0.08}
                          dot={{ r: 3, fill: "#1c1512", strokeWidth: 0 }}
                          activeDot={{ r: 5, fill: "#e8b746", strokeWidth: 0 }}
                        />
                        <Tooltip formatter={(v) => [`${v}%`, "Probability"]} />
                      </RadarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="chart-card">
                  <div className="chart-title">
                    <BarChart3 size={16} className="icon" /> Model Weights
                  </div>
                  <div className="model-table">
                    {results.map((entry, i) => (
                      <ModelRow
                        key={entry.model_name}
                        entry={entry}
                        color={PALETTE[i % PALETTE.length]}
                      />
                    ))}
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="card empty-state">
              <div className="empty-icon">
                <ShieldAlert size={32} strokeWidth={2} />
              </div>
              <h3>System Ready</h3>
              <p>
                Enter profile parameters and execute to receive probabilistic
                inference and risk driver extraction.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
