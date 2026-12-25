import type { SeatsUpdate } from '~/types/api'

export default defineNuxtPlugin(() => {
    const live = useLiveSeats()
    const statuses = useLiveStatuses()
    const lastUpdate = useLiveUpdate()
    const connection = useLiveConnection()
    const wakeUp = useWakeUp()

    let source: EventSource | undefined

    function open() {
        source?.close()
        source = new EventSource('/api/live/seats')

        // Индикатор в шапке: open → «на связи», error → «переподключаемся».
        // readyState: 0 — connecting, 1 — open, 2 — closed (после close() автореконнекта нет).
        source.onopen = () => { connection.value = 'connected' }
        source.onerror = () => { connection.value = 'reconnecting' }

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
    }

    function close() {
        source?.close()
        source = undefined
        connection.value = 'reconnecting'
    }

    // Возвращение из скрытой вкладки: страницы перечитывают данные, т.к. снапшот
    // не несёт изменений статуса/состава афиши за время скрытия.
    const visibility = useTabVisibility(open, close, () => { wakeUp.value++ })

    onNuxtReady(() => {
        open()
        visibility.start()
        // Плагин живёт всё время работы SPA — слушатель не снимаем.
    })
})
