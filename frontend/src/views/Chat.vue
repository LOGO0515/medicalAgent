<template>
  <div class="chat-container">
    <!-- 左侧边栏 -->
    <div class="sidebar">
      <div class="sidebar-header">
        <el-button type="primary" :icon="Plus" class="new-chat-btn" @click="startNewChat">
          开启新对话
        </el-button>
      </div>

      <div class="sidebar-content">
        <div class="sidebar-section">
          <h3 class="section-title">最近咨询</h3>
          <div class="chat-history">
            <div 
              v-for="(chat, index) in chatHistory" 
              :key="chat.id"
              class="chat-history-item"
              :class="{ active: currentChatId === chat.id }"
              @click="loadChat(chat.id)"
            >
              <el-icon class="chat-icon"><Message /></el-icon>
              <span class="chat-title">{{ chat.title }}</span>
              <el-icon
                class="chat-delete-btn"
                title="删除该对话"
                @click.stop="deleteChat(chat)"
              >
                <Close />
              </el-icon>
            </div>
            <div v-if="chatHistory.length === 0" class="empty-history">
              暂无历史记录
            </div>
          </div>
        </div>

        <div class="sidebar-footer">
          <div class="sidebar-item" @click="showSettings = true">
            <el-icon><Setting /></el-icon>
            <span>系统设置</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="main-content">
      <!-- 顶部导航栏 -->
      <div class="top-header">
        <div class="header-left">
          <h1 class="app-title">医疗问答系统</h1>
        </div>
        <div class="header-right">
          <span class="welcome-text">欢迎，{{ userStore.userName }}</span>
          <el-button type="danger" size="small" @click="handleLogout">
            退出登录
          </el-button>
        </div>
      </div>

      <!-- 聊天区域 -->
      <div class="chat-area" v-if="messages.length > 0 || loading || pharmacopoeiaList.length > 0" ref="messagesContainer">
        <div class="chat-messages">
          <div v-for="(message, index) in messages" :key="index" :class="['message-item', message.type]">
            <div class="message-content">
              <!-- 思考过程（仅助手消息显示，且仅在展开时显示） -->
              <div v-if="message.type === 'assistant' && message.thinkingSteps && message.thinkingSteps.length > 0" 
                   class="thinking-section">
                <div class="thinking-header" @click="message.showThinking = !message.showThinking">
                  <el-icon class="thinking-icon" :class="{ 'rotated': message.showThinking }">
                    <ArrowRight />
                  </el-icon>
                  <span class="thinking-title">检索过程</span>
                  <span class="thinking-count">({{ message.thinkingSteps.length }})</span>
                </div>
                <div v-show="message.showThinking" class="thinking-steps">
                  <div v-for="(step, stepIndex) in message.thinkingSteps" :key="stepIndex" class="thinking-step-wrapper">
                    <div class="thinking-step">
                      <el-icon class="step-icon" :class="step.type">
                        <Right v-if="step.type === 'tool_start'" />
                        <Right v-else-if="step.type === 'tool_end'" />
                      </el-icon>
                      <span class="step-message">{{ step.message }}</span>
                      <el-button 
                        v-if="step.output" 
                        type="primary" 
                        link 
                        size="small" 
                        class="detail-btn"
                        @click.stop="step.showDetail = !step.showDetail"
                      >
                        {{ step.showDetail ? '收起数据' : '查看数据' }}
                      </el-button>
                    </div>
                    <!-- 数据详情展示 -->
                    <el-collapse-transition>
                      <div v-if="step.showDetail" class="step-output-detail">
                        <pre><code>{{ step.output }}</code></pre>
                      </div>
                    </el-collapse-transition>
                  </div>
                </div>
              </div>
              
              <!-- 消息内容 -->
              <div class="message-text" v-html="formatMessage(message.content)"></div>
              <div class="message-time">{{ formatTime(message.time) }}</div>
            </div>
          </div>

          <div v-if="loading" class="message-item assistant">
            <div class="message-content">
              <!-- 实时显示思考过程 -->
              <div v-if="thinkingSteps.length > 0" class="thinking-section">
                <div class="thinking-header">
                  <el-icon class="thinking-icon rotating">
                    <Right />
                  </el-icon>
                  <span class="thinking-title">检索过程</span>
                  <span class="thinking-count">({{ thinkingSteps.length }})</span>
                </div>
                <div class="thinking-steps">
                  <div v-for="(step, stepIndex) in thinkingSteps" :key="stepIndex" class="thinking-step-wrapper">
                    <div class="thinking-step">
                      <el-icon class="step-icon" :class="step.type">
                        <Right v-if="step.type === 'tool_start'" />
                        <Right v-else-if="step.type === 'tool_end'" />
                      </el-icon>
                      <span class="step-message">{{ step.message }}</span>
                      <el-button 
                        v-if="step.output" 
                        type="primary" 
                        link 
                        size="small" 
                        class="detail-btn"
                        @click.stop="step.showDetail = !step.showDetail"
                      >
                        {{ step.showDetail ? '收起数据' : '查看数据' }}
                      </el-button>
                    </div>
                    <el-collapse-transition>
                      <div v-if="step.showDetail" class="step-output-detail">
                        <pre><code>{{ step.output }}</code></pre>
                      </div>
                    </el-collapse-transition>
                  </div>
                </div>
              </div>
              
              <!-- 实时显示的增量回答内容 -->
              <div v-if="currentAssistantMessage" class="message-text" v-html="formatMessage(currentAssistantMessage)"></div>

              <div class="message-text typing">
                <div class="typing-indicator">
                  <span class="typing-dot"></span>
                  <span class="typing-dot"></span>
                  <span class="typing-dot"></span>
                </div>
                <div class="typing-text">{{ currentThinkingMessage || '正在检索知识库并生成答案，请稍候...' }}</div>
              </div>
            </div>
          </div>

          <!-- 中国药典搜索结果列表：点击条目看 AI 摘要，点击链接跳转官网 -->
          <div v-if="pharmacopoeiaList.length > 0" class="pharmacopoeia-list-wrap">
            <div class="pharmacopoeia-list-title">《中国药典》2020版 搜索结果</div>
            <div class="pharmacopoeia-list-hint">
              💡 点击条目可在本页查看 AI 摘要；点击「在官网查看」可跳转国家药典委官网查看完整标准。
            </div>
            <div
              v-for="item in pharmacopoeiaList"
              :key="item.id"
              class="pharmacopoeia-list-item"
              @click="fetchPharmacopoeiaDetail(item)"
            >
              <div class="pharmacopoeia-item-title" v-html="item.title || '未命名'"></div>
              <div class="pharmacopoeia-item-meta">
                <span class="tag-book">{{ item.bookName }}</span>
                <span class="tag-category">{{ item.directoryTitle }}</span>
              </div>
              <div v-if="item.textContent" class="pharmacopoeia-item-summary" v-html="item.textContent"></div>
              <a
                v-if="item.sourceUrl"
                :href="item.sourceUrl"
                :title="item.sourceUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="pharmacopoeia-item-link"
                @click.stop
              >
                <el-icon><Link /></el-icon>
                在官网查看
              </a>
            </div>
          </div>
        </div>
      </div>

      <!-- 欢迎页面（无消息时显示） -->
      <div class="welcome-screen" v-else>
        <div class="welcome-content">
          <div class="welcome-icon">
            <el-icon :size="64" color="#409eff"><User /></el-icon>
          </div>
          <h2 class="welcome-title">有什么可以帮您？</h2>
          <p class="welcome-desc">
            已接入3个外部MCP服务：医院HIS系统、国家药品知识库、检验报告分析引擎。
          </p>

          <!-- 服务卡片 -->
          <div class="service-cards">
            <div class="service-card" @click="selectService('triage')">
              <div class="service-icon">
                <el-icon :size="32" color="#409eff"><User /></el-icon>
              </div>
              <h3 class="service-title">智能分诊</h3>
              <p class="service-desc">描述症状，自动推荐科室</p>
              <el-icon class="service-arrow"><ArrowRight /></el-icon>
            </div>

            <div class="service-card" @click="selectService('appointment')">
              <div class="service-icon">
                <el-icon :size="32" color="#67c23a"><Calendar /></el-icon>
              </div>
              <h3 class="service-title">预约挂号</h3>
              <p class="service-desc">快速预约专家号源</p>
              <el-icon class="service-arrow"><ArrowRight /></el-icon>
            </div>

            <div class="service-card" @click="insertTemplate('pharmacopoeia')">
              <div class="service-icon">
                <el-icon :size="32" color="#e6a23c"><Document /></el-icon>
              </div>
              <h3 class="service-title">用药查询</h3>
              <p class="service-desc">药典查询药品用法及禁忌</p>
              <el-icon class="service-arrow"><ArrowRight /></el-icon>
            </div>

            <div class="service-card" @click="onReportAnalysisClick">
              <div class="service-icon">
                <el-icon :size="32" color="#f56c6c"><Histogram /></el-icon>
              </div>
              <h3 class="service-title">报告解读</h3>
              <p class="service-desc">专业解读检验检查报告</p>
              <el-icon class="service-arrow"><ArrowRight /></el-icon>
            </div>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="input-area">
        <div class="input-toolbar">
          <el-button link :icon="Location" @click="insertTemplate('hospital')" title="使用浏览器定位（需 HTTPS 或 localhost，并允许位置权限）">附近医院</el-button>
          <el-button link :icon="Document" @click="insertTemplate('pharmacopoeia')" title="《中国药典》2020版药品查询">药典查询</el-button>
          <el-button link :icon="Histogram" @click="onReportAnalysisClick" title="选择报告图片，可先打码隐私信息再分析">报告分析</el-button>
        </div>
        <div class="input-wrapper">
          <el-input
            v-model="inputMessage"
            type="textarea"
            :rows="3"
            placeholder="输入您的问题，如：最近感觉头晕目眩是怎么回事？"
            resize="none"
            @keydown.enter.prevent="handleSend"
            :disabled="loading"
          ></el-input>
          <div class="input-footer">
            <span class="input-tips">按 Enter 发送</span>
            <el-button 
              type="primary" 
              :icon="Right" 
              @click="handleSend"
              :loading="loading" 
              :disabled="!inputMessage.trim()"
            >
              发送
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- 报告分析：隐藏的文件选择 -->
    <input
      ref="reportFileInputRef"
      type="file"
      accept="image/*"
      style="display: none"
      @change="onReportFileChange"
    />

    <!-- 报告分析：选图后打码编辑弹窗 -->
    <el-dialog
      v-model="showReportEditor"
      title="报告图片隐私处理"
      width="720px"
      :close-on-click-modal="false"
      @closed="resetReportEditor"
    >
      <p class="report-editor-tip">在图片上框选需要打码的隐私区域，可多次框选；确认后将发送打码后的图片进行分析。</p>
      <div class="report-editor-area" v-if="reportEditorImageUrl">
        <div class="report-editor-canvas-wrap" ref="reportCanvasWrapRef">
          <img
            :src="reportEditorImageUrl"
            ref="reportImgRef"
            class="report-editor-img"
            @load="onReportImageLoad"
          />
          <canvas
            ref="reportCanvasRef"
            class="report-editor-canvas"
            @mousedown="onReportCanvasMouseDown"
            @mousemove="onReportCanvasMouseMove"
            @mouseup="onReportCanvasMouseUp"
            @mouseleave="onReportCanvasMouseUp"
          />
        </div>
        <div class="report-mask-list" v-if="reportMaskRects.length > 0">
          <span class="mask-list-label">已选打码区域：</span>
          <el-tag
            v-for="(r, i) in reportMaskRects"
            :key="i"
            size="small"
            closable
            @close="removeReportMask(i)"
            class="mask-tag"
          >区域 {{ i + 1 }}</el-tag>
          <el-button link type="danger" size="small" @click="reportMaskRects = []">清除全部</el-button>
        </div>
      </div>
      <template #footer>
        <el-button @click="showReportEditor = false">取消</el-button>
        <el-button type="primary" :loading="reportSending" @click="confirmReportSend">
          确认发送并分析
        </el-button>
      </template>
    </el-dialog>

    <!-- 设置弹窗 -->
    <el-dialog v-model="showSettings" title="系统设置" width="400px">
      <el-form label-width="100px">
        <el-form-item label="模型选择">
          <el-select v-model="userStore.modelName" disabled>
            <el-option label="Qwen-Max (推荐)" value="qwen-max"></el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="检索Top-K">
          <el-input-number v-model="userStore.ragK" :min="1" :max="10"></el-input-number>
        </el-form-item>
      </el-form>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Plus, 
  Message, 
  Setting, 
  User, 
  Calendar, 
  Document, 
  Histogram, 
  ArrowRight,
  Location,
  Right,
  Close,
  Link
} from '@element-plus/icons-vue'
import { sendMessageStream, getChatSessions, createChatSession, getChatSessionMessages, deleteChatSession, getPharmacopoeiaDetail } from '@/api/chat'
import { useUserStore } from '@/stores/user'
import { marked } from 'marked'

