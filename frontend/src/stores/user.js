import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useUserStore = defineStore('user', () => {
  const userId = ref(localStorage.getItem('userId') || '')
  const userName = ref(localStorage.getItem('userName') || '')
  const token = ref(localStorage.getItem('token') || '')

  const isLoggedIn = computed(() => !!userId.value)

  function setUser(userIdValue, userNameValue, tokenValue = '') {
    userId.value = userIdValue
    userName.value = userNameValue
    token.value = tokenValue
    
    localStorage.setItem('userId', userIdValue)
    localStorage.setItem('userName', userNameValue)
    if (tokenValue) {
      localStorage.setItem('token', tokenValue)
    }
  }

  function logout() {
    userId.value = ''
    userName.value = ''
    token.value = ''
    
    localStorage.removeItem('userId')
    localStorage.removeItem('userName')
    localStorage.removeItem('token')
  }

  return {
    userId,
    userName,
    token,
    isLoggedIn,
    setUser,
    logout
  }
})
