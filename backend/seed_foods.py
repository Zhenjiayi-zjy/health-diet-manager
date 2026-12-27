# -*- coding: utf-8 -*-
"""
食物库预置数据脚本（解决 Food 表为空、前端下拉框加载不出来的问题）

用法（在 backend 目录下执行）：
    python seed_foods.py

特点：
- 幂等：按食物名判断，已存在就跳过，可以重复执行；
- 只补数据，不删除任何已有记录；
- 为常见食物补充膳食纤维、维生素C、钙、铁等估算值，用于首页营养提醒。
  数值来自常见食物成分表的每 100g 近似值，课程演示用，不作为医疗营养处方。
"""
from app import create_app, db
from app.models import Food

# 名称, 每100g热量(kcal), 蛋白质(g), 脂肪(g), 碳水(g)
SEED_FOODS = [
    ("米饭", 116, 2.6, 0.3, 25.9),
    ("白粥", 46, 1.1, 0.2, 9.9),
    ("馒头", 223, 7.0, 1.1, 47.0),
    ("全麦面包", 246, 8.5, 3.3, 45.6),
    ("鸡蛋", 144, 13.3, 8.8, 2.8),
    ("鸡胸肉", 133, 24.6, 1.9, 0.6),
    ("牛肉(瘦)", 106, 20.2, 2.3, 1.2),
    ("猪里脊", 155, 20.2, 7.9, 0.7),
    ("三文鱼", 139, 17.2, 7.8, 0.0),
    ("豆腐", 82, 8.1, 3.7, 4.2),
    ("牛奶", 54, 3.0, 3.2, 3.4),
    ("无糖酸奶", 57, 3.2, 3.0, 4.0),
    ("西兰花", 33, 4.1, 0.6, 4.3),
    ("番茄", 15, 0.9, 0.2, 3.3),
    ("黄瓜", 15, 0.8, 0.2, 2.9),
    ("生菜", 13, 1.3, 0.3, 1.3),
    ("苹果", 53, 0.2, 0.2, 13.5),
    ("香蕉", 93, 1.4, 0.2, 22.0),
    ("燕麦片", 338, 10.1, 0.2, 77.4),
    ("红薯", 102, 1.1, 0.2, 24.7),
    ("坚果混合", 594, 15.0, 52.0, 20.0),
    ("可乐", 43, 0.1, 0.0, 10.6),
]

# 名称 -> (膳食纤维g, 维生素C mg, 钙mg, 铁mg, 分类)
NUTRITION_EXTRA = {
    "米饭": (0.3, 0, 10, 0.2, "主食"),
    "白粥": (0.1, 0, 7, 0.1, "主食"),
    "馒头": (1.3, 0, 38, 1.8, "主食"),
    "全麦面包": (6.0, 0, 75, 2.5, "主食"),
    "鸡蛋": (0.0, 0, 56, 2.0, "肉蛋奶"),
    "鸡胸肉": (0.0, 0, 15, 1.0, "肉蛋奶"),
    "牛肉(瘦)": (0.0, 0, 9, 2.6, "肉蛋奶"),
    "猪里脊": (0.0, 0, 6, 1.5, "肉蛋奶"),
    "三文鱼": (0.0, 0, 9, 0.5, "肉蛋奶"),
    "豆腐": (0.4, 0, 138, 1.5, "肉蛋奶"),
    "牛奶": (0.0, 1, 104, 0.3, "肉蛋奶"),
    "无糖酸奶": (0.0, 1, 118, 0.1, "肉蛋奶"),
    "西兰花": (2.6, 51, 47, 0.7, "蔬菜"),
    "番茄": (0.5, 14, 10, 0.3, "蔬菜"),
    "黄瓜": (0.5, 3, 16, 0.5, "蔬菜"),
    "生菜": (0.7, 9, 36, 0.9, "蔬菜"),
    "苹果": (1.2, 4, 6, 0.1, "水果"),
    "香蕉": (2.6, 9, 5, 0.3, "水果"),
    "燕麦片": (10.6, 0, 54, 4.7, "主食"),
    "红薯": (3.0, 2.4, 23, 0.5, "主食"),
    "坚果混合": (8.0, 0, 70, 3.0, "坚果"),
    "可乐": (0.0, 0, 3, 0.1, "饮料"),
}


def main():
    app = create_app()
    with app.app_context():
        created = 0
        skipped = 0
        filled = 0
        for name, calories, protein, fat, carbs in SEED_FOODS:
            extra = NUTRITION_EXTRA.get(name, (0, 0, 0, 0, "其他"))
            fiber, vitamin_c, calcium, iron, category = extra

            exist = Food.query.filter_by(name=name).first()
            if exist:
                changed = False
                # 老数据基础营养素为 0 时回填，避免营养结构统计全为 0
                if not exist.protein and not exist.fat and not exist.carbs:
                    exist.calories = calories
                    exist.protein = protein
                    exist.fat = fat
                    exist.carbs = carbs
                    changed = True

                # 新增字段只在旧库默认空值时补齐，不覆盖用户后续手动维护的值
                if not getattr(exist, "category", None) or exist.category == "其他":
                    if category != "其他":
                        exist.category = category
                        changed = True
                if not exist.fiber and fiber:
                    exist.fiber = fiber
                    changed = True
                if not exist.vitamin_c and vitamin_c:
                    exist.vitamin_c = vitamin_c
                    changed = True
                if not exist.calcium and calcium:
                    exist.calcium = calcium
                    changed = True
                if not exist.iron and iron:
                    exist.iron = iron
                    changed = True

                if changed:
                    filled += 1
                else:
                    skipped += 1
                continue

            db.session.add(Food(
                name=name,
                calories=calories,
                protein=protein,
                fat=fat,
                carbs=carbs,
                fiber=fiber,
                vitamin_c=vitamin_c,
                calcium=calcium,
                iron=iron,
                category=category,
                is_custom=False
            ))
            created += 1

        db.session.commit()
        total = Food.query.count()
        print(f"预置食物完成：新增 {created} 条，回填/补充 {filled} 条，已存在跳过 {skipped} 条，当前食物库共 {total} 条")


if __name__ == "__main__":
    main()
