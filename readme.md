# 微链文档后端说明

## 1. 项目说明
本次在现有三端前端原型基础上新增了 `FastAPI + MySQL` 后端，目录位于 [server](E:\文档安全分享系统0\server)。

后端职责：

- 提供微信登录占位与模拟登录接口
- 提供文档管理接口
- 提供分享链路接口
- 提供传播分析接口
- 提供事件埋点接口

## 2. 后端目录
```text
server/
├─ app/
│  ├─ routers/        # 路由层
│  ├─ config.py       # 环境配置
│  ├─ crud.py         # 业务查询与聚合
│  ├─ db.py           # SQLAlchemy 连接
│  ├─ main.py         # FastAPI 应用入口
│  ├─ models.py       # MySQL ORM 模型
│  ├─ schemas.py      # Pydantic 请求/响应模型
│  └─ seed.py         # 演示数据初始化
├─ .env.example       # 环境变量模板
├─ init.sql           # MySQL 建库建表 SQL
├─ main.py            # 运行入口
└─ requirements.txt   # Python 依赖
```

## 3. 启动方式
### 3.1 安装依赖
```bash
cd server
pip install -r requirements.txt
```

### 3.2 配置环境变量
复制一份 `.env.example` 为 `.env`，至少改下面几项：

```env
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_DATABASE=wendanganquan
MYSQL_USER=root
MYSQL_PASSWORD=你的数据库密码
```

### 3.3 初始化数据库
```bash
mysql -u root -p < init.sql
```

### 3.4 启动后端
```bash
cd server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

启动后可访问：

- 健康检查: [http://localhost:8000/health](http://localhost:8000/health)
- Swagger 文档: [http://localhost:8000/docs](http://localhost:8000/docs)

## 4. 接口文档
### 4.1 Auth
#### `GET /api/auth/wechat/url`
获取微信 OAuth 授权地址占位。

返回示例：
```json
{
  "url": "https://open.weixin.qq.com/connect/oauth2/authorize?..."
}
```

#### `POST /api/auth/mock-login`
模拟 H5 端通过 `share_token` 登录。

请求体：
```json
{
  "token": "WL-DOC001-ROOT-LISI"
}
```

返回字段：

- `user`: 当前用户信息
- `session_token`: 模拟登录态

#### `GET /api/auth/me`
获取当前用户占位信息。

### 4.2 Documents
#### `GET /api/documents`
获取文档列表。

返回字段重点：

- `id`
- `title`
- `category`
- `status`
- `created_at`
- `visits`
- `shares`
- `progress_rate`
- `watermark_enabled`

#### `GET /api/documents/{document_id}`
获取文档详情。

#### `POST /api/documents`
创建文档。

请求体示例：
```json
{
  "title": "2026 招生宣传手册",
  "category": "招生资料",
  "summary": "用于区域招生说明的对外材料",
  "cover_label": "招生封面",
  "owner_name": "宣传中心",
  "watermark_enabled": true,
  "require_wechat_login": true,
  "allow_forward": true,
  "visit_limit": null,
  "tags": ["微信传播", "招生", "PDF"],
  "status": "draft",
  "file_key": "local/demo.pdf"
}
```

#### `PUT /api/documents/{document_id}`
更新文档信息。

### 4.3 Shares
#### `POST /api/shares/root/{document_id}`
生成根分享链接。

请求体：
```json
{
  "expiry_label": "7天有效",
  "visit_limit_label": "不限次数"
}
```

返回字段重点：

- `token`
- `share_type`
- `parent_share_id`
- `root_share_id`
- `expiry_label`
- `visit_limit_label`
- `viewer_url`

#### `POST /api/shares/child/{document_id}/{parent_share_id}`
基于父分享链接生成子链接。

#### `GET /api/shares/token/{token}`
根据 `share_token` 获取分享详情。

#### `GET /api/shares/{share_id}/visits`
获取该分享链接的访问记录。

### 4.4 Analytics
#### `GET /api/analytics/overview?document_id=1`
获取顶部指标卡数据。

返回字段：

- `id`
- `label`
- `value`
- `trend`

#### `GET /api/analytics/trends?date_range=7天&document_id=1`
获取访问/分享/转化趋势数据。

#### `GET /api/analytics/propagation-tree?document_id=1`
获取传播树。

#### `GET /api/analytics/top-users?document_id=1`
获取传播用户排行榜。

#### `GET /api/analytics/top-documents`
获取文档排行榜。

### 4.5 Events
#### `POST /api/events`
记录埋点事件。

请求体示例：
```json
{
  "user_id": 1,
  "document_id": 1,
  "share_id": 1,
  "event_type": "page_change",
  "metadata_json": {
    "page": 8
  }
}
```

## 5. 数据库设计
数据库名称建议：`wendanganquan`

### 5.1 `users`
用户表。

表头：

- `id`
- `openid`
- `unionid`
- `nickname`
- `phone_masked`
- `department`
- `avatar`
- `avatar_color`
- `created_at`
- `updated_at`

### 5.2 `documents`
文档主表。

表头：

- `id`
- `title`
- `category`
- `summary`
- `file_key`
- `cover_label`
- `owner_id`
- `owner_name`
- `status`
- `watermark_enabled`
- `require_wechat_login`
- `allow_forward`
- `access_start_at`
- `access_end_at`
- `visit_limit`
- `tags`
- `created_at`
- `updated_at`

### 5.3 `share_links`
分享链路表。

表头：

- `id`
- `document_id`
- `creator_user_id`
- `token`
- `share_type`
- `parent_share_id`
- `root_share_id`
- `expiry_at`
- `visit_limit`
- `visit_count`
- `conversion_count`
- `created_at`

### 5.4 `document_views`
文档访问记录表。

表头：

- `id`
- `document_id`
- `share_id`
- `viewer_user_id`
- `opened_at`
- `closed_at`
- `duration_seconds`
- `last_page`
- `completed`

### 5.5 `event_logs`
事件埋点表。

表头：

- `id`
- `user_id`
- `document_id`
- `share_id`
- `event_type`
- `metadata_json`
- `created_at`

## 6. 当前实现说明
- 已实现 MySQL ORM 模型与 `init.sql` 建表脚本
- 已实现接口分层：`auth / documents / shares / analytics / events`
- 已实现启动时自动建表和演示数据初始化
- 已对齐前端预留接口结构，后续前端从 mock 切真实接口时改动会比较小

## 7. 后续建议
- 将前端 `packages/shared/src/api.ts` 从 mock 切换到真实 HTTP 请求
- 为后台登录增加管理员账号体系
- 为 H5 端补真实微信 OAuth
- 增加文件上传接口与对象存储对接
- 增加 Alembic 迁移管理
