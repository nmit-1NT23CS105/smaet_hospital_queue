interface TokenCardProps {
  token: string
  doctorName: string
  departmentName: string
  queuePosition?: number | null
  estimatedWaitMinutes?: number | null
  emergency?: boolean
}

export function TokenCard({ token, doctorName, departmentName, queuePosition, estimatedWaitMinutes, emergency }: TokenCardProps) {
  return (
    <article className="token-card">
      <div>
        <p className="eyebrow">Current Token</p>
        <h2>{token}</h2>
        <p className="token-subtitle">
          {departmentName} with {doctorName}
        </p>
      </div>
      <div className="token-grid">
        <div>
          <span>Queue Position</span>
          <strong>{queuePosition ?? '-'}</strong>
        </div>
        <div>
          <span>Estimated Wait</span>
          <strong>{estimatedWaitMinutes ?? '-'} min</strong>
        </div>
        <div>
          <span>Priority</span>
          <strong>{emergency ? 'Emergency' : 'Standard'}</strong>
        </div>
      </div>
    </article>
  )
}
