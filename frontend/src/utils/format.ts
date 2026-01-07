/**
 * Format lamports to USDT
 * 1 USDT = 1,000,000 lamports
 */
export function formatLamports(lamports: number): string {
  const usdt = lamports / 1_000_000
  return usdt.toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 6,
  })
}

/**
 * Format number with commas
 */
export function formatNumber(num: number): string {
  return num.toLocaleString()
}

/**
 * Truncate address
 */
export function truncateAddress(address: string, start = 4, end = 4): string {
  if (address.length <= start + end) return address
  return `${address.slice(0, start)}...${address.slice(-end)}`
}

