"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import Link from "next/link";
import { ArrowRight, Lightning, ShieldCheck, Browser, HardDrives } from "@phosphor-icons/react";

const EASE_SPRING = [0.32, 0.72, 0, 1];

export default function Home() {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [stageLabel, setStageLabel] = useState("Initializing");
  const [analysisId, setAnalysisId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const pollUntilReady = async (repoId: string): Promise<boolean> => {
    for (let i = 0; i < 30; i++) {
      const res = await fetch(`/api/v1/repositories/${repoId}`);
      if (!res.ok) return false;
      const data = await res.json();
      if (data.status === "cloning") setStageLabel("Cloning repository...");
      else if (data.status === "indexing") setStageLabel("Indexing codebase...");
      if (data.status === "ready" || data.status === "error") return data.status === "ready";
      await new Promise((r) => setTimeout(r, 1200));
    }
    return false;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;

    setLoading(true);
    setStageLabel("Registering repository...");
    setError(null);
    try {
      const res = await fetch("/api/v1/repositories", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: url.trim(), branch: "main" }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        const msg = err.error?.message || err.detail || `Server error (${res.status})`;
        throw new Error(msg);
      }
      const data = await res.json();
      if (!data.id) throw new Error("No repository ID returned");

      const ready = await pollUntilReady(data.id);
      if (!ready) throw new Error("Repository clone or indexing failed");

      setStageLabel("Deploying AI team...");
      const analysisRes = await fetch("/api/v1/analyses", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ repository_id: data.id }),
      });
      if (!analysisRes.ok) {
        const err = await analysisRes.json().catch(() => ({}));
        const msg = err.error?.message || err.detail || `Analysis trigger failed (${analysisRes.status})`;
        throw new Error(msg);
      }
      const analysisData = await analysisRes.json();
      setAnalysisId(analysisData.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "An unexpected error occurred");
      console.error("Submission failed:", err);
    } finally {
      setLoading(false);
    }
  };

  if (analysisId) {
    return (
      <div className="min-h-[100dvh] flex items-center justify-center bg-[#050505] relative overflow-hidden">
        {/* Subtle radial mesh gradient background */}
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,rgba(34,197,94,0.08)_0%,transparent_60%)]" />
        
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.8, ease: EASE_SPRING }}
          className="text-center z-10"
        >
          <motion.div 
            className="text-brand-accent/80 mb-6 flex justify-center"
            animate={{ scale: [1, 1.05, 1], opacity: [0.8, 1, 0.8] }}
            transition={{ duration: 3, ease: EASE_SPRING, repeat: Infinity }}
          >
            <Lightning size={64} weight="duotone" />
          </motion.div>
          <h1 className="text-4xl md:text-5xl font-semibold mb-4 text-[#f8f9fa] tracking-tight">
            Analysis initiated.
          </h1>
          <p className="text-white/40 mb-10 font-medium">
            Helios is deconstructing your repository.
          </p>
          <Link
            href={"/analysis/" + analysisId}
            className="group inline-flex items-center gap-4 bg-white/5 border border-white/10 px-6 py-4 rounded-full text-sm font-medium hover:bg-white/10 transition-colors duration-500 ease-spring active:scale-[0.98]"
          >
            Enter Dashboard
            <span className="w-8 h-8 rounded-full bg-white/10 flex items-center justify-center group-hover:bg-white/20 transition-all duration-500 ease-spring group-hover:translate-x-1">
              <ArrowRight size={16} weight="bold" />
            </span>
          </Link>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="min-h-[100dvh] bg-[#050505] flex flex-col relative">
      {/* Background textures */}
      <div className="absolute top-0 left-0 right-0 h-[800px] bg-[radial-gradient(ellipse_at_top_center,rgba(34,197,94,0.08)_0%,transparent_80%)] pointer-events-none" />
      <div className="fixed inset-0 bg-grid-white opacity-[0.02] pointer-events-none z-0" />
      
      {/* Fluid Island Nav */}
      <motion.nav 
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, ease: EASE_SPRING }}
        className="fixed top-6 left-1/2 -translate-x-1/2 z-50 w-max"
      >
        <div className="backdrop-blur-2xl bg-[#050505]/40 border border-white/10 rounded-full px-6 py-3 flex items-center gap-8 shadow-2xl">
          <Link href="/" className="text-lg font-semibold tracking-tight text-[#f8f9fa]">
            Helios
          </Link>
          <div className="h-4 w-[1px] bg-white/10" />
          <span className="text-xs uppercase tracking-[0.2em] font-medium text-white/40">
            AI Engineering
          </span>
        </div>
      </motion.nav>

      <main className="flex-1 flex flex-col items-center justify-center px-6 py-40 z-10 w-full max-w-6xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 40, filter: "blur(10px)" }}
          animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
          transition={{ duration: 1, ease: EASE_SPRING }}
          className="w-full text-center mb-24"
        >
          <div className="mb-8 flex justify-center">
            <span className="inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-[11px] uppercase tracking-[0.2em] font-medium bg-brand-accent/10 text-brand-accent border border-brand-accent/20">
              <Lightning size={14} weight="bold" />
              Autonomous Analysis
            </span>
          </div>

          <h1 className="text-6xl md:text-8xl font-semibold mb-6 tracking-tighter leading-[1.1]">
            <span className="text-white/40">Deploy your</span>
            <br />
            <span className="text-[#f8f9fa]">engineering team.</span>
          </h1>

          <p className="text-lg md:text-xl text-white/40 max-w-2xl mx-auto leading-relaxed mt-8">
            Paste any GitHub repository URL. Helios provisions specialized agents to deconstruct architecture, review code, and audit security in seconds.
          </p>

          <motion.form
            onSubmit={handleSubmit}
            className="max-w-xl mx-auto mt-16"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2, duration: 0.8, ease: EASE_SPRING }}
          >
            <div className="relative group">
              <div className="absolute -inset-1 bg-gradient-to-r from-brand-accent/20 to-transparent rounded-[2.5rem] blur opacity-25 group-hover:opacity-50 transition duration-1000 ease-spring" />
              <div className="relative flex items-center bg-[#050505] border border-white/10 rounded-[2rem] p-2 hover:border-white/20 transition-colors duration-500 shadow-2xl">
                <input
                  type="url"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  placeholder="https://github.com/..."
                  className="flex-1 px-6 py-4 bg-transparent border-none outline-none text-[#f8f9fa] placeholder:text-white/20 text-base"
                  required
                />
                <button
                  type="submit"
                  disabled={loading || !url.trim()}
                  className="group/btn bg-[#f8f9fa] text-[#050505] rounded-full px-6 py-4 font-semibold text-sm flex items-center gap-3 hover:bg-white transition-colors duration-300 disabled:opacity-50 active:scale-[0.97]"
                >
                  {loading ? (
                    <span className="flex items-center gap-2">
                      <span className="w-4 h-4 border-2 border-[#050505]/20 border-t-[#050505] rounded-full animate-spin" />
                      {stageLabel}
                    </span>
                  ) : (
                    <>
                      Analyze
                      <span className="w-6 h-6 rounded-full bg-[#050505]/10 flex items-center justify-center group-hover/btn:bg-[#050505]/20 transition-all duration-300">
                        <ArrowRight size={14} weight="bold" />
                      </span>
                    </>
                  )}
                </button>
              </div>
            </div>
            {error && (
              <p className="text-red-400 text-sm mt-4 text-center">{error}</p>
            )}
          </motion.form>
        </motion.div>

        {/* Asymmetrical Bento Grid */}
        <div className="w-full grid grid-cols-1 md:grid-cols-12 gap-6 mt-12">
          {/* Architecture - Span 7 */}
          <motion.div 
            initial={{ opacity: 0, y: 40 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-100px" }}
            transition={{ duration: 0.8, ease: EASE_SPRING }}
            className="md:col-span-7 double-bezel group cursor-default"
          >
            <div className="double-bezel-inner p-8 md:p-12 flex flex-col justify-between min-h-[320px]">
              <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center border border-white/10 mb-12">
                <HardDrives size={24} weight="light" className="text-white/60" />
              </div>
              <div>
                <h3 className="text-2xl font-semibold mb-3 text-[#f8f9fa] tracking-tight">System Architecture</h3>
                <p className="text-white/40 leading-relaxed max-w-md text-sm">
                  Deep structural analysis of your codebase. We map out dependencies, domain boundaries, and overall system design automatically.
                </p>
              </div>
            </div>
          </motion.div>

          {/* Code Review - Span 5 */}
          <motion.div 
            initial={{ opacity: 0, y: 40 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-100px" }}
            transition={{ duration: 0.8, delay: 0.1, ease: EASE_SPRING }}
            className="md:col-span-5 double-bezel group cursor-default"
          >
            <div className="double-bezel-inner p-8 md:p-12 flex flex-col justify-between min-h-[320px]">
              <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center border border-white/10 mb-12">
                <Browser size={24} weight="light" className="text-white/60" />
              </div>
              <div>
                <h3 className="text-2xl font-semibold mb-3 text-[#f8f9fa] tracking-tight">Code Review</h3>
                <p className="text-white/40 leading-relaxed text-sm">
                  Quality and best practices evaluated by specialized AI agents to ensure your code is production-ready.
                </p>
              </div>
            </div>
          </motion.div>

          {/* Security - Span 5 */}
          <motion.div 
            initial={{ opacity: 0, y: 40 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-100px" }}
            transition={{ duration: 0.8, ease: EASE_SPRING }}
            className="md:col-span-5 double-bezel group cursor-default"
          >
            <div className="double-bezel-inner p-8 md:p-12 flex flex-col justify-between min-h-[320px]">
              <div className="w-12 h-12 rounded-full bg-brand-accent/5 flex items-center justify-center border border-brand-accent/20 mb-12">
                <ShieldCheck size={24} weight="light" className="text-brand-accent/80" />
              </div>
              <div>
                <h3 className="text-2xl font-semibold mb-3 text-[#f8f9fa] tracking-tight">Security Audit</h3>
                <p className="text-white/40 leading-relaxed text-sm">
                  Vulnerability detection and threat modeling across your entire stack before you ship.
                </p>
              </div>
            </div>
          </motion.div>

          {/* Performance - Span 7 */}
          <motion.div 
            initial={{ opacity: 0, y: 40 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-100px" }}
            transition={{ duration: 0.8, delay: 0.1, ease: EASE_SPRING }}
            className="md:col-span-7 double-bezel group cursor-default"
          >
            <div className="double-bezel-inner p-8 md:p-12 flex flex-col justify-between min-h-[320px]">
              <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center border border-white/10 mb-12">
                <Lightning size={24} weight="light" className="text-white/60" />
              </div>
              <div>
                <h3 className="text-2xl font-semibold mb-3 text-[#f8f9fa] tracking-tight">Performance</h3>
                <p className="text-white/40 leading-relaxed max-w-md text-sm">
                  Bottleneck analysis and optimization recommendations to keep your application blazing fast.
                </p>
              </div>
            </div>
          </motion.div>
        </div>
      </main>

      <footer className="py-12 text-center text-xs font-medium tracking-widest uppercase text-white/20 border-t border-white/5">
        Helios Vanguard UI
      </footer>
    </div>
  );
}
