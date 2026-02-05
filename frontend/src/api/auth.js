import request from './request'

/**
 * 登录
 */
export function login(userName, passWord) {
  return request({
    url: '/login',
    method: 'post',
    data: {
      userName,
      passWord
    }
  })
}

/**
 * 发送注册验证码到邮箱
 */
export function sendVerificationCode(email) {
  return request({
    url: '/send_verification_code',
    method: 'post',
    data: { email }
  })
}

/**
 * 注册（邮箱必填，需先获取验证码）
 */
export function register(userName, passWord, name, email, verificationCode, phone) {
  return request({
    url: '/register',
    method: 'post',
    data: {
      userName,
      passWord,
      name,
      email: email || '',
      verificationCode: verificationCode || '',
      phone: phone || ''
    }
  })
}
