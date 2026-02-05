# 解决 npm 权限问题

## 问题描述

错误信息：`EPERM: operation not permitted, mkdir 'D:\software\nodejs\node_cache'`

这是因为 npm 试图在 `D:\software\nodejs\node_cache` 创建缓存目录，但没有写权限。

## 解决方案

### 方案一：更改 npm 缓存目录（推荐）

将 npm 缓存目录改为用户目录，避免权限问题：

```powershell
# 1. 设置缓存目录到用户目录
npm config set cache "$env:USERPROFILE\.npm-cache"

# 2. 设置全局安装目录到用户目录（可选）
npm config set prefix "$env:USERPROFILE\.npm-global"

# 3. 验证配置
npm config get cache
npm config get prefix

# 4. 重新尝试安装
npm install
```

### 方案二：以管理员身份运行

1. 右键点击 PowerShell
2. 选择"以管理员身份运行"
3. 切换到 frontend 目录
4. 运行 `npm install`

### 方案三：手动创建缓存目录并设置权限

```powershell
# 1. 以管理员身份运行 PowerShell
# 2. 创建目录
New-Item -ItemType Directory -Force -Path "D:\software\nodejs\node_cache"

# 3. 设置权限（允许当前用户完全控制）
icacls "D:\software\nodejs\node_cache" /grant "$env:USERNAME:(OI)(CI)F" /T
```

## 推荐操作步骤

**最简单的方法**（推荐）：

```powershell
# 1. 切换到 frontend 目录
cd "E:\毕业设计\毕业论文\master\frontend"

# 2. 更改 npm 缓存目录
npm config set cache "$env:USERPROFILE\.npm-cache"

# 3. 安装依赖
npm install

# 4. 启动开发服务器
npm run dev
```

## 验证配置

运行以下命令检查配置：

```powershell
npm config list
```

应该看到：
- `cache = "C:\Users\你的用户名\.npm-cache"`（或类似路径）
- 而不是 `D:\software\nodejs\node_cache`
