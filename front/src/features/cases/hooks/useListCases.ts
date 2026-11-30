import { keepPreviousData, useQuery } from "@tanstack/react-query";
import {
  listCases,
  listCasesCliente,
  type ListCasesParams,
} from "@/features/cases/api/casesClient";

export function useListCases(params: ListCasesParams = {}) {
  return useQuery({
    queryKey: ["cases", params],
    queryFn: () => listCases(params),
    placeholderData: keepPreviousData,
  });
}

export function useListCasesCliente(params: Pick<ListCasesParams, "limit" | "offset"> = {}) {
  return useQuery({
    queryKey: ["cases", "cliente", params],
    queryFn: () => listCasesCliente(params),
    placeholderData: keepPreviousData,
  });
}
