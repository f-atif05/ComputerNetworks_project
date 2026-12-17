<script setup>
import { useRouter } from 'vue-router'
import { auth, logout } from './auth'

const router = useRouter()
async function doLogout() {
  await logout()
  router.push('/login')
}
</script>

<template>
  <nav class="topbar">
    <router-link class="brand" to="/">
      <span class="mark">SB</span>
      Silent Box
    </router-link>
    <template v-if="auth.user">
      <router-link to="/complaints">Complaints</router-link>
      <router-link v-if="auth.user.role === 'user'" to="/submit">New complaint</router-link>
      <router-link to="/password">Password</router-link>
      <span class="right userchip">{{ auth.user.email }} · {{ auth.user.role }}</span>
      <button class="btn btn-ghost" @click="doLogout">Logout</button>
    </template>
    <template v-else>
      <span class="right"></span>
      <router-link to="/login">Login</router-link>
      <router-link to="/register">Register</router-link>
    </template>
  </nav>
  <router-view />
</template>

<style>
.topbar {
  display: flex;
  gap: 1rem;
  align-items: center;
  padding: 0.85rem 1.4rem;
  background: var(--navy);
  color: #e8f2f1;
}

.topbar a {
  color: #d7ecea;
  text-decoration: none;
  font-weight: 600;
}

.topbar a.router-link-active:not(.brand) {
  color: #fff;
  border-bottom: 2px solid #7ad4cc;
  padding-bottom: 0.12rem;
}

.brand {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  color: #fff !important;
  font-weight: 800;
  letter-spacing: 0.01em;
}

.mark {
  width: 32px;
  height: 32px;
  border-radius: 9px;
  display: grid;
  place-items: center;
  background: var(--teal);
  font-size: 0.72rem;
}

.right { margin-left: auto; }

.userchip {
  font-size: 0.85rem;
  color: #b9cdc9;
}

@media (max-width: 720px) {
  .topbar { flex-wrap: wrap; }
  .right { margin-left: 0; width: 100%; }
}
</style>
