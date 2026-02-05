# 医疗问答系统

基于LangChain Agent和MCP的医疗问答系统，使用华佗数据集构建医疗知识库。

## 项目结构

```
master/
├── scripts/                    # 数据库初始化脚本
│   ├── init_database.sql      # SQL初始化脚本
│   └── init_database.py       # Python初始化脚本
├── src/                        # 后端代码
│   ├── api/                    # API层
│   │   ├── routes/            # 路由定义
│   │   │   ├── chat.py        # 聊天路由
│   │   │   └── auth.py        # 认证路由
│   │   ├── schemas/           # 数据模型
│   │   └── app.py             # FastAPI应用
│   ├── core/                   # 核心业务逻辑
│   │   └── agent/             # Agent模块
│   │       └── medical_agent.py  # 医疗问答Agent
│   ├── models/                 # 模型管理
│   │   └── model_manager.py   # 模型管理器
│   ├── services/               # 服务层
│   │   ├── rag/               # RAG服务
│   │   │   └── rag_service.py
│   │   └── database/          # 数据库服务
│   │       ├── sql_service.py
│   │       └── neo4j_service.py
│   ├── tools/                  # 工具层
│   │   ├── rag_tool.py
│   │   ├── sql_tool.py
│   │   ├── neo4j_tool.py
│   │   └── amap_tool.py
│   ├── mcp_service/            # MCP服务
│   │   └── server/
│   │       └── mcp_server.py
│   ├── utils/                  # 工具函数
│   │   ├── cache.py           # 缓存管理
│   │   └── history.py         # 历史管理
│   ├── config/                 # 配置管理
│   │   └── settings.py
│   ├── data/                   # 数据处理
│   │   └── huatuo_processor.py
│   ├── main.py                 # FastAPI入口
│   └── mcp_main.py            # MCP服务入口
├── frontend/                   # 前端代码（Vue 3）
│   ├── src/
│   │   ├── api/               # API接口
│   │   ├── router/            # 路由配置
│   │   ├── stores/            # 状态管理
│   │   └── views/             # 页面组件
│   ├── package.json           # 前端依赖
│   └── vite.config.js         # Vite配置
├── requirements.txt           # 后端依赖列表
└── README.md                  # 项目说明
```

## 功能特性

### 后端功能
1. **医疗知识问答**：基于华佗数据集构建的RAG知识库
2. **多数据源查询**：支持SQL数据库和Neo4j知识图谱查询
3. **智能Agent**：基于LangChain的医疗问答Agent
4. **MCP服务**：通过MCP协议提供工具服务
5. **对话历史**：支持多轮对话，历史记录存储在Redis
6. **缓存机制**：使用Redis缓存查询结果，提升响应速度

### 前端功能
1. **用户登录/注册**：支持用户名密码登录和注册
2. **实时聊天**：美观的聊天界面，支持Markdown渲染
3. **消息历史**：自动保存对话记录
4. **响应式设计**：适配不同屏幕尺寸
5. **现代化UI**：基于Element Plus的现代化界面

## 环境配置

1. 在项目根目录（`master/`）创建`.env`文件，配置以下环境变量：

   **注意**：`.env`文件应该放在项目根目录（与`requirements.txt`同级），而不是`src/`目录下。

