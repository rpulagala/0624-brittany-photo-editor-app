"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { ApiError, apiFetch } from "@/lib/api-client";

export function AddConsultationNoteForm({ customerId }: { customerId: string }) {
  const router = useRouter();
  const [content, setContent] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<{ kind: "error" | "success"; text: string } | null>(null);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setMessage(null);
    try {
      await apiFetch(`/customers/${customerId}/consultation-notes`, {
        method: "POST",
        body: JSON.stringify({ content }),
      });
      setMessage({ kind: "success", text: "Note added." });
      setContent("");
      router.refresh();
    } catch (err) {
      const text =
        err instanceof ApiError
          ? err.status === 403
            ? "Only stylists and admins can add consultation notes."
            : err.status === 401
              ? "Sign in to add notes."
              : err.message
          : "Failed to add note.";
      setMessage({ kind: "error", text });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mt-4 flex flex-col gap-3 rounded-lg border border-zinc-200 p-4">
      <textarea
        placeholder="Add a consultation note…"
        value={content}
        onChange={(event) => setContent(event.target.value)}
        required
        rows={3}
        className="rounded border border-zinc-300 px-2 py-1 text-sm"
      />
      <button
        type="submit"
        disabled={submitting}
        className="self-start rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
      >
        {submitting ? "Saving…" : "Add Note"}
      </button>
      {message && (
        <p className={`text-sm ${message.kind === "error" ? "text-red-600" : "text-emerald-600"}`}>
          {message.text}
        </p>
      )}
    </form>
  );
}
