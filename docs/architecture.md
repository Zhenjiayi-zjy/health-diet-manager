# 系统架构文档

本文档描述当前已合并到 `dev` 分支的系统架构。未合并到 `dev` 的功能见文末「待补充」。

## 1. 总体架构

系统采用前后端分离架构：前端负责页面展示与交互，后端提供 RESTful 接口并负责数据存取，两者通过 HTTP + JSON 通信，鉴权使用 JWT。

```mermaid
flowchart LR
    A[浏览器] --> B[Vue3 页面层]
    B --> C[请求封装层 Axios]
    C --> D[Flask 接口层 路由]
    D --> E[ORM 模型层 SQLAlchemy]
    E --> F[(SQLite 数据库)]
```

## 2. 技术栈

| 层级 | 技术 |
|---|---|
| 前端框架 | Vue 3 + Vite |
| 前端组件库 | Element Plus |
| 前端路由 | Vue Router 4 |
| 前端请求 | Axios（统一拦截器） |
| 后端框架 | Flask |
| 后端 ORM | SQLAlchemy |
| 数据库 | SQLite |
| 鉴权 | JWT |

## 3. 分层职责

### 3.1 前端展示层（views / components）

- `views`：业务页面，包括登录、注册、首页、饮食记录、个人中心。
- `components`：公共组件，如底部导航栏。
- `router`：路由配置，维护页面路径与组件的对应关系。

### 3.2 前端请求层（utils/request.js）

- 创建 Axios 实例，统一配置 `baseURL` 为 `/api`、超时时间 10 秒。
- 请求拦截器：本地存在 token 时自动在请求头携带 `Authorization: Bearer <token>`。
- 响应拦截器：按统一返回格式解析；业务错误弹出提示；返回 401 时清除 token 并跳转登录页。

### 3.3 后端接口层（routes.py）

- 使用 Flask Blueprint 注册所有 `/api` 路由。
- 负责参数校验、调用模型层完成数据读写，并按统一格式返回结果。
- 全局异常处理在应用工厂中注册，统一返回错误响应。

### 3.4 后端数据层（models.py）

- 定义 `User`、`Food`、`DietRecord` 三个 ORM 模型。
- 模型提供 `to_dict()` 方法，将数据库记录转换为接口返回的字典结构。

## 4. 目录结构

```
health-diet-manager
├── backend
│   └── app
│       ├── __init__.py      # 应用工厂、数据库初始化、蓝图注册、异常处理
│       ├── routes.py         # 路由接口
│       ├── models.py         # ORM 数据模型
│       └── utils.py         # 统一响应、异常、token 生成、登录校验
├── frontend
│   └── src
│       ├── views            # 业务页面
│       ├── components        # 公共组件
│       ├── router           # 路由配置
│       ├── utils             # 请求封装
│       └── assets           # 静态资源
└── docs                      # 项目文档
```

## 5. 数据模型与 ER 关系

### 5.1 实体说明

- **用户（users）**：存储登录账号与基本信息，密码仅保存哈希值，不返回明文。
- **食物（foods）**：存储食物名称与每 100g 的热量、蛋白质、脂肪、碳水含量。
- **饮食记录（diet_records）**：记录某用户在某餐次食用的某食物及重量，通过外键关联用户和食物。

### 5.2 ER 图

```mermaid
erDiagram
    USERS ||--o{ DIET_RECORDS : "产生"
    FOODS ||--o{ DIET_RECORDS : "被记录"
    USERS {
        int id PK
        string username
        string email
        datetime created_at
    }
    FOODS {
        int id PK
        string name
        float calories
        float protein
        float fat
        float carbs
    }
    DIET_RECORDS {
        int id PK
        int user_id FK
        int food_id FK
        float amount
        datetime eaten_at
        string meal_type
    }
```

### 5.3 关联关系

- 一个用户可以有多条饮食记录；一条饮食记录只属于一个用户。
- 一种食物可以被多条饮食记录引用；一条饮食记录只引用一种食物。

## 6. 鉴权流程

1. 用户在登录页提交用户名和密码，后端校验通过后生成 JWT 返回给前端。
2. 前端将 token 存入 `localStorage`，后续请求由请求拦截器自动携带。
3. 后端通过 `login_required` 校验 token，解析出当前用户后再处理业务。
4. token 失效或未登录时返回 401，前端清除 token 并跳转登录页。

> 当前状态：当日统计接口已挂载登录校验；用户信息、新增记录、记录列表三个接口的鉴权装饰器待后端补齐，详见 `docs/api.md` 第 5 节。

## 7. 待补充

以下功能在开放分支中开发，合并到 `dev` 后再补充进本文档：

- 每周 / 阶段统计与图表页面
- 删除饮食记录
- 用户饮食目标设置
- 健康档案与个性化推荐
