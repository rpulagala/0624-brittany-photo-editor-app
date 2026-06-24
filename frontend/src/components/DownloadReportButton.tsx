"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { ApiError, apiFetchBlob } from "@/lib/api-client";

export function DownloadReportButton({ customerId }: { customerId: string }) {
  const router = useRouter();
  const [recommendations, setRecommendations] = useState("");
  const [generating, setGenerating] = useState(false);
  const [message, setMessage] = useState<{ kind: "error" | "success"; text: string } | null>(null);

  async function handleDownload() {
    setGenerating(true);
    setMessage(null);
    try {
      const blob = await apiFetchBlob(`/customers/${customerId}/progress-report`, {
        method: "POST",
        body: JSON.stringify({ recommendations: recommendations || null }),
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `progress-report-${customerId}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
      setMessage({ kind: "success", text: "Report downloaded." });
      router.refresh();
    } catch (err) {
      const text =
        err instanceof ApiError
          ? err.status === 403
            ? "Your role can't generate progress reports."
            : err.status === 401
              ? "Sign in to generate reports."
              : err.message
          : "Failed to generate report.";
      setMessage({ kind: "error", text });
    } finally {
      setGenerating(false);
    }
  }

  return (
    <div className="mt-4 flex flex-col gap-3 rounded-lg border border-zinc-200 p-4">
      <textarea
        placeholder="Recommendations (optional)"
        value={recommendations}
        onChange={(event) => setRecommendations(event.target.value)}
        rows={2}
        className="rounded border border-zinc-300 px-2 py-1 text-sm"
      />
      <button
        type="button"
        onClick={handleDownload}
        disabled={generating}
        className="self-start rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
      >
        {generating ? "Generating…" : "Download PDF Report"}
      </button>
      {message && (
        <p className={`text-sm ${message.kind === "error" ? "text-red-600" : "text-emerald-600"}`}>
          {message.text}
        </p>
      )}
    </div>
  );
}
