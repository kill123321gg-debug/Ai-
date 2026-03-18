# 智能体育考试管理系统

基于 YOLO11 与 Ollama 的智能体育考试管理系统 | Intelligent Sports Exam Management System

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Vue](https://img.shields.io/badge/Vue-3-green.svg)](https://vuejs.org/)
[![Flask](https://img.shields.io/badge/Flask-2.0+-lightgrey.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 📋 项目简介

利用AI姿态识别技术实现体育考试的自动化计数、评分与智能评测，解决传统体育考试人工计数效率低、误差大的问题。

### 核心功能

- ✅ **人脸识别登录** - 学生通过人脸识别验证身份参加考试
- ✅ **AI姿态检测** - 使用YOLO-Pose实时检测运动动作并自动计数
- ✅ **智能评分** - 支持AI自动评分和人工修正的双评分机制
- ✅ **大模型评价** - 结合Ollama/Gemini生成个性化训练建议
- ✅ **视频分析** - 支持本地视频批量分析和考试录像回放
- ✅ **数据管理** - MySQL/SQLite数据库存储，支持导出统计

### 解决的问题

| 传统问题 | 本系统解决方案 |
|----------|----------------|
| 人工计数效率低、易漏计 | YOLO-Pose实时姿态检测自动计数 |
| 裁判主观性强、标准不一 | 统一算法判定，客观公正 |
| 成绩统计繁琐、纸质记录易出错 | 数据库存储，数据可追溯 |
| 考生无法获得实时反馈 | 实时显示计数 + AI生成个性化建议 |

## 🛠️ 技术栈

### 前端
- **Vue 3** - 渐进式前端框架
- **Element Plus** - UI组件库
- **Vite** - 构建工具
- **Axios** - HTTP请求

### 后端
- **Python 3.10** - 编程语言
- **Flask** - Web框架
- **SQLAlchemy** - ORM
- **OpenCV** - 图像处理
- **Ultralytics YOLO** - 姿态检测

### 数据库
- **MySQL** / **SQLite** - 关系型数据库

### AI服务
- **Ollama** - 本地大模型部署（支持DeepSeek、Qwen等）
- **Gemini API** - Google大模型API（备选方案）

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/kill123321gg-debug/Ai-.git
cd Ai-
```

### 2. 后端配置

#### 创建虚拟环境（推荐）

```bash
cd backend
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

#### 安装依赖

```bash
pip install -r requirements.txt
```

#### 下载AI模型

```bash
# YOLO姿态检测模型（自动下载或手动下载）
# 访问: https://docs.ultralytics.com/models/yolo-v8/#models
```

#### 配置数据库

默认使用SQLite，如需使用MySQL：

```python
# backend/config.py
DB_TYPE = 'mysql'
MYSQL_HOST = 'localhost'
MYSQL_PORT = 3306
MYSQL_DB = 'sports_exam'
MYSQL_USER = 'root'
MYSQL_PASSWORD = 'your_password'
```

#### 配置AI服务（可选）

**方式一：使用Ollama（推荐）**
```bash
# 安装Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 下载模型
ollama pull deepseek-r1
```

**方式二：使用Gemini API**
```python
# backend/config.py
GEMINI_API_KEY = 'your_gemini_api_key'
USE_GEMINI_FALLBACK = true
```

#### 启动后端

```bash
python app.py
```

后端服务将在 http://localhost:5001 启动

### 3. 前端配置

```bash
cd frontend
npm install
npm run dev
```

前端服务将在 http://localhost:5173 启动

### 4. 访问系统

| 角色 | 地址 | 默认账号 |
|------|------|----------|
| 管理员 | http://localhost:5173/admin | admin / admin123 |
| 学生入口 | http://localhost:5173/exam | - |

## 📁 项目结构

```
├── backend/                 # 后端服务
│   ├── models/             # 数据模型
│   ├── routes/             # API路由
│   ├── utils/              # 工具函数
│   │   ├── cv_utils.py     # 图像处理工具
│   │   └── ollama_utils.py # AI服务工具
│   ├── static/             # 静态文件
│   ├── templates/          # 模板文件
│   ├── app.py              # 应用入口
│   └── config.py           # 配置文件
│
├── frontend/               # 前端应用
│   ├── src/
│   │   ├── api/            # API接口
│   │   ├── router/         # 路由配置
│   │   ├── views/          # 页面组件
│   │   │   └── admin/      # 管理后台
│   │   └── main.js         # 入口文件
│   ├── index.html
│   └── vite.config.js
│
├── database/               # 数据库脚本
│   └── mysql_init.sql
│
├── 备份/                   # 历史版本备份
├── 项目简介.md             # 项目介绍
├── 需求规格说明书.md       # 需求文档
├── 测试报告.md             # 测试报告
├── 用户手册.md             # 使用手册
└── README.md               # 说明文档
```

## 📖 文档

- [项目简介](项目简介.md)
- [需求规格说明书](需求规格说明书.md)
- [测试报告](测试报告.md)
- [用户手册](用户手册.md)

## 🔧 常用命令

### 后端

```bash
# 初始化数据库
python init_db.py

# 迁移到MySQL
python migrate_to_mysql.py
```

### 前端

```bash
# 开发模式
npm run dev

# 构建生产版本
npm run build
```

## 📝 API接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/auth/login | 管理员登录 |
| POST | /api/students/register | 学生注册 |
| POST | /api/ai/verify-face | 人脸验证 |
| POST | /api/exam/start | 开始考试 |
| POST | /api/exam/submit | 提交成绩 |
| POST | /api/evaluate | AI评价 |
| POST | /api/video/upload | 视频分析 |

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

## 👨‍💻 开发者

- 开发者本人

## 📅 更新日志

### v2.0 (2026-03-18)
- 添加Gemini API作为备选AI服务
- 优化前端UI设计
- 支持MySQL数据库
- 完善错误处理机制

### v1.0 (2026-03-13)
- 初始版本
- YOLO姿态检测
- Ollama集成
- 基本考试功能
