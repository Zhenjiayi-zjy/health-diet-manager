# -*- coding: utf-8 -*-
"""后端纯函数单元测试：参数校验、热量计算、日期区间。"""
from datetime import datetime

import pytest

from app.routes import to_float, sum_calories, day_range
from app.models import Food


def make_food(name, calories):
    food = Food(name=name, calories=calories)
    return food


class TestToFloat:
    def test_valid_number(self):
        assert to_float('100', 'amount') == 100.0

    def test_empty_raises(self):
        with pytest.raises(Exception, match='不能为空'):
            to_float('', 'amount')

    def test_none_raises(self):
        with pytest.raises(Exception, match='不能为空'):
            to_float(None, 'amount')

    def test_non_number_raises(self):
        with pytest.raises(Exception, match='格式错误'):
            to_float('abc', 'amount')

    def test_zero_raises(self):
        with pytest.raises(Exception, match='大于 0'):
            to_float('0', 'amount')

    def test_negative_raises(self):
        with pytest.raises(Exception, match='大于 0'):
            to_float('-10', 'amount')

    def test_over_max_raises(self):
        with pytest.raises(Exception, match='不能超过'):
            to_float('7000', 'daily_goal', maximum=6000)


class TestSumCalories:
    def test_single_record(self):
        food = make_food('米饭', 116)
        record = type('R', (), {'amount': 100})()
        total = sum_calories([(record, food)])
        assert total == 116.0

    def test_multiple_records(self):
        rice = make_food('米饭', 116)
        egg = make_food('鸡蛋', 144)
        r1 = type('R', (), {'amount': 100})()
        r2 = type('R', (), {'amount': 50})()
        total = sum_calories([(r1, rice), (r2, egg)])
        assert total == round(116.0 + 72.0, 1)


class TestDayRange:
    def test_range_ends_next_day(self):
        start, end = day_range(datetime(2026, 12, 27).date())
        assert start == datetime(2026, 12, 27, 0, 0, 0)
        assert end == datetime(2026, 12, 28, 0, 0, 0)
