"use client";

import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";

import { ApiError, apiFetch } from "@/lib/api-client";
import type { MessageChannel, MessageTemplate } from "@/types";

type DraftPurpose = "appointment_reminder" | "follow_up" | "general";

interface MessageDraftResponse {
  draft: string;
}

export function SendMessageForm({
  customerId,
  templates,
}: {
  customerId: string;
  templates: MessageTemplate[];
}) {
  const router = useRouter();
  const [channel, setChannel] = useState<MessageChannel>("sms");
  const [templateId, setTemplateId] = useState<string>("");
  const [content, setContent] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<{ kind: "error" | "success"; text: string } | null>(null);

  const [purpose, setPurpose] = useState<DraftPurpose>("appointment_reminder");
  const [instructions, setInstructions] = useState("");
  const [generating, setGenerating] = useState(false);
  const [draftMessage, setDraftMessage] = useState<{ kind: "error" | "success"; text: string } | null>(
    null,
  );

  const templatesForChannel = useMemo(
    () => templates.filter((template) => template.channel === channel),
    [templates, channel],
  );

  function handleChannelChange(next: MessageChannel) {
    setChannel(next);
    setTemplateId("");
  }

  async function handleGenerateDraft() {
    setGenerating(true);
    setDraftMessage(null);
    try {
      const response = await apiFetch<MessageDraftResponse>("/ai/message-draft", {
        method: "POST",
        body: JSON.stringify({
          customer_id: customerId,
          channel,
          purpose,
          instructions: instructions || null,
        }),
      });
      setContent(response.draft);
      setDraftMessage({ kind: "success", text: "Draft generated — review and edit before sending." });
    } catch (err) {
      const text =
        err instanceof ApiError
          ? err.status === 503
            ? "AI assistant isn't configured yet."
            : err.status === 403
              ? "Your role can't generate message drafts."
              : err.status === 401
                ? "Sign in to generate drafts."
                : err.message
          : "Failed to generate draft.";
      setDraftMessage({ kind: "error", text });
    } finally {
      setGenerating(false);
    }
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setMessage(null);
    try {
      await apiFetch(`/customers/${customerId}/messages`, {
        method: "POST",
        body: JSON.stringify({
          channel,
          template_id: templateId || null,
          content: templateId ? null : content,
        }),
      });
      setMessage({ kind: "success", text: "Message sent." });
      setContent("");
      router.refresh();
    } catch (err) {
      const text =
        err instanceof ApiError
          ? err.status === 503
            ? "Messaging provider isn't configured yet — the attempt was still recorded."
            : err.status === 403
              ? "Your role can't send messages."
              : err.status === 401
                ? "Sign in to send messages."
                : err.message
          : "Failed to send message.";
      setMessage({ kind: "error", text });
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mt-4 flex flex-col gap-3 rounded-lg border border-zinc-200 p-4">
      <div className="flex gap-3">
        <select
          value={channel}
          onChange={(event) => handleChannelChange(event.target.value as MessageChannel)}
          className="rounded border border-zinc-300 px-2 py-1 text-sm"
        >
          <option value="sms">SMS</option>
          <option value="email">Email</option>
          <option value="whatsapp">WhatsApp</option>
        </select>
        <select
          value={templateId}
          onChange={(event) => setTemplateId(event.target.value)}
          className="rounded border border-zinc-300 px-2 py-1 text-sm"
        >
          <option value="">No template (write custom message)</option>
          {templatesForChannel.map((template) => (
            <option key={template.id} value={template.id}>
              {template.name}
            </option>
          ))}
        </select>
      </div>

      {!templateId && channel !== "whatsapp" && (
        <div className="flex flex-col gap-2 rounded border border-dashed border-zinc-300 p-3">
          <div className="flex flex-wrap gap-2">
            <select
              value={purpose}
              onChange={(event) => setPurpose(event.target.value as DraftPurpose)}
              className="rounded border border-zinc-300 px-2 py-1 text-sm"
            >
              <option value="appointment_reminder">Appointment reminder</option>
              <option value="follow_up">Follow-up check-in</option>
              <option value="general">General outreach</option>
            </select>
            <input
              type="text"
              placeholder="Extra instructions (optional)"
              value={instructions}
              onChange={(event) => setInstructions(event.target.value)}
              className="flex-1 rounded border border-zinc-300 px-2 py-1 text-sm"
            />
            <button
              type="button"
              onClick={handleGenerateDraft}
              disabled={generating}
              className="rounded border border-zinc-300 px-3 py-1 text-sm font-medium text-zinc-700 disabled:opacity-50"
            >
              {generating ? "Generating…" : "✨ Generate with AI"}
            </button>
          </div>
          {draftMessage && (
            <p className={`text-xs ${draftMessage.kind === "error" ? "text-red-600" : "text-emerald-600"}`}>
              {draftMessage.text}
            </p>
          )}
        </div>
      )}

      {!templateId && (
        <textarea
          placeholder="Message content"
          value={content}
          onChange={(event) => setContent(event.target.value)}
          rows={3}
          className="rounded border border-zinc-300 px-2 py-1 text-sm"
        />
      )}
      <button
        type="submit"
        disabled={submitting}
        className="self-start rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
      >
        {submitting ? "Sending…" : "Send Message"}
      </button>
      {message && (
        <p className={`text-sm ${message.kind === "error" ? "text-red-600" : "text-emerald-600"}`}>
          {message.text}
        </p>
      )}
    </form>
  );
}
