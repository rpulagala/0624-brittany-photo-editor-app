import { MessageTemplateForm } from "@/components/MessageTemplateForm";
import { fetchWithSession } from "@/lib/api-client";
import type { MessageTemplate } from "@/types";

export const dynamic = "force-dynamic";

export default async function TemplatesPage() {
  const { data: templates, error } = await fetchWithSession<MessageTemplate[]>(
    "/message-templates",
    [],
  );

  return (
    <div className="p-8">
      <h1 className="text-2xl font-semibold text-zinc-900">Message Templates</h1>
      {error && <p className="mt-2 text-sm text-amber-600">{error}</p>}

      <div className="mt-6 flex flex-col gap-3">
        {templates.length === 0 && <p className="text-sm text-zinc-400">No templates yet.</p>}
        {templates.map((template) => (
          <div key={template.id} className="rounded-lg border border-zinc-200 p-4">
            <div className="flex items-center justify-between">
              <p className="font-medium text-zinc-900">{template.name}</p>
              <span className="rounded bg-zinc-100 px-2 py-0.5 text-xs uppercase text-zinc-600">
                {template.channel}
              </span>
            </div>
            {template.subject && <p className="mt-1 text-sm text-zinc-500">Subject: {template.subject}</p>}
            <p className="mt-1 whitespace-pre-wrap text-sm text-zinc-700">{template.body}</p>
          </div>
        ))}
      </div>

      <MessageTemplateForm />
    </div>
  );
}
