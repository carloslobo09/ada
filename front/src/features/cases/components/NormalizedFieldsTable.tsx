import type { ReactNode } from "react";
import { humanize } from "@/lib/strings";

interface NormalizedFieldsTableProps {
  data: Record<string, unknown>;
  labels?: Record<string, string>;
  confidences?: Record<string, number>;
}

const LOW_CONFIDENCE = 0.7;

export function NormalizedFieldsTable({
  data,
  labels,
  confidences,
}: NormalizedFieldsTableProps): ReactNode {
  const keys = Object.keys(data);
  if (keys.length === 0) {
    return (
      <p className="text-sm text-slate-500">
        El modelo no devolvio campos extraidos.
      </p>
    );
  }

  return (
    <dl className="grid gap-y-3 gap-x-6 rounded-md border border-slate-200 bg-white p-4 sm:grid-cols-2">
      {keys.map((key) => (
        <div key={key} className="flex flex-col">
          <dt className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-slate-500">
            {labels?.[key] ?? humanize(key)}
            {confidences?.[key] !== undefined && (
              <ConfidenceBadge value={confidences[key]} />
            )}
          </dt>
          <dd className="text-sm text-slate-900">{formatValue(data[key])}</dd>
        </div>
      ))}
    </dl>
  );
}

function ConfidenceBadge({ value }: { value: number }): ReactNode {
  const low = value < LOW_CONFIDENCE;
  return (
    <span
      title="Confianza informada por el modelo para este campo"
      className={`rounded-full px-1.5 py-0.5 text-[10px] font-semibold normal-case tracking-normal ${
        low ? "bg-rose-100 text-rose-800" : "bg-emerald-100 text-emerald-800"
      }`}
    >
      {Math.round(value * 100)}%
    </span>
  );
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "-";
  if (typeof value === "boolean") return value ? "Si" : "No";
  return String(value);
}
