# -*- coding: utf-8 -*-
"""
食物库预置数据脚本（解决 Food 表为空、前端下拉框加载不出来的问题）

用法（在 backend 目录下执行）：
    python seed_foods.py

特点：
- 幂等：按食物名判断，已存在就跳过，可以重复执行；
- 只补数据，不删除任何已有记录。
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


def main():
    app = create_app()
    with app.app_context():
        created = 0
        skipped = 0
        filled = 0
        for name, calories, protein, fat, carbs in SEED_FOODS:
            exist = Food.query.filter_by(name=name).first()
            if exist:
                # 老数据营养素为 0 时回填，避免营养结构统计全为 0
                if not exist.protein and not exist.fat and not exist.carbs:
                    exist.calories = calories
                    exist.protein = protein
                    exist.fat = fat
                    exist.carbs = carbs
                    filled += 1
                else:
                    skipped += 1
                continue

            db.session.add(Food(
                name=name,
                calories=calories,
                protein=protein,
                fat=fat,
                carbs=carbs
            ))
            created += 1

        db.session.commit()
        total = Food.query.count()
        print(f"预置食物完成：新增 {created} 条，回填营养素 {filled} 条，已存在跳过 {skipped} 条，当前食物库共 {total} 条")


if __name__ == "__main__":
    main()
