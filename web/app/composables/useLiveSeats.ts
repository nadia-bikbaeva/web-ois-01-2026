import type { MaybeRefOrGetter } from 'vue'
import type { EventItem, SeatsUpdate } from '~/types/api'

export const useLiveSeats = () => useState<Record<number, number>>('live-seats', () => ({}))
export const useLiveStatuses = () => useState<Record<number, string>>('live-statuses', () => ({}))
export const useLiveUpdate = () => useState<SeatsUpdate | null>('live-update', () => null)

export function useEventStatus(event: MaybeRefOrGetter<Pick<EventItem, 'id' | 'status'>>) {
  const statuses = useLiveStatuses()
  return computed(() => {
    const { id, status } = toValue(event)
    return statuses.value[id] ?? status
  })
}

export function useFreeSeats(event: MaybeRefOrGetter<Pick<EventItem, 'id' | 'free_seats' | 'status'>>) {
  const live = useLiveSeats()
  const status = useEventStatus(event)
  return computed(() => {
    const { id, free_seats } = toValue(event)
    if (status.value !== 'published') return 0
    return live.value[id] ?? free_seats
  })
}
