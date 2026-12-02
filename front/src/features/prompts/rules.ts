import type { RuleCatalogItem, RuleConfig } from "@/features/prompts/types";

export function mergeWithCatalog(
  catalog: RuleCatalogItem[],
  config: RuleConfig[] | null,
): RuleConfig[] {
  const byName = new Map((config ?? []).map((rule) => [rule.name, rule]));
  return catalog.map(
    (item) =>
      byName.get(item.name) ?? {
        name: item.name,
        // Version nueva: todas las reglas. Version existente: las no configuradas quedan sin aplicar.
        enabled: config === null,
        critical: item.default_critical,
      },
  );
}

export function missingFields(item: RuleCatalogItem, fieldNames: string[]): string[] {
  return item.requires.filter((field) => !fieldNames.includes(field));
}

// Reglas habilitadas que necesitan campos que la version no extrae.
export function rulesProblems(
  catalog: RuleCatalogItem[],
  config: RuleConfig[],
  fieldNames: string[],
): string[] {
  const enabled = new Set(config.filter((rule) => rule.enabled).map((rule) => rule.name));
  return catalog
    .filter((item) => enabled.has(item.name))
    .map((item) => ({ item, missing: missingFields(item, fieldNames) }))
    .filter(({ missing }) => missing.length > 0)
    .map(({ item, missing }) => `${item.name} necesita: ${missing.join(", ")}`);
}
