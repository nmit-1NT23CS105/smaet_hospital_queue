export function formatDateTime(value?: string | null): string {
  if (!value) {
    return '--'
  }
  return new Date(value).toLocaleString([], {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

export function formatShortTime(value?: string | null): string {
  if (!value) {
    return '--'
  }
  return new Date(value).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function toDatetimeLocalValue(value?: string | null): string {
  if (!value) {
    return ''
  }
  const date = new Date(value)
  const offset = date.getTimezoneOffset()
  const adjusted = new Date(date.getTime() - offset * 60_000)
  return adjusted.toISOString().slice(0, 16)
}
