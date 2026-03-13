"use client";

import { useState } from "react";

export default function Home() {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<any>(null);

  const analyzeMarket = async () => {
    if (!url) return;
    setLoading(true);
    setResults(null);
    
    try {
      const response = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      
      const data = await response.json();
      
      if (data.error) {
        alert("Error: " + data.error);
      } else {
        setResults(data);
      }
    } catch (err) {
      console.error("Fetch error:", err);
      alert("Failed to connect to the analysis engine.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-slate-950 text-white p-8 font-sans">
      <div className="max-w-4xl mx-auto">
        <header className="mb-12">
          <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-400 to-emerald-400 bg-clip-text text-transparent">
            Competitive Intelligence Agent
          </h1>
          <p className="text-slate-400 mt-2">Autonomous Market Analysis & Pivot Strategy Engine</p>
        </header>

        <section className="bg-slate-900/50 border border-slate-800 p-6 rounded-2xl backdrop-blur-sm shadow-xl">
          <div className="flex gap-4">
            <input
              type="text"
              placeholder="Enter competitor product URL..."
              className="flex-1 bg-slate-800 border-slate-700 rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500 transition-all"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
            />
            <button
              onClick={analyzeMarket}
              disabled={loading}
              className="bg-blue-600 hover:bg-blue-500 text-white px-6 py-2 rounded-lg font-medium transition-all disabled:opacity-50"
            >
              {loading ? "Analyzing..." : "Run Analysis"}
            </button>
          </div>
        </section>

        {results && (
          <div className="mt-8 space-y-8">
            {/* Signals and Strategies */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl shadow-lg">
                <h2 className="text-xl font-semibold text-emerald-400 mb-4 flex items-center gap-2">
                  <span className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse"></span>
                  Detected Signals
                </h2>
                <ul className="space-y-3">
                  {results.signals.map((s: string, i: number) => (
                    <li key={i} className="bg-slate-800/50 p-4 rounded-xl text-slate-200 border border-slate-700 leading-relaxed text-sm">
                      <div className="font-bold text-emerald-300 mb-1">SIGNAL:</div>
                      {s}
                      {results.evidence && results.evidence[i] && (
                        <div className="mt-2 pt-2 border-t border-slate-700/50 text-slate-400 italic text-xs">
                          <span className="text-blue-400 font-semibold not-italic">EVIDENCE: </span> 
                          "{results.evidence[i]}"
                        </div>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
              <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl shadow-lg">
                <h2 className="text-xl font-semibold text-blue-400 mb-4 flex items-center gap-2">
                  <span className="w-2 h-2 bg-blue-400 rounded-full animate-pulse"></span>
                  Pivot Strategies
                </h2>
                <ul className="space-y-3">
                  {results.strategies.map((s: string, i: number) => (
                    <li key={i} className="bg-blue-900/20 p-4 rounded-xl text-blue-100 border border-blue-800/50 font-medium leading-relaxed">
                      {s}
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            {/* Ingestion Logs */}
            <div className="bg-slate-950/50 border border-slate-900 p-6 rounded-2xl">
              <h3 className="text-slate-500 text-sm font-mono uppercase tracking-widest mb-4">Agent Execution Logs</h3>
              <div className="space-y-1 font-mono text-xs text-slate-400">
                {results.logs.map((log: string, i: number) => (
                  <div key={i} className="flex gap-3">
                    <span className="text-slate-600">[{new Date().toLocaleTimeString()}]</span>
                    <span>{log}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
