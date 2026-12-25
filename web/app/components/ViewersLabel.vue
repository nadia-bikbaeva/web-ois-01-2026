<script setup lang="ts">
const props = defineProps<{ eventId: number }>()

const viewers = ref(0)
let source: EventSource | undefined

function open(id: number) {
  source?.close()
  viewers.value = 0
  source = new EventSource(`/api/live/events/${id}/viewers`)
  source.addEventListener('viewers', (message) => {
    viewers.value = JSON.parse(message.data).viewers
  })
}

function close() {
  source?.close()
  source = undefined
}

// Скрытая дольше минуты вкладка закрывает поток зрителей — сервер снимает подписку,
// и «Сейчас смотрят» у остальных честно уменьшается.
const visibility = useTabVisibility(() => open(props.eventId), close)

onMounted(() => {
  open(props.eventId)
  visibility.start()
})
watch(() => props.eventId, open)
onBeforeUnmount(() => {
  visibility.stop()
  close()
})
</script>

<template>
  <span class="viewers">Сейчас смотрят: {{ viewers }}</span>
</template>
