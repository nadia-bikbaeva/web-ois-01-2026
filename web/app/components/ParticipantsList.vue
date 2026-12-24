<script setup lang="ts">
import type { Participant } from '~/types/api'

const props = defineProps<{ eventId: number }>()

const { data: list, status } = await useFetch<Participant[]>(
  `/bff/events/${props.eventId}/participants`,
  { server: false },
)

const timeFmt = new Intl.DateTimeFormat('ru-RU', { timeZone: 'Asia/Tomsk', hour: '2-digit', minute: '2-digit' })
</script>

<template>
  <section class="participants">
    <h2>Участники<span v-if="list"> ({{ list.length }})</span></h2>
    <p v-if="status !== 'success'" class="participants__hint">Загружаем список…</p>
    <p v-else-if="!list?.length" class="participants__hint">Пока никто не записался</p>
    <ul v-else class="participants__list">
      <li v-for="p in list" :key="p.user_id">
        {{ p.full_name }} — {{ formatDate(p.created_at) }}, {{ timeFmt.format(new Date(p.created_at)) }}
      </li>
    </ul>
  </section>
</template>
