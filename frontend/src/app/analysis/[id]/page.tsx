import AnalysisDashboard from "@/components/AnalysisDashboard";
import { Suspense } from "react";

export default async function AnalysisPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center">
          <div className="text-6xl animate-pulse-slow">⚡</div>
        </div>
      }
    >
      <AnalysisDashboard analysisId={id} />
    </Suspense>
  );
}