const router = useRouter()
const userStore = useUserStore()

const messages = ref([])
const inputMessage = ref('')
const loading = ref(false)
const messagesContainer = ref(null)
const showSettings = ref(false)
const currentChatId = ref(null)
const chatHistory = ref([])
const thinkingSteps = ref([]) // 存储当前消息的思考过程
const currentThinkingMessage = ref('正在检索知识库并生成答案，请稍候...')
const currentAssistantMessage = ref('') // 存储当前正在生成的助手消息
// 当前坐标来源：浏览器 Geolocation API（navigator.geolocation.getCurrentPosition）
// 要求：HTTPS 或 localhost、用户允许位置权限；Mac/Safari 需在系统设置中允许该网站使用定位
const userLocation = ref(null) // 存储用户经纬度
const pharmacopoeiaList = ref([]) // 中国药典搜索结果列表，点击某项后请求详情
const pharmacopoeiaDetailLoading = ref(false) // 正在拉取药典详情

// 报告分析：选图 + 打码
const reportFileInputRef = ref(null)
const showReportEditor = ref(false)
const reportEditorImageUrl = ref('') // 原始图片 data URL
const reportMaskRects = ref([]) // { x, y, w, h } 相对图片比例 0~1
const reportCanvasRef = ref(null)
const reportCanvasWrapRef = ref(null)
const reportImgRef = ref(null)
const reportSending = ref(false)
const reportDrawing = ref(null) // { startX, startY } 当前拖拽起点（比例）
const reportImageNaturalSize = ref({ width: 0, height: 0 })

