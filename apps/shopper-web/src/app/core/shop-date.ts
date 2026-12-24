/** Today in Bangladesh as YYYY-MM-DD, whatever the computer's own time zone. */
export function shopToday(now = new Date()): string {
  return new Date(now.getTime() + 6 * 3600_000).toISOString().slice(0, 10);
}
