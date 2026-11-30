const HAS_ZONE = /([zZ]|[+-]\d{2}:?\d{2})$/;

const DATE_TIME_FORMAT = new Intl.DateTimeFormat("es-AR", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

/**
 * La API devuelve las fechas en UTC y sin sufijo de zona. Sin esta correccion
 * el navegador las interpreta como hora local.
 */
export function parseApiDate(value: string): Date {
  return new Date(HAS_ZONE.test(value) ? value : `${value}Z`);
}

export function formatDateTime(value: string): string {
  return DATE_TIME_FORMAT.format(parseApiDate(value));
}
