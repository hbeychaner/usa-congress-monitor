/** A calendar day as published, without moving it to the visitor's time zone. */
export function formatDay(value: string): string {
  const day = new Date(`${value.slice(0, 10)}T00:00:00Z`);
  return Number.isNaN(day.getTime()) ? value : day.toLocaleDateString(undefined, { timeZone: 'UTC', dateStyle: 'medium' });
}
