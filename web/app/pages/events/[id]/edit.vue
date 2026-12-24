<script setup lang="ts">
import type { Club, EventItem, EventPayload, Room } from '~/types/api'

definePageMeta({ middleware: 'organizer' })

const route = useRoute()
const user = useUser()

const { data: event, error } = await useFetch<EventItem>(() => `/api/events/${route.params.id}`)

if (error.value) {
  const notFound = error.value.status === 404 || error.value.status === 422
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого мероприятия нет' : 'Не удалось загрузить мероприятие',
    fatal: true,
  })
}

const u = user.value!
const e = event.value!
if (u.role !== 'admin' && !u.clubs.some(c => c.id === e.club_id)) {
  throw createError({
    status: 403,
    statusText: 'Forbidden',
    message: 'Изменять мероприятия могут только организаторы клуба и администратор',
    fatal: true,
  })
}

useSeoMeta({ title: 'Изменение мероприятия', robots: 'noindex' })

const { data: options } = await useFetch<{ clubs: Club[], rooms: Room[] }>('/bff/event-form')

function tomskParts(iso: string) {
  const d = new Date(iso)
  return {
    date: new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Tomsk' }).format(d),
    time: new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Tomsk', hour: '2-digit', minute: '2-digit', hour12: false }).format(d),
  }
}

const start = tomskParts(e.starts_at)
const end = tomskParts(e.ends_at)
const initial = {
  title: e.title,
  description: e.description,
  club_id: e.club_id,
  room_id: e.room_id,
  date: start.date,
  start: start.time,
  end: end.time,
  capacity: e.capacity,
}

const formError = ref('')
const pending = ref(false)

async function submit(payload: EventPayload) {
  formError.value = ''
  pending.value = true
  try {
    const { club_id, ...body } = payload
    await $fetch<EventItem>(`/bff/events/${e.id}`, { method: 'PATCH', body })
    await navigateTo(`/events/${e.id}`)
  }
  catch (err) {
    formError.value = apiErrorMessage(err)
  }
  finally {
    pending.value = false
  }
}
</script>

<template>
  <EventForm
    :clubs="options?.clubs ?? []"
    :rooms="options?.rooms ?? []"
    :initial="initial"
    lock-club
    heading="Изменение мероприятия"
    hint="Время — по Томску. Клуб мероприятия поменять нельзя."
    submit-text="Сохранить"
    pending-text="Сохраняем…"
    :error="formError"
    :pending="pending"
    @submit="submit"
  />
</template>
