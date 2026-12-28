import type { InputHTMLAttributes } from "react";

type Props = InputHTMLAttributes<HTMLInputElement> & { label?: string };

export function Input({ label, id, className = "", ...props }: Props) {
  return (
    <label className="block text-sm">
      {label ? <span className="mb-1 block font-medium text-slate-700">{label}</span> : null}
      <input
        id={id}
        className={`w-full rounded-md border border-slate-300 px-3 py-2 text-sm ${className}`}
        {...props}
      />
    </label>
  );
}
