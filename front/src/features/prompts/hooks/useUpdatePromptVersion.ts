import { useMutation, useQueryClient } from "@tanstack/react-query";
import { updatePromptVersion } from "@/features/prompts/api/promptsClient";
import type { UpdatePromptVersionInput } from "@/features/prompts/types";

export function useUpdatePromptVersion() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ versionId, payload }: { versionId: string; payload: UpdatePromptVersionInput }) =>
      updatePromptVersion(versionId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["prompt-versions"] });
    },
  });
}
