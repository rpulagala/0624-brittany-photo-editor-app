"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { ApiError, apiFetch } from "@/lib/api-client";
import type { MessageChannel } from "@/types";

export function MessageTemplateForm() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [channel, setChannel] = useState<MessageChannel>("sms");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<{ kind: "error" | "success"; text: string } | null>(null);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setMessage(null);
    try {
      await apiFetch("/message-templates", {
        method: "POST",
        body: JSON.stringify({
          name,
          channel,
          subject: channel === "email" ? subject || null : null,
          body,
        }),
      });
      setMessage({ kind: "success", text: "Template created." });
      setName("");
      setSubject("");
      setBody("");
      router.refresh();
    } catch (err) {
      const text =
        err instanceof ApiError
          ? err.status === 403
            ? "Only administrators can create message templates."
            : err.status === 401
              ? "Sign in to create templates."
              : err.message
          : "Failed to create template.";
      setMessage({ kind: "error", text });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mt-6 flex flex-col gap-3 rounded-lg border border-zinc-200 p-4">
      <h2 className="text-sm font-medium text-zinc-900">New Template</h2>
      <input
        type="text"
        placeholder="Template name"
        value={name}
        onChange={(event) => setName(event.target.value)}
        required
        className="rounded border border-zinc-300 px-2 py-1 text-sm"
      />
      <select
        value={channel}
        onChange={(event) => setChannel(event.target.value as MessageChannel)}
        className="rounded border border-zinc-300 px-2 py-1 text-sm"
      >
        <option value="sms">SMS</option>
        <option value="email">Email</option>
        <option value="whatsapp">WhatsApp</option>
      </select>
      {channel === "email" && (
        <input
          type="text"
          placeholder="Subject"
          value={subject}
          onChange={(event) => setSubject(event.target.value)}
          className="rounded border border-zinc-300 px-2 py-1 text-sm"
        />
      )}
      <textarea
        placeholder="Body — use {{customer_name}} etc. for variables"
        value={body}
        onChange={(event) => setBody(event.target.value)}
        required
        rows={3}
        className="rounded border border-zinc-300 px-2 py-1 text-sm"
      />
      <button
        type="submit"
        disabled={submitting}
        className="self-start rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
      >
        {submitting ? "Saving…" : "Create Template"}
      </button>
      {message && (
        <p className={`text-sm ${message.kind === "error" ? "text-red-600" : "text-emerald-600"}`}>
          {message.text}
        </p>
      )}
    </form>
  );
}
