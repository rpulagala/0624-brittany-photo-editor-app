import Link from "next/link";

import { AppointmentCalendar } from "@/components/AppointmentCalendar";
import { fetchWithSession } from "@/lib/api-client";
import { type CalendarView, dateKey, formatRangeLabel, getRangeForView, shiftDate } from "@/lib/calendar";
import type { Appointment, Customer } from "@/types";

export const dynamic = "force-dynamic";

const VIEWS: CalendarView[] = ["day", "week", "month"];

function parseView(value: string | string[] | undefined): CalendarView {
  return value === "week" || value === "month" ? value : "day";
}

function parseDate(value: string | string[] | undefined): Date {
  if (typeof value === "string") {
    const parsed = new Date(`${value}T00:00:00`);
    if (!Number.isNaN(parsed.getTime())) return parsed;
  }
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth(), now.getDate());
}

export default async function AppointmentsPage({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const params = await searchParams;
  const view = parseView(params.view);
  const focusDate = parseDate(params.date);
  const { start, end } = getRangeForView(view, focusDate);

  const [appointmentsResult, customersResult] = await Promise.all([
    fetchWithSession<Appointment[]>(
      `/appointments?start=${start.toISOString()}&end=${end.toISOString()}`,
      [],
    ),
    fetchWithSession<Customer[]>("/customers", []),
  ]);
  const { data: appointments, error } = appointmentsResult;
  const { data: customers } = customersResult;
  const customerNameById = new Map(customers.map((customer) => [customer.id, customer.name]));

  const hrefFor = (nextView: CalendarView, date: Date) =>
    `/appointments?view=${nextView}&date=${dateKey(date)}`;

  return (
    <div className="p-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-zinc-900">Appointments</h1>
        <div className="flex gap-2 text-sm">
          {VIEWS.map((v) => (
            <Link
              key={v}
              href={hrefFor(v, focusDate)}
              className={`rounded px-3 py-1 capitalize ${
                v === view ? "bg-zinc-900 text-white" : "border border-zinc-300 text-zinc-700"
              }`}
            >
              {v}
            </Link>
          ))}
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between">
        <div className="flex gap-2 text-sm">
          <Link href={hrefFor(view, shiftDate(view, focusDate, -1))} className="rounded border border-zinc-300 px-3 py-1">
            ‹ Prev
          </Link>
          <Link href={hrefFor(view, new Date())} className="rounded border border-zinc-300 px-3 py-1">
            Today
          </Link>
          <Link href={hrefFor(view, shiftDate(view, focusDate, 1))} className="rounded border border-zinc-300 px-3 py-1">
            Next ›
          </Link>
        </div>
        <p className="text-sm text-zinc-500">{formatRangeLabel(view, focusDate)}</p>
      </div>

      {error && <p className="mt-2 text-sm text-amber-600">{error}</p>}
      {appointments.length === 0 && <p className="mt-4 text-sm text-zinc-400">No appointments scheduled.</p>}

      <AppointmentCalendar
        view={view}
        focusDate={focusDate}
        appointments={appointments}
        customerNameById={customerNameById}
      />
    </div>
  );
}
