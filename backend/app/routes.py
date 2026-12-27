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


def day_pairs(user_id, day):
    """取某用户某天的 (DietRecord, Food) 联表记录，按用餐时间升序。"""
    start_time, end_time = day_range(day)
    return (db.session.query(DietRecord, Food)
            .join(Food, DietRecord.food_id == Food.id)
            .filter(
                DietRecord.user_id == user_id,
                DietRecord.eaten_at >= start_time,
                DietRecord.eaten_at < end_time
            )
            .order_by(DietRecord.eaten_at.asc())
            .all())


def accumulate_nutrition(record_food_pairs):
    """累计热量、三大营养素及膳食纤维/维生素C/钙/铁。"""
    totals = {
        "calories": 0.0,
        "protein": 0.0,
        "fat": 0.0,
        "carbs": 0.0,
        "fiber": 0.0,
        "vitaminC": 0.0,
        "calcium": 0.0,
        "iron": 0.0
    }
    for record, food in record_food_pairs:
        ratio = record.amount / 100
        totals["calories"] += (food.calories or 0) * ratio
        totals["protein"] += (food.protein or 0) * ratio
        totals["fat"] += (food.fat or 0) * ratio
        totals["carbs"] += (food.carbs or 0) * ratio
        totals["fiber"] += (getattr(food, "fiber", 0) or 0) * ratio
        totals["vitaminC"] += (getattr(food, "vitamin_c", 0) or 0) * ratio
        totals["calcium"] += (getattr(food, "calcium", 0) or 0) * ratio
        totals["iron"] += (getattr(food, "iron", 0) or 0) * ratio
    return {key: round(value, 1) for key, value in totals.items()}


# 营养目标采用常见成人轻体力活动参考值；蛋白质/脂肪/碳水按热量比例估算。
# 这是课程项目的大众参考，不替代医生或注册营养师的个体化方案。
def nutrition_goals(calorie_target):
    target = float(calorie_target or DEFAULT_DAILY_GOAL)
    return {
        "protein": round(max(45.0, target * 0.15 / 4), 1),
        "fat": round(target * 0.25 / 9, 1),
        "carbs": round(target * 0.60 / 4, 1),
        "fiber": 25.0,
        "vitaminC": 100.0,
        "calcium": 800.0,
        "iron": 15.0
    }


NUTRIENT_META = {
    "protein": {"label": "蛋白质", "unit": "g", "source_attr": "protein", "food_tip": "鸡蛋、鸡胸肉、牛肉、豆腐、牛奶"},
    "fiber": {"label": "膳食纤维", "unit": "g", "source_attr": "fiber", "food_tip": "燕麦、西兰花、苹果、红薯、全麦面包"},
    "vitaminC": {"label": "维生素C", "unit": "mg", "source_attr": "vitamin_c", "food_tip": "西兰花、番茄、黄瓜、苹果"},
    "calcium": {"label": "钙", "unit": "mg", "source_attr": "calcium", "food_tip": "牛奶、无糖酸奶、豆腐、西兰花"},
    "iron": {"label": "铁", "unit": "mg", "source_attr": "iron", "food_tip": "瘦牛肉、猪里脊、燕麦、鸡蛋"}
}


def nutrient_status(percent):
    if percent < 80:
        return "low"
    if percent <= 120:
        return "good"
    return "high"


def recommend_sources_for_nutrient(attr, limit=3):
    """按每 100g 营养素含量从食物库中找来源，自定义食物也会参与。"""
    column = getattr(Food, attr, None)
    if column is None:
        return []
    foods = (Food.query.filter(column > 0)
             .order_by(column.desc(), Food.id.asc())
             .limit(limit)
             .all())
    return [f.to_dict() for f in foods]


