import Link from "next/link";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/customers", label: "Customers" },
  { href: "/appointments", label: "Appointments" },
  { href: "/templates", label: "Templates" },
];

export default function StaffLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-full flex-col">
      <nav className="flex gap-4 border-b border-zinc-200 px-8 py-3 text-sm">
        {NAV_ITEMS.map((item) => (
          <Link key={item.href} href={item.href} className="text-zinc-700 hover:underline">
            {item.label}
          </Link>
        ))}
      </nav>
      <div className="flex-1">{children}</div>
    </div>
  );
}
