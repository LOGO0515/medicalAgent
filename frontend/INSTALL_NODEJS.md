# Node.js 安装指南

## 问题说明

运行 `npm run dev` 时出现错误，提示 `npm` 无法识别，这是因为系统未安装 Node.js。

## 解决方案

### 方法一：安装 Node.js（推荐）

1. **下载 Node.js**
   - 访问 Node.js 官网：https://nodejs.org/
   - 下载 LTS（长期支持）版本（推荐 v18.x 或 v20.x）
   - 选择 Windows Installer (.msi) 64-bit

2. **安装 Node.js**
   - 运行下载的安装程序
   - 按照安装向导完成安装
   - **重要**：确保勾选 "Add to PATH" 选项

3. **验证安装**
   - 打开新的 PowerShell 或命令提示符窗口
   - 运行以下命令验证：
     ```bash
     node --version
     npm --version
     ```
   - 如果显示版本号，说明安装成功

4. **安装前端依赖**
   ```bash
   cd frontend
   npm install
   ```

5. **启动开发服务器**
   ```bash
   npm run dev
   ```

### 方法二：使用 Anaconda 环境（如果已安装 Anaconda）

如果你已经安装了 Anaconda，可以使用 conda 安装 Node.js：

```bash
conda install -c conda-forge nodejs npm
```

然后验证安装：
```bash
node --version
npm --version
```

### 方法三：使用 Chocolatey（如果已安装 Chocolatey）

```bash
choco install nodejs
```

## 常见问题

### 1. 安装后仍然无法识别 npm

**解决方案**：
- 关闭并重新打开 PowerShell/命令提示符
- 或者重启计算机
- 检查环境变量 PATH 中是否包含 Node.js 的安装路径

### 2. 权限问题

如果遇到权限问题，可以：
- 以管理员身份运行 PowerShell
- 或者使用 `npm install --global` 时添加 `--force` 参数

### 3. 网络问题（npm 安装依赖慢）

可以使用国内镜像源加速：

```bash
# 使用淘宝镜像
npm config set registry https://registry.npmmirror.com

# 或者使用 cnpm
npm install -g cnpm --registry=https://registry.npmmirror.com
cnpm install
```

## 安装完成后

安装 Node.js 后，按照以下步骤启动前端项目：

```bash
# 1. 进入前端目录
cd frontend

# 2. 安装依赖（首次运行）
npm install

# 3. 启动开发服务器
npm run dev
```

前端服务将在 `http://localhost:8080` 启动。

## 系统要求

- Node.js >= 16.0.0（推荐使用 LTS 版本）
- npm >= 8.0.0（通常随 Node.js 一起安装）
