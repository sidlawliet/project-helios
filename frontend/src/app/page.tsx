"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import Link from "next/link";

export default function Home() {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [analysisId, setAnalysisId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const pollUntilReady = async (repoId: string): Promise<boolean> => {
    for (let i = 0; i < 30; i++) {
      const res = await fetch(`/api/v1/repositories/${repoId}`);
      if (!res.ok) return false;
      const data = await res.json();
      if (data.status === "ready" || data.status === "error") return data.status === "ready";
      await new Promise((r) => setTimeout(r, 2000));
    }
    return false;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;

    setLoading(true);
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

      // Wait for clone+index to complete
      const ready = await pollUntilReady(data.id);
      if (!ready) throw new Error("Repository clone or indexing failed");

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
      <div className="min-h-screen flex items-center justify-center">
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="text-center"
        >
          <div className="text-6xl mb-6 animate-pulse-slow">⚡</div>
          <h1 className="text-3xl font-bold gradient-text mb-4">
            Analysis Started!
          </h1>
          <p className="text-gray-400 mb-8">
            Helios is analyzing your repository...
          </p>
          <Link
            href={"/analysis/" + analysisId}
            className="btn-primary inline-block"
          >
            View Dashboard
          </Link>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col">
      <nav className="border-b border-gray-800/50 backdrop-blur-xl bg-gray-950/80 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <Link href="/" className="text-2xl font-bold gradient-text">
            Helios
          </Link>
          <span className="text-sm text-gray-500">AI Engineering Team</span>
        </div>
      </nav>

      <main className="flex-1 flex flex-col items-center justify-center px-6">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-center max-w-3xl"
        >
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{
              delay: 0.2,
              type: "spring",
              stiffness: 200,
            }}
            className="text-7xl mb-8"
          >
            ☀️
          </motion.div>

          <h1 className="text-5xl md:text-7xl font-extrabold mb-6 tracking-tight">
            <span className="gradient-text">Your AI</span>
            <br />
            <span className="text-white">Engineering Team</span>
          </h1>

          <p className="text-lg md:text-xl text-gray-400 mb-12 max-w-2xl mx-auto leading-relaxed">
            Paste any GitHub repository URL and watch as Helios deploys
            <span className="text-helios-300">
              {" "}
              specialized AI engineers
            </span>{" "}
            to analyze architecture, review code, check security, and generate
            comprehensive reports.
          </p>

          <motion.form
            onSubmit={handleSubmit}
            className="max-w-2xl mx-auto"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4 }}
          >
            <div className="flex gap-3 glass-panel p-2 rounded-2xl">
              <input
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://github.com/owner/repository"
                className="flex-1 px-4 py-3 bg-transparent border-none outline-none text-gray-100 placeholder-gray-600 text-base"
                required
              />
              <button
                type="submit"
                disabled={loading || !url.trim()}
                className="btn-primary whitespace-nowrap"
              >
                {loading ? (
                  <span className="flex items-center gap-2">
                    <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    Analyzing...
                  </span>
                ) : (
                  "Analyze →"
                )}
              </button>
            </div>
          </motion.form>

          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.8 }}
            className="mt-20 grid grid-cols-2 md:grid-cols-4 gap-4 text-left"
          >
            {[
              {
                icon: "🏗️",
                title: "Architecture",
                desc: "System design analysis",
              },
              {
                icon: "🔍",
                title: "Code Review",
                desc: "Quality & best practices",
              },
              {
                icon: "🛡️",
                title: "Security",
                desc: "Vulnerability detection",
              },
              {
                icon: "⚡",
                title: "Performance",
                desc: "Bottleneck analysis",
              },
            ].map((f) => (
              <div key={f.title} className="card hover:-translate-y-1">
                <div className="text-2xl mb-2">{f.icon}</div>
                <h3 className="font-semibold text-sm mb-1">{f.title}</h3>
                <p className="text-xs text-gray-500">{f.desc}</p>
              </div>
            ))}
          </motion.div>
        </motion.div>
      </main>

      <footer className="border-t border-gray-800/30 py-6 text-center text-sm text-gray-600">
        Helios — AI Engineering Platform
      </footer>
    </div>
  );
}
