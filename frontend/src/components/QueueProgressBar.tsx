interface QueueProgressBarProps {
  position?: number | null
  total?: number | null
}

export function QueueProgressBar({ position, total }: QueueProgressBarProps) {
  const progress = !position || !total ? 0 : Math.max(0, Math.min(100, ((total - position + 1) / total) * 100))

  return <progress aria-label="Queue progress" className="progress-shell" max={100} value={progress} />
}