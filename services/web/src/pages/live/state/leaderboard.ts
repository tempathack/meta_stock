export interface LeaderboardRow {
  ticker: string;
  ts: string;
  value: number;
  absValue: number;
  context: Record<string, unknown> | unknown[] | null;
  updatedAt: string;
}

/** Pure helper: sort descending by absValue, return top-N as a new array. */
function sortDescAndTruncate(rows: LeaderboardRow[], n: number): LeaderboardRow[] {
  return [...rows].sort((a, b) => b.absValue - a.absValue).slice(0, n);
}

/**
 * Seed the leaderboard from an initial query result.
 * Sorts descending by absValue and truncates to topN.
 */
export function seedLeaderboard(rows: LeaderboardRow[], topN: number): LeaderboardRow[] {
  return sortDescAndTruncate(rows, topN);
}

/**
 * Apply a single score message to the leaderboard.
 *
 * Filters out any existing row for the same ticker (upsert),
 * appends the new message, then re-sorts and truncates to topN.
 */
export function applyScore(
  rows: LeaderboardRow[],
  msg: LeaderboardRow,
  topN: number,
): LeaderboardRow[] {
  const next = rows.filter((x) => x.ticker !== msg.ticker);
  next.push(msg);
  return sortDescAndTruncate(next, topN);
}
