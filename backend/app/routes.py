from flask import Blueprint, request, jsonify
from app import db
from app.models import User, Food, DietRecord
from app.utils import APIResponse, APIException, generate_token, login_required
from datetime import datetime, timedelta


main_bp = Blueprint('main', __name__)

# 健康检查
@main_bp.route('/api/health', methods=['GET'])
def health():
    return APIResponse.success(message="后端服务正常运行中")

# 用户注册
@main_bp.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        raise APIException("用户名和密码不能为空")

    if User.query.filter_by(username=username).first():
        raise APIException("用户名已存在")

    user = User(username=username, email=data.get('email'))
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return APIResponse.success(data=user.to_dict(), message="注册成功")

# 用户登录
@main_bp.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        raise APIException("用户名或密码错误")

    token = generate_token(user.id)
    return APIResponse.success(
        data={"token": token, "user": user.to_dict()},
        message="登录成功"
    )

# 获取当前用户信息
@main_bp.route('/api/user/info', methods=['GET'])
@login_required
def user_info(user_id):
    user = User.query.get(user_id)
    if not user:
        raise APIException("用户不存在", 404)
    return APIResponse.success(data=user.to_dict())

# 添加饮食记录
@main_bp.route('/api/diet/add', methods=['POST'])
@login_required
def add_diet(user_id):
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求无JSON数据"}), 400

    # 映射前端传来的字段
    food_id = data.get("foodId")
    amount_raw = data.get("amount")
    date_str = data.get("date")

    # 参数校验，提前拦截，避免直接抛500数据库异常
    if not food_id:
        return jsonify({"code": 400, "msg": "foodId 不能为空"}), 400
    if amount_raw is None:
        return jsonify({"code": 400, "msg": "amount 不能为空"}), 400

    try:
        amount = float(amount_raw)
        if amount <= 0:
            return jsonify({"code": 400, "msg": "分量必须大于0"}), 400
    except ValueError:
        return jsonify({"code": 400, "msg": "分量格式错误"}), 400

    # 时间处理：前端有传就用，没传自动拿当前时间
    if date_str:
        eaten_at = date_str
    else:
        eaten_at = datetime.now()

    # 写入数据库
    try:
        record = DietRecord(
            user_id=user_id,
            food_id=food_id,
            amount=amount,
            eaten_at=eaten_at,
            meal_type=data.get("meal_type", "午餐")
        )
        db.session.add(record)
        db.session.commit()
        return jsonify({"code": 200, "msg": "饮食记录添加成功"}), 200
    except Exception as e:
        db.session.rollback()
        # 控制台打印详细错误，方便你排错
        print("添加diet记录异常：", str(e))
        return jsonify({"code": 500, "msg": "保存失败"}), 500@main_bp.route('/api/diet/add', methods=['POST'])
@login_required
def add_diet(user_id):
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求无JSON数据"}), 400

    # 映射前端字段
    food_id_raw = data.get("foodId")
    amount_raw = data.get("amount")
    date_str = data.get("date")

    # 1. 处理 food_id：必须是数字
    try:
        food_id = int(food_id_raw)
    except (ValueError, TypeError):
        return jsonify({"code": 400, "msg": "foodId 必须为数字ID"}), 400

    # 校验食物是否真实存在
    food = Food.query.get(food_id)
    if not food:
        return jsonify({"code": 404, "msg": "食物不存在"}), 404

    # 2. 处理分量
    try:
        amount = float(amount_raw)
        if amount <= 0:
            return jsonify({"code": 400, "msg": "分量必须大于0"}), 400
    except (ValueError, TypeError):
        return jsonify({"code": 400, "msg": "分量格式错误"}), 400

    # 3. 处理时间：字符串转 datetime 对象
    if date_str:
        try:
            # 兼容 "2026-12-05" 纯日期格式
            eaten_at = datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            try:
                # 兼容带时分秒的格式
                eaten_at = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                return jsonify({"code": 400, "msg": "日期格式错误"}), 400
    else:
        eaten_at = datetime.now()

    # 写入数据库
    try:
        record = DietRecord(
            user_id=user_id,
            food_id=food_id,
            amount=amount,
            eaten_at=eaten_at,
            meal_type=data.get("meal_type", "午餐")
        )
        db.session.add(record)
        db.session.commit()
        return jsonify({"code": 200, "msg": "饮食记录添加成功"}), 200
    except Exception as e:
        db.session.rollback()
        print("添加diet记录异常：", str(e))
        return jsonify({"code": 500, "msg": "保存失败"}), 500

# 获取某用户的饮食记录列表
@main_bp.route('/api/diet/list', methods=['GET'])
@login_required
def diet_list(user_id):
    records = DietRecord.query.filter_by(user_id=user_id).order_by(DietRecord.eaten_at.desc()).all()
    return APIResponse.success(data=[r.to_dict() for r in records])

