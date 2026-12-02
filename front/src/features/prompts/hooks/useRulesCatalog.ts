import { useQuery } from "@tanstack/react-query";
import { getRulesCatalog } from "@/features/prompts/api/promptsClient";

export function useRulesCatalog(tipoDocumentoId: string | undefined) {
  return useQuery({
    queryKey: ["document-types", tipoDocumentoId, "rules"],
    queryFn: () => getRulesCatalog(tipoDocumentoId as string),
    enabled: Boolean(tipoDocumentoId),
    staleTime: Infinity,
  });
}
