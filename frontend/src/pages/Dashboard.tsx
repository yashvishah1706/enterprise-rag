import { useState, useEffect } from "react";
import axios from "axios";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";

const API = "";

function authHeaders() {
  return { Authorization: `Bearer ${localStorage.getItem("token")}` };
}

type TraceStep = {
  name: string;
  status: string;
  data: Record<string, unknown>;
  elapsed_ms: number;
};

type QueryResult = {
  answer: string;
  blocked: boolean;
  flags?: string[];
  sources?: { uri: string; type: string }[];
  model?: string;
  latency_ms?: number;
  retrieval_latency_ms?: number;
  trace?: { steps: TraceStep[]; total_elapsed_ms: number };
};

const STATUS_COLOR: Record<string, string> = {
  passed: "bg-green-500",
  completed: "bg-blue-500",
  blocked: "bg-red-500",
  running: "bg-yellow-500",
};

const STATUS_BADGE: Record<string, string> = {
  passed: "bg-green-900 text-green-300",
  completed: "bg-blue-900 text-blue-300",
  blocked: "bg-red-900 text-red-300",
  running: "bg-yellow-900 text-yellow-300",
};

export default function Dashboard() {
  const [tab, setTab] = useState<"query" | "ingest" | "analytics">("query");
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<QueryResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [ingestUrl, setIngestUrl] = useState("");
  const [ingestStatus, setIngestStatus] = useState("");
  const [analytics, setAnalytics] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    if (tab === "analytics") loadAnalytics();
  }, [tab]);

  const askQuery = async () => {
    setLoading(true);
    setResult(null);
    try {
      const res = await axios.post(
        `${API}/query`,
        { question },
        { headers: authHeaders() }
      );
      setResult(res.data);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Unknown error";
      setResult({ answer: `Error: ${msg}`, blocked: false });
    } finally {
      setLoading(false);
    }
  };

  const ingestURL = async () => {
    setIngestStatus("Ingesting...");
    try {
      const res = await axios.post(
        `${API}/ingest/url`,
        { url: ingestUrl },
        { headers: authHeaders() }
      );
      setIngestStatus(
        `✅ Indexed ${res.data.chunks_indexed} chunks (doc: ${res.data.document_id.slice(0, 8)}...)`
      );
    } catch {
      setIngestStatus("❌ Ingestion failed. Check the URL and try again.");
    }
  };

  const ingestFile = async (e: React.ChangeEvent<HTMLInputElement>, type: "pdf" | "audio") => {
    const file = e.target.files?.[0];
    if (!file) return;
    setIngestStatus(`Uploading ${file.name}...`);
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await axios.post(`${API}/ingest/${type}`, form, {
        headers: { ...authHeaders(), "Content-Type": "multipart/form-data" },
      });
      setIngestStatus(`✅ Indexed ${res.data.chunks_indexed} chunks from ${file.name}`);
    } catch {
      setIngestStatus("❌ Upload failed.");
    }
  };

  const loadAnalytics = async () => {
    try {
      const res = await axios.get(`${API}/analytics`, { headers: authHeaders() });
      setAnalytics(res.data);
    } catch {
      setAnalytics(null);
    }
  };

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      {/* Header */}
      <div className="border-b border-gray-800 px-8 py-4 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">🧠 Enterprise RAG Platform</h1>
          <p className="text-gray-500 text-xs">Gemini · AlloyDB pgvector · GCP · &lt;300ms retrieval</p>
        </div>
        <button
          onClick={() => { localStorage.removeItem("token"); window.location.href = "/login"; }}
          className="text-gray-500 hover:text-white text-sm"
        >
          Sign out
        </button>
      </div>

      {/* Tabs */}
      <div className="border-b border-gray-800 px-8">
        {(["query", "ingest", "analytics"] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-4 py-3 text-sm font-medium capitalize border-b-2 mr-4 ${
              tab === t
                ? "border-blue-500 text-blue-400"
                : "border-transparent text-gray-500 hover:text-white"
            }`}
          >
            {t === "query" ? "🔍 Query" : t === "ingest" ? "📥 Ingest" : "📊 Analytics"}
          </button>
        ))}
      </div>

      <div className="p-8 max-w-5xl mx-auto">
        {/* ── QUERY TAB ── */}
        {tab === "query" && (
          <div className="space-y-6">
            <div className="bg-gray-900 rounded-xl p-6">
              <label className="block text-sm text-gray-400 mb-2">Ask your enterprise knowledge base</label>
              <textarea
                className="w-full bg-gray-800 rounded-lg p-3 text-white mb-3 border border-gray-700 resize-none"
                rows={3}
                placeholder="e.g. What are the key findings from the Q3 report?"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
              />
              <button
                onClick={askQuery}
                disabled={loading || !question.trim()}
                className="bg-blue-600 hover:bg-blue-500 px-6 py-2 rounded-lg font-semibold disabled:opacity-50 transition"
              >
                {loading ? "Processing..." : "Query"}
              </button>
            </div>

            {result && (
              <>
                {result.blocked ? (
                  <div className="bg-red-950 border border-red-700 rounded-xl p-5">
                    <p className="font-bold text-red-300 mb-1">🛡️ Blocked by Safety Layer</p>
                    <p className="text-sm text-red-400">Flags: {result.flags?.join(", ")}</p>
                  </div>
                ) : (
                  <div className="bg-gray-900 rounded-xl p-6">
                    <div className="flex justify-between items-start mb-3">
                      <h2 className="font-semibold text-lg">Answer</h2>
                      <div className="flex gap-3 text-xs text-gray-400 flex-wrap justify-end">
                        <span>⚡ {result.latency_ms}ms total</span>
                        <span>🔍 {result.retrieval_latency_ms}ms retrieval</span>
                        <span>🤖 {result.model}</span>
                      </div>
                    </div>
                    <p className="text-gray-200 leading-relaxed whitespace-pre-wrap">{result.answer}</p>
                  </div>
                )}

                {/* Execution Trace */}
                {result.trace && (
                  <div className="bg-gray-900 rounded-xl p-6">
                    <h2 className="font-semibold mb-4">🔬 Execution Trace
                      <span className="text-gray-500 text-sm font-normal ml-2">
                        {result.trace.total_elapsed_ms}ms end-to-end
                      </span>
                    </h2>
                    <div className="space-y-2">
                      {result.trace.steps.map((step, i) => (
                        <div key={i} className="flex items-center gap-3 bg-gray-800 rounded-lg px-4 py-2.5">
                          <div className={`w-2 h-2 rounded-full flex-shrink-0 ${STATUS_COLOR[step.status] ?? "bg-gray-500"}`} />
                          <span className="font-mono text-sm w-36 flex-shrink-0 text-gray-300">{step.name}</span>
                          <span className={`text-xs px-2 py-0.5 rounded font-medium ${STATUS_BADGE[step.status] ?? "bg-gray-700 text-gray-300"}`}>
                            {step.status}
                          </span>
                          <span className="text-gray-500 text-xs ml-1">+{step.elapsed_ms}ms</span>
                          {Object.keys(step.data).length > 0 && (
                            <span className="text-gray-600 text-xs font-mono ml-auto truncate max-w-xs">
                              {JSON.stringify(step.data)}
                            </span>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Sources */}
                {result.sources && result.sources.length > 0 && (
                  <div className="bg-gray-900 rounded-xl p-6">
                    <h2 className="font-semibold mb-3">📚 Sources</h2>
                    <div className="space-y-2">
                      {result.sources.map((s, i) => (
                        <div key={i} className="flex items-center gap-3 text-sm">
                          <span className="bg-blue-900 text-blue-300 px-2 py-0.5 rounded text-xs uppercase font-medium">
                            {s.type}
                          </span>
                          <span className="text-gray-400 font-mono text-xs truncate">{s.uri}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* ── INGEST TAB ── */}
        {tab === "ingest" && (
          <div className="space-y-6">
            <div className="bg-gray-900 rounded-xl p-6">
              <h2 className="font-semibold mb-4">📄 Ingest PDF</h2>
              <input
                type="file"
                accept=".pdf"
                onChange={(e) => ingestFile(e, "pdf")}
                className="text-gray-300 text-sm"
              />
            </div>

            <div className="bg-gray-900 rounded-xl p-6">
              <h2 className="font-semibold mb-4">🌐 Ingest URL</h2>
              <div className="flex gap-3">
                <input
                  className="flex-1 bg-gray-800 rounded-lg p-3 text-white border border-gray-700 text-sm"
                  placeholder="https://example.com/article"
                  value={ingestUrl}
                  onChange={(e) => setIngestUrl(e.target.value)}
                />
                <button
                  onClick={ingestURL}
                  disabled={!ingestUrl.trim()}
                  className="bg-blue-600 hover:bg-blue-500 px-5 py-2 rounded-lg font-semibold disabled:opacity-50"
                >
                  Ingest
                </button>
              </div>
            </div>

            <div className="bg-gray-900 rounded-xl p-6">
              <h2 className="font-semibold mb-4">🎧 Ingest Audio</h2>
              <input
                type="file"
                accept=".mp3,.wav,.m4a"
                onChange={(e) => ingestFile(e, "audio")}
                className="text-gray-300 text-sm"
              />
            </div>

            {ingestStatus && (
              <div className="bg-gray-900 rounded-xl p-4">
                <p className="text-sm">{ingestStatus}</p>
              </div>
            )}
          </div>
        )}

        {/* ── ANALYTICS TAB ── */}
        {tab === "analytics" && (
          <div className="space-y-6">
            {analytics ? (
              <>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  {[
                    { label: "Total Queries", value: analytics.total_queries as string },
                    { label: "Avg Latency", value: `${analytics.avg_latency_ms}ms` },
                    { label: "Total Cost", value: `$${Number(analytics.total_cost_usd).toFixed(4)}` },
                    { label: "Blocked", value: analytics.blocked_queries as string },
                  ].map((stat) => (
                    <div key={stat.label} className="bg-gray-900 rounded-xl p-5 text-center">
                      <p className="text-2xl font-bold text-blue-400">{stat.value}</p>
                      <p className="text-gray-500 text-sm mt-1">{stat.label}</p>
                    </div>
                  ))}
                </div>

                <div className="bg-gray-900 rounded-xl p-6">
                  <h2 className="font-semibold mb-4">Cost & Latency Overview</h2>
                  <ResponsiveContainer width="100%" height={200}>
                    <BarChart data={[{
                      name: "Stats",
                      latency: Number(analytics.avg_latency_ms),
                      tokens: Number(analytics.avg_tokens),
                    }]}>
                      <XAxis dataKey="name" stroke="#6b7280" />
                      <YAxis stroke="#6b7280" />
                      <Tooltip
                        contentStyle={{ backgroundColor: "#1f2937", border: "none" }}
                      />
                      <Bar dataKey="latency" name="Avg Latency (ms)" fill="#3b82f6" radius={[4,4,0,0]} />
                      <Bar dataKey="tokens" name="Avg Tokens" fill="#8b5cf6" radius={[4,4,0,0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </>
            ) : (
              <div className="text-gray-500 text-center py-12">
                No analytics data yet. Run some queries first.
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
