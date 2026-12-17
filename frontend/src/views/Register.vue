<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'

const router = useRouter()
const email = ref('')
const password = ref('')
const error = ref('')

async function submit() {
  error.value = ''
  try {
    await api('/auth/register', { method: 'POST', body: { email: email.value, password: password.value } })
    router.push('/login')
  } catch (e) { error.value = e.message }
}
</script>

<template>
  <div class="auth-wrap">
    <p class="kicker">Silent Box</p>
    <h1>Create an account</h1>
    <p class="lede">Register with a campus email. Complaints stay encrypted and routed by category.</p>
    <form class="panel stack" @submit.prevent="submit">
      <label>Email
        <input v-model="email" type="email" placeholder="you@university.edu" required />
      </label>
      <label>Password
        <input v-model="password" type="password" placeholder="At least 8 characters" minlength="8" required />
      </label>
      <button class="btn">Register</button>
      <p class="err">{{ error }}</p>
    </form>
    <p class="lede" style="margin-top:1rem">Already registered? <router-link to="/login">Login</router-link></p>
  </div>
</template>