# 搜索食物
# 搜索食物
# 搜索食物
@main_bp.route('/api/food/search', methods=['GET'])
def search_food():
    keyword = request.args.get('keyword', '').strip()
    
    if not keyword:
        # 空关键词：返回全部食物
        foods = Food.query.all()
    else:
        # 有关键词：模糊搜索
        foods = Food.query.filter(Food.name.like(f'%{keyword}%')).all()
    
    return APIResponse.success(data=[f.to_dict() for f in foods])



# 每日热量统计
@main_bp.route('/api/diet/daily-summary', methods=['GET'])
@login_required
def daily_summary(user_id):
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow_start = today_start + timedelta(days=1)
    
    records = DietRecord.query.filter(
        DietRecord.user_id == user_id,
        DietRecord.eaten_at >= today_start,
        DietRecord.eaten_at < tomorrow_start
    ).all()

    total_calories = 0
    total_protein = 0
    total_fat = 0
    total_carbs = 0
    valid_count = 0

    for r in records:
        food = r.food
        if food:
            ratio = r.amount / 100
            total_calories += food.calories * ratio
            total_protein += food.protein * ratio
            total_fat += food.fat * ratio
            total_carbs += food.carbs * ratio
            valid_count += 1

    return APIResponse.success(data={
        "date": today_start.strftime("%Y-%m-%d"),
        "total_calories": round(total_calories, 1),
        "total_protein": round(total_protein, 1),
        "total_fat": round(total_fat, 1),
        "total_carbs": round(total_carbs, 1),
        "record_count": valid_count
    })

# ==================== 扩展功能接口 ====================

# 删除饮食记录
@main_bp.route('/api/diet/<int:record_id>', methods=['DELETE'])
@login_required
def delete_diet(user_id, record_id):
    record = DietRecord.query.filter_by(id=record_id, user_id=user_id).first()
    if not record:
        raise APIException('记录不存在', 404)
    db.session.delete(record)
    db.session.commit()
    return APIResponse.success(message='删除成功')


# 近7天统计
@main_bp.route('/api/diet/weekly-summary', methods=['GET'])
@login_required
def weekly_summary(user_id):
    from datetime import timedelta
    today = datetime.now().date()
    start_date = today - timedelta(days=6)
    
    records = DietRecord.query.filter(
        DietRecord.user_id == user_id,
        DietRecord.eaten_at >= start_date,
        DietRecord.eaten_at < today + timedelta(days=1)
    ).all()
    
    # 按天分组
    daily_data = {}
    for i in range(7):
        day = start_date + timedelta(days=i)
        daily_data[str(day)] = 0
    
    for r in records:
        food = r.food
        if food:
            day_str = r.eaten_at.strftime('%Y-%m-%d')
            daily_data[day_str] = daily_data.get(day_str, 0) + food.calories * (r.amount / 100)
    
    result = [{"date": k, "calories": round(v, 1)} for k, v in sorted(daily_data.items())]
    return APIResponse.success(data=result)


# 设置每日目标
@main_bp.route('/api/user/goal', methods=['PUT'])
@login_required
def update_goal(user_id):
    data = request.get_json()
    goal = data.get('daily_goal')
    if not goal or goal <= 0:
        raise APIException('请输入有效的热量目标', 400)
    
    user = User.query.get(user_id)
    user.daily_goal = goal
    db.session.commit()
    return APIResponse.success(message='目标设置成功')


# 获取每日目标
@main_bp.route('/api/user/goal', methods=['GET'])
@login_required
def get_goal(user_id):
    user = User.query.get(user_id)
    return APIResponse.success(data={"daily_goal": user.daily_goal})




# 当日饮食统计接口
@main_bp.route('/api/diet/stat', methods=['GET'])
@login_required
def diet_stat(user_id):
    # 1. 获取并校验日期参数
    date_str = request.args.get('date')
    if not date_str:
        return jsonify({"code": 400, "msg": "缺少date参数"}), 400

    try:
        query_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"code": 400, "msg": "日期格式错误，应为yyyy-MM-dd"}), 400

    try:
        # 2. 计算当天时间范围，查询该用户当天的所有记录（关联食物表）
        start_time = datetime.combine(query_date, datetime.min.time())
        end_time = start_time + timedelta(days=1)

        records = db.session.query(DietRecord, Food)\
            .join(Food, DietRecord.food_id == Food.id)\
            .filter(
                DietRecord.user_id == user_id,
                DietRecord.eaten_at >= start_time,
                DietRecord.eaten_at < end_time
            ).all()

        # 3. 组装返回数据，计算总热量
        total_calorie = 0
        record_list = []

        for record, food in records:
            # 热量计算：食物每100g热量 × 食用克数 ÷ 100
            # 如果你们 calories 是每份热量、amount 是份数，去掉 /100 即可
            item_calorie = round(food.calories * record.amount / 100, 1)
            total_calorie += item_calorie

            record_list.append({
                "foodName": food.name,
                "calorie": item_calorie,
                "amount": record.amount
            })

        # 目标热量暂时写死，后续可从用户表读取
        target_calorie = 1800

        # ========== 重点修改这里！直接返回，不再套code、data外层 ==========
        return jsonify({
            "totalCalorie": round(total_calorie, 1),
            "targetCalorie": target_calorie,
            "list": record_list
        }), 200

    except Exception as e:
        print("饮食统计接口异常:", str(e))
        return jsonify({"code": 500, "msg": "查询失败"}), 500

