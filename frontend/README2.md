# 医疗问答系统 - 前端

基于 Vue 3 + Vite + Element Plus 的医疗问答系统前端。

## 技术栈

- **Vue 3** - 渐进式 JavaScript 框架
- **Vite** - 下一代前端构建工具
- **Vue Router** - 官方路由管理器
- **Pinia** - 状态管理
- **Element Plus** - Vue 3 组件库
- **Axios** - HTTP 客户端
- **Marked** - Markdown 解析器

## 项目结构

```
frontend/
├── src/
│   ├── api/              # API 接口
│   │   ├── request.js    # axios 封装
│   │   ├── auth.js       # 认证接口
│   │   └── chat.js       # 聊天接口
│   ├── router/           # 路由配置
│   │   └── index.js
│   ├── stores/           # Pinia 状态管理
│   │   └── user.js       # 用户状态
│   ├── views/            # 页面组件
│   │   ├── Login.vue     # 登录页
│   │   └── Chat.vue      # 聊天页
│   ├── App.vue           # 根组件
│   └── main.js           # 入口文件
├── index.html            # HTML 模板
├── vite.config.js        # Vite 配置
└── package.json          # 项目配置
```

## 安装依赖

```bash
cd frontend
npm install
```

## 开发

```bash
npm run dev
```

访问 http://localhost:8080

## 构建

```bash
npm run build
```

构建产物在 `dist` 目录。

## 功能特性

1. **用户登录** - 支持用户名密码登录
2. **医疗问答** - 实时对话界面，支持 Markdown 渲染
3. **消息历史** - 保存对话记录
4. **响应式设计** - 适配不同屏幕尺寸

## API 配置

前端默认代理到后端 API (`http://localhost:8000`)，可在 `vite.config.js` 中修改。