def build_nutrition_report(user, day, pairs):
    """生成首页营养达标卡片和次日建议。"""
    totals = accumulate_nutrition(pairs)
    target_calorie = get_daily_goal(user)
    goals = nutrition_goals(target_calorie)

    # 首页重点提醒 5 项；脂肪/碳水仍返回，供后续扩展使用。
    focus_keys = ("protein", "fiber", "vitaminC", "calcium", "iron")
    items = []
    low_keys = []
    for key in focus_keys:
        value = totals.get(key, 0.0)
        goal = goals[key]
        percent = round(value / goal * 100) if goal else 0
        status = nutrient_status(percent)
        if status == "low":
            low_keys.append(key)
        items.append({
            "key": key,
            "label": NUTRIENT_META[key]["label"],
            "unit": NUTRIENT_META[key]["unit"],
            "value": value,
            "goal": goal,
            "percent": min(percent, 999),
            "status": status,
            "tip": NUTRIENT_META[key]["food_tip"]
        })

    tomorrow_advice = []
    recommended_foods = []
    if not pairs:
        tomorrow_advice.append("今天还没有饮食记录。明天建议三餐规律，主食、优质蛋白和蔬菜搭配着吃。")

    if pairs and not low_keys:
        tomorrow_advice.append("今天重点营养素覆盖较均衡，明天可继续保持多样化饮食，不必暴饮暴食。")
    elif low_keys:
        # 无记录日所有指标都会偏低，只展开前 3 项，避免一次性给同学太多条建议。
        advice_keys = low_keys[:3] if not pairs else low_keys
        for key in advice_keys:
            meta = NUTRIENT_META[key]
            sources = recommend_sources_for_nutrient(meta["source_attr"])
            if sources:
                top = sources[0]
                # 不按“缺口 ÷ 密度”硬算克数：那会给出 200 多克干燕麦这类不现实建议。
                # 按食物类别给常见一份的份量，重点是告诉同学明天可以吃什么。
                category = top.get("category") or "其他"
                if category == "蔬菜":
                    suggest_amount = 200
                elif category == "水果":
                    suggest_amount = 200
                elif category == "坚果":
                    suggest_amount = 30
                elif category == "主食":
                    suggest_amount = 100
                elif category == "肉蛋奶":
                    suggest_amount = 150
                else:
                    suggest_amount = 150
                food_names = "、".join(f["name"] for f in sources[:3])
                tomorrow_advice.append(
                    f"{meta['label']}偏少，明天可安排 {food_names}，例如约 {suggest_amount}g {top['name']}。"
                )
                for food in sources[:2]:
                    recommended_foods.append({
                        "id": food["id"],
                        "foodName": food["name"],
                        "calorie": food["calories"],
                        "suggestAmount": suggest_amount,
                        "reason": f"补充{meta['label']}"
                    })
            else:
                tomorrow_advice.append(f"{meta['label']}偏少，明天可适当选择：{meta['food_tip']}。")

    # 去重推荐食物（同一种食物可能同时补充多个营养素）
    deduped = {}
    for item in recommended_foods:
        deduped.setdefault(item["id"], item)
    recommended_foods = list(deduped.values())[:6]

    if totals["calories"] > target_calorie * 1.1:
        tomorrow_advice.append("今日总热量已明显超出目标，明天可减少油炸、含糖饮料和额外加餐，优先选择高纤维蔬菜。")

    return {
        "date": day.strftime("%Y-%m-%d"),
        "totals": totals,
        "goals": goals,
        "items": items,
        "lowCount": len(low_keys),
        "tomorrowAdvice": tomorrow_advice,
        "recommendList": recommended_foods,
        "disclaimer": "营养目标为通用估算，仅供课程演示和日常参考。"
    }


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


@main_bp.route('/api/user/username', methods=['PUT'])
@login_required
def update_username(user_id):
    """修改用户名：需要再次输入密码确认，避免登录态被借用后直接改名。"""
    data = request.get_json(silent=True) or {}
    new_username = (data.get('username') or data.get('newUsername') or '').strip()
    password = data.get('password') or ''

    if not new_username:
        raise APIException("新用户名不能为空")
    if not (3 <= len(new_username) <= 20):
        raise APIException("用户名长度需为 3-20 个字符")
    if not password:
        raise APIException("请输入当前密码以确认修改")

    user = get_current_user(user_id)
    if not user.check_password(password):
        raise APIException("当前密码不正确")

    if new_username == user.username:
        return APIResponse.success(data=user.to_dict(), message="用户名未变化")

    if User.query.filter(User.username == new_username, User.id != user.id).first():
        raise APIException("该用户名已被使用")

    old_username = user.username
    user.username = new_username
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print("修改用户名异常：", repr(e))
        raise APIException("修改失败，请稍后重试", 500)

    return APIResponse.success(
        data=user.to_dict(),
        message=f"用户名已由 {old_username} 修改为 {new_username}"
    )


