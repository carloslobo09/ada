import { apiClient } from "@/lib/apiClient";
import type {
  Case,
  CaseCliente,
  CasesPage,
  CasesPageCliente,
  EstadoRecontrol,
  ReviewInput,
} from "@/features/cases/types";

export async function getCase(caseId: string): Promise<Case> {
  const response = await apiClient.get<Case>(`/cases/${caseId}`);
  return response.data;
}

export async function getCaseCliente(caseId: string): Promise<CaseCliente> {
  const response = await apiClient.get<CaseCliente>(`/cases/${caseId}`);
  return response.data;
}

export interface ListCasesParams {
  limit?: number;
  offset?: number;
  recontrol?: EstadoRecontrol;
  desde?: string;
  hasta?: string;
  q?: string;
}

export async function listCases(params: ListCasesParams = {}): Promise<CasesPage> {
  const { limit = 50, offset = 0, recontrol, desde, hasta, q } = params;
  const response = await apiClient.get<CasesPage>("/cases", {
    params: {
      limit,
      offset,
      ...(recontrol ? { recontrol } : {}),
      ...(desde ? { desde } : {}),
      ...(hasta ? { hasta } : {}),
      ...(q ? { q } : {}),
    },
  });
  return response.data;
}

export async function listCasesCliente(
  params: Pick<ListCasesParams, "limit" | "offset"> = {},
): Promise<CasesPageCliente> {
  const { limit = 50, offset = 0 } = params;
  const response = await apiClient.get<CasesPageCliente>("/cases", {
    params: { limit, offset },
  });
  return response.data;
}

export async function reviewCase(caseId: string, input: ReviewInput): Promise<Case> {
  const response = await apiClient.patch<Case>(`/cases/${caseId}/review`, input);
  return response.data;
}

export async function getCaseDocument(caseId: string): Promise<Blob> {
  const response = await apiClient.get<Blob>(`/cases/${caseId}/document`, {
    responseType: "blob",
  });
  return response.data;
}
