import type { ReactNode } from "react";

export function AuthLayout({ title, intro, children }: { title: string; intro?: string; children: ReactNode }) {
  return (
    <div className="mx-auto flex max-w-[420px] flex-col gap-6 px-4 py-8">
      <div className="flex flex-col gap-2">
        <h1 className="text-title">{title}</h1>
        {intro && <p className="text-body text-ink-muted">{intro}</p>}
      </div>
      {children}
    </div>
  );
}
