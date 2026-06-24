import { type CalendarView, dateKey, getMonthGridDays, getWeekDays } from "@/lib/calendar";
import type { Appointment } from "@/types";

const STATUS_STYLES: Record<string, string> = {
  scheduled: "bg-blue-100 text-blue-700",
  confirmed: "bg-emerald-100 text-emerald-700",
  completed: "bg-zinc-200 text-zinc-700",
  cancelled: "bg-red-100 text-red-700",
  no_show: "bg-amber-100 text-amber-700",
};

function groupByDate(appointments: Appointment[]): Map<string, Appointment[]> {
  const map = new Map<string, Appointment[]>();
  for (const appointment of appointments) {
    const key = dateKey(new Date(appointment.scheduled_at));
    const list = map.get(key) ?? [];
    list.push(appointment);
    map.set(key, list);
  }
  for (const list of map.values()) {
    list.sort((a, b) => a.scheduled_at.localeCompare(b.scheduled_at));
  }
  return map;
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
}

function AppointmentChip({
  appointment,
  customerName,
}: {
  appointment: Appointment;
  customerName: string;
}) {
  return (
    <div
      className={`rounded px-2 py-1 text-xs ${STATUS_STYLES[appointment.status] ?? "bg-zinc-100 text-zinc-700"}`}
    >
      <div className="font-medium">
        {formatTime(appointment.scheduled_at)} · {customerName}
      </div>
      <div className="text-[11px] opacity-80">{appointment.type.replace(/_/g, " ")}</div>
    </div>
  );
}

export function AppointmentCalendar({
  view,
  focusDate,
  appointments,
  customerNameById,
}: {
  view: CalendarView;
  focusDate: Date;
  appointments: Appointment[];
  customerNameById: Map<string, string>;
}) {
  const byDate = groupByDate(appointments);
  const nameFor = (customerId: string) => customerNameById.get(customerId) ?? "Unknown customer";

  if (view === "day") {
    const items = byDate.get(dateKey(focusDate)) ?? [];
    return (
      <div className="mt-4 divide-y divide-zinc-100 rounded-lg border border-zinc-200">
        {items.map((appointment) => (
          <div key={appointment.id} className="flex items-center justify-between p-3 text-sm">
            <span className="font-medium text-zinc-900">{formatTime(appointment.scheduled_at)}</span>
            <span>{nameFor(appointment.customer_id)}</span>
            <span className="text-zinc-500">{appointment.type.replace(/_/g, " ")}</span>
            <span
              className={`rounded px-2 py-0.5 text-xs ${STATUS_STYLES[appointment.status] ?? "bg-zinc-100 text-zinc-700"}`}
            >
              {appointment.status.replace(/_/g, " ")}
            </span>
          </div>
        ))}
      </div>
    );
  }

  if (view === "week") {
    const days = getWeekDays(focusDate);
    return (
      <div className="mt-4 grid grid-cols-7 gap-2">
        {days.map((day) => {
          const key = dateKey(day);
          const items = byDate.get(key) ?? [];
          return (
            <div key={key} className="rounded-lg border border-zinc-200 p-2">
              <p className="text-xs font-medium text-zinc-500">
                {day.toLocaleDateString(undefined, { weekday: "short", day: "numeric" })}
              </p>
              <div className="mt-2 flex flex-col gap-1">
                {items.map((appointment) => (
                  <AppointmentChip
                    key={appointment.id}
                    appointment={appointment}
                    customerName={nameFor(appointment.customer_id)}
                  />
                ))}
              </div>
            </div>
          );
        })}
      </div>
    );
  }

  const days = getMonthGridDays(focusDate);
  const currentMonth = focusDate.getMonth();
  return (
    <div className="mt-4 grid grid-cols-7 gap-2">
      {days.map((day) => {
        const key = dateKey(day);
        const items = byDate.get(key) ?? [];
        const inMonth = day.getMonth() === currentMonth;
        return (
          <div
            key={key}
            className={`min-h-[90px] rounded-lg border border-zinc-200 p-2 ${inMonth ? "" : "bg-zinc-50 text-zinc-400"}`}
          >
            <p className="text-xs font-medium">{day.getDate()}</p>
            <div className="mt-1 flex flex-col gap-1">
              {items.slice(0, 3).map((appointment) => (
                <AppointmentChip
                  key={appointment.id}
                  appointment={appointment}
                  customerName={nameFor(appointment.customer_id)}
                />
              ))}
              {items.length > 3 && <p className="text-[11px] text-zinc-500">+{items.length - 3} more</p>}
            </div>
          </div>
        );
      })}
    </div>
  );
}
