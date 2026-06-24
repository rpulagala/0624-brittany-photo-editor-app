import Link from "next/link";

export default function Home() {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-6 bg-zinc-50 p-16 text-center">
      <h1 className="text-3xl font-semibold tracking-tight text-zinc-900">
        Hair Restoration & Wig Business Management Platform
      </h1>
      <div className="flex gap-4">
        <Link
          href="/dashboard"
          className="rounded-full bg-zinc-900 px-5 py-3 text-sm font-medium text-white"
        >
          Staff Dashboard
        </Link>
        <Link
          href="/portal"
          className="rounded-full border border-zinc-300 px-5 py-3 text-sm font-medium text-zinc-900"
        >
          Customer Portal
        </Link>
      </div>
    </div>
  );
}
