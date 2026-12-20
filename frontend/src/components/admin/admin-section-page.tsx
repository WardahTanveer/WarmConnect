import type { ReactNode } from "react";

type AdminSectionPageProps = {
  title: string;
  description: string;
  children?: ReactNode;
};

export default function AdminSectionPage({
  title,
  description,
  children,
}: AdminSectionPageProps) {
  return (
    <section className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#172B4D]">{title}</h1>
        <p className="mt-2 text-sm text-slate-500">{description}</p>
      </div>

      {children ?? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center shadow-sm">
          <p className="text-sm text-slate-500">
            This section isn&apos;t connected to data yet. Existing admin
            tables are on the Dashboard page.
          </p>
        </div>
      )}
    </section>
  );
}