# EmoSense - 智能情感陪伴系统

## 项目简介

EmoSense 是一个面向情绪陪伴场景的多模态智能体系统。系统支持文本、语音、视频等多种输入方式，融合 Whisper 语音转写、自研 CGRNet（Causal Graph Regularized Representation Learning）多模态情绪识别模型与大语言模型推理能力，实现用户情绪感知、情感理解、个性化回复生成及连续对话交互。本项目为独立开发项目，并将本人多模态情感分析研究成果CGRNet集成至实际应用场景，实现科研成果向系统原型的落地验证。

---

## 主要功能

### 🧠 情绪识别

- 支持多种输入方式：文本、语音、视频
- 实时分析用户情绪状态
- 输出情绪标签、等级和置信度分数

### 💬 共情回应

- 基于情绪状态生成个性化回复
- 集成大语言模型提供智能对话能力

### 📝 对话管理

- 多会话管理：创建、删除、收藏会话
- 对话历史记录保存与查看
- 用户个人中心与数据统计

### 🔐 用户系统

- 用户注册与登录
- Token认证机制
- 个人信息管理

### ⚙️ 管理后台

- 会话数据统计与分析
- 用户行为数据可视化
- 系统监控与管理

---

## 技术栈

### AI模块

- CGRNet（自研多模态情绪识别模型）
- Whisper语音转写
- 通义千问 / OpenAI GPT
- AutoDL（模型训练与部署平台）

### 后端技术

- **框架**: Django 4.x + Django REST Framework
- **语言**: Python 3.8+
- **数据库**: SQLite (开发) / PostgreSQL (生产)
- **认证**: Token Authentication
- **ASR**: 语音转文字服务

### 前端技术

- **框架**: Vue.js 3.x
- **构建工具**: Vite
- **状态管理**: Pinia
- **路由**: Vue Router
- **UI组件**: 自定义组件库
- **HTTP客户端**: Axios

### 开发工具

- **版本控制**: Git
- **包管理**: npm / pip
- **开发环境**: VS Code + 插件生态

---

## 系统架构

![系统架构图](docs/architecture.png)

---

## 科研成果关联

本系统中的情绪识别模块基于本人第一作者论文成果实现：

**CGRNet: Causal Graph Regularized Representation Learning for Multimodal Sentiment Analysis**

目前论文已投稿至《Multimedia Systems》期刊。

系统将论文模型集成至实际情绪陪伴场景，实现多模态情绪感知与智能交互。

## 系统展示

### 聊天界面

![聊天界面](docs/chat.png)

**功能特点:**

- 实时消息发送与接收
- 情绪状态实时显示
- 多媒体消息支持（文本/图片/语音）
- 流畅的对话交互体验

### 情绪识别结果

![情绪识别](docs/emotion.png)

系统能够对用户输入进行多模态情绪分析，输出情绪类别及情绪强度，为Agent回复生成提供依据。

### 个人中心

![个人中心1](docs/profile1.png)
![个人中心2](docs/profile2.png)
![个人中心3](docs/profile3.png)
![个人中心4](docs/profile4.png)

**功能特点:**

- 个人信息展示与编辑
- 历史会话列表管理
- 收藏夹功能
- 使用统计数据

### 后台管理

![管理后台1](docs/admin1.png)
![管理后台2](docs/admin2.png)
![管理后台3](docs/admin3.png)
![管理后台4](docs/admin4.png)

**功能特点:**

- 数据统计面板
- 用户活跃度分析
- 会话趋势图表
- 系统运行状态监控

---

## 个人贡献（独立开发）

本项目由本人独立完成，包括：

- 系统需求分析与架构设计
- Vue3前端开发
- Django REST Framework后端开发
- Agent设计与实现
- Whisper语音转写模块集成
- 自研CGRNet多模态情绪识别模型集成
- 对话记忆管理模块开发
- 系统测试与部署

## 开源说明

本仓库主要公开情感陪伴Agent系统的前后端实现、Agent逻辑及系统集成部分。

**包含内容：**

- ✅ 完整的前端Vue.js应用代码
- ✅ Django REST Framework后端API实现
- ✅ AI Agent回复生成逻辑
- ✅ 对话记忆管理系统
- ✅ 用户认证与会话管理
- ✅ 语音转文字服务集成
- ✅ AutoDL模型服务客户端

**未公开内容：**

- ❌ CGRNet模型训练代码
- ❌ 模型实验环境配置
- ❌ 模型权重文件

上述内容部署于 AutoDL 平台，用于论文实验与系统推理服务。

---
