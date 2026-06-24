export type CalendarView = "day" | "week" | "month";

function atMidnight(date: Date): Date {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

export function addDays(date: Date, amount: number): Date {
  const next = new Date(date);
  next.setDate(next.getDate() + amount);
  return next;
}

export function getWeekDays(date: Date): Date[] {
  const weekStart = addDays(atMidnight(date), -atMidnight(date).getDay());
  return Array.from({ length: 7 }, (_, i) => addDays(weekStart, i));
}

/** 6 full weeks (42 days) starting on the Sunday on/before the 1st of the
 * month — enough to cover any month's grid including lead/trail days. */
export function getMonthGridDays(date: Date): Date[] {
  const day = atMidnight(date);
  const monthStart = new Date(day.getFullYear(), day.getMonth(), 1);
  const gridStart = addDays(monthStart, -monthStart.getDay());
  return Array.from({ length: 42 }, (_, i) => addDays(gridStart, i));
}

/** Range to request from the API — matches exactly what the view renders,
 * including month view's grid padding, so nothing on a padding day is missed. */
export function getRangeForView(view: CalendarView, date: Date): { start: Date; end: Date } {
  const day = atMidnight(date);
  if (view === "day") {
    return { start: day, end: addDays(day, 1) };
  }
  if (view === "week") {
    const days = getWeekDays(day);
    return { start: days[0], end: addDays(days[6], 1) };
  }
  const gridDays = getMonthGridDays(day);
  return { start: gridDays[0], end: addDays(gridDays[41], 1) };
}

export function shiftDate(view: CalendarView, date: Date, direction: 1 | -1): Date {
  if (view === "day") return addDays(date, direction);
  if (view === "week") return addDays(date, direction * 7);
  return new Date(date.getFullYear(), date.getMonth() + direction, 1);
}

export function dateKey(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function formatRangeLabel(view: CalendarView, date: Date): string {
  const fmt = (d: Date) => d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
  if (view === "day") return fmt(date);
  if (view === "month") return date.toLocaleDateString(undefined, { month: "long", year: "numeric" });
  const days = getWeekDays(date);
  return `${fmt(days[0])} – ${fmt(days[6])}`;
}
