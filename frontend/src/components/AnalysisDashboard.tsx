"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import Link from "next/link";
import FindingsPanel from "./FindingsPanel";
import DependencyGraph from "./DependencyGraph";

interface AgentStatus {
  id: string;
  role: string;
  status: string;
  progress_pct: number;
  findings_count: number;
}

export default function AnalysisDashboard({
  analysisId,
}: {
  analysisId: string;
}) {
  const [analysis, setAnalysis] = useState<any>(null);
  const [agents, setAgents] = useState<AgentStatus[]>([]);
  const [activeTab, setActiveTab] = useState("overview");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    let intervalId: ReturnType<typeof setInterval>;

    const fetchAgents = async () => {
      try {
        const res = await fetch(`/api/v1/analyses/${analysisId}/agents`);
        if (res.ok && !cancelled) {
          const data = await res.json();
          setAgents(data.agents || []);
        }
      } catch (err) {
        console.error("Fetch agents error:", err);
      }
    };

    const check = async () => {
      try {
        const res = await fetch(`/api/v1/analyses/${analysisId}`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (cancelled) return;
        setAnalysis(data);

        if (data.status === "completed" || data.status === "running") {
          await fetchAgents();
        }

        // Stop polling on terminal states
        if (data.status === "completed" || data.status === "failed") {
          clearInterval(intervalId);
        }
      } catch (err) {
        console.error("Fetch error:", err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    check();
    intervalId = setInterval(check, 2000);

    return () => {
      cancelled = true;
      clearInterval(intervalId);
    };
  }, [analysisId]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-6xl animate-pulse-slow">⚡</div>
      </div>
    );
  }

  const isComplete = analysis?.status === "completed";
  const isRunning =
    analysis?.status === "running" || analysis?.status === "queued";

  const agentIcons: Record<string, string> = {
    architecture: "🏗️",
    code_review: "🔍",
    security: "🛡️",
    performance: "⚡",
  };

  return (
    <div className="min-h-screen bg-gray-950">
      <header className="border-b border-gray-800/50 backdrop-blur-xl bg-gray-950/80 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <Link href="/" className="text-xl font-bold gradient-text">
            Helios
          </Link>
          <div className="flex items-center gap-4">
            <span
              className={`px-3 py-1 rounded-full text-xs font-medium ${
                isComplete
                  ? "bg-green-500/10 text-green-400"
                  : isRunning
                  ? "bg-yellow-500/10 text-yellow-400"
                  : "bg-red-500/10 text-red-400"
              }`}
            >
              {isComplete ? "Complete" : isRunning ? "Running" : "Failed"}
            </span>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        <div className="flex gap-1 mb-8 glass-panel p-1 inline-flex">
          {[
            { id: "overview", label: "Overview" },
            { id: "architecture", label: "Architecture" },
            { id: "agents", label: "Engineering Team" },
            { id: "findings", label: "Findings" },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                activeTab === tab.id
                  ? "bg-helios-500/20 text-helios-300"
                  : "text-gray-500 hover:text-gray-300"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <AnimatePresence mode="wait">
          {activeTab === "overview" && (
            <motion.div
              key="overview"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              className="space-y-6"
            >
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                {[
                  {
                    label: "Status",
                    value: analysis?.status || "—",
                    icon: "📊",
                  },
                  {
                    label: "Progress",
                    value: isComplete
                      ? "100%"
                      : Math.round(
                          (analysis?.overall_progress || 0) * 100
                        ) + "%",
                    icon: "📈",
                  },
                  {
                    label: "Agents",
                    value: analysis?.result_summary?.agents_total || 4,
                    icon: "🤖",
                  },
                  {
                    label: "Findings",
                    value: analysis?.result_summary?.total_findings || 0,
                    icon: "🎯",
                  },
                ].map((stat) => (
                  <div key={stat.label} className="card">
                    <div className="text-2xl mb-2">{stat.icon}</div>
                    <div className="text-2xl font-bold">{stat.value}</div>
                    <div className="text-sm text-gray-500">{stat.label}</div>
                  </div>
                ))}
              </div>

              {isRunning && (
                <div className="card">
                  <h3 className="font-semibold mb-4">
                    Analysis In Progress
                  </h3>
                  <div className="relative h-2 bg-gray-800 rounded-full overflow-hidden">
                    <motion.div
                      className="absolute inset-y-0 left-0 bg-gradient-to-r from-helios-500 to-purple-500 rounded-full"
                      initial={{ width: "0%" }}
                      animate={{
                        width: `${Math.round(
                          (analysis?.overall_progress || 0) * 100
                        )}%`,
                      }}
                      transition={{ duration: 0.5 }}
                    />
                  </div>
                  <p className="text-sm text-gray-500 mt-2">
                    AI agents are analyzing your repository...
                  </p>
                </div>
              )}

              {isComplete && (
                <div className="card border-green-500/20">
                  <div className="flex items-center gap-3">
                    <span className="text-2xl">✅</span>
                    <div>
                      <h3 className="font-semibold text-green-400">
                        Analysis Complete
                      </h3>
                      <p className="text-sm text-gray-500">
                        Found{" "}
                        {analysis?.result_summary?.total_findings || 0}{" "}
                        issues across{" "}
                        {analysis?.result_summary?.agents_completed || 0}{" "}
                        agents
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {isComplete && (
                <div>
                  <h3 className="font-semibold mb-3">Dependency Graph</h3>
                  <DependencyGraph analysisId={analysisId} />
                </div>
              )}
            </motion.div>
          )}

          {activeTab === "architecture" && (
            <motion.div
              key="architecture"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
            >
              <DependencyGraph analysisId={analysisId} />
            </motion.div>
          )}

          {activeTab === "agents" && (
            <motion.div
              key="agents"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              className="grid grid-cols-1 md:grid-cols-2 gap-4"
            >
              {["architecture", "code_review", "security", "performance"].map(
                (role) => {
                  const agent = agents.find((a) => a.role === role);
                  return (
                    <div key={role} className="card">
                      <div className="flex items-center justify-between mb-4">
                        <div className="flex items-center gap-3">
                          <span className="text-2xl">
                            {agentIcons[role]}
                          </span>
                          <div>
                            <h3 className="font-semibold capitalize">
                              {role.replace("_", " ")}
                            </h3>
                          </div>
                        </div>
                        <span
                          className={`px-2 py-0.5 text-xs rounded-full ${
                            agent?.status === "completed"
                              ? "bg-green-500/10 text-green-400"
                              : agent?.status === "running"
                              ? "bg-yellow-500/10 text-yellow-400 animate-pulse"
                              : agent?.status === "failed"
                              ? "bg-red-500/10 text-red-400"
                              : "bg-gray-500/10 text-gray-400"
                          }`}
                        >
                          {agent?.status === "completed"
                            ? "Complete"
                            : agent?.status === "running"
                            ? "Analyzing..."
                            : agent?.status === "failed"
                            ? "Failed"
                            : "Pending"}
                        </span>
                      </div>
                      <div className="relative h-1.5 bg-gray-800 rounded-full overflow-hidden">
                        <motion.div
                          className="absolute inset-y-0 left-0 bg-gradient-to-r from-helios-500 to-purple-500 rounded-full"
                          initial={{ width: "0%" }}
                          animate={{
                            width: agent
                              ? `${agent.progress_pct}%`
                              : "0%",
                          }}
                          transition={{ duration: 1 }}
                        />
                      </div>
                      <div className="flex justify-between text-xs text-gray-600 mt-2">
                        <span>
                          {agent?.status === "completed"
                            ? "Analysis complete"
                            : agent?.status === "running"
                            ? "Scanning files..."
                            : "Awaiting analysis"}
                        </span>
                        {agent?.findings_count ? (
                          <span>
                            {agent.findings_count} findings
                          </span>
                        ) : null}
                      </div>
                    </div>
                  );
                }
              )}
            </motion.div>
          )}

          {activeTab === "findings" && (
            <motion.div
              key="findings"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
            >
              <FindingsPanel analysisId={analysisId} />
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </div>
  );
}
