import { AddConsultationNoteForm } from "@/components/AddConsultationNoteForm";
import { DownloadReportButton } from "@/components/DownloadReportButton";
import { fetchWithSession } from "@/lib/api-client";
import { PhotoUploadForm } from "@/components/PhotoUploadForm";
import { ProgressTimeline } from "@/components/ProgressTimeline";
import { SendMessageForm } from "@/components/SendMessageForm";
import type {
  ConsultationNote,
  Customer,
  Message,
  MessageTemplate,
  Photo,
  ProgressReport,
  ProgressTimelineResponse,
} from "@/types";

export const dynamic = "force-dynamic";

const MESSAGE_STATUS_STYLES: Record<string, string> = {
  sent: "bg-emerald-100 text-emerald-700",
  delivered: "bg-emerald-100 text-emerald-700",
  queued: "bg-blue-100 text-blue-700",
  failed: "bg-red-100 text-red-700",
};

export default async function CustomerDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  const [
    customerResult,
    photosResult,
    messagesResult,
    templatesResult,
    timelineResult,
    notesResult,
    reportsResult,
  ] = await Promise.all([
    fetchWithSession<Customer | null>(`/customers/${id}`, null),
    fetchWithSession<Photo[]>(`/customers/${id}/photos`, []),
    fetchWithSession<Message[]>(`/customers/${id}/messages`, []),
    fetchWithSession<MessageTemplate[]>("/message-templates", []),
    fetchWithSession<ProgressTimelineResponse | null>(`/customers/${id}/progress-timeline`, null),
    fetchWithSession<ConsultationNote[]>(`/customers/${id}/consultation-notes`, []),
    fetchWithSession<ProgressReport[]>(`/customers/${id}/progress-report`, []),
  ]);
  const { data: customer, error: customerError } = customerResult;
  const { data: photos, error: photosError } = photosResult;
  const { data: messages, error: messagesError } = messagesResult;
  const { data: templates } = templatesResult;
  const { data: timeline, error: timelineError } = timelineResult;
  const { data: notes, error: notesError } = notesResult;
  const { data: reports, error: reportsError } = reportsResult;

  return (
    <div className="p-8">
      {customerError && <p className="text-sm text-amber-600">{customerError}</p>}
      {customer && (
        <>
          <h1 className="text-2xl font-semibold text-zinc-900">{customer.name}</h1>
          <p className="mt-1 text-sm text-zinc-500">
            {customer.status} · {customer.hair_loss_stage ?? "No stage recorded"}
          </p>
        </>
      )}

      <h2 className="mt-8 text-lg font-medium text-zinc-900">Consultation Notes</h2>
      {notesError && <p className="mt-2 text-sm text-amber-600">{notesError}</p>}
      <div className="mt-4 flex flex-col gap-3">
        {notes.length === 0 && <p className="text-sm text-zinc-400">No consultation notes yet.</p>}
        {notes.map((note) => (
          <div key={note.id} className="rounded-lg border border-zinc-200 p-3 text-sm">
            <p className="whitespace-pre-wrap text-zinc-900">{note.content}</p>
            <p className="mt-1 text-xs text-zinc-500">{new Date(note.created_at).toLocaleString()}</p>
          </div>
        ))}
      </div>
      <AddConsultationNoteForm customerId={id} />

      <h2 className="mt-10 text-lg font-medium text-zinc-900">Progress Timeline</h2>
      {timelineError && <p className="mt-2 text-sm text-amber-600">{timelineError}</p>}
      <ProgressTimeline entries={timeline?.entries ?? []} />

      <h2 className="mt-10 text-lg font-medium text-zinc-900">Progress Report</h2>
      {reportsError && <p className="mt-2 text-sm text-amber-600">{reportsError}</p>}
      <div className="mt-4 flex flex-col gap-2">
        {reports.length === 0 && <p className="text-sm text-zinc-400">No reports generated yet.</p>}
        {reports.map((report) => (
          <div key={report.id} className="flex items-center justify-between rounded border border-zinc-200 p-2 text-sm">
            <span className="text-zinc-700">{new Date(report.created_at).toLocaleString()}</span>
            {report.download_url ? (
              <a href={report.download_url} target="_blank" rel="noreferrer" className="text-zinc-700 underline">
                Download
              </a>
            ) : (
              <span className="text-zinc-400">Not saved for re-download (storage not configured)</span>
            )}
          </div>
        ))}
      </div>
      <DownloadReportButton customerId={id} />

      <h2 className="mt-10 text-lg font-medium text-zinc-900">Photos</h2>
      {photosError && <p className="mt-2 text-sm text-amber-600">{photosError}</p>}
      <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
        {photos.length === 0 && <p className="text-sm text-zinc-400">No photos uploaded yet.</p>}
        {photos.map((photo) => (
          <div key={photo.id} className="rounded-lg border border-zinc-200 p-3 text-sm">
            <p className="font-medium text-zinc-900">
              {photo.category} / {photo.subtype.replace(/_/g, " ")}
            </p>
            <p className="text-zinc-500">{new Date(photo.upload_date).toLocaleDateString()}</p>
            {photo.view_url ? (
              <a
                href={photo.view_url}
                target="_blank"
                rel="noreferrer"
                className="text-zinc-700 underline"
              >
                View
              </a>
            ) : (
              <span className="text-zinc-400">No preview (storage not configured)</span>
            )}
          </div>
        ))}
      </div>

      <PhotoUploadForm customerId={id} />

      <h2 className="mt-10 text-lg font-medium text-zinc-900">Messages</h2>
      {messagesError && <p className="mt-2 text-sm text-amber-600">{messagesError}</p>}
      <div className="mt-4 divide-y divide-zinc-100 rounded-lg border border-zinc-200">
        {messages.length === 0 && <p className="p-4 text-sm text-zinc-400">No messages yet.</p>}
        {messages.map((msg) => (
          <div key={msg.id} className="flex items-start justify-between gap-4 p-3 text-sm">
            <div>
              <p className="text-zinc-900">{msg.content}</p>
              <p className="mt-1 text-xs text-zinc-500">
                {msg.channel.toUpperCase()} · {new Date(msg.created_at).toLocaleString()}
              </p>
            </div>
            <span
              className={`shrink-0 rounded px-2 py-0.5 text-xs ${MESSAGE_STATUS_STYLES[msg.status] ?? "bg-zinc-100 text-zinc-700"}`}
            >
              {msg.status}
            </span>
          </div>
        ))}
      </div>

      <SendMessageForm customerId={id} templates={templates} />
    </div>
  );
}
