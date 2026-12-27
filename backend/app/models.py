from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    email = db.Column(db.String(120), unique=True)
    daily_goal = db.Column(db.Float, default=2000)  # 每日热量目标，默认2000千卡
    created_at = db.Column(db.DateTime, default=datetime.now)

    diet_records = db.relationship('DietRecord', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        # 前端健康档案页需要每日目标，必须随用户信息一起返回，
        # 否则前端只能拿到兜底值（1800/2000），修改目标后也不回显。
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "daily_goal": self.daily_goal,
            "dailyGoal": self.daily_goal,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S")
        }


class Food(db.Model):
    __tablename__ = 'foods'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    calories = db.Column(db.Float, nullable=False)   # 每100g热量(千卡)
    protein = db.Column(db.Float, default=0)          # 蛋白质(g/100g)
    fat = db.Column(db.Float, default=0)              # 脂肪(g/100g)
    carbs = db.Column(db.Float, default=0)            # 碳水(g/100g)
    # 微量元素/膳食纤维：课程项目用常见食物估算值，允许为空（按 0 处理）
    fiber = db.Column(db.Float, default=0)            # 膳食纤维(g/100g)
    vitamin_c = db.Column(db.Float, default=0)        # 维生素C(mg/100g)
    calcium = db.Column(db.Float, default=0)          # 钙(mg/100g)
    iron = db.Column(db.Float, default=0)             # 铁(mg/100g)
    category = db.Column(db.String(30), default='其他')  # 主食/蔬菜/水果/肉蛋奶等
    is_custom = db.Column(db.Boolean, default=False)  # 用户手动新增
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "calories": self.calories,
            "protein": self.protein,
            "fat": self.fat,
            "carbs": self.carbs,
            "fiber": self.fiber or 0,
            "vitaminC": self.vitamin_c or 0,
            "calcium": self.calcium or 0,
            "iron": self.iron or 0,
            "category": self.category or '其他',
            "isCustom": bool(self.is_custom)
        }


class DietRecord(db.Model):
    __tablename__ = 'diet_records'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    food_id = db.Column(db.Integer, db.ForeignKey('foods.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)       # 食用重量(g)
    eaten_at = db.Column(db.DateTime, default=datetime.now)
    meal_type = db.Column(db.String(20), default='午餐')  # 早餐/午餐/晚餐/加餐

    food = db.relationship('Food')

    def to_dict(self):
        food = self.food
        return {
            "id": self.id,
            "user_id": self.user_id,
            "foodId": self.food_id,
            # 扁平字段：前端列表/统计直接绑这几个键，避免再去嵌套里取
            "foodName": food.name if food else "",
            "calorie": round(food.calories * self.amount / 100, 1) if food else 0.0,
            "amount": self.amount,
            "mealType": self.meal_type,
            "eatenAt": self.eaten_at.strftime("%Y-%m-%d %H:%M:%S"),
            # 兼容旧字段（snake_case + 嵌套 food 对象）
            "food": food.to_dict() if food else None,
            "eaten_at": self.eaten_at.strftime("%Y-%m-%d %H:%M:%S"),
            "meal_type": self.meal_type
        }