```env
# API配置
API_HOST=0.0.0.0
API_PORT=8000

# Redis配置
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
REDIS_DB=0

# 模型配置
MODEL_NAME=qwen-max
OPENAI_API_BASE=your_api_base
OPENAI_API_KEY=your_api_key

# 嵌入模型配置
EMBEDDING_MODEL=path/to/embedding/model
USE_GPU=0

# 向量数据库配置 (Milvus)
MILVUS_HOST=127.0.0.1
MILVUS_PORT=19530
MILVUS_COLLECTION=huatuo_rag
# 如果使用Milvus Cloud，使用MILVUS_URI替代HOST和PORT
# MILVUS_URI=https://your-instance.vectordb.io
# MILVUS_USER=your_username
# MILVUS_PASSWORD=your_password

# 数据库配置
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=medical_db

# Neo4j配置
NEO4J_URI=bolt://127.0.0.1:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
NEO4J_DATABASE=qamedicalgraph

# MCP服务配置
MCP_HOST=0.0.0.0
MCP_PORT=9000
MCP_TRANSPORT=sse

# RAG配置
RAG_DOC_DIR=./data/raw/medical_docs
RAG_TOP_K=3  # 返回前3条最相关的检索结果
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用说明

### 0. 初始化数据库

在首次使用前，需要初始化数据库表结构和示例数据：

**方式一：使用SQL脚本（推荐）**

```bash
# 使用MySQL客户端执行SQL脚本
mysql -u root -p < scripts/init_database.sql
```

**方式二：使用Python脚本**

```bash
cd master
python scripts/init_database.py
```

这将创建以下表：
- `patients` - 患者信息表（用于登录验证，密码使用 PBKDF2-SHA256 哈希存储）
- `doctors` - 医生信息表
- `departments` - 科室表
- `medical_records` - 病历表
- `medicines` - 药品表
- `prescriptions` - 处方表

并插入示例数据，包括3个测试用户：
- 用户名: `admin`, 密码: `admin123`
- 用户名: `test`, 密码: `test123`
- 用户名: `user1`, 密码: `user123`

> **安全说明**：系统不会在数据库中存储明文密码，而是存储 `password_hash`（PBKDF2-SHA256 哈希）。登录时会对输入密码进行哈希校验。

### 0.1 已有明文密码用户如何迁移？

如果你之前已经用旧版本初始化过数据库（表里是 `password` 明文列），建议：
- **直接删库重建**（开发阶段最省事）：删除 `medical_db` 后重新执行 `scripts/init_database.py`
- 或者手动迁移：新增 `password_hash` 列，将每个用户的明文密码用 PBKDF2-SHA256 重新哈希后写入 `password_hash`，再删除 `password` 列

### 1. 启动MCP服务

```bash
cd master/src
python mcp_main.py
```

MCP服务将在 `http://localhost:9000` 启动。

### 2. 启动FastAPI服务

```bash
cd master/src
python main.py
```

API服务将在 `http://localhost:8000` 启动。

### 3. 启动前端服务

**前置要求**：需要安装 Node.js（>= 16.0.0）

如果未安装 Node.js，请参考 `frontend/INSTALL_NODEJS.md` 进行安装。

```bash
cd frontend
npm install
npm run dev
```

前端服务将在 `http://localhost:8080` 启动。

**注意**：如果遇到 `npm` 无法识别的问题，说明 Node.js 未安装或未添加到系统 PATH，请先安装 Node.js。

### 4. 处理华佗数据集

```bash
cd master/src
python -m data.huatuo_processor
```

这将处理华佗数据集并生成医疗知识文档。

## API接口

### 聊天接口

```http
POST /api/chat
Content-Type: application/json

{
  "question": "高血压的症状有哪些？",
  "userId": "user123"
}
```

### 登录接口

```http
POST /api/login
Content-Type: application/json

{
  "userName": "username",
  "passWord": "password"
}
```

### 注册接口

```http
POST /api/register
Content-Type: application/json

{
  "userName": "username",
  "passWord": "password",
  "name": "用户姓名",
  "email": "user@example.com",  // 可选
  "phone": "13800138000"         // 可选
}
```

## 架构说明

### 分层架构

1. **API层** (`api/`)：处理HTTP请求，定义路由和数据模型
2. **核心层** (`core/`)：包含Agent核心逻辑
3. **服务层** (`services/`)：业务服务，包括RAG、数据库等
4. **工具层** (`tools/`)：LangChain工具，通过MCP调用服务
5. **模型层** (`models/`)：模型管理，统一管理LLM和Embedding模型
6. **工具函数层** (`utils/`)：缓存、历史记录等工具函数
7. **配置层** (`config/`)：统一配置管理

### 数据流

1. 用户请求 → FastAPI → Agent
2. Agent → 工具层 → MCP服务 → 服务层
3. 服务层 → 数据库/向量库 → 返回结果
4. Agent整合结果 → 返回给用户

## 注意事项

1. 确保Redis服务已启动
2. 确保MySQL和Neo4j数据库已配置并运行
3. **确保Milvus服务已启动**（默认端口19530）
   - 本地安装：参考 [Milvus安装文档](https://milvus.io/docs/install_standalone-docker.md)
   - Docker方式：`docker run -d -p 19530:19530 milvusdb/milvus:latest`
4. 首次运行需要初始化向量数据库（会自动处理）
5. 华佗数据集需要先下载并处理

## 开发说明

项目采用模块化设计，各层职责清晰：

- **配置集中管理**：所有配置项在`config/settings.py`中统一管理
- **服务解耦**：服务层独立，可单独测试和替换
- **工具标准化**：所有工具都通过MCP协议提供服务
- **缓存优化**：使用Redis缓存，提升性能

## 许可证

MIT License