@main_bp.route('/api/user/password', methods=['PUT'])
@login_required
def update_password(user_id):
    """修改密码：校验旧密码，新密码至少 6 位。"""
    data = request.get_json(silent=True) or {}
    old_password = data.get('oldPassword') or data.get('old_password') or ''
    new_password = data.get('newPassword') or data.get('new_password') or ''

    if not old_password or not new_password:
        raise APIException("旧密码和新密码不能为空")
    if len(new_password) < 6:
        raise APIException("新密码长度不能少于 6 位")
    if old_password == new_password:
        raise APIException("新密码不能与旧密码相同")

    user = get_current_user(user_id)
    if not user.check_password(old_password):
        raise APIException("旧密码不正确")

    user.set_password(new_password)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print("修改密码异常：", repr(e))
        raise APIException("修改失败，请稍后重试", 500)

    # token 中只存 user_id，改密码后当前 token 仍有效；其他设备如需失效可后续加 token 版本号。
    return APIResponse.success(message="密码修改成功")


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

    foods = query.order_by(Food.is_custom.asc(), Food.id.asc()).all()
    return APIResponse.success(data=[f.to_dict() for f in foods])


@main_bp.route('/api/food/custom', methods=['POST'])
@login_required
def create_custom_food(user_id):
    """用户在记录页手动新增食物；食物库全局共享，创建者记录在 creator_id。"""
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    if not name:
        raise APIException("食物名称不能为空")
    if len(name) > 100:
        raise APIException("食物名称不能超过 100 个字符")

    # 允许热量为 0（如水、无糖饮品），因此不能直接用要求 >0 的 to_float。
    raw_calories = data.get('calories')
    calories = 0.0
    if raw_calories is not None and str(raw_calories).strip() != "":
        try:
            calories = float(raw_calories)
        except (TypeError, ValueError):
            raise APIException("热量格式错误，必须为数字")
        if calories < 0 or calories > 900:
            raise APIException("每 100g 热量应在 0~900 kcal 之间")
    else:
        raise APIException("请填写每 100g 的热量")

    optional_number_fields = {
        "protein": ("蛋白质", 500),
        "fat": ("脂肪", 500),
        "carbs": ("碳水", 500),
        "fiber": ("膳食纤维", 100),
        "vitaminC": ("维生素C", 5000),
        "calcium": ("钙", 5000),
        "iron": ("铁", 200)
    }
    values = {}
    for field, (label, maximum) in optional_number_fields.items():
        raw = data.get(field)
        if raw is None or str(raw).strip() == "":
            values[field] = 0.0
        else:
            try:
                value = float(raw)
            except (TypeError, ValueError):
                raise APIException(f"{label}格式错误，必须为数字")
            if value < 0 or value > maximum:
                raise APIException(f"{label}应在 0~{maximum:g} 之间")
            values[field] = value

    # 同名食物直接复用，避免同学们反复创建“米饭”“米饭1”。
    existing = Food.query.filter(Food.name == name).first()
    if existing:
        return APIResponse.success(
            data=existing.to_dict(),
            message="食物库中已有同名食物，已直接选中"
        )

    category = (data.get('category') or '自定义').strip()[:30] or '自定义'
    food = Food(
        name=name,
        calories=calories,
        protein=values["protein"],
        fat=values["fat"],
        carbs=values["carbs"],
        fiber=values["fiber"],
        vitamin_c=values["vitaminC"],
        calcium=values["calcium"],
        iron=values["iron"],
        category=category,
        is_custom=True,
        creator_id=user_id
    )
    try:
        db.session.add(food)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print("新增自定义食物异常：", repr(e))
        raise APIException("新增食物失败，请稍后重试", 500)

    return APIResponse.success(data=food.to_dict(), message="已加入食物库")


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
    pairs = day_pairs(user_id, day)
    totals = accumulate_nutrition(pairs)

    user = get_current_user(user_id)
    target = get_daily_goal(user)

    return APIResponse.success(data={
        "date": day.strftime("%Y-%m-%d"),
        "total_calories": totals["calories"],
        "total_protein": totals["protein"],
        "total_fat": totals["fat"],
        "total_carbs": totals["carbs"],
        "total_fiber": totals["fiber"],
        "total_vitamin_c": totals["vitaminC"],
        "total_calcium": totals["calcium"],
        "total_iron": totals["iron"],
        "record_count": len(pairs),
        "target_calorie": round(target, 1),
        "calorie_gap": round(target - totals["calories"], 1)
    }, message="统计成功")


@main_bp.route('/api/diet/nutrition', methods=['GET'])
@login_required
def diet_nutrition(user_id):
    """首页营养达标提醒与次日建议。"""
    date_str = (request.args.get('date') or '').strip()
    if date_str:
        try:
            day = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            raise APIException("日期格式错误，应为 yyyy-MM-dd")
    else:
        day = datetime.now().date()

    user = get_current_user(user_id)
    pairs = day_pairs(user_id, day)
    report = build_nutrition_report(user, day, pairs)
    return APIResponse.success(data=report, message="营养分析成功")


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
