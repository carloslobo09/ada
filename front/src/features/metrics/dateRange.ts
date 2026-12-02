export interface DateRange {
  desde: string;
  hasta: string;
}

export function isoDate(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export function addDays(d: Date, days: number): Date {
  const next = new Date(d);
  next.setDate(d.getDate() + days);
  return next;
}

export function lastDays(days: number): DateRange {
  const today = new Date();
  return { desde: isoDate(addDays(today, -(days - 1))), hasta: isoDate(today) };
}

export function defaultRange(): DateRange {
  return lastDays(7);
}
