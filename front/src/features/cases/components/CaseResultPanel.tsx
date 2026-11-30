import type { ReactNode } from "react";
import type { Case } from "@/features/cases/types";
import { Alert } from "@/components/Alert";
import { DecisionBadge } from "@/features/cases/components/DecisionBadge";
import { DocumentViewer } from "@/features/cases/components/DocumentViewer";
import { RuleResultsList } from "@/features/cases/components/RuleResultsList";
import { CrossValidationList } from "@/features/cases/components/CrossValidationList";
import { NormalizedFieldsTable } from "@/features/cases/components/NormalizedFieldsTable";
import { formatDateTime } from "@/lib/dates";

interface CaseResultPanelProps {
  caso: Case;
}

export function CaseResultPanel({ caso }: CaseResultPanelProps): ReactNode {
  const decision = caso.decision;
  const refs = decision?.refs_evidencias ?? null;

  return (
    <div className="space-y-6">
      <section className="rounded-lg border border-slate-200 bg-white p-6">
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1">
            <p className="text-xs uppercase tracking-wide text-slate-500">Decision</p>
            <DecisionBadge veredicto={decision?.veredicto ?? null} />
          </div>
          <div className="text-right text-xs text-slate-500">
            <p>Caso #{caso.id.slice(0, 8)}</p>
            <p>{formatDateTime(caso.fecha_creacion)}</p>
            <p>
              Estado del caso: <span className="font-medium">{caso.estado}</span>
            </p>
          </div>
        </div>
        {decision?.motivos && (
          <p className="mt-3 text-sm text-slate-700">{decision.motivos}</p>
        )}
        {decision?.confianza_global !== null && decision?.confianza_global !== undefined && (
          <p className="mt-2 text-xs text-slate-500">
            Confianza global: <span className="font-medium">{decision.confianza_global.toFixed(2)}</span>
          </p>
        )}
      </section>

      {caso.documento && (
        <Section title="Documento recibido">
          <dl className="grid gap-y-2 gap-x-6 rounded-md border border-slate-200 bg-white p-4 sm:grid-cols-2">
            <Detail label="Archivo original" value={caso.documento.nombre_original} />
            <Detail label="Tipo de documento" value={caso.documento.tipo_documento_id} />
            <Detail label="Hash integridad" value={caso.documento.hash_integridad} />
            <Detail label="Ubicacion" value={caso.documento.ubicacion_s3} />
            <Detail
              label="Recepcion"
              value={formatDateTime(caso.documento.fecha_recepcion)}
            />
            <Detail label="MIME" value={caso.documento.content_type} />
            <Detail label="Tamano" value={`${(caso.documento.file_size / 1024).toFixed(1)} KB`} />
          </dl>
        </Section>
      )}

      {caso.estado === "rechazado_pre_llm" && (
        <Alert variant="info" title="Sin datos extraidos">
          El caso se rechazo antes de invocar al modelo porque los datos de referencia
          enviados por el cliente estaban incompletos o no correspondian al perfil. Por
          eso no hay extraccion, reglas ni validacion cruzada para revisar.
        </Alert>
      )}

      <div className={caso.documento ? "grid gap-6 lg:grid-cols-2" : undefined}>
        {caso.documento && (
          <Section title="Documento original">
            <DocumentViewer
              caseId={caso.id}
              contentType={caso.documento.content_type}
              fileName={caso.documento.nombre_original}
            />
          </Section>
        )}

        {refs?.resultado_extraccion?.campos_normalizados && (
          <Section title="Datos extraidos">
            <NormalizedFieldsTable
              data={refs.resultado_extraccion.campos_normalizados}
              confidences={refs.resultado_extraccion.confianza_por_campo}
            />
          </Section>
        )}
      </div>

      {refs?.salida_modelo?.contenido_raw && (
        <Section title="Salida del modelo">
          <details className="rounded-md border border-slate-200 bg-white">
            <summary className="cursor-pointer px-4 py-3 text-sm text-slate-700">
              Respuesta cruda del modelo, sin normalizar (version de prompt{" "}
              <span className="font-mono">{refs.salida_modelo.ref_version_prompt.slice(0, 8)}</span>)
            </summary>
            <pre className="overflow-x-auto border-t border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
              {JSON.stringify(refs.salida_modelo.contenido_raw, null, 2)}
            </pre>
          </details>
        </Section>
      )}

      {refs?.evaluacion_reglas && refs.evaluacion_reglas.length > 0 && (
        <Section title="Reglas internas">
          <RuleResultsList results={refs.evaluacion_reglas} />
        </Section>
      )}

      {decision?.cross_validation_results && decision.cross_validation_results.length > 0 && (
        <Section title="Validacion cruzada">
          <CrossValidationList results={decision.cross_validation_results} />
        </Section>
      )}

      {decision?.expected_received && Object.keys(decision.expected_received).length > 0 && (
        <Section title="Datos recibidos del cliente">
          <pre className="overflow-x-auto rounded-md border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
            {JSON.stringify(decision.expected_received, null, 2)}
          </pre>
        </Section>
      )}
    </div>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }): ReactNode {
  return (
    <section className="space-y-3">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">{title}</h2>
      {children}
    </section>
  );
}

function Detail({ label, value }: { label: string; value: string }): ReactNode {
  return (
    <div className="flex flex-col">
      <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</dt>
      <dd className="break-all text-sm text-slate-900">{value}</dd>
    </div>
  );
}
