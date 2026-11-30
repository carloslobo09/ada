import { useQuery } from "@tanstack/react-query";
import { getCaseDocument } from "@/features/cases/api/casesClient";

export function useCaseDocument(caseId: string | undefined) {
  return useQuery({
    queryKey: ["cases", caseId, "document"],
    queryFn: () => getCaseDocument(caseId as string),
    enabled: Boolean(caseId),
    staleTime: Infinity,
  });
}
