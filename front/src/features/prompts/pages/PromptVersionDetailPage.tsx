import type { ReactNode } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Alert } from "@/components/Alert";
import { Button } from "@/components/Button";
import { Spinner } from "@/components/Spinner";
import { useConfirm } from "@/contexts/ConfirmContext";
import { ActiveBadge } from "@/features/prompts/components/ActiveBadge";
import { CrossFieldsEditor } from "@/features/prompts/components/CrossFieldsEditor";
import { ExtractionFieldsEditor } from "@/features/prompts/components/ExtractionFieldsEditor";
import { RulesEditor } from "@/features/prompts/components/RulesEditor";
import { SimulationPanel } from "@/features/prompts/components/SimulationPanel";
import { useDeletePromptVersion } from "@/features/prompts/hooks/useDeletePromptVersion";
import { useGetPromptVersion } from "@/features/prompts/hooks/useGetPromptVersion";
import { usePublishPromptVersion } from "@/features/prompts/hooks/usePublishPromptVersion";
import { useRulesCatalog } from "@/features/prompts/hooks/useRulesCatalog";
import { rulesProblems } from "@/features/prompts/rules";
import { extractApiMessage } from "@/lib/errors";
import { formatDateTime } from "@/lib/dates";

export function PromptVersionDetailPage(): ReactNode {
  const { tipoId, versionId } = useParams<{ tipoId: string; versionId: string }>();
  const navigate = useNavigate();
  const confirm = useConfirm();

  const { data, isLoading, isError, error } = useGetPromptVersion(versionId);
  const catalog = useRulesCatalog(tipoId);
  const publish = usePublishPromptVersion();
  const remove = useDeletePromptVersion();

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-500">
        <Spinner size="lg" />
      </div>
    );
  }

  if (isError || !data) {
    return (
      <Alert variant="danger" title="No se pudo cargar la version">
        {extractApiMessage(error)}
      </Alert>
    );
  }

  async function handlePublish(): Promise<void> {
    if (!data) return;
    const ok = await confirm({
      title: "Publicar version",
      message:
        "La version publicada pasa a usarse para procesar nuevos casos. La version publicada anterior queda archivada.",
      confirmLabel: "Publicar",
      variant: "primary",
    });
    if (!ok) return;
    publish.mutate(data.id);
  }

  async function handleDelete(): Promise<void> {
    if (!data) return;
    const ok = await confirm({
      title: "Eliminar version",
      message: `Vas a eliminar la version v${data.numero}. Esta accion no se puede deshacer.`,
      confirmLabel: "Eliminar",
      variant: "danger",
    });
    if (!ok) return;
    remove.mutate(data.id, {
      onSuccess: () => navigate(`/configuracion/tipos/${tipoId}`),
    });
  }

  const esPublicada = data.estado === "publicada";
  const esBorrador = data.estado === "borrador";
  const fieldNames = data.extraction_fields.map((f) => f.name);
  const problemasReglas = rulesProblems(catalog.data ?? [], data.rules_config, fieldNames);

  return (
    <div className="space-y-6">
      <Link
        to={`/configuracion/tipos/${tipoId}`}
        className="text-sm text-brand-700 hover:underline"
      >
        ← Volver al tipo documental
      </Link>

      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold text-slate-900">
              Version v{data.numero}
            </h1>
            <ActiveBadge estado={data.estado} />
          </div>
          <p className="text-sm text-slate-600">
            Creada {formatDateTime(data.created_at)}
            {data.activated_at &&
              ` - Publicada ${formatDateTime(data.activated_at)}`}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to={`/configuracion/tipos/${tipoId}/versiones/nueva?base=${data.id}`}
            className="inline-flex items-center gap-2 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Duplicar a nueva version
          </Link>
          {esBorrador && (
            <Link
              to={`/configuracion/tipos/${tipoId}/versiones/${data.id}/editar`}
              className="inline-flex items-center gap-2 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Editar
            </Link>
          )}
          {esBorrador && (
            <Button onClick={handlePublish} loading={publish.isPending}>
              Publicar
            </Button>
          )}
          {!esPublicada && (
            <Button variant="secondary" onClick={handleDelete} loading={remove.isPending}>
              Eliminar
            </Button>
          )}
        </div>
      </header>

      {publish.error && (
        <Alert variant="danger" title="No se pudo publicar">
          {extractApiMessage(publish.error)}
        </Alert>
      )}
      {remove.error && (
        <Alert variant="danger" title="No se pudo eliminar">
          {extractApiMessage(remove.error)}
        </Alert>
      )}

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
          Campos a extraer
        </h2>
        <ExtractionFieldsEditor value={data.extraction_fields} onChange={() => {}} readOnly />
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">Prompt</h2>
        <pre className="overflow-x-auto rounded-md border border-slate-200 bg-white p-4 font-mono text-xs text-slate-800 whitespace-pre-wrap">
          {data.prompt_text}
        </pre>
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
          Validacion cruzada
        </h2>
        <CrossFieldsEditor
          extractionFields={data.extraction_fields}
          value={data.cross_validation_config}
          onChange={() => {}}
          readOnly
        />
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
          Reglas internas
        </h2>
        {problemasReglas.length > 0 && (
          <Alert variant="warning" title="Esta version no se puede publicar asi">
            Hay reglas que necesitan campos que la version no extrae, por lo que fallan
            siempre: {problemasReglas.join(". ")}. Edita el borrador para agregar esos campos
            o dejar de aplicar esas reglas.
          </Alert>
        )}
        <RulesEditor
          catalog={catalog.data ?? []}
          fieldNames={fieldNames}
          value={data.rules_config}
          onChange={() => {}}
          readOnly
        />
      </section>

      <SimulationPanel
        versionId={data.id}
        extractionFields={data.extraction_fields}
        crossFields={data.cross_validation_config}
      />
    </div>
  );
}
