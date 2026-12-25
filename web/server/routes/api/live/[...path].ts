export default defineEventHandler(async (event) => {
  const target = `${useRuntimeConfig().apiInternalUrl}${event.path}`
  const controller = new AbortController()
  event.node.res.on('close', () => controller.abort())

  const upstream = await fetch(target, {
    signal: controller.signal,
    headers: {
      accept: getHeader(event, 'accept') ?? 'text/event-stream',
      cookie: getHeader(event, 'cookie') ?? '',
    },
  })

  setResponseStatus(event, upstream.status)
  setResponseHeaders(event, {
    'content-type': upstream.headers.get('content-type') ?? 'text/event-stream',
    'cache-control': 'no-cache',
  })

  const reader = upstream.body!.getReader()
  try {
    for (;;) {
      const { done, value } = await reader.read()
      if (done) break
      event.node.res.write(value)
    }
  } catch {
    // зритель отключился — обрываем upstream, чтобы API снял подписку
  } finally {
    controller.abort()
    event.node.res.end()
  }
})
