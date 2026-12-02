import type { ReactNode } from "react";
import { missingFields } from "@/features/prompts/rules";
import type { RuleCatalogItem, RuleConfig } from "@/features/prompts/types";

interface RulesEditorProps {
  catalog: RuleCatalogItem[];
  fieldNames: string[];
  value: RuleConfig[];
  onChange: (value: RuleConfig[]) => void;
  readOnly?: boolean;
}

export function RulesEditor({
  catalog,
  fieldNames,
  value,
  onChange,
  readOnly = false,
}: RulesEditorProps): ReactNode {
  if (catalog.length === 0) {
    return (
      <p className="text-sm text-slate-500">
        Este tipo documental no tiene reglas internas registradas. La decision depende solo
        de la validacion cruzada.
      </p>
    );
  }

  const byName = new Map(value.map((rule) => [rule.name, rule]));

  function update(name: string, patch: Partial<RuleConfig>): void {
    onChange(value.map((rule) => (rule.name === name ? { ...rule, ...patch } : rule)));
  }

  return (
    <div className="space-y-3">
      {catalog.map((item) => {
        const cfg = byName.get(item.name);
        const enabled = cfg?.enabled ?? false;
        const critical = cfg?.critical ?? item.default_critical;
        const missing = missingFields(item, fieldNames);

        return (
          <div
            key={item.name}
            className={`space-y-2 rounded-md border p-4 ${
              enabled ? "border-slate-200 bg-white" : "border-slate-200 bg-slate-50"
            }`}
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="space-y-0.5">
                <p className="font-mono text-sm text-slate-900">{item.name}</p>
                <p className="text-sm text-slate-600">{item.description}</p>
                <p className="text-xs text-slate-500">
                  Campos que necesita:{" "}
                  <span className="font-mono">{item.requires.join(", ") || "ninguno"}</span>
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-4 text-sm">
                <label className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={enabled}
                    disabled={readOnly}
                    onChange={(e) => update(item.name, { enabled: e.target.checked })}
                  />
                  <span className="text-slate-700">Aplicar</span>
                </label>
                <label className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={critical}
                    disabled={readOnly || !enabled}
                    onChange={(e) => update(item.name, { critical: e.target.checked })}
                  />
                  <span className="text-slate-700">Critica</span>
                </label>
              </div>
            </div>

            {enabled && missing.length > 0 && (
              <p className="rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                Esta version no extrae <span className="font-mono">{missing.join(", ")}</span>.
                Agrega esos campos o deja de aplicar la regla: sin ellos la regla falla
                siempre.
              </p>
            )}
            {enabled && !critical && (
              <p className="text-xs text-slate-500">
                Informativa: si falla, el caso se aprueba con observaciones.
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}
