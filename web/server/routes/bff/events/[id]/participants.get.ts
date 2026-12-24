type ApiParticipant = { user_id: number, full_name: string, email: string, created_at: string }

export default defineEventHandler(async (event) => {
    const id = idParam(event)
    const { status, data } = await callApi<ApiParticipant[]>(event, `/api/events/${id}/registrations`)
    if (status !== 200) {
        setResponseStatus(event, status)
        return data ?? null
    }
    // email участникам на странице не нужен — в браузер не отдаём
    return data.map(({ user_id, full_name, created_at }) => ({ user_id, full_name, created_at }))
})
