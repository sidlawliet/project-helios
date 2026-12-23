"use client";

import { useEffect, useMemo, useState } from "react";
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
  category?: string;
}

interface FindingsData {
  total_findings: number;
  severity_counts: Record<string, number>;
  categories: Record<string, { findings: Finding[]; count: number }>;
  agents: Record<string, { role: string; status: string }>;
}

const SEVERITY_ORDER = ["critical", "high", "medium", "low", "info"] as const;

const severityRank: Record<string, number> = {
  critical: 0,
  high: 1,
  medium: 2,
  low: 3,
  info: 4,
};

const severityColors: Record<
  string,
  { bg: string; text: string; border: string; activeBorder: string }
> = {
  critical: {
    bg: "bg-red-500/10",
    text: "text-red-400",
    border: "border-red-500/20",
    activeBorder: "border-red-400 ring-1 ring-red-400/50 bg-red-500/15",
  },
  high: {
    bg: "bg-orange-500/10",
    text: "text-orange-400",
    border: "border-orange-500/20",
    activeBorder: "border-orange-400 ring-1 ring-orange-400/50 bg-orange-500/15",
  },
  medium: {
    bg: "bg-yellow-500/10",
    text: "text-yellow-400",
    border: "border-yellow-500/20",
    activeBorder: "border-yellow-400 ring-1 ring-yellow-400/50 bg-yellow-500/15",
  },
  low: {
    bg: "bg-blue-500/10",
    text: "text-blue-400",
    border: "border-blue-500/20",
    activeBorder: "border-blue-400 ring-1 ring-blue-400/50 bg-blue-500/15",
  },
  info: {
    bg: "bg-gray-500/10",
    text: "text-gray-400",
    border: "border-gray-500/20",
    activeBorder: "border-gray-400 ring-1 ring-gray-400/50 bg-gray-500/15",
  },
};

