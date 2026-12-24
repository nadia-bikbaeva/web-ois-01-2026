<script setup lang="ts">
import type { User } from '~/types/api'

const route = useRoute()
const user = useUser()

const fullName = ref('')
const email = ref('')
const password = ref('')
const errors = ref<{ full_name?: string, email?: string, password?: string, common?: string }>({})
const pending = ref(false)

const next = computed(() => {
  const value = String(route.query.next ?? '/')
  return value.startsWith('/') && !value.startsWith('//') && !value.startsWith('/\\') ? value : '/'
})

type FieldErrors = typeof errors.value

function fieldErrors(e: unknown): FieldErrors {
  const err = e as { status?: number, statusCode?: number, data?: { detail?: unknown } }
  const status = err.status ?? err.statusCode
  const detail = err.data?.detail
  if (status === 409) {
    return { email: typeof detail === 'string' ? detail : 'Этот email уже зарегистрирован' }
  }
  if (status === 422 && Array.isArray(detail)) {
    const out: FieldErrors = {}
    for (const item of detail as { loc?: (string | number)[] }[]) {
      const field = String(item.loc?.[item.loc.length - 1] ?? '')
      if (field === 'password') out.password = 'Пароль — не короче 15 символов'
      else if (field === 'email') out.email = 'Проверьте адрес почты'
      else if (field === 'full_name') out.full_name = 'Укажите имя — не короче 2 символов'
      else out.common = apiErrorMessage(e)
    }
    return out
  }
  return { common: apiErrorMessage(e) }
}

async function submit() {
  errors.value = {}
  pending.value = true
  try {
    const answer = await $fetch<{ user: User, loggedIn: boolean }>('/bff/register', {
      method: 'POST',
      body: { full_name: fullName.value, email: email.value, password: password.value },
    })
    if (!answer.loggedIn) {
      await navigateTo({ path: '/login', query: { next: next.value, registered: '1' } })
      return
    }
    user.value = answer.user
    await navigateTo(next.value)
  }
  catch (e) {
    errors.value = fieldErrors(e)
  }
  finally {
    pending.value = false
  }
}

useSeoMeta({ title: 'Регистрация', robots: 'noindex' })
</script>

<template>
  <form class="form" @submit.prevent="submit">
    <h1>Регистрация</h1>
    <label class="field">
      <span>Имя</span>
      <input v-model="fullName" type="text" autocomplete="name" minlength="2" required>
      <p v-if="errors.full_name" class="form__error" role="alert">{{ errors.full_name }}</p>
    </label>
    <label class="field">
      <span>Email</span>
      <input v-model="email" type="email" autocomplete="username" required>
      <p v-if="errors.email" class="form__error" role="alert">{{ errors.email }}</p>
    </label>
    <label class="field">
      <span>Пароль</span>
      <input v-model="password" type="password" autocomplete="new-password" minlength="15" required>
      <p v-if="errors.password" class="form__error" role="alert">{{ errors.password }}</p>
    </label>
    <p v-if="errors.common" class="form__error" role="alert">{{ errors.common }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Создаём аккаунт…' : 'Зарегистрироваться' }}</button>
    <p class="form__hint">
      Уже есть аккаунт?
      <NuxtLink :to="{ path: '/login', query: route.query }">Войти</NuxtLink>
    </p>
  </form>
</template>
