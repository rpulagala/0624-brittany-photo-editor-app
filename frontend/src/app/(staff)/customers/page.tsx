import Link from "next/link";

import { fetchWithSession } from "@/lib/api-client";
import type { Customer } from "@/types";

export const dynamic = "force-dynamic";

export default async function CustomersPage() {
  const { data: customers, error } = await fetchWithSession<Customer[]>("/customers", []);

  return (
    <div className="p-8">
      <h1 className="text-2xl font-semibold text-zinc-900">Customers</h1>
      {error && <p className="mt-2 text-sm text-amber-600">{error}</p>}
      <table className="mt-6 w-full text-left text-sm">
        <thead>
          <tr className="border-b border-zinc-200 text-zinc-500">
            <th className="py-2">Name</th>
            <th className="py-2">Status</th>
            <th className="py-2">Stylist</th>
            <th className="py-2">Consultation Date</th>
          </tr>
        </thead>
        <tbody>
          {customers.length === 0 && (
            <tr>
              <td colSpan={4} className="py-6 text-center text-zinc-400">
                No customers yet.
              </td>
            </tr>
          )}
          {customers.map((customer) => (
            <tr key={customer.id} className="border-b border-zinc-100">
              <td className="py-2">
                <Link href={`/customers/${customer.id}`} className="underline">
                  {customer.name}
                </Link>
              </td>
              <td className="py-2">{customer.status}</td>
              <td className="py-2">{customer.assigned_stylist_id ?? "Unassigned"}</td>
              <td className="py-2">{customer.consultation_date ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
