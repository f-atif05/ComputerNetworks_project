<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api'
import { auth } from '../auth'

const items = ref([])
const error = ref('')
const paths = { user: '/complaints', department: '/department/complaints', admin: '/admin/complaints' }

onMounted(async () => {
  try { items.value = await api(paths[auth.user.role]) } catch (e) { error.value = e.message }
})

function pretty(value) {
  return (value || '').replaceAll('_', ' ')
}
async function resolveComplaint(id) {
  try {
    const updated = await api(`/complaints/${id}/status`, {
      method: 'PATCH',
      body: { status: 'resolved' }
    })
    items.value = items.value.map(c => c.id === id ? updated : c)
  } catch (e) {
    error.value = e.message
  }
}
</script>

<template>
  <div class="page">
    <div class="hero">
      <div>
        <p class="kicker">Inbox</p>
        <h2>Complaints</h2>
      </div>
      <router-link v-if="auth.user?.role === 'user'" class="btn" to="/submit">New complaint</router-link>
    </div>
    <p class="err">{{ error }}</p>
    <div v-if="!items.length && !error" class="panel empty">
      <strong>No complaints yet</strong>
      <p>When a case is submitted, it will show up here with its tracking code and status.</p>
    </div>
    <article v-for="c in items" :key="c.id" class="card">
      <div class="card-head">
        <span class="tracking">{{ c.tracking_code }}</span>
        <span class="badge">{{ pretty(c.category) }}</span>
        <span class="badge" :class="c.status">{{ pretty(c.status) }}</span>
        <span class="meta">{{ pretty(c.department) }} Â· {{ pretty(c.origin) }}</span>
      </div>
      <p class="body-text">{{ c.text }}</p>
      <p v-if="c.contact" class="meta">Contact: {{ c.contact }}</p>
      <div v-if="c.replies?.length" class="replies">
        <div v-for="r in c.replies" :key="r.id" class="reply">
          <b>{{ r.from }}:</b> {{ r.message }}
        </div>
      </div>
    <button
  v-if="auth.user?.role === 'department' && c.status !== 'resolved'"
  style="background: #16a34a; color: white; padding: 12px; border-radius: 8px; cursor: pointer;"
  @click="resolveComplaint(c.id)"
>
  Resolve Complaint
</button>
</article>
  </div>
</template>

