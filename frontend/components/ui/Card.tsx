import type { ReactNode } from "react";

export function Card({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      {title ? <h2 className="mb-3 text-lg font-semibold text-slate-900">{title}</h2> : null}
      {children}
    </section>
  );
}

export function StateMessage({ text }: { text: string }) {
  return <p className="rounded-md bg-slate-100 p-3 text-sm text-slate-600">{text}</p>;
}

export function ErrorMessage({ text }: { text: string }) {
  return (
    <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-700">
      {text}
    </p>
  );
}
