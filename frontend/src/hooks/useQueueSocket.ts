import { useEffect, useRef } from 'react'

import { useToast } from '../context/ToastContext'
import { createQueueSocketUrl } from '../services/api'
import type { QueueSnapshot } from '../types/api'

interface QueueSocketOptions {
  hospitalId?: string | null
  departmentId?: string | null
  doctorId?: string | null
  enabled?: boolean
  announce?: boolean
  onSnapshot: (snapshot: QueueSnapshot) => void
}

export function useQueueSocket({ hospitalId, departmentId, doctorId, enabled = true, announce = false, onSnapshot }: QueueSocketOptions): void {
  const { showToast } = useToast()
  const onSnapshotRef = useRef(onSnapshot)

  useEffect(() => {
    onSnapshotRef.current = onSnapshot
  }, [onSnapshot])

  useEffect(() => {
    if (!enabled || !hospitalId) {
      return undefined
    }

    const socket = new WebSocket(
      createQueueSocketUrl({
        hospitalId,
        departmentId,
        doctorId,
      }),
    )

    socket.onmessage = (event) => {
      const payload = JSON.parse(event.data) as { type: string; snapshot: QueueSnapshot }
      if (payload.type === 'queue_snapshot') {
        onSnapshotRef.current(payload.snapshot)
        if (announce) {
          showToast({
            title: 'Queue updated',
            message: `Live status refreshed for ${payload.snapshot.hospital_name}.`,
            tone: 'info',
          })
        }
      }
    }

    return () => {
      socket.close()
    }
  }, [announce, departmentId, doctorId, enabled, hospitalId, showToast])
}