# 健康档案查询接口
@main_bp.route('/api/user/profile', methods=['GET'])
@login_required
def user_profile(user_id):
    try:
        # 校验用户是否存在
        user = User.query.get(user_id)
        if not user:
            return jsonify({"code": 404, "msg": "用户不存在"}), 404

        # 计算时间范围
        today = datetime.now().date()
        today_start = datetime.combine(today, datetime.min.time())
        today_end = today_start + timedelta(days=1)
        week_start = datetime.combine(today - timedelta(days=6), datetime.min.time())
        week_end = today_end

        # 查询今日饮食记录
        today_records = db.session.query(DietRecord, Food)\
            .join(Food, DietRecord.food_id == Food.id)\
            .filter(
                DietRecord.user_id == user_id,
                DietRecord.eaten_at >= today_start,
                DietRecord.eaten_at < today_end
            ).all()

        # 查询近7天饮食记录
        week_records = db.session.query(DietRecord, Food)\
            .join(Food, DietRecord.food_id == Food.id)\
            .filter(
                DietRecord.user_id == user_id,
                DietRecord.eaten_at >= week_start,
                DietRecord.eaten_at < week_end
            ).all()

        # 计算今日总热量
        today_calorie = 0
        for record, food in today_records:
            today_calorie += food.calories * record.amount / 100

        # 计算近7天总热量、日均热量
        week_total = 0
        for record, food in week_records:
            week_total += food.calories * record.amount / 100
        avg_daily = round(week_total / 7, 1)

        # 组装返回数据
        profile_data = {
            "username": user.username,
            "email": user.email,
            "dailyGoal": user.daily_goal,
            "todayCalorie": round(today_calorie, 1),
            "weekTotalCalorie": round(week_total, 1),
            "avgDailyCalorie": avg_daily,
            "calorieGap": round(user.daily_goal - today_calorie, 1)
        }

        return jsonify({
            "code": 200,
            "data": profile_data,
            "msg": "获取成功"
        }), 200

    except Exception as e:
        print("健康档案接口异常:", str(e))
        return jsonify({"code": 500, "msg": "查询失败"}), 500

# 个性化食物推荐接口（基础规则版）
@main_bp.route('/api/food/recommend', methods=['GET'])
@login_required
def food_recommend(user_id):
    try:
        # 校验用户
        user = User.query.get(user_id)
        if not user:
            return jsonify({"code": 404, "msg": "用户不存在"}), 404

        # 计算今日已摄入热量
        today = datetime.now().date()
        today_start = datetime.combine(today, datetime.min.time())
        today_end = today_start + timedelta(days=1)

        today_records = db.session.query(DietRecord, Food)\
            .join(Food, DietRecord.food_id == Food.id)\
            .filter(
                DietRecord.user_id == user_id,
                DietRecord.eaten_at >= today_start,
                DietRecord.eaten_at < today_end
            ).all()

        today_calorie = 0
        for record, food in today_records:
            today_calorie += food.calories * record.amount / 100

        calorie_gap = user.daily_goal - today_calorie
        all_foods = Food.query.all()

        # 分级推荐规则
        if calorie_gap >= 500:
            recommend_list = [f for f in all_foods if 80 <= f.calories <= 200]
            tip = "今日热量缺口充足，可正常搭配饮食"
        elif 200 <= calorie_gap < 500:
            recommend_list = [f for f in all_foods if 30 <= f.calories < 100]
            tip = "剩余热量适中，推荐低卡饱腹食物"
        else:
            recommend_list = [f for f in all_foods if f.calories < 60]
            tip = "今日热量已接近/超出目标，建议选择低卡食物"

        # 组装推荐结果，最多返回6条
        recommend_data = []
        for food in recommend_list[:6]:
            suggest_amount = 0
            if calorie_gap > 0 and food.calories > 0:
                # 按单餐最多补 600 大卡估算，并把克数限制在 50-300g 的合理区间
                per_meal_gap = min(calorie_gap, 600)
                suggest_amount = int(per_meal_gap / food.calories * 100)
                suggest_amount = max(50, min(suggest_amount, 300))

            recommend_data.append({
                "id": food.id,
                "foodName": food.name,
                "calorie": food.calories,
                "suggestAmount": suggest_amount
            })

        return jsonify({
            "code": 200,
            "data": {
                "todayCalorie": round(today_calorie, 1),
                "dailyGoal": user.daily_goal,
                "calorieGap": round(calorie_gap, 1),
                "tip": tip,
                "recommendList": recommend_data
            },
            "msg": "推荐成功"
        }), 200

    except Exception as e:
        print("食物推荐接口异常:", str(e))
        return jsonify({"code": 500, "msg": "推荐失败"}), 500
