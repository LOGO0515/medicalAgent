<template>
  <div class="login-container">
    <div class="login-box">
      <div class="login-header">
        <h1>医疗问答系统</h1>
        <p>基于AI的智能医疗咨询平台</p>
      </div>

      <el-tabs v-model="activeTab" class="auth-tabs" stretch>
        <el-tab-pane label="登录" name="login">
          <el-form ref="loginFormRef" :model="loginForm" :rules="loginRules" class="login-form"
            @submit.prevent="handleLogin">
            <el-form-item prop="userName">
              <el-input 
                v-model="loginForm.userName" 
                placeholder="请输入用户名" 
                size="large" 
                :prefix-icon="User" 
                clearable 
              />
            </el-form-item>

            <el-form-item prop="passWord">
              <el-input 
                v-model="loginForm.passWord" 
                type="password" 
                placeholder="请输入密码" 
                size="large" 
                :prefix-icon="Lock"
                show-password 
                @keyup.enter="handleLogin" 
              />
            </el-form-item>

            <el-form-item>
              <el-button 
                type="primary" 
                size="large" 
                :loading="loading" 
                class="auth-button" 
                @click="handleLogin"
              >
                {{ loading ? '登录中...' : '登录' }}
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="注册" name="register">
          <el-form ref="registerFormRef" :model="registerForm" :rules="registerRules" class="register-form"
            @submit.prevent="handleRegister">
            <el-form-item prop="userName">
              <el-input 
                v-model="registerForm.userName" 
                placeholder="请输入用户名" 
                size="large" 
                :prefix-icon="User" 
                clearable 
              />
            </el-form-item>

            <el-form-item prop="passWord">
              <el-input 
                v-model="registerForm.passWord" 
                type="password" 
                placeholder="请输入密码" 
                size="large" 
                :prefix-icon="Lock"
                show-password 
              />
            </el-form-item>

            <el-form-item prop="name">
              <el-input 
                v-model="registerForm.name" 
                placeholder="请输入姓名" 
                size="large" 
                :prefix-icon="User" 
                clearable 
              />
            </el-form-item>

            <el-form-item prop="email">
              <el-input 
                v-model="registerForm.email" 
                placeholder="请输入邮箱（必填）" 
                size="large" 
                :prefix-icon="Message" 
                clearable 
              />
            </el-form-item>

            <el-form-item prop="verificationCode">
              <div class="code-input-wrap">
                <el-input 
                  v-model="registerForm.verificationCode" 
                  placeholder="请输入邮箱验证码" 
                  size="large" 
                  maxlength="6"
                  clearable 
                  class="code-input"
                />
                <el-button 
                  type="primary" 
                  size="large" 
                  :disabled="codeCountdown > 0 || !registerForm.email"
                  :loading="codeLoading"
                  class="send-code-btn"
                  @click="handleSendCode"
                >
                  {{ codeCountdown > 0 ? `${codeCountdown}s 后重发` : '获取验证码' }}
                </el-button>
              </div>
            </el-form-item>

            <el-form-item prop="phone">
              <el-input 
                v-model="registerForm.phone" 
                placeholder="请输入联系电话（可选）" 
                size="large" 
                :prefix-icon="Phone" 
                clearable 
              />
            </el-form-item>

            <el-form-item>
              <el-button 
                type="primary" 
                size="large" 
                :loading="registerLoading" 
                class="auth-button" 
                @click="handleRegister"
              >
                {{ registerLoading ? '注册中...' : '注册' }}
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock, Message, Phone } from '@element-plus/icons-vue'
import { login, register, sendVerificationCode } from '@/api/auth'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

const activeTab = ref('login')
const loginFormRef = ref(null)
const registerFormRef = ref(null)
const loading = ref(false)
const registerLoading = ref(false)
const codeLoading = ref(false)
const codeCountdown = ref(0)
let codeTimer = null

const loginForm = reactive({
  userName: '',
  passWord: ''
})

const registerForm = reactive({
  userName: '',
  passWord: '',
  name: '',
  email: '',
  verificationCode: '',
  phone: ''
})

const loginRules = {
  userName: [
    { required: true, message: '请输入用户名', trigger: 'blur' }
  ],
  passWord: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ]
}

const registerRules = {
  userName: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, message: '用户名长度不能少于3位', trigger: 'blur' }
  ],
  passWord: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  name: [
    { required: true, message: '请输入姓名', trigger: 'blur' }
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱地址', trigger: 'blur' }
  ],
  verificationCode: [
    { required: true, message: '请输入邮箱验证码', trigger: 'blur' },
    { len: 6, message: '验证码为6位', trigger: 'blur' }
  ],
  phone: [
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号码', trigger: 'blur' }
  ]
}

const handleSendCode = async () => {
  const email = registerForm.email?.trim()
  if (!email) {
    ElMessage.warning('请先输入邮箱')
    return
  }
  const emailReg = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  if (!emailReg.test(email)) {
    ElMessage.warning('请输入正确的邮箱地址')
    return
  }
  codeLoading.value = true
  try {
    const res = await sendVerificationCode(email)
    if (res.code === 200) {
      ElMessage.success(res.msg || '验证码已发送')
      codeCountdown.value = 60
      codeTimer = setInterval(() => {
        codeCountdown.value--
        if (codeCountdown.value <= 0 && codeTimer) {
          clearInterval(codeTimer)
          codeTimer = null
        }
      }, 1000)
    } else {
      ElMessage.error(res.msg || '发送失败')
    }
  } catch (e) {
    ElMessage.error('发送验证码失败，请稍后重试')
  } finally {
    codeLoading.value = false
  }
}

