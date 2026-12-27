# -*- coding: utf-8 -*-
"""后端接口集成测试：注册登录、鉴权、饮食记录、目标、档案与推荐。"""
from datetime import date

from app.models import Food, DietRecord
from tests.conftest import register, login, auth_header


def _food_id(client, name='米饭'):
    food = Food.query.filter_by(name=name).first()
    return food.id


class TestAuth:
    def test_register_success(self, client):
        resp = register(client, 'alice')
        assert resp.status_code == 200
        body = resp.get_json()
        assert body['code'] == 200
        assert body['data']['username'] == 'alice'

    def test_duplicate_register_rejected(self, client):
        register(client, 'bob')
        resp = register(client, 'bob')
        body = resp.get_json()
        assert body['code'] != 200
        assert '已存在' in body['message']

    def test_short_password_rejected(self, client):
        resp = register(client, 'carol', password='12345')
        body = resp.get_json()
        assert body['code'] != 200
        assert '6 位' in body['message']

    def test_login_success(self, client):
        register(client, 'david')
        resp = login(client, 'david')
        body = resp.get_json()
        assert body['code'] == 200
        assert body['data']['token']

    def test_wrong_password_rejected(self, client):
        register(client, 'erin')
        resp = login(client, 'erin', 'wrong1')
        body = resp.get_json()
        assert body['code'] != 200
        assert '错误' in body['message']

    def test_unauthenticated_rejected(self, client):
        resp = client.get('/api/user/info')
        body = resp.get_json()
        assert body['code'] == 401


class TestDietRecord:
    def test_add_record_success(self, client, app):
        register(client, 'frank')
        token = login(client, 'frank').get_json()['data']['token']
        with app.app_context():
            food_id = _food_id(client)
        resp = client.post('/api/diet/add', headers=auth_header(token),
                           json={'foodId': food_id, 'amount': 100, 'meal_type': '午餐'})
        body = resp.get_json()
        assert body['code'] == 200
        assert body['data']['calorie'] == 116.0

    def test_add_without_food_rejected(self, client, app):
        register(client, 'grace')
        token = login(client, 'grace').get_json()['data']['token']
        resp = client.post('/api/diet/add', headers=auth_header(token), json={'amount': 100})
        assert resp.get_json()['code'] != 200

    def test_add_amount_zero_rejected(self, client, app):
        register(client, 'henry')
        token = login(client, 'henry').get_json()['data']['token']
        with app.app_context():
            food_id = _food_id(client)
        resp = client.post('/api/diet/add', headers=auth_header(token),
                           json={'foodId': food_id, 'amount': 0})
        body = resp.get_json()
        assert body['code'] != 200
        assert '大于 0' in body['message']

    def test_list_date_filter(self, client, app):
        register(client, 'iris')
        token = login(client, 'iris').get_json()['data']['token']
        with app.app_context():
            food_id = _food_id(client)
        client.post('/api/diet/add', headers=auth_header(token),
                    json={'foodId': food_id, 'amount': 100, 'date': '2020-01-01'})
        today = date.today().strftime('%Y-%m-%d')
        all_resp = client.get('/api/diet/list', headers=auth_header(token))
        today_resp = client.get(f'/api/diet/list?date={today}', headers=auth_header(token))
        history_resp = client.get('/api/diet/list?date=2020-01-01', headers=auth_header(token))
        assert len(all_resp.get_json()['data']) == 1
        assert len(today_resp.get_json()['data']) == 0
        assert len(history_resp.get_json()['data']) == 1

    def test_delete_own_record(self, client, app):
        register(client, 'judy')
        token = login(client, 'judy').get_json()['data']['token']
        with app.app_context():
            food_id = _food_id(client)
        add = client.post('/api/diet/add', headers=auth_header(token),
                          json={'foodId': food_id, 'amount': 100}).get_json()
        record_id = add['data']['id']
        resp = client.delete(f'/api/diet/{record_id}', headers=auth_header(token))
        assert resp.get_json()['code'] == 200

    def test_delete_nonexistent_rejected(self, client):
        register(client, 'kevin')
        token = login(client, 'kevin').get_json()['data']['token']
        resp = client.delete('/api/diet/999999', headers=auth_header(token))
        body = resp.get_json()
        assert body['code'] == 404
        assert '不存在' in body['message']

    def test_delete_other_record_rejected(self, client, app):
        register(client, 'luna')
        token_a = login(client, 'luna').get_json()['data']['token']
        register(client, 'mike')
        token_b = login(client, 'mike').get_json()['data']['token']
        with app.app_context():
            food_id = _food_id(client)
        add = client.post('/api/diet/add', headers=auth_header(token_a),
                          json={'foodId': food_id, 'amount': 100}).get_json()
        record_id = add['data']['id']
        resp = client.delete(f'/api/diet/{record_id}', headers=auth_header(token_b))
        assert resp.get_json()['code'] == 404


class TestGoal:
    def test_set_and_get_goal(self, client):
        register(client, 'nancy')
        token = login(client, 'nancy').get_json()['data']['token']
        client.put('/api/user/goal', headers=auth_header(token), json={'daily_goal': 1800})
        resp = client.get('/api/user/goal', headers=auth_header(token))
        assert resp.get_json()['data']['daily_goal'] == 1800

    def test_default_goal(self, client):
        register(client, 'olivia')
        token = login(client, 'olivia').get_json()['data']['token']
        resp = client.get('/api/user/goal', headers=auth_header(token))
        assert resp.get_json()['data']['daily_goal'] == 2000

    def test_goal_over_max_rejected(self, client):
        register(client, 'peter')
        token = login(client, 'peter').get_json()['data']['token']
        resp = client.put('/api/user/goal', headers=auth_header(token), json={'daily_goal': 7000})
        body = resp.get_json()
        assert body['code'] != 200
        assert '6000' in body['message']


class TestProfileAndRecommend:
    def test_profile_fields(self, client):
        register(client, 'queen', email='q@t.com')
        token = login(client, 'queen').get_json()['data']['token']
        resp = client.get('/api/user/profile', headers=auth_header(token))
        body = resp.get_json()['data']
        for key in ('username', 'email', 'dailyGoal', 'todayCalorie', 'weekTotalCalorie',
                    'avgDailyCalorie', 'calorieGap'):
            assert key in body

    def test_recommend_list(self, client):
        register(client, 'ray')
        token = login(client, 'ray').get_json()['data']['token']
        resp = client.get('/api/food/recommend', headers=auth_header(token))
        body = resp.get_json()['data']
        for key in ('todayCalorie', 'dailyGoal', 'calorieGap', 'tip', 'recommendList'):
            assert key in body
        if body['recommendList']:
            item = body['recommendList'][0]
            for key in ('id', 'foodName', 'calorie', 'suggestAmount'):
                assert key in item
