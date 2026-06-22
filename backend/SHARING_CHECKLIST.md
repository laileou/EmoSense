# 📋 新成员分发清单

当你要分享项目给其他开发者时，请确保以下文件被包含在内：

## ✅ 必需文件

```
backend/
├── .env.dev                    ← ✨ 开发环境配置模板（新增）
├── .env.example               ← 生产环境配置示例
├── DEVELOPMENT.md             ← ✨ 开发指南（新增）
├── check_env.py              ← ✨ 环境检查脚本（新增）
├── requirements.txt           ← 依赖列表
├── manage.py
├── config/
│   ├── settings.py           ← ⭐ 已修改（添加 USE_MOCK_MODEL）
│   ├── urls.py
│   └── wsgi.py
└── app/
    ├── mock_client.py        ← ✨ Mock客户端（新增）
    ├── autodl_client.py      ← 真实模型客户端
    ├── agent.py              ← 已支持无LLM模式
    ├── views.py              ← ⭐ 已修改（支持Mock选择）
    ├── models.py
    ├── urls.py
    └── ...
```

## 🎯 给新成员的指令

### 第一次设置（3行命令）

```powershell
# 1. 进入项目目录
cd backend

# 2. 复制开发配置
cp .env.dev .env

# 3. 安装依赖（一次性）
pip install -r requirements.txt
python manage.py migrate
```

### 每次开发

```powershell
# 启动后端
python manage.py runserver

# 另一个终端启动前端
cd frontend && npm run dev
```

## 📊 模式对比

### 离线开发模式 ✅（推荐新成员）

- **USE_MOCK_MODEL**: `true`
- **LLM_API_KEY**: 空
- **需要**: Python + Node.js
- **不需要**: 任何外部服务或API密钥

### 完整测试模式 🔌（有LLM API时）

- **USE_MOCK_MODEL**: `true`
- **LLM_API_KEY**: `sk-xxx...`
- **需要**: Python + Node.js + 阿里云Key
- **好处**: 可以测试真实的LLM回复

### 生产模式 🔒（项目所有者）

- **USE_MOCK_MODEL**: `false`
- **LLM_API_KEY**: `sk-xxx...`
- **需要**: SSH隧道 + 所有API密钥
- **用途**: 完整功能

## ❓ 常见问题

**Q: 新成员按指令操作后无法启动？**
A: 运行 `python check_env.py` 诊断问题

**Q: 情绪分析和回复看起来很简单？**
A: 这是正常的，Mock模式就是这样设计的。如果需要真实效果，后续可配置LLM_API_KEY

**Q: 可以直接用我的 .env 吗？**
A: ❌ 不可以！因为包含敏感的API密钥。使用 `.env.dev` 是安全的做法。

## 📞 协作建议

1. **版本控制**:
   - ✅ 提交: `.env.dev`, `mock_client.py`, `DEVELOPMENT.md`
   - ❌ 不提交: `.env`, `.env.local`, API密钥

2. **新成员入职流程**:

   ```
   克隆仓库
      ↓
   cp .env.dev .env
      ↓
   pip install -r requirements.txt
      ↓
   python manage.py migrate
      ↓
   启动开发！
   ```

3. **需要真实模型时**:
   - 联系项目所有者获取 LLM_API_KEY
   - 或获取 SSH 隧道指令

---

**最后检查**: 新成员能否在3分钟内启动项目？如果不能，优化 `.env.dev` 和 `DEVELOPMENT.md`