const handleLogin = async () => {
  if (!loginFormRef.value) return

  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        const res = await login(loginForm.userName, loginForm.passWord)

        if (res.code === 200) {
          userStore.setUser(res.data, loginForm.userName)
          ElMessage.success('登录成功')
          router.push('/chat')
        } else {
          ElMessage.error(res.msg || '登录失败')
        }
      } catch (error) {
        console.error('登录错误:', error)
        ElMessage.error('登录失败，请检查用户名和密码')
      } finally {
        loading.value = false
      }
    }
  })
}

const handleRegister = async () => {
  if (!registerFormRef.value) return

  await registerFormRef.value.validate(async (valid) => {
    if (valid) {
      registerLoading.value = true
      try {
        const res = await register(
          registerForm.userName,
          registerForm.passWord,
          registerForm.name,
          registerForm.email,
          registerForm.verificationCode,
          registerForm.phone
        )

        if (res.code === 200) {
          ElMessage.success('注册成功，请登录')
          // 切换到登录标签页，并填充用户名
          activeTab.value = 'login'
          loginForm.userName = registerForm.userName
          // 清空注册表单
          registerForm.userName = ''
          registerForm.passWord = ''
          registerForm.name = ''
          registerForm.email = ''
          registerForm.verificationCode = ''
          registerForm.phone = ''
        } else {
          ElMessage.error(res.msg || res.data || '注册失败')
        }
      } catch (error) {
        console.error('注册错误:', error)
        ElMessage.error('注册失败，请稍后重试')
      } finally {
        registerLoading.value = false
      }
    }
  })
}
</script>

<style scoped lang="scss">
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
}

.login-box {
  width: 480px;
  padding: 50px 40px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
  transition: transform 0.3s ease, box-shadow 0.3s ease;

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 25px 70px rgba(0, 0, 0, 0.2);
  }
}

.login-header {
  text-align: center;
  margin-bottom: 40px;

  h1 {
    font-size: 32px;
    font-weight: 600;
    color: #2c3e50;
    margin-bottom: 8px;
    letter-spacing: 1px;
  }

  p {
    color: #7f8c8d;
    font-size: 15px;
    font-weight: 400;
  }
}

.auth-tabs {
  margin-bottom: 10px;

  :deep(.el-tabs__header) {
    margin-bottom: 30px;
  }

  :deep(.el-tabs__nav-wrap::after) {
    background-color: #e4e7ed;
    height: 1px;
  }

  :deep(.el-tabs__nav) {
    width: 100%;
    display: flex;
  }

  :deep(.el-tabs__item) {
    flex: 1;
    text-align: center;
    font-size: 16px;
    font-weight: 500;
    color: #606266;
    padding: 0;
    height: 50px;
    line-height: 50px;
    transition: all 0.3s ease;
    position: relative;

    &:hover {
      color: #409eff;
    }

    &.is-active {
      color: #409eff;
      font-weight: 600;
    }

    // 确保两个标签页各占一半
    &:first-child {
      flex: 1;
    }

    &:last-child {
      flex: 1;
    }
  }

  :deep(.el-tabs__active-bar) {
    background-color: #409eff;
    height: 3px;
    border-radius: 2px;
  }
}

.login-form,
.register-form {
  .el-form-item {
    margin-bottom: 24px;

    &:last-child {
      margin-bottom: 0;
    }
  }

  :deep(.el-input__wrapper) {
    border-radius: 8px;
    box-shadow: 0 0 0 1px #dcdfe6 inset;
    transition: all 0.3s ease;
    padding: 12px 15px;

    &:hover {
      box-shadow: 0 0 0 1px #c0c4cc inset;
    }

    &.is-focus {
      box-shadow: 0 0 0 1px #409eff inset;
    }
  }

  :deep(.el-input__inner) {
    font-size: 15px;
    height: 24px;
    line-height: 24px;
  }

  :deep(.el-input__prefix) {
    left: 15px;
  }

  .auth-button {
    width: 100%;
    height: 48px;
    font-size: 16px;
    font-weight: 500;
    border-radius: 8px;
    margin-top: 10px;
    transition: all 0.3s ease;
    box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);

    &:hover {
      transform: translateY(-1px);
      box-shadow: 0 6px 16px rgba(64, 158, 255, 0.4);
    }

    &:active {
      transform: translateY(0);
    }
  }
}

// 确保注册表单和登录表单的输入框样式完全一致
.register-form {
  .el-form-item {
    margin-bottom: 20px;
  }
}

.code-input-wrap {
  display: flex;
  gap: 12px;
  width: 100%;
  .code-input {
    flex: 1;
    :deep(.el-input__wrapper) {
      border-radius: 8px;
    }
  }
  .send-code-btn {
    flex-shrink: 0;
    border-radius: 8px;
    white-space: nowrap;
  }
}
</style>
