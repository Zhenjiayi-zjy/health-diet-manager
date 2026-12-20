# -*- coding: utf-8 -*-
"""
健康饮食管理系统 - 后端路由

统一约定（与前端评审意见对齐）：
1. 所有接口一律用 utils.APIResponse 返回 {"code", "message", "data"}，不再裸写 jsonify；
2. 参数/业务校验失败时抛 APIException，由 app/__init__.py 的全局异常处理器统一转 JSON；
3. 时间统一使用服务器本地时间（datetime.now()），日期比较统一转成 datetime 边界，
   避免 DateTime 字段直接和 date 对象比较导致当天记录被漏掉；
4. 每日热量目标统一从用户表 daily_goal 读取，未设置时才用常量兜底。
"""
from datetime import datetime, timedelta

from flask import Blueprint, request

from app import db
from app.models import User, Food, DietRecord
from app.utils import APIResponse, APIException, generate_token, login_required

main_bp = Blueprint('main', __name__)

# 用户未设置每日目标时的兜底值（与 models.User.daily_goal 默认值保持一致）
DEFAULT_DAILY_GOAL = 2000.0

# 允许的餐次
VALID_MEALS = ("早餐", "午餐", "晚餐", "加餐")

# 支持的日期格式，按优先级依次尝试
DATE_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d")


# ==================== 内部工具函数 ====================

def get_current_user(user_id):
    """按 token 里的 user_id 取用户，不存在则抛 404"""
    user = User.query.get(user_id)
    if not user:
        raise APIException("用户不存在", 404)
    return user


def get_daily_goal(user):
    """取用户每日目标热量，未设置时兜底"""
    return float(user.daily_goal) if user.daily_goal else DEFAULT_DAILY_GOAL


def day_range(day):
    """把一个 date 转成 [当天 00:00:00, 次日 00:00:00) 的 datetime 区间"""
    start = datetime.combine(day, datetime.min.time())
    return start, start + timedelta(days=1)


def parse_eaten_at(date_str):
    """
    解析前端传来的用餐时间：
    - 不传：取当前时间；
    - 传 "yyyy-MM-dd HH:mm:ss" / "yyyy-MM-dd HH:mm"：原样使用；
    - 只传 "yyyy-MM-dd"：当天取当前时刻（避免多条记录时间都是 00:00:00），
      历史日期统一记为该日 12:00:00，保证同一餐次还能按时间排序。
    """
    if not date_str:
        return datetime.now().replace(microsecond=0)

    text = str(date_str).strip().replace("T", " ")
    parsed = None
    for fmt in DATE_FORMATS:
        try:
            parsed = datetime.strptime(text, fmt)
            break
        except ValueError:
            continue

    if parsed is None:
        raise APIException("日期格式错误，应为 yyyy-MM-dd 或 yyyy-MM-dd HH:mm:ss")

    now = datetime.now().replace(microsecond=0)
    if len(text) <= 10:  # 前端只给了日期
        if parsed.date() == now.date():
            return now
        return parsed.replace(hour=12, minute=0, second=0)
    return parsed


def to_float(value, field_name, minimum=0.0, maximum=None):
    """把请求参数安全地转成 float，并做区间校验"""
    if value is None or str(value).strip() == "":
        raise APIException(f"{field_name} 不能为空")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise APIException(f"{field_name} 格式错误，必须为数字")
    if number <= minimum:
        raise APIException(f"{field_name} 必须大于 {minimum:g}")
    if maximum is not None and number > maximum:
        raise APIException(f"{field_name} 不能超过 {maximum:g}")
    return number


def sum_calories(record_food_pairs):
    """累计 (记录, 食物) 列表的热量总和：每 100g 热量 × 克数 ÷ 100"""
    total = 0.0
    for record, food in record_food_pairs:
        total += food.calories * record.amount / 100
    return round(total, 1)


# ==================== 基础接口 ====================

@main_bp.route('/api/health', methods=['GET'])
def health():
    return APIResponse.success(message="后端服务正常运行中")


