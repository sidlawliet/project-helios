"use client";

interface SeverityBadgeProps {
  severity: string;
}

export default function SeverityBadge({ severity }: SeverityBadgeProps) {
  const styles: Record<string, string> = {
    critical:
      "badge-danger",
    high: "badge-warning",
    medium: "badge-info",
    low: "bg-gray-500/10 text-gray-400 border-gray-500/20",
    info: "bg-blue-500/10 text-blue-400 border-blue-500/20",
  };

  return (
    <span
      className={`px-2 py-0.5 text-xs font-medium rounded-full border ${
        styles[severity] || styles.low
      }`}
    >
      {severity}
    </span>
  );
}