export default function FindingsPanel({ analysisId }: { analysisId: string }) {
  const [data, setData] = useState<FindingsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState<string>("all");
  const [selectedSeverity, setSelectedSeverity] = useState<string>("all");
  const [selectedFinding, setSelectedFinding] = useState<Finding | null>(null);

  useEffect(() => {
    fetch(`/api/v1/analyses/${analysisId}/findings/grouped`)
      .then((r) => r.json())
      .then((d: FindingsData) => {
        setData(d);
        setSelectedCategory("all");
        setSelectedSeverity("all");
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [analysisId]);

  const allFindings = useMemo<Finding[]>(() => {
    if (!data?.categories) return [];
    const list: Finding[] = [];
    for (const [cat, catData] of Object.entries(data.categories)) {
      for (const f of catData.findings) {
        list.push({ ...f, category: cat });
      }
    }
    return list.sort(
      (a, b) =>
        (severityRank[a.severity?.toLowerCase()] ?? 99) -
        (severityRank[b.severity?.toLowerCase()] ?? 99)
    );
  }, [data]);

  const visibleFindings = useMemo(() => {
    return allFindings.filter((f) => {
      const matchesCat =
        selectedCategory === "all" || f.category === selectedCategory;
      const matchesSev =
        selectedSeverity === "all" ||
        f.severity?.toLowerCase() === selectedSeverity;
      return matchesCat && matchesSev;
    });
  }, [allFindings, selectedCategory, selectedSeverity]);

  const handleSeverityClick = (sev: string) => {
    const nextSev = selectedSeverity === sev ? "all" : sev;
    setSelectedSeverity(nextSev);
    setSelectedFinding(null);

    if (nextSev !== "all" && selectedCategory !== "all") {
      const hasMatchInCat = allFindings.some(
        (f) => f.category === selectedCategory && f.severity?.toLowerCase() === nextSev
      );
      if (!hasMatchInCat) {
        setSelectedCategory("all");
      }
    }
  };

  const handleCategoryClick = (cat: string) => {
    setSelectedCategory(cat);
    setSelectedFinding(null);

    if (cat !== "all" && selectedSeverity !== "all") {
      const hasMatchInSev = allFindings.some(
        (f) => f.category === cat && f.severity?.toLowerCase() === selectedSeverity
      );
      if (!hasMatchInSev) {
        setSelectedSeverity("all");
      }
    }
  };

  if (loading) {
    return (
      <div className="space-y-4 p-6">
        {[1, 2, 3].map((i) => (
          <div
            key={i}
            className="rounded-xl border border-white/10 bg-white/[0.02] p-6 animate-pulse"
          >
            <div className="h-4 bg-white/10 rounded w-1/3 mb-3" />
            <div className="h-3 bg-white/10 rounded w-2/3" />
          </div>
        ))}
      </div>
    );
  }

  if (!data || data.total_findings === 0) {
    return (
      <div className="rounded-2xl border border-white/10 bg-white/[0.02] text-center py-12 px-6">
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

  return (
    <div className="space-y-6 p-6">
      {/* Clickable Priority / Severity Tabs */}
      <div>
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs uppercase tracking-[0.18em] text-white/40 font-medium">
            Filter by Priority
          </span>
          {(selectedSeverity !== "all" || selectedCategory !== "all") && (
            <button
              type="button"
              onClick={() => {
                setSelectedSeverity("all");
                setSelectedCategory("all");
                setSelectedFinding(null);
              }}
              className="text-xs text-brand-accent hover:underline"
            >
              Reset filters
            </button>
          )}
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <button
            type="button"
            onClick={() => {
              setSelectedSeverity("all");
              setSelectedFinding(null);
            }}
            className={`rounded-xl border text-center py-4 px-3 transition-all cursor-pointer ${
              selectedSeverity === "all"
                ? "border-brand-accent/60 bg-brand-accent/10 ring-1 ring-brand-accent/40"
                : "border-white/10 bg-white/[0.02] hover:border-white/25"
            }`}
          >
            <div className="text-2xl font-bold text-[#f8f9fa]">
              {data.total_findings}
            </div>
            <div className="text-xs text-white/50 capitalize mt-0.5">
              All Priorities
            </div>
          </button>

          {SEVERITY_ORDER.map((sev) => {
            const count = data.severity_counts?.[sev] || 0;
            const colors = severityColors[sev] || severityColors.info;
            const isActive = selectedSeverity === sev;
            return (
              <button
                key={sev}
                type="button"
                disabled={count === 0}
                onClick={() => handleSeverityClick(sev)}
                className={`rounded-xl border text-center py-4 px-3 transition-all ${
                  count === 0
                    ? "border-white/5 bg-white/[0.01] opacity-35 cursor-not-allowed"
                    : isActive
                    ? `${colors.activeBorder} cursor-pointer`
                    : `${colors.border} bg-white/[0.02] hover:border-white/30 cursor-pointer`
                }`}
              >
                <div className={`text-2xl font-bold ${colors.text}`}>
                  {count}
                </div>
                <div className="text-xs text-white/50 capitalize mt-0.5">
                  {sev}
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Category Tabs */}
      <div>
        <div className="text-xs uppercase tracking-[0.18em] text-white/40 font-medium mb-2">
          Category
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => handleCategoryClick("all")}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
              selectedCategory === "all"
                ? "bg-brand-accent/15 text-brand-accent border border-brand-accent/30"
                : "bg-gray-800/50 text-gray-400 hover:text-gray-300 border border-gray-800"
            }`}
          >
            All Categories
            <span className="ml-1.5 text-xs opacity-60">
              ({data.total_findings})
            </span>
          </button>

          {categories.map(([cat, catData]) => (
            <button
              key={cat}
              type="button"
              onClick={() => handleCategoryClick(cat)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
                selectedCategory === cat
                  ? "bg-brand-accent/15 text-brand-accent border border-brand-accent/30"
                  : "bg-gray-800/50 text-gray-400 hover:text-gray-300 border border-gray-800"
              }`}
            >
              {cat.replace(/_/g, " ")}
              <span className="ml-1.5 text-xs opacity-60">
                ({catData.count})
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Findings List + Detail */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* List */}
        <div className="space-y-2 max-h-[560px] overflow-y-auto pr-1">
          {visibleFindings.length === 0 ? (
            <div className="rounded-xl border border-white/10 bg-white/[0.02] p-8 text-center text-sm text-white/40">
              No findings match this priority and category filter.
            </div>
          ) : (
            visibleFindings.map((f) => {
              const sevKey = f.severity?.toLowerCase() || "info";
              const colors = severityColors[sevKey] || severityColors.info;
              return (
                <button
                  key={f.id}
                  type="button"
                  onClick={() => setSelectedFinding(f)}
                  className={`w-full text-left p-3.5 rounded-xl transition-all border ${
                    selectedFinding?.id === f.id
                      ? "bg-brand-accent/10 border-brand-accent/35"
                      : "bg-white/[0.02] border-white/10 hover:border-white/25"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <span className="text-sm font-medium text-gray-200 line-clamp-2">
                      {f.title}
                    </span>
                    <span
                      className={`shrink-0 px-2 py-0.5 text-xs font-medium rounded-full capitalize ${colors.bg} ${colors.text} border ${colors.border}`}
                    >
                      {f.severity}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 mt-1.5 text-xs text-white/40">
                    {f.category && (
                      <span className="px-1.5 py-0.5 rounded bg-white/5 text-white/50 capitalize">
                        {f.category.replace(/_/g, " ")}
                      </span>
                    )}
                    {f.file_path && (
                      <span className="truncate font-mono">{f.file_path}</span>
                    )}
                  </div>
                </button>
              );
            })
          )}
        </div>

        {/* Detail */}
        <AnimatePresence mode="wait">
          {selectedFinding ? (
            <motion.div
              key={selectedFinding.id}
              initial={{ opacity: 0, x: 10 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -10 }}
              className="rounded-xl border border-white/10 bg-white/[0.02] p-6 space-y-4 h-fit"
            >
              <div className="flex items-start justify-between gap-3">
                <h3 className="font-semibold text-base text-[#f8f9fa]">
                  {selectedFinding.title}
                </h3>
                <span
                  className={`shrink-0 px-2 py-0.5 text-xs font-medium rounded-full capitalize ${
                    severityColors[selectedFinding.severity?.toLowerCase()]
                      ?.bg || severityColors.info.bg
                  } ${
                    severityColors[selectedFinding.severity?.toLowerCase()]
                      ?.text || severityColors.info.text
                  } border ${
                    severityColors[selectedFinding.severity?.toLowerCase()]
                      ?.border || severityColors.info.border
                  }`}
                >
                  {selectedFinding.severity}
                </span>
              </div>

              {selectedFinding.file_path && (
                <div className="flex items-center gap-2 text-xs text-gray-400">
                  <span>📁</span>
                  <code className="font-mono text-gray-300">
                    {selectedFinding.file_path}
                  </code>
                  {selectedFinding.line_start && (
                    <span>
                      :{selectedFinding.line_start}
                      {selectedFinding.line_end &&
                        selectedFinding.line_end !==
                          selectedFinding.line_start &&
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
                  <pre className="text-xs font-mono bg-[#030303] rounded-lg p-3 overflow-x-auto text-gray-300 border border-white/10">
                    {selectedFinding.code_snippet}
                  </pre>
                </div>
              )}

              {selectedFinding.suggestion && (
                <div className="bg-green-500/5 border border-green-500/20 rounded-lg p-3">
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
            <div className="rounded-xl border border-white/10 bg-white/[0.02] flex items-center justify-center text-center py-12 text-gray-500">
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