@main_bp.route('/api/register', methods=['POST'])
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''

    if not username or not password:
        raise APIException("用户名和密码不能为空")
    if len(password) < 6:
        raise APIException("密码长度不能少于 6 位")

    if User.query.filter_by(username=username).first():
        raise APIException("用户名已存在")

    email = (data.get('email') or '').strip() or None
    if email and User.query.filter_by(email=email).first():
        # 提前拦截，否则 email 有唯一约束，提交时会抛 IntegrityError 变成 500
        raise APIException("邮箱已被注册")

    user = User(username=username, email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return APIResponse.success(data=user.to_dict(), message="注册成功")


@main_bp.route('/api/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''

    if not username or not password:
        raise APIException("用户名和密码不能为空")

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        raise APIException("用户名或密码错误")

    token = generate_token(user.id)
    return APIResponse.success(
        data={"token": token, "user": user.to_dict()},
        message="登录成功"
    )


@main_bp.route('/api/user/info', methods=['GET'])
@login_required
def user_info(user_id):
    user = get_current_user(user_id)
    return APIResponse.success(data=user.to_dict())


# ==================== 饮食记录 ====================

@main_bp.route('/api/diet/add', methods=['POST'])
@login_required
def add_diet(user_id):
    """新增一条饮食记录（全项目仅此一处实现，旧版本已删除）"""
    data = request.get_json(silent=True)
    if not data:
        raise APIException("请求体必须为 JSON")

    # 1. foodId：必须是数字，且食物必须存在
    raw_food_id = data.get("foodId")
    try:
        food_id = int(raw_food_id)
    except (TypeError, ValueError):
        raise APIException("foodId 必须为数字ID")

    food = Food.query.get(food_id)
    if not food:
        raise APIException("食物不存在", 404)

    # 2. amount：克数，必须为大于 0 的数字
    amount = to_float(data.get("amount"), "amount", minimum=0, maximum=5000)

    # 3. 用餐时间：前端传就解析，不传取当前时间
    eaten_at = parse_eaten_at(data.get("date"))

    # 4. 餐次：兼容 meal_type / mealType 两种写法，非法值回退为午餐，避免脏数据
    raw_meal = data.get("meal_type")
    if raw_meal is None:
        raw_meal = data.get("mealType")
    meal_type = str(raw_meal).strip() if raw_meal else ""
    if meal_type not in VALID_MEALS:
        meal_type = "午餐"

    try:
        record = DietRecord(
            user_id=user_id,
            food_id=food_id,
            amount=amount,
            eaten_at=eaten_at,
            meal_type=meal_type
        )
        db.session.add(record)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print("添加 diet 记录异常：", repr(e))
        raise APIException("保存失败，请稍后重试", 500)

    return APIResponse.success(
        data={
            "id": record.id,
            "foodName": food.name,
            "amount": record.amount,
            "calorie": round(food.calories * record.amount / 100, 1),
            "eatenAt": record.eaten_at.strftime("%Y-%m-%d %H:%M:%S"),
            "mealType": record.meal_type
        },
        message="饮食记录添加成功"
    )


@main_bp.route('/api/diet/list', methods=['GET'])
@login_required
def diet_list(user_id):
    """
    饮食记录列表。
    支持 ?date=yyyy-MM-dd 只查某天（前端记录页按天查看），不传则返回全部记录。
    返回项已由 DietRecord.to_dict() 拍平成 foodName/calorie/amount/mealType/eatenAt。
    """
    query = DietRecord.query.filter_by(user_id=user_id)

    date_str = (request.args.get('date') or '').strip()
    if date_str:
        try:
            day = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            raise APIException("日期格式错误，应为 yyyy-MM-dd")
        start_time, end_time = day_range(day)
        query = query.filter(
            DietRecord.eaten_at >= start_time,
            DietRecord.eaten_at < end_time
        )

    records = query.order_by(DietRecord.eaten_at.desc()).all()
    return APIResponse.success(data=[r.to_dict() for r in records])


@main_bp.route('/api/diet/<int:record_id>', methods=['DELETE'])
@login_required
def delete_diet(user_id, record_id):
    record = DietRecord.query.filter_by(id=record_id, user_id=user_id).first()
    if not record:
        raise APIException('记录不存在', 404)

    try:
        db.session.delete(record)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print("删除 diet 记录异常：", repr(e))
        raise APIException("删除失败，请稍后重试", 500)

    return APIResponse.success(message='删除成功')


# ==================== 食物 ====================

@main_bp.route('/api/food/search', methods=['GET'])
@login_required
def search_food(user_id):
    keyword = (request.args.get('keyword') or '').strip()

    query = Food.query
    if keyword:
        query = query.filter(Food.name.like(f'%{keyword}%'))

    foods = query.order_by(Food.id.asc()).all()
    return APIResponse.success(data=[f.to_dict() for f in foods])


@main_bp.route('/api/food/<int:food_id>', methods=['GET'])
@login_required
def food_detail(user_id, food_id):
    food = Food.query.get(food_id)
    if not food:
        raise APIException("食物不存在", 404)
    return APIResponse.success(data=food.to_dict())


# ==================== 统计 ====================

@main_bp.route('/api/diet/daily-summary', methods=['GET'])
@login_required
def daily_summary(user_id):
    """当日热量与三大营养素汇总"""
    support_date = request.args.get('date')
    if support_date:
        try:
            day = datetime.strptime(support_date.strip(), "%Y-%m-%d").date()
        except ValueError:
            raise APIException("日期格式错误，应为 yyyy-MM-dd")
    else:
        day = datetime.now().date()

    start_time, end_time = day_range(day)

    pairs = (db.session.query(DietRecord, Food)
             .join(Food, DietRecord.food_id == Food.id)
             .filter(
                 DietRecord.user_id == user_id,
                 DietRecord.eaten_at >= start_time,
                 DietRecord.eaten_at < end_time
             ).all())

    total_calories = total_protein = total_fat = total_carbs = 0.0
    for record, food in pairs:
        ratio = record.amount / 100
        total_calories += food.calories * ratio
        total_protein += (food.protein or 0) * ratio
        total_fat += (food.fat or 0) * ratio
        total_carbs += (food.carbs or 0) * ratio

    user = get_current_user(user_id)
    target = get_daily_goal(user)

    return APIResponse.success(data={
        "date": day.strftime("%Y-%m-%d"),
        "total_calories": round(total_calories, 1),
        "total_protein": round(total_protein, 1),
        "total_fat": round(total_fat, 1),
        "total_carbs": round(total_carbs, 1),
        "record_count": len(pairs),
        "target_calorie": round(target, 1),
        "calorie_gap": round(target - total_calories, 1)
    }, message="统计成功")


@main_bp.route('/api/diet/stat', methods=['GET'])
@login_required
def diet_stat(user_id):
    """指定日期的热量明细（前端计算器/统计页使用）"""
    date_str = (request.args.get('date') or '').strip()
    if not date_str:
        raise APIException("缺少 date 参数")

    try:
        query_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise APIException("日期格式错误，应为 yyyy-MM-dd")

    user = get_current_user(user_id)
    start_time, end_time = day_range(query_date)

    pairs = (db.session.query(DietRecord, Food)
             .join(Food, DietRecord.food_id == Food.id)
             .filter(
                 DietRecord.user_id == user_id,
                 DietRecord.eaten_at >= start_time,
                 DietRecord.eaten_at < end_time
             ).order_by(DietRecord.eaten_at.asc()).all())

    record_list = []
    total_calorie = 0.0
    meal_summary = {meal: 0.0 for meal in VALID_MEALS}

    for record, food in pairs:
        item_calorie = round(food.calories * record.amount / 100, 1)
        total_calorie += item_calorie
        if record.meal_type in meal_summary:
            meal_summary[record.meal_type] += item_calorie

        record_list.append({
            "id": record.id,
            "foodName": food.name,
            "calorie": item_calorie,
            "amount": record.amount,
            "mealType": record.meal_type,
            "eatenAt": record.eaten_at.strftime("%Y-%m-%d %H:%M:%S")
        })

    # 目标热量：优先读用户表 daily_goal，不再硬编码
    target_calorie = round(get_daily_goal(user), 1)

    return APIResponse.success(data={
        "date": query_date.strftime("%Y-%m-%d"),
        "totalCalorie": round(total_calorie, 1),
        "targetCalorie": target_calorie,
        "calorieGap": round(target_calorie - total_calorie, 1),
        "mealSummary": {k: round(v, 1) for k, v in meal_summary.items()},
        "list": record_list
    }, message="统计成功")


@main_bp.route('/api/diet/weekly-summary', methods=['GET'])
@login_required
def weekly_summary(user_id):
    """近 7 天（含今天）每日热量，日期连续、无记录补 0"""
    today = datetime.now().date()
    start_day = today - timedelta(days=6)

    # 关键修复：DateTime 字段必须和 datetime 边界比较，
    # 不能直接和 date 比较，否则 SQLite 里 "2026-12-17 12:00:00" >= "2026-12-17" 的
    # 字符串比较结果不可靠，容易漏掉当天的记录
    start_time = datetime.combine(start_day, datetime.min.time())
    end_time = datetime.combine(today, datetime.min.time()) + timedelta(days=1)

    pairs = (db.session.query(DietRecord, Food)
             .join(Food, DietRecord.food_id == Food.id)
             .filter(
                 DietRecord.user_id == user_id,
                 DietRecord.eaten_at >= start_time,
                 DietRecord.eaten_at < end_time
             ).all())

    daily_data = {}
    for i in range(7):
        daily_data[(start_day + timedelta(days=i)).strftime('%Y-%m-%d')] = 0.0

    for record, food in pairs:
        key = record.eaten_at.strftime('%Y-%m-%d')
        daily_data[key] = daily_data.get(key, 0.0) + food.calories * record.amount / 100

    user = get_current_user(user_id)
    target = round(get_daily_goal(user), 1)

    return APIResponse.success(data=[
        {
            "date": day,
            # calorie 与 calories 同时返回：前端折线图读 calorie，旧代码读 calories
            "calorie": round(value, 1),
            "calories": round(value, 1),
            "target": target,
            "reached": value <= target
        }
        for day, value in sorted(daily_data.items())
    ], message="统计成功")


# ==================== 用户目标与健康档案 ====================

@main_bp.route('/api/user/goal', methods=['PUT'])
@login_required
def update_goal(user_id):
    data = request.get_json(silent=True) or {}
    # 兼容前端三种写法：daily_goal（规范）/ dailyGoal / dailygoal（历史遗留）
    raw_goal = data.get('daily_goal')
    if raw_goal is None:
        raw_goal = data.get('dailyGoal')
    if raw_goal is None:
        raw_goal = data.get('dailygoal')
    goal = to_float(raw_goal, "daily_goal", minimum=0, maximum=6000)

    user = get_current_user(user_id)
    user.daily_goal = goal
    db.session.commit()
    return APIResponse.success(data={"daily_goal": goal}, message='目标设置成功')


@main_bp.route('/api/user/goal', methods=['GET'])
@login_required
def get_goal(user_id):
    user = get_current_user(user_id)
    return APIResponse.success(data={"daily_goal": get_daily_goal(user)})


@main_bp.route('/api/user/profile', methods=['GET'])
@login_required
def user_profile(user_id):
    """健康档案：今日摄入、近 7 天合计与日均、热量缺口"""
    user = get_current_user(user_id)

    today = datetime.now().date()
    today_start, today_end = day_range(today)
    week_start = datetime.combine(today - timedelta(days=6), datetime.min.time())

    today_pairs = (db.session.query(DietRecord, Food)
                   .join(Food, DietRecord.food_id == Food.id)
                   .filter(
                       DietRecord.user_id == user_id,
                       DietRecord.eaten_at >= today_start,
                       DietRecord.eaten_at < today_end
                   ).all())

    week_pairs = (db.session.query(DietRecord, Food)
                  .join(Food, DietRecord.food_id == Food.id)
                  .filter(
                      DietRecord.user_id == user_id,
                      DietRecord.eaten_at >= week_start,
                      DietRecord.eaten_at < today_end
                  ).all())

    today_calorie = sum_calories(today_pairs)
    week_total = sum_calories(week_pairs)
    target = round(get_daily_goal(user), 1)

    return APIResponse.success(data={
        "username": user.username,
        "email": user.email,
        "dailyGoal": target,
        "todayCalorie": today_calorie,
        "weekTotalCalorie": week_total,
        "avgDailyCalorie": round(week_total / 7, 1),
        "calorieGap": round(target - today_calorie, 1)
    }, message="获取成功")


# ==================== 个性化推荐 ====================

@main_bp.route('/api/food/recommend', methods=['GET'])
@login_required
def food_recommend(user_id):
    """按今日热量缺口分级推荐食物，建议克数限制在 50~300g"""
    user = get_current_user(user_id)
    target = get_daily_goal(user)

    today = datetime.now().date()
    today_start, today_end = day_range(today)

    today_pairs = (db.session.query(DietRecord, Food)
                   .join(Food, DietRecord.food_id == Food.id)
                   .filter(
                       DietRecord.user_id == user_id,
                       DietRecord.eaten_at >= today_start,
                       DietRecord.eaten_at < today_end
                   ).all())

    today_calorie = sum_calories(today_pairs)
    calorie_gap = round(target - today_calorie, 1)

    all_foods = Food.query.all()

    # 分级推荐规则：缺口越充足，可选范围越宽
    if calorie_gap >= 500:
        candidates = [f for f in all_foods if 80 <= f.calories <= 200]
        tip = "今日热量缺口充足，可正常搭配饮食"
    elif calorie_gap >= 200:
        candidates = [f for f in all_foods if 30 <= f.calories < 100]
        tip = "剩余热量适中，推荐低卡饱腹食物"
    else:
        candidates = [f for f in all_foods if f.calories < 60]
        tip = "今日热量已接近或超出目标，建议选择低卡食物"

    recommend_data = []
    for food in candidates[:6]:
        suggest_amount = 0
        if calorie_gap > 0 and food.calories > 0:
            per_meal_gap = min(calorie_gap, 600)
            suggest_amount = int(per_meal_gap / food.calories * 100)
            suggest_amount = max(50, min(suggest_amount, 300))

        recommend_data.append({
            "id": food.id,
            "foodName": food.name,
            "calorie": food.calories,
            "suggestAmount": suggest_amount
        })

    return APIResponse.success(data={
        "todayCalorie": today_calorie,
        "dailyGoal": round(target, 1),
        "calorieGap": calorie_gap,
        "tip": tip,
        "recommendList": recommend_data
    }, message="推荐成功")
