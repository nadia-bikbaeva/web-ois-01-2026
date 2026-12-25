import type { SeatsUpdate } from '~/types/api'

export default defineNuxtPlugin(() => {
    const live = useLiveSeats()
    const statuses = useLiveStatuses()
    const lastUpdate = useLiveUpdate()

    onNuxtReady(() => {
        const source = new EventSource('/api/live/seats')

        source.addEventListener('snapshot', (message) => {
            const items: SeatsUpdate[] = JSON.parse(message.data)
            live.value = Object.fromEntries(items.map(item => [item.event_id, item.free_seats]))
            statuses.value = Object.fromEntries(items.map(item => [item.event_id, 'published']))
        })

        source.addEventListener('seats', (message) => {
            const update: SeatsUpdate = JSON.parse(message.data)
            live.value[update.event_id] = update.free_seats
            statuses.value[update.event_id] = update.status
            lastUpdate.value = update
        })
    })
})
