import type { RuleCatalogItem, RuleConfig } from "@/features/prompts/types";

/** Completa la configuracion con las reglas del catalogo que todavia no figuran. */
export function mergeWithCatalog(
  catalog: RuleCatalogItem[],
  config: RuleConfig[] | null,
): RuleConfig[] {
  const byName = new Map((config ?? []).map((rule) => [rule.name, rule]));
  return catalog.map(
    (item) =>
      byName.get(item.name) ?? {
        name: item.name,
        // Una version nueva parte con todas las reglas; en una existente, las
        // reglas que no estaban configuradas quedan sin aplicar.
        enabled: config === null,
        critical: item.default_critical,
      },
  );
}

/** Campos que una regla necesita y que la version no extrae. */
export function missingFields(item: RuleCatalogItem, fieldNames: string[]): string[] {
  return item.requires.filter((field) => !fieldNames.includes(field));
}

/** Mensajes para las reglas habilitadas que no pueden evaluarse con los campos actuales. */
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