/** 获取浏览器定位，返回 Promise；失败时弹出提示（Mac/非 HTTPS 常见失败） */
const getUserLocation = (options = {}) => {
  const { showError = false } = options
  return new Promise((resolve) => {
    if (!navigator.geolocation) {
      if (showError) ElMessage.warning('当前浏览器不支持定位')
      resolve(null)
      return
    }
    navigator.geolocation.getCurrentPosition(
      (position) => {
        userLocation.value = {
          lng: position.coords.longitude,
          lat: position.coords.latitude
        }
        console.log('获取地理位置成功:', userLocation.value)
        resolve(userLocation.value)
      },
      (error) => {
        console.warn('获取地理位置失败:', error.code, error.message)
        if (showError) {
          const msg = error.code === 1
            ? '未获得位置权限或已拒绝。请允许浏览器使用您的位置（Mac：Safari/系统偏好设置 → 隐私与安全性 → 定位服务）'
            : '定位失败。请确保使用 HTTPS 或 localhost（Mac/Safari 对非安全页面不提供定位）'
          ElMessage.warning(msg)
        }
        resolve(null)
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
    )
  })
}

// 初始化：加载对话列表，并尝试静默获取定位（不弹失败提示）
onMounted(() => {
  getUserLocation({ showError: false })
  fetchChatHistory()
})

// 从后端加载会话列表
const fetchChatHistory = async () => {
  if (!userStore.userId) return
  try {
    const res = await getChatSessions(userStore.userId)
    chatHistory.value = (res.data || []).map(s => ({
      id: String(s.id),
      title: s.title || '新对话',
      updatedAt: s.updatedAt
    }))
  } catch (e) {
    console.error('加载对话列表失败', e)
  }
}

const startNewChat = async () => {
  try {
    const res = await createChatSession(userStore.userId, '新对话')
    const session = res.data
    if (!session || !session.id) {
      ElMessage.error('创建会话失败')
      return
    }
    messages.value = []
    inputMessage.value = ''
    currentChatId.value = String(session.id)
    chatHistory.value.unshift({ id: String(session.id), title: session.title || '新对话', updatedAt: session.createdAt })
    ElMessage.success('已开启新会话')
  } catch (e) {
    console.error('创建会话失败', e)
    ElMessage.error('创建会话失败')
  }
}

const loadChat = async (chatId) => {
  if (currentChatId.value === chatId) return
  try {
    const res = await getChatSessionMessages(chatId, userStore.userId)
    const list = res.data || []
    messages.value = list.map(m => ({
      type: m.type === 'assistant' ? 'assistant' : 'user',
      content: m.content || '',
      time: m.time ? new Date(m.time) : new Date(),
      thinkingSteps: m.thinkingSteps || [],
      showThinking: false
    }))
    currentChatId.value = chatId
    ElMessage.success('已加载历史会话')
    scrollToBottom()
  } catch (e) {
    console.error('加载会话消息失败', e)
    ElMessage.error('加载会话失败')
  }
}

const deleteChat = async (chat) => {
  try {
    await ElMessageBox.confirm(`确定删除对话「${chat.title || '未命名'}」吗？删除后无法恢复。`, '删除对话', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
  } catch {
    return
  }
  try {
    await deleteChatSession(chat.id, String(userStore.userId ?? ''))
    chatHistory.value = chatHistory.value.filter(c => c.id !== chat.id)
    if (currentChatId.value === chat.id) {
      currentChatId.value = null
      messages.value = []
    }
    ElMessage.success('已删除')
  } catch (e) {
    console.error('删除会话失败', e)
    const is404 = e?.response?.status === 404
    const msg = e?.response?.data?.detail || (is404 ? '会话不存在或已被删除' : '删除失败，请重试')
    ElMessage.error(msg)
    if (is404) {
      chatHistory.value = chatHistory.value.filter(c => c.id !== chat.id)
      if (currentChatId.value === chat.id) {
        currentChatId.value = null
        messages.value = []
      }
    }
  }
}

const selectService = (service) => {
  const templates = {
    triage: '我最近感觉胸闷气短，请帮我推荐合适的科室',
    appointment: '帮我挂号',
    report: '帮我分析一下血常规报告'
  }
  if (service === 'report') {
    onReportAnalysisClick()
    return
  }
  inputMessage.value = templates[service] || ''
  inputMessage.value && handleSend()
}

// 点击「附近医院」时：先弹窗询问是否允许获取定位（类似高德），用户点「允许」后再调浏览器定位
const onHospitalClick = async () => {
  const fillWithLocation = () => {
    if (userLocation.value) {
      inputMessage.value = `我现在的坐标是 ${userLocation.value.lng},${userLocation.value.lat}，请帮我寻找最近的医院并导航`
    } else {
      inputMessage.value = '导航到我当前位置最近的医院'
      ElMessage.info('未使用定位，将按 IP 推荐附近医院，结果可能不够准确')
    }
  }

  if (userLocation.value) {
    fillWithLocation()
    return
  }

  try {
    await ElMessageBox.confirm(
      '为准确推荐您附近的医院，需要获取您的位置信息。是否允许？',
      '获取定位',
      {
        confirmButtonText: '允许',
        cancelButtonText: '暂不',
        type: 'info',
        distinguishCancelAndClose: true
      }
    )
    // 用户点击「允许」：在用户主动同意后再调浏览器定位（符合高德等产品的交互）
    ElMessage.info('正在获取定位…')
    await getUserLocation({ showError: true })
    fillWithLocation()
  } catch (action) {
    // 用户点击「暂不」或关闭弹窗
    if (action === 'cancel') {
      inputMessage.value = '导航到我当前位置最近的医院'
      ElMessage.info('将使用 IP 定位，结果可能不够准确')
    }
  }
}

const insertTemplate = (type) => {
  if (type === 'hospital') {
    onHospitalClick()
    return
  }
  if (type === 'report') {
    onReportAnalysisClick()
    return
  }
  const templates = {
    pharmacopoeia: '查询药品名称（如胃康灵、布洛芬）'
  }
  inputMessage.value = templates[type] || ''
}

// ---------- 报告分析：选图、打码、发送 ----------
const onReportAnalysisClick = () => {
  reportFileInputRef.value?.click()
}

const onReportFileChange = (e) => {
  const file = e.target?.files?.[0]
  if (!file || !file.type.startsWith('image/')) {
    ElMessage.warning('请选择图片文件')
    return
  }
  const url = URL.createObjectURL(file)
  reportEditorImageUrl.value = url
  reportMaskRects.value = []
  showReportEditor.value = true
  e.target.value = ''
}

const onReportImageLoad = () => {
  nextTick(() => {
    const img = reportImgRef.value
    if (!img) return
    reportImageNaturalSize.value = { width: img.naturalWidth, height: img.naturalHeight }
    drawReportCanvas()
  })
}

function getReportCanvasRect() {
  const wrap = reportCanvasWrapRef.value
  const img = reportImgRef.value
  if (!wrap || !img) return null
  const imgRect = img.getBoundingClientRect()
  return {
    width: imgRect.width,
    height: imgRect.height,
    scaleX: img.naturalWidth / imgRect.width,
    scaleY: img.naturalHeight / imgRect.height
  }
}

const onReportCanvasMouseDown = (e) => {
  const r = getReportCanvasRect()
  if (!r || r.width <= 0 || r.height <= 0) return
  const x = e.offsetX / r.width
  const y = e.offsetY / r.height
  if (x < 0 || x > 1 || y < 0 || y > 1) return
  reportDrawing.value = { startX: x, startY: y }
}

const onReportCanvasMouseMove = (e) => {
  if (!reportDrawing.value) return
  const r = getReportCanvasRect()
  if (!r || r.width <= 0 || r.height <= 0) return
  const x = e.offsetX / r.width
  const y = e.offsetY / r.height
  drawReportCanvas(reportDrawing.value.startX, reportDrawing.value.startY, x, y)
}

const onReportCanvasMouseUp = (e) => {
  if (!reportDrawing.value) return
  const r = getReportCanvasRect()
  if (!r || r.width <= 0 || r.height <= 0) return
  const x = Math.max(0, Math.min(1, e.offsetX / r.width))
  const y = Math.max(0, Math.min(1, e.offsetY / r.height))
  const sx = reportDrawing.value.startX
  const sy = reportDrawing.value.startY
  const x1 = Math.min(sx, x)
  const y1 = Math.min(sy, y)
  const w = Math.abs(x - sx)
  const h = Math.abs(y - sy)
  if (w >= 0.02 && h >= 0.02) {
    reportMaskRects.value = [...reportMaskRects.value, { x: x1, y: y1, w, h }]
  }
  reportDrawing.value = null
  drawReportCanvas()
}

function drawReportCanvas(tempX1, tempY1, tempX2, tempY2) {
  const canvas = reportCanvasRef.value
  const img = reportImgRef.value
  if (!canvas || !img) return
  const rect = getReportCanvasRect()
  if (!rect) return
  const dpr = window.devicePixelRatio || 1
  canvas.width = rect.width * dpr
  canvas.height = rect.height * dpr
  canvas.style.width = rect.width + 'px'
  canvas.style.height = rect.height + 'px'
  const ctx = canvas.getContext('2d')
  ctx.scale(dpr, dpr)
  ctx.clearRect(0, 0, rect.width, rect.height)
  const drawRect = (x, y, w, h, fill) => {
    ctx.strokeStyle = '#f56c6c'
    ctx.lineWidth = 2
    ctx.fillStyle = fill || 'rgba(245, 108, 108, 0.25)'
    ctx.fillRect(x * rect.width, y * rect.height, w * rect.width, h * rect.height)
    ctx.strokeRect(x * rect.width, y * rect.height, w * rect.width, h * rect.height)
  }
  reportMaskRects.value.forEach((r) => drawRect(r.x, r.y, r.w, r.h))
  if (tempX1 != null && tempY1 != null && tempX2 != null && tempY2 != null) {
    const x1 = Math.min(tempX1, tempX2)
    const y1 = Math.min(tempY1, tempY2)
    const w = Math.abs(tempX2 - tempX1)
    const h = Math.abs(tempY2 - tempY1)
    drawRect(x1, y1, w, h)
  }
}

const removeReportMask = (index) => {
  reportMaskRects.value = reportMaskRects.value.filter((_, i) => i !== index)
  drawReportCanvas()
}

const resetReportEditor = () => {
  if (reportEditorImageUrl.value) URL.revokeObjectURL(reportEditorImageUrl.value)
  reportEditorImageUrl.value = ''
  reportMaskRects.value = []
  reportDrawing.value = null
}

/** 在 canvas 上对指定区域做马赛克（像素块） */
function mosaicRect(ctx, img, x, y, w, h, blockSize = 12) {
  const sx = Math.round(x)
  const sy = Math.round(y)
  const sw = Math.round(w)
  const sh = Math.round(h)
  const size = Math.max(2, Math.min(blockSize, Math.floor(sw / 4), Math.floor(sh / 4)))
  const tw = Math.ceil(sw / size)
  const th = Math.ceil(sh / size)
  for (let i = 0; i < tw; i++) {
    for (let j = 0; j < th; j++) {
      const px = sx + i * size
      const py = sy + j * size
      const block = ctx.getImageData(px, py, size, size)
      const d = block.data
      let r = 0, g = 0, b = 0, a = 0, n = 0
      for (let k = 0; k < d.length; k += 4) {
        r += d[k]; g += d[k + 1]; b += d[k + 2]; a += d[k + 3]; n++
      }
      if (n) {
        r = Math.round(r / n); g = Math.round(g / n); b = Math.round(b / n); a = Math.round(a / n)
        ctx.fillStyle = `rgba(${r},${g},${b},${a})`
        ctx.fillRect(px, py, size, size)
      }
    }
  }
}

const confirmReportSend = async () => {
  if (!reportEditorImageUrl.value) return
  const img = reportImgRef.value
  if (!img) return
  reportSending.value = true
  try {
    const nw = reportImageNaturalSize.value.width || img.naturalWidth
    const nh = reportImageNaturalSize.value.height || img.naturalHeight
    const off = document.createElement('canvas')
    off.width = nw
    off.height = nh
    const ctx = off.getContext('2d')
    ctx.drawImage(img, 0, 0, nw, nh)
    reportMaskRects.value.forEach((r) => {
      const x = r.x * nw
      const y = r.y * nh
      const w = r.w * nw
      const h = r.h * nh
      mosaicRect(ctx, img, x, y, w, h)
    })
    const dataUrl = off.toDataURL('image/jpeg', 0.85)
    const base64 = dataUrl.replace(/^data:image\/\w+;base64,/, '')
    showReportEditor.value = false
    await handleSendWithImage(base64)
  } catch (e) {
    console.error('报告图片处理失败', e)
    ElMessage.error('图片处理失败，请重试')
  } finally {
    reportSending.value = false
  }
}

/** 发送带图片的消息（报告分析） */
async function handleSendWithImage(imageBase64) {
  if (loading.value) return
  const question = '请分析此检验报告图片'
  pharmacopoeiaList.value = []
  addMessage('user', '[已上传报告图片]')
  scrollToBottom()

  if (!currentChatId.value) {
    try {
      const res = await createChatSession(userStore.userId, '报告分析')
      const session = res.data
      if (session?.id) {
        currentChatId.value = String(session.id)
        chatHistory.value.unshift({ id: String(session.id), title: session.title || '新对话', updatedAt: session.createdAt })
      }
    } catch (e) {
      console.error('创建会话失败', e)
    }
  }

  thinkingSteps.value = []
  currentAssistantMessage.value = ''
  currentThinkingMessage.value = '正在分析报告图片...'
  loading.value = true
  let finalThinkingSteps = []
  const sessionId = currentChatId.value ? String(currentChatId.value) : null

  try {
    await sendMessageStream(question, userStore.userId, (event) => {
      const { type, message, tool, content, output } = event
      if (type === 'thinking') currentThinkingMessage.value = message
      else if (type === 'tool_start') {
        const step = { type: 'tool_start', tool, message, status: 'processing' }
        thinkingSteps.value.push(step)
        finalThinkingSteps.push(step)
        scrollToBottom()
      } else if (type === 'tool_end') {
        const index = thinkingSteps.value.findIndex((s) => s.tool === tool && s.status === 'processing')
        if (index !== -1) {
          thinkingSteps.value[index].status = 'completed'
          thinkingSteps.value[index].output = output
          thinkingSteps.value[index].message = message
        } else {
          thinkingSteps.value.push({ type: 'tool_end', tool, message, output, status: 'completed' })
          finalThinkingSteps.push(thinkingSteps.value[thinkingSteps.value.length - 1])
        }
        scrollToBottom()
      } else if (type === 'answer_chunk') {
        currentAssistantMessage.value += content
        scrollToBottom()
      } else if (type === 'session_title' && event.title) {
        const sid = currentChatId.value
        if (sid) {
          const item = chatHistory.value.find((c) => c.id === sid)
          if (item) item.title = event.title
        }
      } else if (type === 'pharmacopoeia_list' && event.data) {
        pharmacopoeiaList.value = event.data || []
        scrollToBottom()
      } else if (type === 'error') throw new Error(message)
    }, sessionId, userLocation.value, imageBase64)

    if (currentAssistantMessage.value) {
      addMessage('assistant', currentAssistantMessage.value, finalThinkingSteps)
    }
  } catch (error) {
    console.error('发送失败:', error)
    addMessage('assistant', `抱歉，分析报告时遇到了问题: ${error.message}`)
  } finally {
    loading.value = false
    currentAssistantMessage.value = ''
    thinkingSteps.value = []
    scrollToBottom()
  }
}

// 点击药典列表某一项：拉取详情并用 LLM 总结，展示来源链接
const fetchPharmacopoeiaDetail = async (item) => {
  if (pharmacopoeiaDetailLoading.value) return
  const entryId = item.id
  if (entryId == null) return
  pharmacopoeiaDetailLoading.value = true
  try {
    const res = await getPharmacopoeiaDetail(Number(entryId))
    const d = res.data || {}
    const summary = d.summary || ''
    const sourceUrl = d.sourceUrl || ''
    const title = d.title || item.title || '药典条目'
    const content = summary + (sourceUrl ? `\n\n---\n\n🔗 **参考来源**：[中华人民共和国药典 (2020年版) - ${title}](${sourceUrl})` : '')
    addMessage('assistant', content, null)
    pharmacopoeiaList.value = []
  } catch (e) {
    console.error('药典详情失败', e)
    ElMessage.error('获取药典详情失败，请稍后重试')
  } finally {
    pharmacopoeiaDetailLoading.value = false
    scrollToBottom()
  }
}

const addMessage = (type, content, thinkingSteps = null) => {
  messages.value.push({
    type,
    content,
    time: new Date(),
    thinkingSteps: thinkingSteps || [],
    showThinking: false // 默认收起思考过程
  })
  scrollToBottom()
}

// 滚动到底部
const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      // 使用 requestAnimationFrame 实现更平滑且可靠的滚动
      const scroll = () => {
        const target = messagesContainer.value.scrollHeight
        if (messagesContainer.value.scrollTop !== target) {
          messagesContainer.value.scrollTop = target
        }
      }
      requestAnimationFrame(scroll)
      setTimeout(scroll, 100) // 兜底补丁
    }
  })
}

