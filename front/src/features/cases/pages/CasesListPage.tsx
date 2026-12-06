import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { Alert } from "@/components/Alert";
import { Pagination } from "@/components/Pagination";
import { Spinner } from "@/components/Spinner";
import { useAuth } from "@/features/auth/hooks/useAuth";
import { DecisionBadge } from "@/features/cases/components/DecisionBadge";
import { RecontrolBadge } from "@/features/cases/components/RecontrolBadge";
import { useListCases, useListCasesCliente } from "@/features/cases/hooks/useListCases";
import type {
  CaseClienteListItem,
  CasesListItem,
  EstadoRecontrol,
} from "@/features/cases/types";
import { DashboardPanel } from "@/features/metrics/components/DashboardPanel";
import { defaultRange, type DateRange } from "@/features/metrics/dateRange";
import { extractApiMessage } from "@/lib/errors";
import { formatDateTime } from "@/lib/dates";

type Tab = EstadoRecontrol | "todos";

const PAGE_SIZE = 10;
const SEARCH_DELAY_MS = 300;
const CASE_ID_FRAGMENT = /^[0-9a-f-]{1,36}$/i;

function cleanSearch(text: string): string {
  return text.trim().replace(/^#/, "");
}

const TABS: { id: Tab; label: string; description: string }[] = [
  {
    id: "todos",
    label: "Todos",
    description: "Todos los casos sin filtrar por estado de Re Control.",
  },
  {
    id: "pendiente",
    label: "Sin revisar",
    description:
      "Casos emitidos por la plataforma que aun no fueron revisados por el entrenador.",
  },
  {
    id: "incorrecto",
    label: "Con observacion",
    description:
      "Casos en los que el entrenador marco el analisis como incorrecto. Insumo para la siguiente version del prompt.",
  },
];

export function CasesListPage(): ReactNode {
  const { user } = useAuth();
  const isEntrenador = user?.rol === "entrenador" || user?.rol === "admin";

  return isEntrenador ? <EntrenadorView /> : <ClienteView />;
}

function EntrenadorView(): ReactNode {
  const [tab, setTab] = useState<Tab>("todos");
  const [page, setPage] = useState(1);
  const [range, setRange] = useState<DateRange>(defaultRange);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const typed = cleanSearch(search);
  const searchInvalid = typed !== "" && !CASE_ID_FRAGMENT.test(typed);

  useEffect(() => {
    const next = searchInvalid ? "" : typed;
    const timer = setTimeout(() => {
      setQuery(next);
      setPage(1);
    }, SEARCH_DELAY_MS);
    return () => clearTimeout(timer);
  }, [typed, searchInvalid]);

  const isSearching = query !== "";
  const pageParams = { limit: PAGE_SIZE, offset: (page - 1) * PAGE_SIZE };
  const params = isSearching
    ? { ...pageParams, q: query }
    : {
        ...pageParams,
        desde: range.desde,
        hasta: range.hasta,
        ...(tab === "todos" ? {} : { recontrol: tab }),
      };
  const { data, isLoading, isError, error } = useListCases(params);
  const current = TABS.find((t) => t.id === tab) as (typeof TABS)[number];

  return (
    <div className="space-y-6">
      <header className="space-y-1">
        <h1 className="text-2xl font-semibold text-slate-900">Re Control</h1>
        <p className="text-sm text-slate-600">
          Panel operativo del entrenador: indicadores de proceso y bandeja de casos para
          revisar.
        </p>
      </header>

      <DashboardPanel
        range={range}
        onRangeChange={(next) => {
          setRange(next);
          setPage(1);
        }}
      />

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
          Bandeja de casos
        </h2>

        <div className="space-y-1">
          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-700">Buscar caso por numero</span>
            <div className="flex gap-2">
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Ej: 3f2a9c1e"
                autoComplete="off"
                spellCheck={false}
                className="w-full max-w-sm rounded-md border border-slate-300 px-3 py-1.5 font-mono text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
              />
              {search !== "" && (
                <button
                  type="button"
                  onClick={() => setSearch("")}
                  className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                >
                  Limpiar
                </button>
              )}
            </div>
          </label>
          {searchInvalid && (
            <p className="text-xs text-red-600">
              El numero de caso solo tiene digitos, letras de la a a la f y guiones.
            </p>
          )}
        </div>

        {!isSearching && (
          <nav className="flex flex-wrap gap-1 rounded-lg border border-slate-200 bg-white p-1">
            {TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => {
                  setTab(t.id);
                  setPage(1);
                }}
                className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                  tab === t.id
                    ? "bg-brand-50 text-brand-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                {t.label}
              </button>
            ))}
          </nav>
        )}

        <p className="text-xs text-slate-500">
          {isSearching
            ? `Casos cuyo numero empieza con ${query}. La busqueda recorre todos los casos, sin filtro de fechas ni de estado.`
            : current.description}
        </p>

        {isLoading && (
          <div className="flex items-center justify-center py-12 text-slate-500">
            <Spinner size="lg" />
          </div>
        )}

        {isError && (
          <Alert variant="danger" title="No se pudo cargar la bandeja">
            {extractApiMessage(error)}
          </Alert>
        )}

        {data && data.items.length === 0 && (
          <Alert variant="info">
            {isSearching
              ? "No hay ningun caso cuyo numero empiece con ese texto."
              : "No hay casos en esta vista para el rango de fechas elegido."}
          </Alert>
        )}

        {data && data.items.length > 0 && <CasesList items={data.items} />}

        {data && (
          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            total={data.total}
            onPageChange={setPage}
          />
        )}
      </section>
    </div>
  );
}

