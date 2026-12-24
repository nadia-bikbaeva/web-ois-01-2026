export default defineEventHandler(async (event) => {
    const body = await readBody(event)
    const register = await callApi(event, '/api/auth/resister', { method: 'POST', body })
    if (register.status !== 201) {
        setResponseStatus(event, register.status)
        return register.data ?? null
    }

    const { email, password } = body as { email?: string, password?: string }
    const login = await callApi(event, '/api/auth/login', { method: 'POST', body: { email, password } })
    if (login.status !== 201) {
        // аккаунт создан, но сессии нет — страница отправит человека на форму входа
        return { user: register.data, loggedIn: false }
    }
    return { user: login.data, loggedIn: true }
})
