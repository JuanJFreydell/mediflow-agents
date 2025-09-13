# Medical AI Agent System - 修正后的系统架构

## 系统架构图

```
Database API → Main Agent → Patient Agent (Subagent) → 3 Tools
     ↓              ↓              ↓                    ↓
patient_id    <build_agent>    永久context         工具状态返回
              <cancel_agent>   (patient_id)        主模型
```

## 详细数据流设计

### 1. **Main Agent (Planner)**
**输入**: `patient_id` from database API
**输出**: `<build_agent>` 或 `<cancel_agent>` 指令

### 2. **Patient Agent (Subagent)**
**输入**: 
- `patient_id` (作为永久context)
- 主模型的cancel指令
**功能**: 使用patient_id调取database相关数据

### 3. **三个工具系统**

#### Tool 1: Diagnose Tool
**输入**: `{medical_history}{patient_data}`
**输出**: `[your conclusion]` 或 `<need further help>` 或 `<need further test>`

#### Tool 2: Test Request Tool  
**输入**: `[your conclusion]`
**输出**: `<need further test> <test label>` 或 `<no further test>`

#### Tool 3: Notification Tool
**输入**: `patient_id`里的email
**输出**: 真实的邮件发送

## 前后端连接方案

### API架构
```
Frontend → FastAPI Backend → Agent System → Database
    ↓           ↓                ↓            ↓
   Web UI    REST API         Agent流程    SQLite/PostgreSQL
```

### 邮件发送部署
**选项1: SMTP直接发送**
- 使用Gmail SMTP
- 需要应用专用密码
- 配置在config.py中

**选项2: 邮件服务API**
- SendGrid API
- Mailgun API
- AWS SES API

**选项3: 本地模拟**
- 写入日志文件
- 开发测试使用