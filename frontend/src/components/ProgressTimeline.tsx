import type { TimelineEntry } from "@/types";

const APPOINTMENT_STATUS_STYLES: Record<string, string> = {
  scheduled: "bg-blue-100 text-blue-700",
  confirmed: "bg-emerald-100 text-emerald-700",
  completed: "bg-zinc-200 text-zinc-700",
  cancelled: "bg-red-100 text-red-700",
  no_show: "bg-amber-100 text-amber-700",
};

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

export function ProgressTimeline({ entries }: { entries: TimelineEntry[] }) {
  if (entries.length === 0) {
    return <p className="mt-4 text-sm text-zinc-400">No progress recorded yet.</p>;
  }

  return (
    <ol className="mt-4 flex flex-col gap-4 border-l border-zinc-200 pl-4">
      {entries.map((entry) => (
        <li key={`${entry.entry_type}-${entry.occurred_at}-${"photo" in entry ? entry.photo.id : entry.appointment.id}`} className="relative flex gap-3">
          <span className="absolute -left-[21px] mt-1.5 h-2 w-2 rounded-full bg-zinc-400" />
          <div className="flex-1">
            <p className="text-xs text-zinc-500">{formatDate(entry.occurred_at)}</p>
            {entry.entry_type === "photo" ? (
              <div className="mt-1 flex items-center gap-2 text-sm">
                <span className="rounded bg-zinc-100 px-2 py-0.5 text-xs uppercase text-zinc-600">
                  {entry.photo.category}
                </span>
                <span className="text-zinc-900">{entry.photo.subtype.replace(/_/g, " ")}</span>
                {entry.photo.view_url ? (
                  <a href={entry.photo.view_url} target="_blank" rel="noreferrer" className="text-zinc-700 underline">
                    View
                  </a>
                ) : (
                  <span className="text-zinc-400">(no preview)</span>
                )}
              </div>
            ) : (
              <div className="mt-1 flex items-center gap-2 text-sm">
                <span className="text-zinc-900">{entry.appointment.type.replace(/_/g, " ")}</span>
                <span
                  className={`rounded px-2 py-0.5 text-xs ${APPOINTMENT_STATUS_STYLES[entry.appointment.status] ?? "bg-zinc-100 text-zinc-700"}`}
                >
                  {entry.appointment.status.replace(/_/g, " ")}
                </span>
              </div>
            )}
          </div>
        </li>
      ))}
    </ol>
  );
}