// 监听消息变化强制滚动
watch(() => messages.value.length, () => scrollToBottom())
watch(() => currentAssistantMessage.value, () => {
  // 仅在有内容增加时滚动
  if (currentAssistantMessage.value) scrollToBottom()
})

const formatMessage = (content) => {
  if (!content) return ''
  try {
    return marked(content)
  } catch (e) {
    return content.replace(/\n/g, '<br>')
  }
}

const formatTime = (time) => {
  const date = new Date(time)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

const handleSend = async () => {
  if (!inputMessage.value.trim() || loading.value) return

  pharmacopoeiaList.value = [] // 新消息时清空药典列表
  const question = inputMessage.value.trim()
  inputMessage.value = ''

  // 1. 立即渲染用户消息并滚动
  addMessage('user', question)
  scrollToBottom()

  // 若当前没有会话（例如在欢迎页直接发送），先创建会话
  if (!currentChatId.value) {
    try {
      const res = await createChatSession(userStore.userId, question.length > 30 ? question.substring(0, 30) + '...' : question)
      const session = res.data
      if (session && session.id) {
        currentChatId.value = String(session.id)
        chatHistory.value.unshift({ id: String(session.id), title: session.title || '新对话', updatedAt: session.createdAt })
      }
    } catch (e) {
      console.error('创建会话失败', e)
    }
  }

  // 2. 初始化状态
  thinkingSteps.value = []
  currentAssistantMessage.value = ''
  currentThinkingMessage.value = '正在分析问题...'
  loading.value = true
  
  let finalThinkingSteps = []
  const sessionId = currentChatId.value ? String(currentChatId.value) : null
  
  try {
    await sendMessageStream(question, userStore.userId, (event) => {
      const { type, message, tool, content, output } = event
      
      if (type === 'thinking') {
        currentThinkingMessage.value = message
      } else if (type === 'tool_start') {
        const step = {
          type: 'tool_start',
          tool: tool,
          message: message,
          status: 'processing'
        }
        thinkingSteps.value.push(step)
        finalThinkingSteps.push(step)
        scrollToBottom()
      } else if (type === 'tool_end') {
        const index = thinkingSteps.value.findIndex(s => s.tool === tool && s.status === 'processing')
        if (index !== -1) {
          thinkingSteps.value[index].status = 'completed'
          thinkingSteps.value[index].output = output
          thinkingSteps.value[index].message = message
        } else {
          // 兜底处理
          const step = { type: 'tool_end', tool, message, output, status: 'completed' }
          thinkingSteps.value.push(step)
          finalThinkingSteps.push(step)
        }
        scrollToBottom()
      } else if (type === 'answer_chunk') {
        currentAssistantMessage.value += content
        scrollToBottom()
      } else if (type === 'session_title' && event.title) {
        const sid = currentChatId.value
        if (sid) {
          const item = chatHistory.value.find(c => c.id === sid)
          if (item) item.title = event.title
        }
      } else if (type === 'pharmacopoeia_list' && event.data) {
        pharmacopoeiaList.value = event.data || []
        scrollToBottom()
      } else if (type === 'error') {
        throw new Error(message)
      }
    }, sessionId, userLocation.value)

    // 3. 归档消息（后端已写入 MySQL，标题由 session_title 事件或后端更新）
    if (currentAssistantMessage.value) {
      addMessage('assistant', currentAssistantMessage.value, finalThinkingSteps)
    }
    
  } catch (error) {
    console.error('发送失败:', error)
    addMessage('assistant', `抱歉，检索专家库时遇到了问题: ${error.message}`)
  } finally {
    loading.value = false
    currentAssistantMessage.value = ''
    thinkingSteps.value = []
    scrollToBottom()
  }
}

const handleLogout = () => {
  userStore.logout()
  ElMessage.success('已退出登录')
  router.push('/login')
}
</script>

<style scoped lang="scss">
.chat-container {
  display: flex;
  height: 100vh;
  background-color: #f5f7fa;
  overflow: hidden;
}

// 左侧边栏
.sidebar {
  width: 260px;
  background: white;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.04);

  .sidebar-header {
    padding: 20px;
    .new-chat-btn {
      width: 100%;
      height: 42px;
      border-radius: 8px;
      font-weight: 500;
    }
  }

  .sidebar-content {
    flex: 1;
    overflow-y: auto;
    padding: 0 12px;

    .sidebar-section {
      margin-bottom: 24px;
      .section-title {
        font-size: 12px;
        color: #909399;
        margin-bottom: 12px;
        padding-left: 8px;
        text-transform: uppercase;
        letter-spacing: 1px;
      }
    }

    .chat-history-item {
      display: flex;
      align-items: center;
      padding: 12px;
      border-radius: 8px;
      cursor: pointer;
      transition: all 0.2s;
      margin-bottom: 4px;
      color: #606266;
      position: relative;

      &:hover {
        background-color: #f0f2f5;
      }

      &.active {
        background-color: #ecf5ff;
        color: #409eff;
      }

      .chat-icon {
        margin-right: 10px;
        font-size: 16px;
        flex-shrink: 0;
      }

      .chat-title {
        flex: 1;
        font-size: 14px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }

      .chat-delete-btn {
        flex-shrink: 0;
        margin-left: 6px;
        font-size: 14px;
        color: #c0c4cc;
        opacity: 0.8;
        transition: color 0.2s, opacity 0.2s;
        &:hover {
          color: #f56c6c;
          opacity: 1;
        }
      }
    }

    .empty-history {
      padding: 20px;
      text-align: center;
      color: #c0c4cc;
      font-size: 13px;
    }
  }

  .sidebar-footer {
    padding: 16px;
    border-top: 1px solid #f0f2f5;
    .sidebar-item {
      display: flex;
      align-items: center;
      padding: 10px;
      border-radius: 8px;
      cursor: pointer;
      color: #606266;
      transition: background 0.2s;

      &:hover {
        background-color: #f0f2f5;
      }

      span {
        margin-left: 10px;
        font-size: 14px;
      }
    }
  }
}

