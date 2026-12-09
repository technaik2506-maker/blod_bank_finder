const TWENTY_FOUR_HOURS_MS = 24 * 60 * 60 * 1000;

export function isStockOutdated(
  stockLastUpdatedAt: string | null,
  referenceNowMs: number = Date.now(),
): boolean {
  if (!stockLastUpdatedAt) {
    return true;
  }
  const updatedMs = new Date(stockLastUpdatedAt).getTime();
  if (Number.isNaN(updatedMs)) {
    return true;
  }
  return referenceNowMs - updatedMs > TWENTY_FOUR_HOURS_MS;
}

export function formatTimestamp(isoString: string | null): string {
  if (!isoString) {
    return 'Never updated';
  }
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return 'Unknown';
  }
  return new Intl.DateTimeFormat('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date);
}

export function formatRelativeAge(
  isoString: string | null,
  referenceNowMs: number = Date.now(),
): string {
  if (!isoString) {
    return 'No verified stock update yet';
  }
  const updatedMs = new Date(isoString).getTime();
  if (Number.isNaN(updatedMs)) {
    return 'Unknown';
  }
  const diffMinutes = Math.max(0, Math.floor((referenceNowMs - updatedMs) / 60000));
  if (diffMinutes < 1) {
    return 'Just now';
  }
  if (diffMinutes < 60) {
    return `${diffMinutes} min${diffMinutes === 1 ? '' : 's'} ago`;
  }
  const diffHours = Math.floor(diffMinutes / 60);
  if (diffHours < 24) {
    return `${diffHours} hour${diffHours === 1 ? '' : 's'} ago`;
  }
  const diffDays = Math.floor(diffHours / 24);
  return `${diffDays} day${diffDays === 1 ? '' : 's'} ago`;
}

export function sanitizeLocationQuery(value: string): string {
  return value.trim().replace(/\s+/g, ' ');
}

export function isValidLocationQuery(value: string): boolean {
  const cleaned = sanitizeLocationQuery(value);
  return cleaned.length >= 2 && cleaned.length <= 120;
}
