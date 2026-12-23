"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import Link from "next/link";
import FindingsPanel from "./FindingsPanel";
import DependencyGraph from "./DependencyGraph";
import { CheckCircle, ShieldCheck, Lightning, HardDrives, Browser, ChartBar, Graph, Target } from "@phosphor-icons/react";

const EASE_SPRING = [0.32, 0.72, 0, 1];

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
  const [displayProgress, setDisplayProgress] = useState(0);
  const [agentDisplayPct, setAgentDisplayPct] = useState<Record<string, number>>({});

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

        if (data.status === "completed" || data.status === "running" || data.status === "queued") {
          await fetchAgents();
        }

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
    intervalId = setInterval(check, 1200);

    return () => {
      cancelled = true;
      clearInterval(intervalId);
    };
  }, [analysisId]);

  const isComplete = analysis?.status === "completed";
  const isRunning =
    analysis?.status === "running" || analysis?.status === "queued";

  useEffect(() => {
    if (isComplete) {
      setDisplayProgress(100);
      setAgentDisplayPct((prev) => {
        const next = { ...prev };
        for (const a of agents) next[a.role] = 100;
        return next;
      });
      return;
    }

    if (!isRunning) return;

    const tick = () => {
      const realOverall = Math.round((analysis?.overall_progress || 0) * 100);
      setDisplayProgress((prev) => {
        const floor = Math.max(prev, realOverall, 3);
        if (floor >= 94) return floor;
        const step = Math.max(0.6, (94 - floor) * 0.035);
        return Math.min(94, Math.round((floor + step) * 10) / 10);
      });

      setAgentDisplayPct((prev) => {
        const next = { ...prev };
        for (const a of agents) {
          if (a.status === "completed") {
            next[a.role] = 100;
          } else if (a.status === "running") {
            const floor = Math.max(prev[a.role] || 0, a.progress_pct || 0, 8);
            const step = Math.max(0.8, (92 - floor) * 0.04);
            next[a.role] = Math.min(92, Math.round((floor + step) * 10) / 10);
          } else {
            next[a.role] = Math.max(prev[a.role] || 0, a.progress_pct || 0);
          }
        }
        return next;
      });
    };

    tick();
    const timer = setInterval(tick, 300);
    return () => clearInterval(timer);
  }, [isComplete, isRunning, analysis?.overall_progress, agents]);

  if (loading) {
    return (
      <div className="min-h-[100dvh] flex items-center justify-center bg-[#050505]">
        <motion.div
          animate={{ scale: [1, 1.05, 1], opacity: [0.5, 1, 0.5] }}
          transition={{ duration: 3, ease: EASE_SPRING, repeat: Infinity }}
          className="text-white/20"
        >
          <Lightning size={64} weight="duotone" />
        </motion.div>
      </div>
    );
  }

  const getAgentIcon = (role: string) => {
    switch (role) {
      case "architecture": return <HardDrives size={24} weight="light" />;
      case "code_review": return <Browser size={24} weight="light" />;
      case "security": return <ShieldCheck size={24} weight="light" />;
      case "performance": return <Lightning size={24} weight="light" />;
      default: return <ChartBar size={24} weight="light" />;
    }
  };

  const tabs = [
    { id: "overview", label: "Overview" },
    { id: "architecture", label: "Architecture" },
    { id: "agents", label: "Engineering Team" },
    { id: "findings", label: "Findings" },
  ];

  return (
    <div className="min-h-[100dvh] bg-[#050505] text-[#f8f9fa] selection:bg-brand-accent/20 flex flex-col relative overflow-hidden">
      {/* Background texture */}
      <div className="absolute top-0 left-0 right-0 h-[600px] bg-[radial-gradient(ellipse_at_top_center,rgba(255,255,255,0.03)_0%,transparent_80%)] pointer-events-none z-0" />

      {/* Floating Header */}
      <header className="fixed top-6 w-full z-50 px-6">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="backdrop-blur-2xl bg-[#050505]/40 border border-white/10 rounded-full px-6 py-3 flex items-center gap-6 shadow-2xl">
            <Link href="/" className="text-sm font-semibold tracking-tight text-[#f8f9fa] hover:text-brand-accent transition-colors">
              Helios
            </Link>
            <div className="h-4 w-[1px] bg-white/10" />
            <span className="text-xs font-mono text-white/40">
              {analysisId.split("-")[0]}
            </span>
          </div>
          <div className="backdrop-blur-2xl bg-[#050505]/40 border border-white/10 rounded-full px-4 py-2 flex items-center shadow-2xl">
            <span
              className={`flex items-center gap-2 text-xs font-medium uppercase tracking-wider ${
                isComplete
                  ? "text-brand-accent"
                  : isRunning
                  ? "text-yellow-500 animate-pulse"
                  : "text-red-500"
              }`}
            >
              <div className={`w-2 h-2 rounded-full ${isComplete ? "bg-brand-accent" : isRunning ? "bg-yellow-500" : "bg-red-500"}`} />
              {isComplete ? "Complete" : isRunning ? "Running" : "Failed"}
            </span>
          </div>
        </div>
      </header>

      <main className="flex-1 w-full max-w-7xl mx-auto px-6 pt-32 pb-24 z-10">
        
        {/* Animated Sliding Tabs */}
        <div className="flex gap-2 mb-16 p-1 border border-white/10 rounded-full w-max bg-white/[0.02]">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`relative px-6 py-2.5 rounded-full text-sm font-medium transition-colors ${
                activeTab === tab.id
                  ? "text-[#050505]"
                  : "text-white/40 hover:text-white/80"
              }`}
            >
              {activeTab === tab.id && (
                <motion.div
                  layoutId="active-tab"
                  className="absolute inset-0 bg-[#f8f9fa] rounded-full"
                  transition={{ type: "spring", stiffness: 400, damping: 30 }}
                />
              )}
              <span className="relative z-10">{tab.label}</span>
            </button>
          ))}
        </div>

        <AnimatePresence mode="wait">
          {activeTab === "overview" && (
            <motion.div
              key="overview"
              initial={{ opacity: 0, y: 20, filter: "blur(8px)" }}
              animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
              exit={{ opacity: 0, y: -20, filter: "blur(8px)" }}
              transition={{ duration: 0.8, ease: EASE_SPRING }}
              className="space-y-12"
            >
              {/* Asymmetrical Stats Grid */}
              <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
                {[
                  {
                    label: "Status",
                    value: analysis?.status || "—",
                    icon: <ChartBar size={20} />,
                    span: "col-span-12 md:col-span-3",
                  },
                  {
                    label: "Progress",
                    value: isComplete ? "100%" : `${Math.round(displayProgress)}%`,
                    icon: <Graph size={20} />,
                    span: "col-span-12 md:col-span-3",
                  },
                  {
                    label: "Agents Active",
                    value: analysis?.result_summary?.agents_total || 4,
                    icon: <HardDrives size={20} />,
                    span: "col-span-12 md:col-span-3",
                  },
                  {
                    label: "Findings",
                    value: analysis?.result_summary?.total_findings || 0,
                    icon: <Target size={20} />,
                    span: "col-span-12 md:col-span-3",
                  },
                ].map((stat, i) => (
                  <motion.div 
                    key={stat.label} 
                    className={`${stat.span} double-bezel group`}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.1, duration: 0.8, ease: EASE_SPRING }}
                  >
                    <div className="double-bezel-inner p-6 flex flex-col justify-between">
                      <div className="text-white/20 mb-8">{stat.icon}</div>
                      <div>
                        <div className="text-3xl font-semibold mb-1 tracking-tight capitalize">{stat.value}</div>
                        <div className="text-xs uppercase tracking-widest text-white/40 font-medium">{stat.label}</div>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>

              {isRunning && (
                <div className="double-bezel">
                  <div className="double-bezel-inner p-8 md:p-12">
                    <div className="flex items-center justify-between mb-3">
                      <h3 className="font-semibold text-lg tracking-tight">Analysis Execution</h3>
                      <span className="text-sm font-mono text-brand-accent">{Math.round(displayProgress)}%</span>
                    </div>
                    <p className="text-xs text-white/40 mb-6 font-mono">
                      {displayProgress < 25
                        ? "Preparing repository context and file tree..."
                        : displayProgress < 65
                        ? "4 specialized AI engineers inspecting architecture, code, security & performance..."
                        : "Synthesizing findings and generating recommendations..."}
                    </p>
                    <div className="relative h-[3px] bg-white/5 rounded-full overflow-hidden w-full">
                      <motion.div
                        className="absolute inset-y-0 left-0 bg-brand-accent"
                        initial={{ width: "0%" }}
                        animate={{ width: `${Math.round(displayProgress)}%` }}
                        transition={{ duration: 0.4, ease: "easeOut" }}
                      />
                    </div>
                  </div>
                </div>
              )}

              {isComplete && (
                <div className="double-bezel border-brand-accent/20">
                  <div className="double-bezel-inner p-8 md:p-12 flex items-start gap-6 relative overflow-hidden bg-brand-accent/5">
                    <div className="absolute -inset-24 bg-[radial-gradient(ellipse_at_center,rgba(34,197,94,0.1)_0%,transparent_70%)] pointer-events-none" />
                    <div className="w-12 h-12 rounded-full bg-brand-accent/10 border border-brand-accent/20 flex items-center justify-center shrink-0 relative z-10">
                      <CheckCircle size={24} weight="fill" className="text-brand-accent" />
                    </div>
                    <div className="relative z-10">
                      <h3 className="font-semibold text-2xl tracking-tight text-[#f8f9fa] mb-2">
                        Audit Finalized
                      </h3>
                      <p className="text-white/60">
                        {analysis?.result_summary?.total_findings || 0} anomalies detected by {analysis?.result_summary?.agents_completed || 0} autonomous agents.
                      </p>
                    </div>
                  </div>
                </div>
              )}

            </motion.div>
          )}

          {activeTab === "architecture" && (
            <motion.div
              key="architecture"
              initial={{ opacity: 0, y: 20, filter: "blur(8px)" }}
              animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
              exit={{ opacity: 0, y: -20, filter: "blur(8px)" }}
              transition={{ duration: 0.8, ease: EASE_SPRING }}
            >
              <div className="double-bezel">
                <div className="double-bezel-inner p-4 min-h-[600px]">
                  <DependencyGraph analysisId={analysisId} />
                </div>
              </div>
            </motion.div>
          )}

          {activeTab === "agents" && (
            <motion.div
              key="agents"
              initial={{ opacity: 0, y: 20, filter: "blur(8px)" }}
              animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
              exit={{ opacity: 0, y: -20, filter: "blur(8px)" }}
              transition={{ duration: 0.8, ease: EASE_SPRING }}
              className="grid grid-cols-1 md:grid-cols-2 gap-6"
            >
              {["architecture", "code_review", "security", "performance"].map(
                (role, i) => {
                  const agent = agents.find((a) => a.role === role);
                  return (
                    <motion.div 
                      key={role} 
                      className="double-bezel"
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: i * 0.1, duration: 0.8, ease: EASE_SPRING }}
                    >
                      <div className="double-bezel-inner p-8 flex flex-col justify-between min-h-[240px]">
                        <div className="flex items-start justify-between mb-8">
                          <div className="flex items-center gap-4">
                            <div className="w-10 h-10 rounded-full bg-white/5 border border-white/10 flex items-center justify-center text-white/60">
                              {getAgentIcon(role)}
                            </div>
                            <h3 className="font-semibold text-lg capitalize tracking-tight">
                              {role.replace("_", " ")}
                            </h3>
                          </div>
                          <span
                            className={`px-3 py-1 text-[10px] uppercase tracking-[0.2em] font-medium rounded-full border ${
                              agent?.status === "completed"
                                ? "bg-brand-accent/10 text-brand-accent border-brand-accent/20"
                                : agent?.status === "running"
                                ? "bg-white/10 text-[#f8f9fa] border-white/20 animate-pulse"
                                : agent?.status === "failed"
                                ? "bg-red-500/10 text-red-400 border-red-500/20"
                                : "bg-white/5 text-white/40 border-white/5"
                            }`}
                          >
                            {agent?.status === "completed"
                              ? "Complete"
                              : agent?.status === "running"
                              ? "Analyzing"
                              : agent?.status === "failed"
                              ? "Failed"
                              : "Pending"}
                          </span>
                        </div>
                        
                        <div>
                          <div className="relative h-[2px] bg-white/5 rounded-full overflow-hidden mb-4">
                            <motion.div
                              className={`absolute inset-y-0 left-0 ${agent?.status === 'completed' ? 'bg-brand-accent' : 'bg-white'}`}
                              initial={{ width: "0%" }}
                              animate={{
                                width: `${Math.round(agentDisplayPct[role] ?? agent?.progress_pct ?? 0)}%`,
                              }}
                              transition={{ duration: 0.4, ease: "easeOut" }}
                            />
                          </div>
                          <div className="flex justify-between text-xs font-mono text-white/40 uppercase tracking-wider">
                            <span>
                              {agent?.status === "completed"
                                ? "Finalized"
                                : agent?.status === "running"
                                ? `Analyzing ${Math.round(agentDisplayPct[role] ?? agent?.progress_pct ?? 0)}%`
                                : "Awaiting"}
                            </span>
                            {agent?.findings_count ? (
                              <span>{agent.findings_count} anomalies</span>
                            ) : null}
                          </div>
                        </div>
                      </div>
                    </motion.div>
                  );
                }
              )}
            </motion.div>
          )}

          {activeTab === "findings" && (
            <motion.div
              key="findings"
              initial={{ opacity: 0, y: 20, filter: "blur(8px)" }}
              animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
              exit={{ opacity: 0, y: -20, filter: "blur(8px)" }}
              transition={{ duration: 0.8, ease: EASE_SPRING }}
            >
              <div className="double-bezel">
                <div className="double-bezel-inner p-1">
                  <FindingsPanel analysisId={analysisId} />
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </div>
  );
}
