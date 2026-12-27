# 前后端联调修复说明（feature/12-fullstack-integration）

> 背景：前端在 `D:\A软件工程\小组\...`、后端在 `D:\projects-class\...` 两个仓库各自开发，
> 接口地址、字段名、返回层级、Mock 开关全部对不上，联调必崩。
> 本次把**最新前端并入后端仓库的 `frontend/`**，从此只有一套工程，并逐条对齐接口契约。

---

## 一、怎么跑（本机）

### 方式 A：当网页应用用（推荐，双击即开）

双击仓库根目录的 **`start-web.bat`**：

1. 第一次会自动 `npm run build` 构建前端（约 1 分钟，只做一次）；
2. 自动找 Python（优先 `%USERPROFILE%\anaconda3\python.exe`，其次 PATH）；
3. 在最小化的“健康饮食管理系统-服务”窗口里跑 Flask，并自动打开浏览器；
4. 地址 **http://127.0.0.1:5000** —— 页面和接口同一端口，**不需要再开 5173**。

停止：关掉“健康饮食管理系统-服务”那个窗口。
改过前端代码后：先双击 `rebuild-frontend.bat`，再重开服务。

> 同局域网的同学或手机访问：把 `127.0.0.1` 换成本机 IP（服务已监听 `0.0.0.0`，
> 首次可能弹 Windows 防火墙，选“允许”）。

### 方式 B：开发模式（要改代码、要热更新时）

```powershell
# 1. 后端（必须用 anaconda 的 python，系统 python 里没有 flask）
cd D:\projects-class\health-diet-manager\backend
C:\Users\17951\anaconda3\python.exe run.py

# 2. 前端（另开一个终端）
cd D:\projects-class\health-diet-manager\frontend
npm install        # 首次或 node_modules 缺失时
npm run dev        # 打开 http://localhost:5173
```

`run.py` 支持环境变量：`HDM_DEBUG=0` 关闭调试与热重载、`HDM_PORT` 改端口、
`HDM_HOST` 改监听地址（默认 `0.0.0.0`）。

食物库为空时先初始化（幂等，可重复执行）：

```powershell
cd D:\projects-class\health-diet-manager\backend
C:\Users\17951\anaconda3\python.exe seed_foods.py
```

---

## 二、接口契约（唯一标准，双方都不许私自改）

所有接口统一返回 HTTP 200 + 信封：

```json
{ "code": 200, "message": "成功", "data": {} }
```

- `code === 200` 成功；`code === 401` 未登录/过期；其余为业务错误。
- 前端 `src/utils/request.js` 的拦截器会**自动拆掉信封**，业务代码直接拿 `data`：
  `const list = await request.get('/diet/list')`，`list` 就是数组。
  **禁止再写 `res.data.data` 这类多取一层的写法。**

| 接口 | 方法 | 关键入参 | 返回 data 关键字段 |
| --- | --- | --- | --- |
| /api/register | POST | username, password | 用户对象 |
| /api/login | POST | username, password | `{token, user}` |
| /api/user/info | GET | - | `{id, username, email, daily_goal, dailyGoal, created_at}` |
| /api/diet/add | POST | foodId, amount, meal_type, date | `{id, foodName, amount, calorie, eatenAt, mealType}` |
| /api/diet/list | GET | `?date=yyyy-MM-dd`（可选） | `[{id, foodId, foodName, calorie, amount, mealType, eatenAt, food}]` |
| /api/diet/{id} | DELETE | - | null |
| /api/food/search | GET | `?keyword=`（可选，需登录） | `[{id, name, calories, protein, fat, carbs, fiber, vitaminC, calcium, iron, category, isCustom}]` |
| /api/food/custom | POST | name, calories；可选 protein/fat/carbs/fiber/vitaminC/calcium/iron | 新增或复用同名自定义食物 |
| /api/diet/daily-summary | GET | `?date=`（可选） | `{total_calories, target_calorie, calorie_gap, total_protein, total_fat, total_carbs, total_fiber, total_vitamin_c, total_calcium, total_iron, record_count}` |
| /api/diet/nutrition | GET | `?date=`（可选） | `{totals, goals, items, lowCount, tomorrowAdvice, recommendList, disclaimer}` |
| /api/user/username | PUT | username, password | `{id, username}`；改用户名需验证当前密码 |
| /api/user/password | PUT | oldPassword, newPassword（兼容 snake_case） | null；改密码需验证旧密码 |
| /api/diet/stat | GET | `?date=`（必填） | `{totalCalorie, targetCalorie, calorieGap, mealSummary, list}` |
| /api/diet/weekly-summary | GET | - | `[{date, calorie, calories, target, reached}]`（7 天连续） |
| /api/user/goal | GET / PUT | PUT: `daily_goal` | `{daily_goal}` |
| /api/user/profile | GET | - | 健康档案汇总 |
| /api/food/recommend | GET | - | `{tip, todayCalorie, dailyGoal, calorieGap, recommendList}` |

