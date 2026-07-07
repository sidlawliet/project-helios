"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

interface Finding {
  id: string;
  title: string;
  severity: string;
  file_path: string | null;
  description: string | null;
  code_snippet: string | null;
  suggestion: string | null;
  line_start: number | null;
  line_end: number | null;
}

interface FindingsData {
  total_findings: number;
  severity_counts: Record<string, number>;
  categories: Record<string, { findings: Finding[]; count: number }>;
  agents: Record<string, { role: string; status: string }>;
}

const severityColors: Record<string, { bg: string; text: string; border: string }> = {
  critical: { bg: "bg-red-500/10", text: "text-red-400", border: "border-red-500/20" },
  high: { bg: "bg-orange-500/10", text: "text-orange-400", border: "border-orange-500/20" },
  medium: { bg: "bg-yellow-500/10", text: "text-yellow-400", border: "border-yellow-500/20" },
  low: { bg: "bg-blue-500/10", text: "text-blue-400", border: "border-blue-500/20" },
  info: { bg: "bg-gray-500/10", text: "text-gray-400", border: "border-gray-500/20" },
};

const agentIcons: Record<string, string> = {
  architecture: "🏗️",
  code_review: "🔍",
  security: "🛡️",
  performance: "⚡",
};

export default function FindingsPanel({ analysisId }: { analysisId: string }) {
  const [data, setData] = useState<FindingsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [selectedFinding, setSelectedFinding] = useState<Finding | null>(null);

  useEffect(() => {
    fetch(`/api/v1/analyses/${analysisId}/findings/grouped`)
      .then((r) => r.json())
      .then((d) => {
        setData(d);
        const cats = Object.keys(d.categories || {});
        if (cats.length > 0) setSelectedCategory(cats[0]);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [analysisId]);

  if (loading) {
    return (
      <div className="space-y-4">
        {[1, 2, 3].map((i) => (
          <div key={i} className="card animate-pulse">
            <div className="h-4 bg-gray-800 rounded w-1/3 mb-3" />
            <div className="h-3 bg-gray-800 rounded w-2/3" />
          </div>
        ))}
      </div>
    );
  }

  if (!data || data.total_findings === 0) {
    return (
      <div className="card text-center py-12">
        <div className="text-4xl mb-4">👍</div>
        <h3 className="text-lg font-semibold mb-2">No Findings</h3>
        <p className="text-gray-500">
          The analysis completed but no issues were detected.
          This could mean the repository is well-structured or the AI
          needs more context to provide meaningful results.
        </p>
      </div>
    );
  }

  const categories = Object.entries(data.categories || {});
  const currentCategory = selectedCategory
    ? data.categories[selectedCategory]
    : null;

  return (
    <div className="space-y-6">
      {/* Severity Summary */}
      <div className="grid grid-cols-5 gap-3">
        {Object.entries(data.severity_counts).map(([sev, count]) => {
          if (count === 0) return null;
          const colors = severityColors[sev] || severityColors.info;
          return (
            <div
              key={sev}
              className={`card text-center py-4 ${colors.border}`}
            >
              <div className={`text-2xl font-bold ${colors.text}`}>{count}</div>
              <div className="text-xs text-gray-500 capitalize">{sev}</div>
            </div>
          );
        })}
      </div>

      {/* Category Tabs */}
      <div className="flex flex-wrap gap-2">
        {categories.map(([cat, catData]) => (
          <button
            key={cat}
            onClick={() => {
              setSelectedCategory(cat);
              setSelectedFinding(null);
            }}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
              selectedCategory === cat
                ? "bg-helios-500/20 text-helios-300 border border-helios-500/30"
                : "bg-gray-800/50 text-gray-400 hover:text-gray-300 border border-gray-800"
            }`}
          >
            {cat.replace(/_/g, " ")}
            <span className="ml-1.5 text-xs opacity-60">({catData.count})</span>
          </button>
        ))}
      </div>

      {/* Findings List + Detail */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* List */}
        <div className="space-y-2">
          {currentCategory?.findings.map((f) => (
            <button
              key={f.id}
              onClick={() => setSelectedFinding(f)}
              className={`w-full text-left p-3 rounded-lg transition-all border ${
                selectedFinding?.id === f.id
                  ? "bg-helios-500/10 border-helios-500/30"
                  : "bg-gray-900/40 border-gray-800/50 hover:border-gray-700"
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <span className="text-sm font-medium text-gray-200 line-clamp-2">
                  {f.title}
                </span>
                <span
                  className={`shrink-0 px-2 py-0.5 text-xs font-medium rounded-full ${
                    severityColors[f.severity]?.bg || severityColors.info.bg
                  } ${
                    severityColors[f.severity]?.text || severityColors.info.text
                  } border ${
                    severityColors[f.severity]?.border ||
                    severityColors.info.border
                  }`}
                >
                  {f.severity}
                </span>
              </div>
              {f.file_path && (
                <div className="text-xs text-gray-600 mt-1 truncate">
                  {f.file_path}
                </div>
              )}
            </button>
          ))}
        </div>

        {/* Detail */}
        <AnimatePresence mode="wait">
          {selectedFinding ? (
            <motion.div
              key={selectedFinding.id}
              initial={{ opacity: 0, x: 10 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -10 }}
              className="card space-y-4"
            >
              <div className="flex items-start justify-between gap-3">
                <h3 className="font-semibold text-base">
                  {selectedFinding.title}
                </h3>
                <span
                  className={`shrink-0 px-2 py-0.5 text-xs font-medium rounded-full ${
                    severityColors[selectedFinding.severity]?.bg ||
                    severityColors.info.bg
                  } ${
                    severityColors[selectedFinding.severity]?.text ||
                    severityColors.info.text
                  } border ${
                    severityColors[selectedFinding.severity]?.border ||
                    severityColors.info.border
                  }`}
                >
                  {selectedFinding.severity}
                </span>
              </div>

              {selectedFinding.file_path && (
                <div className="flex items-center gap-2 text-xs text-gray-500">
                  <span>📁</span>
                  <code className="font-mono text-gray-400">
                    {selectedFinding.file_path}
                  </code>
                  {selectedFinding.line_start && (
                    <span>
                      :{selectedFinding.line_start}
                      {selectedFinding.line_end &&
                        selectedFinding.line_end !== selectedFinding.line_start &&
                        `-${selectedFinding.line_end}`}
                    </span>
                  )}
                </div>
              )}

              {selectedFinding.description && (
                <div>
                  <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">
                    Description
                  </h4>
                  <p className="text-sm text-gray-300 leading-relaxed">
                    {selectedFinding.description}
                  </p>
                </div>
              )}

              {selectedFinding.code_snippet && (
                <div>
                  <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">
                    Code
                  </h4>
                  <pre className="text-xs font-mono bg-gray-950 rounded-lg p-3 overflow-x-auto text-gray-300 border border-gray-800">
                    {selectedFinding.code_snippet}
                  </pre>
                </div>
              )}

              {selectedFinding.suggestion && (
                <div className="bg-green-500/5 border border-green-500/10 rounded-lg p-3">
                  <h4 className="text-xs font-semibold text-green-400 uppercase tracking-wider mb-1">
                    💡 Suggestion
                  </h4>
                  <p className="text-sm text-gray-300 leading-relaxed">
                    {selectedFinding.suggestion}
                  </p>
                </div>
              )}
            </motion.div>
          ) : (
            <div className="card flex items-center justify-center text-center py-12 text-gray-600">
              <div>
                <div className="text-3xl mb-2">📋</div>
                <p className="text-sm">Select a finding to view details</p>
              </div>
            </div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
