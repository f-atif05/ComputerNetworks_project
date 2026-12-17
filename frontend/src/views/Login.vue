<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { loadUser } from '../auth'

const router = useRouter()
const email = ref('')
const password = ref('')
const error = ref('')

async function submit() {
  error.value = ''
  try {
    await api('/auth/login', { method: 'POST', body: { email: email.value, password: password.value } })
    await loadUser()
    router.push('/complaints')
  } catch (e) { error.value = e.message }
}
</script>

<template>
  <div class="auth-wrap">
    <p class="kicker">Campus feedback</p>
    <h1>Welcome back</h1>
    <p class="lede">Sign in to submit or review complaints in Silent Box.</p>
    <form class="panel stack" @submit.prevent="submit">
      <label>Email
        <input v-model="email" type="email" placeholder="you@university.edu" required />
      </label>
      <label>Password
        <input v-model="password" type="password" placeholder="Your password" required />
      </label>
      <button class="btn">Login</button>
      <p class="err">{{ error }}</p>
    </form>
    <p class="lede" style="margin-top:1rem">New here? <router-link to="/register">Create an account</router-link></p>
  </div>
</template>
