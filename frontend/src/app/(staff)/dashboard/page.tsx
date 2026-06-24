import Link from "next/link";

import { fetchWithSession } from "@/lib/api-client";
import type { DashboardMetrics, RiskDetectionResponse } from "@/types";

export const dynamic = "force-dynamic";

const RISK_REASON_LABELS: Record<string, string> = {
  overdue_appointment: "Overdue appointment",
  no_recent_contact: "Not responding",
  stalled_lead: "Likely to drop off",
};

export default async function DashboardPage() {
  const [metricsResult, riskResult] = await Promise.all([
    fetchWithSession<DashboardMetrics | null>("/dashboard/metrics", null),
    fetchWithSession<RiskDetectionResponse | null>("/ai/risk-flags", null),
  ]);
  const { data: metrics, error } = metricsResult;
  const { data: risk, error: riskError } = riskResult;

  const customerCards = [
    { label: "New Leads", value: metrics?.customers.new_leads },
    { label: "Conversions", value: metrics?.customers.conversions },
    { label: "Active Customers", value: metrics?.customers.active_customers },
    { label: "Returning Customers", value: metrics?.customers.returning_customers },
  ];

  const appointmentCards = [
    { label: "Appointments Scheduled", value: metrics?.appointments.appointments_scheduled },
    { label: "Appointments Completed", value: metrics?.appointments.appointments_completed },
    {
      label: "No Show Rate",
      value: metrics ? `${metrics.appointments.no_show_rate}%` : undefined,
    },
  ];

  return (
    <div className="p-8">
      <h1 className="text-2xl font-semibold text-zinc-900">Dashboard</h1>
      {metrics && (
        <p className="mt-1 text-sm text-zinc-500">
          {new Date(metrics.range_start).toLocaleDateString()} –{" "}
          {new Date(metrics.range_end).toLocaleDateString()}
        </p>
      )}
      {error && <p className="mt-2 text-sm text-amber-600">{error}</p>}

      <h2 className="mt-8 text-sm font-medium uppercase text-zinc-500">Customer Metrics</h2>
      <div className="mt-3 grid grid-cols-2 gap-4 sm:grid-cols-4">
        {customerCards.map((metric) => (
          <div key={metric.label} className="rounded-lg border border-zinc-200 p-4">
            <p className="text-sm text-zinc-500">{metric.label}</p>
            <p className="mt-2 text-2xl font-semibold text-zinc-900">{metric.value ?? "—"}</p>
          </div>
        ))}
      </div>

      <h2 className="mt-8 text-sm font-medium uppercase text-zinc-500">Appointment Metrics</h2>
      <div className="mt-3 grid grid-cols-2 gap-4 sm:grid-cols-4">
        {appointmentCards.map((metric) => (
          <div key={metric.label} className="rounded-lg border border-zinc-200 p-4">
            <p className="text-sm text-zinc-500">{metric.label}</p>
            <p className="mt-2 text-2xl font-semibold text-zinc-900">{metric.value ?? "—"}</p>
          </div>
        ))}
      </div>

      <h2 className="mt-8 text-sm font-medium uppercase text-zinc-500">Customers Needing Attention</h2>
      {riskError && <p className="mt-2 text-sm text-amber-600">{riskError}</p>}
      <div className="mt-3 flex flex-col gap-2">
        {risk && risk.customers.length === 0 && (
          <p className="text-sm text-zinc-400">No customers currently flagged.</p>
        )}
        {risk?.customers.map((customer) => (
          <Link
            key={customer.customer_id}
            href={`/customers/${customer.customer_id}`}
            className="rounded-lg border border-zinc-200 p-3 text-sm hover:border-zinc-300"
          >
            <div className="flex items-center justify-between">
              <span className="font-medium text-zinc-900">{customer.name}</span>
              <span className="text-xs text-zinc-500">{customer.status}</span>
            </div>
            <div className="mt-1 flex flex-wrap gap-2">
              {customer.flags.map((flag) => (
                <span
                  key={flag.reason}
                  title={flag.detail}
                  className="rounded bg-amber-100 px-2 py-0.5 text-xs text-amber-700"
                >
                  {RISK_REASON_LABELS[flag.reason] ?? flag.reason}
                </span>
              ))}
            </div>
          </Link>
        ))}
      </div>

      <h2 className="mt-8 text-sm font-medium uppercase text-zinc-500">Revenue Metrics</h2>
      <p className="mt-3 text-sm text-zinc-400">
        Not yet available — revenue isn&apos;t recorded anywhere in the system yet. Wiring this up
        needs a way to log what a customer paid for a service first.
      </p>

      <h2 className="mt-8 text-sm font-medium uppercase text-zinc-500">Retention Metrics</h2>
      <p className="mt-3 text-sm text-zinc-400">
        Not yet available — Customer Lifetime Value depends on the same revenue data as the
        metrics above.
      </p>
    </div>
  );
}