字段风格：**扁平用 camelCase（foodName/mealType/eatenAt），用户目标用 snake_case（daily_goal）**。
`/api/user/goal` 同时兼容 `dailyGoal`、`dailygoal` 两种历史写法，不会再 400。

---

## 三、这次修掉的问题（逐条对应）

### 后端（`backend/app/`）

1. **`models.User.to_dict()` 补 `daily_goal` / `dailyGoal`** —— 原来只返回 id/username/email，
   前端健康档案读不到目标，永远显示兜底 1800。
2. **`DietRecord.to_dict()` 拍平字段** —— 补 `foodName / calorie / amount / mealType / eatenAt`，
   同时保留嵌套 `food` 与 snake_case 字段，新旧代码都能取到值。
3. **`GET /api/diet/list` 支持 `?date=` 过滤** —— 原来忽略日期参数，前端按天查看永远是全部记录。
4. **`/api/diet/weekly-summary` 增加 `calorie` 键** —— 前端折线图读的是单数 `calorie`，
   后端原来只给 `calories`，导致趋势图恒为 0。
5. **`/api/diet/add` 餐次兼容 `mealType`** —— 前端 camelCase 也能正常写入，不再一律落到“午餐”。
6. **`/api/user/goal` 兼容三种目标字段名**，并保留 0~6000 的区间校验。
7. **注册接口提前校验邮箱重复** —— 避免直接撞唯一约束抛 IntegrityError 变成 500。
8. **`app/__init__.py` 增加 CORS 与 OPTIONS 预检**（手写响应头，不引入 flask-cors，
   换成用 IP 直连后端 / 手机测试也不会被浏览器拦），并让 JSON 中文不被转义。
9. 删除了 `feature/10-extend-api` 上**重复定义两次的 `add_diet`**（同一函数名注册两次会导致
   蓝图注册异常 + 一半接口返回裸 `jsonify{msg}` 而不是统一信封）。

### 前端（`frontend/src/`）

10. **`vite.config.js` 代理不再硬编码 `10.162.215.159:5000`** —— 改为读 `.env.development` 的
    `VITE_API_TARGET`，默认 `127.0.0.1:5000`。以后换电脑只改 env，不动代码。
11. **`utils/request.js` 拦截器统一解包 + 401 处理**：
    - 成功返回 `res.data`，业务代码不用再猜层级（`res.data.data` 那个 bug 根因）；
    - 后端未登录是 **HTTP 200 + body.code=401**，原来判 `error.response.status===401`
      永远不触发，token 过期会卡在页面；现在按 `body.code` 判断并清 token 跳登录；
    - 断网/超时提示改成“连不上后端服务，请确认 5000 端口已启动”；
    - 同一条错误 800ms 内只弹一次，不再“拦截器弹一条、页面 catch 再弹一条”。
12. **解除循环依赖** —— 原来 `request.js` 反向 import `@/router`，而 router 又静态 import 各页面，
    形成 `router → views → request → router` 循环，热更新时报
    `Cannot access 'DietRecord' before initialization`。改为 `location.hash = '#/login'`。
13. **`DietRecord.vue` 重写** —— 食物下拉走真实接口（不再有硬编码 `米饭=1/鸡蛋=2…` 的兜底假 ID，
    那会把“面条”记到错误食物上）、列表按 `foodName/amount/calorie/mealType/eatenAt` 渲染、
    新增**餐次选择**、加请求 try/catch、加“预计热量”、加当日摄入进度条。