function ClienteView(): ReactNode {
  const [page, setPage] = useState(1);
  const { data, isLoading, isError, error } = useListCasesCliente({
    limit: PAGE_SIZE,
    offset: (page - 1) * PAGE_SIZE,
  });

  return (
    <div className="space-y-4">
      <header className="space-y-1">
        <h1 className="text-2xl font-semibold text-slate-900">Mis casos</h1>
        <p className="text-sm text-slate-600">
          Listado de los documentos que enviaste a la plataforma y la decision asociada.
        </p>
      </header>

      {isLoading && (
        <div className="flex items-center justify-center py-12 text-slate-500">
          <Spinner size="lg" />
        </div>
      )}

      {isError && (
        <Alert variant="danger" title="No se pudo cargar la lista">
          {extractApiMessage(error)}
        </Alert>
      )}

      {data && data.items.length === 0 && (
        <Alert variant="info">Aun no enviaste casos.</Alert>
      )}

      {data && data.items.length > 0 && <ClientesCasesList items={data.items} />}

      {data && (
        <Pagination
          page={page}
          pageSize={PAGE_SIZE}
          total={data.total}
          onPageChange={setPage}
        />
      )}
    </div>
  );
}

function ClientesCasesList({ items }: { items: CaseClienteListItem[] }): ReactNode {
  return (
    <ul className="divide-y divide-slate-100 overflow-hidden rounded-lg border border-slate-200 bg-white">
      {items.map((item) => (
        <li key={item.id}>
          <Link
            to={`/casos/${item.id}`}
            className="flex items-center justify-between gap-4 px-5 py-3 transition-colors hover:bg-slate-50"
          >
            <div>
              <p className="text-sm font-medium text-slate-900">
                Caso #{item.id.slice(0, 8)}
              </p>
              <p className="text-xs text-slate-500">
                {formatDateTime(item.fecha_creacion)} - {item.estado}
              </p>
            </div>
            <DecisionBadge veredicto={item.veredicto} />
          </Link>
        </li>
      ))}
    </ul>
  );
}

function CasesList({ items }: { items: CasesListItem[] }): ReactNode {
  return (
    <ul className="divide-y divide-slate-100 overflow-hidden rounded-lg border border-slate-200 bg-white">
      {items.map((item) => (
        <li key={item.id}>
          <Link
            to={`/casos/${item.id}`}
            className="flex items-center justify-between gap-4 px-5 py-3 transition-colors hover:bg-slate-50"
          >
            <div>
              <p className="text-sm font-medium text-slate-900">
                Caso #{item.id.slice(0, 8)}
              </p>
              <p className="text-xs text-slate-500">
                {formatDateTime(item.fecha_creacion)} - {item.estado}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <RecontrolBadge estado={item.estado_recontrol} />
              <DecisionBadge veredicto={item.decision?.veredicto ?? null} />
            </div>
          </Link>
        </li>
      ))}
    </ul>
  );
}
