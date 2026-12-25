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

onMounted(() => open(props.eventId))
watch(() => props.eventId, open)
onBeforeUnmount(() => source?.close())
</script>

<template>
  <span class="viewers">Сейчас смотрят: {{ viewers }}</span>
</template>
