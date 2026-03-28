import { useToast } from '../context/ToastContext'

export function ToastViewport() {
  const { toasts, dismissToast } = useToast()

  return (
    <aside className="toast-stack" aria-live="polite" aria-atomic="true">
      {toasts.map((toast) => (
        <article className={`toast-card toast-${toast.tone ?? 'info'}`} key={toast.id}>
          <div>
            <strong>{toast.title}</strong>
            <p>{toast.message}</p>
          </div>
          <button aria-label="Dismiss notification" onClick={() => dismissToast(toast.id)} type="button">
            ×
          </button>
        </article>
      ))}
    </aside>
  )
}
