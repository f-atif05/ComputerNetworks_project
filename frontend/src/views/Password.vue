<script setup>
import { ref } from 'vue'
import { api } from '../api'

const oldPassword = ref('')
const newPassword = ref('')
const error = ref('')
const done = ref('')

async function submit() {
  error.value = ''
  done.value = ''
  try {
    await api('/auth/change-password', {
      method: 'POST',
      body: { old_password: oldPassword.value, new_password: newPassword.value },
    })
    done.value = 'Password changed.'
    oldPassword.value = ''
    newPassword.value = ''
  } catch (e) { error.value = e.message }
}
</script>

<template>
  <div class="page">
    <div class="hero">
      <div>
        <p class="kicker">Account</p>
        <h2>Change password</h2>
      </div>
    </div>
    <form class="panel stack" style="max-width:460px" @submit.prevent="submit">
      <label>Current password
        <input v-model="oldPassword" type="password" placeholder="Current password" required />
      </label>
      <label>New password
        <input v-model="newPassword" type="password" placeholder="At least 8 characters" minlength="8" required />
      </label>
      <button class="btn">Update password</button>
      <p class="ok">{{ done }}</p>
      <p class="err">{{ error }}</p>
    </form>
  </div>
</template>
