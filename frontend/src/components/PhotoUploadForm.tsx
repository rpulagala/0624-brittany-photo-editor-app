"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { ApiError, apiFetch } from "@/lib/api-client";
import { PHOTO_SUBTYPES, type PhotoCategory } from "@/types";

interface PresignResponse {
  upload_url: string;
  storage_key: string;
  expires_in: number;
}

export function PhotoUploadForm({ customerId }: { customerId: string }) {
  const router = useRouter();
  const [category, setCategory] = useState<PhotoCategory>("before");
  const [subtype, setSubtype] = useState(PHOTO_SUBTYPES.before[0]);
  const [file, setFile] = useState<File | null>(null);
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<{ kind: "error" | "success"; text: string } | null>(null);

  function handleCategoryChange(next: PhotoCategory) {
    setCategory(next);
    setSubtype(PHOTO_SUBTYPES[next][0]);
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!file) {
      setMessage({ kind: "error", text: "Choose a photo file first." });
      return;
    }

    setSubmitting(true);
    setMessage(null);
    try {
      const contentType = file.type || "image/jpeg";

      const presign = await apiFetch<PresignResponse>(`/customers/${customerId}/photos/presign`, {
        method: "POST",
        body: JSON.stringify({ category, subtype, content_type: contentType }),
      });

      const upload = await fetch(presign.upload_url, {
        method: "PUT",
        headers: { "Content-Type": contentType },
        body: file,
      });
      if (!upload.ok) {
        throw new Error(`Upload to storage failed (HTTP ${upload.status})`);
      }

      await apiFetch(`/customers/${customerId}/photos`, {
        method: "POST",
        body: JSON.stringify({
          storage_key: presign.storage_key,
          category,
          subtype,
          notes: notes || null,
        }),
      });

      setMessage({ kind: "success", text: "Photo uploaded." });
      setFile(null);
      setNotes("");
      router.refresh();
    } catch (err) {
      const text =
        err instanceof ApiError
          ? err.status === 503
            ? "Photo storage isn't configured yet."
            : err.status === 401
              ? "Sign in to upload photos."
              : err.status === 403
                ? "Your role can't upload this type of photo."
                : err.message
          : err instanceof Error
            ? err.message
            : "Upload failed.";
      setMessage({ kind: "error", text });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="mt-4 flex flex-col gap-3 rounded-lg border border-zinc-200 p-4"
    >
      <div className="flex gap-3">
        <select
          value={category}
          onChange={(event) => handleCategoryChange(event.target.value as PhotoCategory)}
          className="rounded border border-zinc-300 px-2 py-1 text-sm"
        >
          <option value="before">Before</option>
          <option value="simulation">Simulation</option>
          <option value="result">Result</option>
        </select>
        <select
          value={subtype}
          onChange={(event) => setSubtype(event.target.value)}
          className="rounded border border-zinc-300 px-2 py-1 text-sm"
        >
          {PHOTO_SUBTYPES[category].map((option) => (
            <option key={option} value={option}>
              {option.replace(/_/g, " ")}
            </option>
          ))}
        </select>
      </div>
      <input
        type="file"
        accept="image/*"
        onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        className="text-sm"
      />
      <input
        type="text"
        placeholder="Notes (optional)"
        value={notes}
        onChange={(event) => setNotes(event.target.value)}
        className="rounded border border-zinc-300 px-2 py-1 text-sm"
      />
      <button
        type="submit"
        disabled={submitting}
        className="self-start rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
      >
        {submitting ? "Uploading…" : "Upload Photo"}
      </button>
      {message && (
        <p className={`text-sm ${message.kind === "error" ? "text-red-600" : "text-emerald-600"}`}>
          {message.text}
        </p>
      )}
    </form>
  );
}