// 主内容区
.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
  background-color: #f9fafb;
}

.top-header {
  height: 60px;
  background: white;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  border-bottom: 1px solid #e4e7ed;
  z-index: 10;

  .app-title {
    font-size: 18px;
    font-weight: 600;
    color: #303133;
    margin: 0;
  }

  .header-right {
    display: flex;
    align-items: center;
    gap: 16px;

    .welcome-text {
      font-size: 14px;
      color: #606266;
    }
  }
}

// 聊天区域
.chat-area {
  flex: 1;
  overflow-y: auto;
  padding: 0; // 移除外层padding，移至内部
  
  .chat-messages {
    max-width: 900px;
    margin: 0 auto;
    display: flex;
    flex-direction: column;
    gap: 24px;
    padding: 24px; // 在这里增加padding
  }
}

// 中国药典搜索结果列表
.pharmacopoeia-list-wrap {
  max-width: 900px;
  margin: 0 auto;
  padding: 16px 24px 24px;
  background: #f5f7fa;
  border-radius: 12px;
  border: 1px solid #e4e7ed;
  .pharmacopoeia-list-title {
    font-size: 14px;
    color: #606266;
    margin-bottom: 12px;
    font-weight: 500;
  }
  .pharmacopoeia-list-item {
    background: white;
    border-radius: 8px;
    padding: 14px 16px;
    margin-bottom: 10px;
    cursor: pointer;
    border: 1px solid #e4e7ed;
    transition: border-color 0.2s, box-shadow 0.2s;
    &:last-child { margin-bottom: 0; }
    &:hover {
      border-color: #409eff;
      box-shadow: 0 2px 8px rgba(64, 158, 255, 0.15);
    }
    .pharmacopoeia-item-title {
      font-size: 15px;
      font-weight: 600;
      color: #303133;
      margin-bottom: 6px;
      :deep(span[style*="color:red"]) { color: #f56c6c; }
    }
    .pharmacopoeia-item-meta {
      display: flex;
      gap: 10px;
      margin-bottom: 6px;
      .tag-book, .tag-category {
        font-size: 12px;
        color: #909399;
      }
    }
    .pharmacopoeia-item-summary {
      font-size: 13px;
      color: #606266;
      line-height: 1.5;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
      :deep(span[style*="color:red"]) { color: #f56c6c; }
    }
    .pharmacopoeia-item-link {
      display: inline-block;
      margin-top: 8px;
      font-size: 12px;
      color: #409eff;
      text-decoration: none;
      word-break: break-all;
      &:hover { text-decoration: underline; }
    }
  }
}

// 报告分析：打码编辑弹窗
.report-editor-tip {
  font-size: 13px;
  color: #606266;
  margin-bottom: 16px;
  line-height: 1.5;
}
.report-editor-area {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.report-editor-canvas-wrap {
  position: relative;
  display: inline-block;
  max-width: 100%;
  max-height: 420px;
  overflow: auto;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background: #f5f7fa;
}
.report-editor-img {
  display: block;
  max-width: 100%;
  max-height: 400px;
}
.report-editor-canvas {
  position: absolute;
  left: 0;
  top: 0;
  cursor: crosshair;
  pointer-events: auto;
}
.report-mask-list {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  .mask-list-label { color: #606266; }
  .mask-tag { margin-right: 4px; }
}

.message-item {
  display: flex;

  &.user {
    justify-content: flex-end;

    .message-content {
      background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%);
      color: white;
      border-radius: 12px 12px 0 12px;
      max-width: 70%;
      box-shadow: 0 2px 12px rgba(64, 158, 255, 0.3);
    }
  }

  &.assistant {
    justify-content: flex-start;

    .message-content {
      background: white;
      color: #303133;
      border-radius: 12px 12px 12px 0;
      max-width: 70%;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
    }
  }
}

.message-content {
  padding: 14px 18px;

  .message-text {
    word-wrap: break-word;
    line-height: 1.7;
    font-size: 15px;

    :deep(p) {
      margin: 0 0 8px 0;

      &:last-child {
        margin-bottom: 0;
      }
    }

    :deep(ul),
    :deep(ol) {
      margin: 8px 0;
      padding-left: 24px;
    }

    :deep(code) {
      background-color: #f0f2f5;
      padding: 2px 4px;
      border-radius: 4px;
      font-family: 'Courier New', monospace;
      font-size: 13px;
    }

    &.typing {
      display: flex;
      flex-direction: column;
      gap: 12px;
      align-items: flex-start;

      .typing-indicator {
        display: flex;
        gap: 4px;
        align-items: center;
      }

      .typing-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #409eff;
        animation: typing 1.4s infinite;

        &:nth-child(2) {
          animation-delay: 0.2s;
        }

        &:nth-child(3) {
          animation-delay: 0.4s;
        }
      }

      .typing-text {
        font-size: 13px;
        color: #909399;
        font-style: italic;
      }
    }
  }

  .message-time {
    font-size: 12px;
    color: #909399;
    margin-top: 8px;
    text-align: right;
  }
}

@keyframes typing {
  0%, 60%, 100% {
    transform: translateY(0);
    opacity: 0.7;
  }
  30% {
    transform: translateY(-10px);
    opacity: 1;
  }
}

// 思考过程样式
.thinking-section {
  margin-bottom: 12px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background: #f5f7fa;
  overflow: hidden;
  transition: all 0.3s ease;

  .thinking-header {
    display: flex;
    align-items: center;
    padding: 10px 14px;
    cursor: pointer;
    user-select: none;
    transition: background-color 0.2s;

    &:hover {
      background-color: #ebeef5;
    }

    .thinking-icon {
      margin-right: 8px;
      font-size: 12px;
      color: #909399;
      transition: transform 0.3s ease;
      transform: rotate(0deg);

      &.rotated {
        transform: rotate(90deg);
      }

      &.rotating {
        animation: rotate 1s linear infinite;
      }
    }

    .thinking-title {
      font-size: 13px;
      font-weight: 500;
      color: #606266;
    }

    .thinking-count {
      margin-left: 6px;
      font-size: 12px;
      color: #909399;
    }
  }

  .thinking-steps {
    padding: 8px 14px 12px 14px;
    background: white;
    border-top: 1px solid #e4e7ed;
    max-height: 500px;
    overflow-y: auto;

    .thinking-step-wrapper {
      border-bottom: 1px dashed #ebeef5;
      &:last-child {
        border-bottom: none;
      }
    }

    .thinking-step {
      display: flex;
      align-items: center;
      padding: 8px 0;
      font-size: 13px;
      color: #606266;

      .step-icon {
        margin-right: 8px;
        font-size: 12px;
        color: #409eff;

        &.tool_start {
          color: #67c23a;
        }

        &.tool_end {
          color: #409eff;
        }
      }

      .step-message {
        flex: 1;
        line-height: 1.5;
      }

      .detail-btn {
        padding: 0;
        height: auto;
        font-size: 12px;
        margin-left: 8px;
      }
    }

    .step-output-detail {
      margin: 4px 0 10px 20px;
      padding: 10px;
      background: #f8f9fa;
      border: 1px solid #e4e7ed;
      border-radius: 4px;
      
      pre {
        margin: 0;
        white-space: pre-wrap;
        word-break: break-all;
        font-family: 'Courier New', monospace;
        font-size: 12px;
        color: #303133;
        max-height: 200px;
        overflow-y: auto;
      }
    }
  }
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

// 欢迎页面
.welcome-screen {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 40px;

  .welcome-content {
    max-width: 800px;
    text-align: center;

    .welcome-icon {
      margin-bottom: 24px;
    }

    .welcome-title {
      font-size: 28px;
      font-weight: 700;
      color: #303133;
      margin-bottom: 12px;
    }

    .welcome-desc {
      font-size: 16px;
      color: #909399;
      margin-bottom: 40px;
    }
  }

  .service-cards {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 20px;
    width: 100%;
  }

  .service-card {
    background: white;
    border: 1px solid #e4e7ed;
    border-radius: 12px;
    padding: 24px;
    text-align: left;
    cursor: pointer;
    transition: all 0.3s;
    position: relative;

    &:hover {
      border-color: #409eff;
      box-shadow: 0 4px 12px rgba(64, 158, 255, 0.1);
      transform: translateY(-2px);
    }

    .service-icon {
      margin-bottom: 16px;
    }

    .service-title {
      font-size: 16px;
      font-weight: 600;
      color: #303133;
      margin-bottom: 8px;
    }

    .service-desc {
      font-size: 14px;
      color: #909399;
      margin: 0;
    }

    .service-arrow {
      position: absolute;
      right: 24px;
      top: 50%;
      transform: translateY(-50%);
      color: #c0c4cc;
      font-size: 18px;
    }
  }
}

// 输入区域
.input-area {
  padding: 20px 24px 30px;
  background: white;
  border-top: 1px solid #e4e7ed;

  .input-toolbar {
    max-width: 900px;
    margin: 0 auto 12px;
    display: flex;
    gap: 12px;
  }

  .input-wrapper {
    max-width: 900px;
    margin: 0 auto;
    border: 1px solid #dcdfe6;
    border-radius: 12px;
    padding: 8px;
    background: #f9fafb;
    transition: all 0.3s;

    &:focus-within {
      border-color: #409eff;
      background: white;
      box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.1);
    }

    :deep(.el-textarea__inner) {
      border: none;
      background: transparent;
      padding: 8px 12px;
      font-size: 15px;
      
      &:focus {
        box-shadow: none;
      }
    }

    .input-footer {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 8px 12px;
      border-top: 1px solid #f0f2f5;

      .input-tips {
        font-size: 12px;
        color: #909399;
      }
    }
  }
}
</style>
