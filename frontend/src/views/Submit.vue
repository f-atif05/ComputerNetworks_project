<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'

const router = useRouter()
const categories = ['hostel', 'transport', 'academics', 'cafeteria', 'library', 'it_services', 'other']
const form = ref({ category: 'hostel', text: '', contact: '' })
const error = ref('')

function pretty(value) {
  return value.replaceAll('_', ' ')
}

async function submit() {
  error.value = ''
  try {
    await api('/complaints', { method: 'POST', body: form.value })
    router.push('/complaints')
  } catch (e) { error.value = e.message }
}
</script>

<template>
  <div class="page">
    <div class="hero">
      <div>
        <p class="kicker">Confidential</p>
        <h2>New complaint</h2>
      </div>
    </div>
    <form class="panel stack" style="max-width:560px" @submit.prevent="submit">
      <label>Category
        <select v-model="form.category">
          <option v-for="c in categories" :key="c" :value="c">{{ pretty(c) }}</option>
        </select>
      </label>
      <label>What happened?
        <textarea v-model="form.text" rows="5" minlength="10" maxlength="2000"
                  placeholder="Describe the problem (at least 10 characters)" required></textarea>
      </label>
      <label>Contact (optional)
        <input v-model="form.contact" maxlength="200" placeholder="Stored encrypted — used only if staff need to follow up" />
      </label>
      <button class="btn">Submit complaint</button>
      <p class="err">{{ error }}</p>
    </form>
  </div>
</template>
