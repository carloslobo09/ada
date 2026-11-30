import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { Alert } from "@/components/Alert";
import { Spinner } from "@/components/Spinner";
import { useCaseDocument } from "@/features/cases/hooks/useCaseDocument";

interface DocumentViewerProps {
  caseId: string;
  contentType: string;
  fileName: string;
}

export function DocumentViewer({ caseId, contentType, fileName }: DocumentViewerProps): ReactNode {
  const { data, isLoading, isError } = useCaseDocument(caseId);
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {
    if (!data) return;
    const objectUrl = URL.createObjectURL(data);
    setUrl(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [data]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center rounded-md border border-slate-200 bg-white py-16 text-slate-500">
        <Spinner />
      </div>
    );
  }

  if (isError || !url) {
    return (
      <Alert variant="warning" title="No se pudo mostrar el documento">
        El archivo original no esta disponible.
      </Alert>
    );
  }

  return (
    <div className="space-y-2">
      <div className="overflow-hidden rounded-md border border-slate-200 bg-slate-50">
        {contentType.startsWith("image/") ? (
          <img src={url} alt={fileName} className="max-h-[70vh] w-full object-contain" />
        ) : (
          <iframe src={url} title={fileName} className="h-[70vh] w-full" />
        )}
      </div>
      <a
        href={url}
        target="_blank"
        rel="noreferrer"
        className="text-xs text-brand-700 hover:underline"
      >
        Abrir en una pestana nueva
      </a>
    </div>
  );
}