14. **`DietStat.vue` 去掉 `USE_MOCK`** —— 原来页面显示的是假数据（按星期几返回三套菜单），
    真实接口从未被调用过；现在读 `/diet/stat`，并新增**餐次分布**与明细里的餐次列。
15. **`HealthProfile.vue` 去掉 `USE_MOCK` 并修正字段** —— `dailygoal` → 读 `daily_goal`、
    保存改发 `daily_goal`、周统计读 `calorie`，改完目标会重算达标线与达标天数。
16. **`Home.vue` 从空壳做成真实首页** —— 问候语、今日摄入/目标/差值、进度条、三大营养素、
    记录条数、`/food/recommend` 智能推荐列表。
17. **`Profile.vue` 做成真实“我的”页** —— 用户信息卡、今日摄入、健康档案/统计/记录入口、退出登录。
18. **`Login.vue` 修重复报错 + 跳转 `/home`**，token 与用户信息落到 `localStorage`。
19. **`index.html` 标题改为“健康饮食管理系统”**，`lang="zh-CN"`。

---

## 四、验证记录

- 后端接口自测（Flask test_client 全链路）：17 项全过，含未登录 401、CORS 预检、改目标、推荐。
- 经 vite 代理的真实链路（注册→登录→记两餐→按天列表→统计→周统计→改目标→推荐→伪造 token）：
  全部通过，字段无缺失。
- 前端 `npm run build` 通过（2269 模块，无报错）。
- 前端单测 `npx vitest run`：3 个文件 / 31 个用例全过。
- 浏览器实测：#/login、#/home、#/diet、#/stat、#/profile/health 均正常渲染，
  UI 内成功添加一条“米饭 150g / 午餐 / 174 kcal”，饼图与 7 天折线图都出图，控制台无报错。
- 第二轮功能：后端 Flask test_client 16 项通过（自定义食物、同名复用、营养累计、改名/改密鉴权）；
  前端 `npm run build` 通过，`npx vitest run` 3 个文件 / 31 个用例全过；
  浏览器检查首页营养建议、记录页“新食物”弹窗、“我的”页改名/改密弹窗和底部图标导航，控制台无报错。

---

## 五、还需要你们做的两件事

1. **两个仓库的关系**：前端同学那份 `D:\A软件工程\小组\health-diet-manager` 已并入
   `D:\projects-class\health-diet-manager\frontend`，以后**只在这一个仓库开发**，
   原来的前端仓库可以归档，避免再次分叉。
2. **`backend/instance/diet.db` 与 `__pycache__` 仍被 git 跟踪**，每次运行都会变脏。
   建议后续执行一次（会影响组员，需要先说好）：
   ```powershell
   git rm -r --cached backend/instance/diet.db backend/app/__pycache__
   # 然后把这两项写进 .gitignore
   ```

---

## 六、发布成网页应用（单端口托管）

### 做了什么

- `backend/app/__init__.py`：`create_app()` 里检测到 `frontend/dist` 存在时，接管静态资源——
  `/` 返回 `dist/index.html`，`/assets/*` 返回构建产物，其他非 `/api` 路径一律回落 `index.html`
  （前端是 hash 路由，刷新任意页面都不会 404），`/api/*` 的未知路径仍返回 JSON 404。
  `dist` 不存在时自动跳过，开发流程完全不受影响。
- `backend/run.py`：端口/监听地址/调试模式改为环境变量驱动（`HDM_HOST` / `HDM_PORT` / `HDM_DEBUG`）。
- `frontend/src/utils/request.js`：`baseURL` 取 `VITE_API_BASE_URL`，默认 `/api`——
  开发态由 vite 代理转发，生产态同源直连，**同一份代码两种模式都能跑**。
- `frontend/.env.production`：清掉占位符 `https://your-api.com`，改为 `/api`。
- 新增 `start-web.bat`（一键启动 + 自动开浏览器）、`rebuild-frontend.bat`（改完前端重建）。
  两个 bat 用 **GBK + CRLF** 保存，这是 cmd 在中文 Windows 下正确显示与解析的前提。

### 为什么不再用 5173

`npm run dev` 是开发服务器：带 HMR、没有压缩、跨端口需要代理，不能当“发布”用。
现在是 `npm run build` 出静态包，由 Flask 单端口一起发出去，
前后端同源，连 CORS 都用不上了，换台电脑只要 Node 构建一次即可。

