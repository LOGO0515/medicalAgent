import request from './request'

/**
 * 发送聊天消息
 * 注意：聊天接口需要更长的超时时间（5分钟），因为RAG检索和模型生成需要较长时间
 */
export function sendMessage(question, userId) {
  return request({
    url: '/chat',
    method: 'post',
    timeout: 300000, // 5分钟超时（300秒），专门用于聊天接口
    data: {
      question,
      userId
    }
  })
}

/**
 * 获取当前用户的对话会话列表（按更新时间倒序）
 */
export function getChatSessions(userId) {
  return request({
    url: '/chat/sessions',
    method: 'get',
    params: { userId }
  })
}

/**
 * 创建新对话会话
 * @returns {Promise<{ data: { id, title, createdAt } }>}
 */
export function createChatSession(userId, title = '新对话') {
  return request({
    url: '/chat/sessions',
    method: 'post',
    data: { userId, title }
  })
}

/**
 * 获取指定会话的消息列表
 */
export function getChatSessionMessages(sessionId, userId) {
  return request({
    url: `/chat/sessions/${sessionId}/messages`,
    method: 'get',
    params: { userId }
  })
}

/**
 * 删除指定会话（会话下的消息会一并删除）
 */
export function deleteChatSession(sessionId, userId) {
  return request({
    url: `/chat/sessions/${sessionId}`,
    method: 'delete',
    params: { userId }
  })
}

/**
 * 中国药典（2020版）条目详情 + LLM 总结
 * @param {number} entryId - 药典条目 ID
 * @returns {Promise<{ data: { summary, sourceUrl, title } }>}
 */
export function getPharmacopoeiaDetail(entryId) {
  return request({
    url: '/pharmacopoeia/detail',
    method: 'post',
    data: { entryId }
  })
}

/**
 * 流式发送聊天消息（SSE）
 * @param {string} question - 用户问题
 * @param {string} userId - 用户ID
 * @param {Function} onEvent - 事件回调函数，接收 {type, data} 对象
 * @param {string} [chatSessionId] - 对话会话ID，用于持久化到 MySQL
 * @param {{ lng: number, lat: number } | null} [userLocation] - 前端定位经纬度，供附近医院等使用（本地测试时必传）
 * @param {string} [imageBase64] - 报告分析时上传的图片 base64（可选）
 * @returns {Promise} 返回一个Promise，resolve时表示流结束
 */
export function sendMessageStream(question, userId, onEvent, chatSessionId = null, userLocation = null, imageBase64 = null) {
  return new Promise((resolve, reject) => {
    const baseURL = import.meta.env.VITE_API_BASE_URL || '/api'
    const url = `${baseURL}/chat/stream`
    const body = { question, userId }
    if (chatSessionId) body.chatSessionId = chatSessionId
    if (userLocation && typeof userLocation.lng === 'number' && typeof userLocation.lat === 'number') {
      body.userLng = userLocation.lng
      body.userLat = userLocation.lat
    }
    if (imageBase64 && typeof imageBase64 === 'string') body.imageBase64 = imageBase64

    fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body)
    })
    .then(response => {
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }
      
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      
      function readStream() {
        reader.read().then(({ done, value }) => {
          if (done) {
            resolve()
            return
          }
          
          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || '' // 保留最后一个不完整的行
          
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6))
                onEvent(data)
              } catch (e) {
                console.error('解析SSE数据失败:', e, line)
              }
            }
          }
          
          readStream()
        }).catch(reject)
      }
      
      readStream()
    })
    .catch(reject)
  })
}