### 实测结果

- `GET /` → 200，`text/html; charset=utf-8`（标题“健康饮食管理系统”正确）。
- `GET /assets/index-*.js` → 200，`application/javascript`，2.2 MB。
- `GET /some/deep/path` → 200 且回 `index.html`（SPA 回落正确）。
- `GET /api/nope` → `{"code":404,"message":"接口不存在"}`（没有把接口 404 吞成页面）。
- 浏览器在 5000 端口完成：登录 → 首页真实数据（174/1750 kcal、三大营养素）→
  食物下拉从真实接口拉取（“鸡蛋 144 kcal/100g”）→ 添加 120g 鸡蛋（172.8 kcal，总计 346.8）→
  删除回 174 kcal，**控制台零报错**。
- `start-web.bat` 全流程实测：检测构建产物 → 选中 Anaconda 的 python → 起服务 → 自动开浏览器，
  进程标题为“健康饮食管理系统-服务”，监听 `0.0.0.0:5000`。

### 想放到公网（答辩/演示用）

现在的 5000 端口只在“本机 / 同一局域网”可达。要给校外的老师看，二选一：

1. **内网穿透**（最快，10 分钟）：装 `cpolar` 或 `natapp`，`cpolar http 5000`，会得到一个
   `https://xxx.cpolar.cn` 的临时域名，关掉就失效。
2. **真部署**（推荐长期）：后端放一台有公网的 Linux（或阿里云/腾讯云学生机），
   `pip install flask flask-sqlalchemy` 后 `HDM_HOST=0.0.0.0 python run.py`，
   前面套 `nginx` 反代 5000；前端 dist 由同一 Flask 发，不用单独配静态站。

---

## 七、第二轮体验完善（自定义食物 / 账号修改 / 界面 / 营养提醒）

### 1. 用户手动补充食物

- 记录页食物下拉旁新增 **“新食物”** 按钮。
- 必须填写食物名称和每 100g 热量；蛋白质、脂肪、碳水可留空，避免用户只输入名称却产生无热量脏数据。
- 后端 `POST /api/food/custom` 会校验热量范围；同名食物直接复用，防止“米饭 / 米饭1”式重复数据。
- 自定义食物带 `isCustom=true` 标记，搜索时优先展示；当前所有登录用户共享食物库，创建者字段保留在 `creator_id`。

### 2. 修改用户名和密码

- 入口位于首页今日热量卡片下方的“修改用户名 / 修改密码”快捷链接，也可以从底部导航 **“我的”** 页面的“账号与安全”区域进入。
- 修改用户名必须输入当前密码；新用户名长度为 3~20 个字符，且不能与他人重复。
- 修改密码必须验证旧密码；新密码至少 6 位，且不能与旧密码相同。
- token 只编码用户 ID，因此改名后当前登录态仍有效；前端会同步更新本地缓存的用户信息。

### 3. 界面优化

- 新增 `frontend/src/components/AppIcon.vue` 内联 SVG 图标集，不依赖外网图标 CDN，离线演示不会出现图标裂图。
- 底部导航改为“图标 + 文字”，全局增加浅色渐变背景、卡片阴影、统一按钮和标签样式。
- 首页、记录页、“我的”页均重新整理信息层级；首页增加营养达标卡片、明日建议和食物图标。

### 4. 营养达标与次日建议

- `Food` 模型新增 `fiber`、`vitamin_c`、`calcium`、`iron`、`category`、`is_custom`、`creator_id` 字段。
- 服务启动时会对旧 SQLite 数据库执行幂等 `ALTER TABLE` 补列，不删除原有饮食记录。
- `seed_foods.py` 已为内置常见食物补充膳食纤维、维生素 C、钙、铁和分类。
- `GET /api/diet/nutrition` 返回蛋白质、膳食纤维、维生素 C、钙、铁的摄入量、目标值、百分比、状态和食物来源建议。
- 无饮食记录时，建议会按营养素分别给出常见食物来源；份量按蔬菜、水果、坚果、主食、肉蛋奶等类别给常见一份，而不是机械按缺口反推出不现实的克数。

> 说明：当前“维生素”只落地了维生素 C；营养目标是课程演示用的通用成人参考值，未按性别、体重、年龄、疾病史个性化，不能替代营养师方案。
