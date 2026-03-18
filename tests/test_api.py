"""
API 测试
"""
import json
import pytest


def test_get_todos_empty(client):
    """测试获取空任务列表"""
    response = client.get('/api/todos')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data'] == []
    assert data['count'] == 0


def test_create_todo(client):
    """测试创建任务"""
    response = client.post('/api/todos',
                          data=json.dumps({'title': '测试任务'}),
                          content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert 'id' in data['data']


def test_create_todo_validation(client):
    """测试创建任务验证"""
    # 空标题
    response = client.post('/api/todos',
                          data=json.dumps({'title': ''}),
                          content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is False
    assert 'error' in data


def test_get_todo(client):
    """测试获取单个任务"""
    # 先创建任务
    response = client.post('/api/todos',
                          data=json.dumps({'title': '测试任务', 'description': '描述'}),
                          content_type='application/json')
    data = json.loads(response.data)
    todo_id = data['data']['id']

    # 获取任务
    response = client.get(f'/api/todos/{todo_id}')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['title'] == '测试任务'
    assert data['data']['description'] == '描述'


def test_get_todo_not_found(client):
    """测试获取不存在的任务"""
    response = client.get('/api/todos/999')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is False
    assert 'error' in data


def test_update_todo(client):
    """测试更新任务"""
    # 创建任务
    response = client.post('/api/todos',
                          data=json.dumps({'title': '原标题'}),
                          content_type='application/json')
    todo_id = json.loads(response.data)['data']['id']

    # 更新任务
    response = client.put(f'/api/todos/{todo_id}',
                         data=json.dumps({'title': '新标题'}),
                         content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['title'] == '新标题'


def test_delete_todo(client):
    """测试删除任务"""
    # 创建任务
    response = client.post('/api/todos',
                          data=json.dumps({'title': '待删除任务'}),
                          content_type='application/json')
    todo_id = json.loads(response.data)['data']['id']

    # 删除任务
    response = client.delete(f'/api/todos/{todo_id}')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True

    # 验证已删除
    response = client.get(f'/api/todos/{todo_id}')
    data = json.loads(response.data)
    assert data['success'] is False


def test_update_status(client):
    """测试更新任务状态"""
    # 创建任务
    response = client.post('/api/todos',
                          data=json.dumps({'title': '测试任务', 'status': 'pending'}),
                          content_type='application/json')
    todo_id = json.loads(response.data)['data']['id']

    # 更新状态
    response = client.post(f'/api/todos/{todo_id}/status',
                          data=json.dumps({'status': 'completed'}),
                          content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['status'] == 'completed'


def test_filter_todos(client):
    """测试任务筛选"""
    # 创建不同状态的任务
    client.post('/api/todos',
               data=json.dumps({'title': '任务1', 'status': 'pending', 'priority': 'high'}),
               content_type='application/json')
    client.post('/api/todos',
               data=json.dumps({'title': '任务2', 'status': 'completed', 'priority': 'low'}),
               content_type='application/json')

    # 按状态筛选
    response = client.get('/api/todos?status=pending')
    data = json.loads(response.data)
    assert data['success'] is True
    assert len(data['data']) == 1
    assert data['data'][0]['title'] == '任务1'

    # 按优先级筛选
    response = client.get('/api/todos?priority=low')
    data = json.loads(response.data)
    assert len(data['data']) == 1
    assert data['data'][0]['title'] == '任务2'


def test_search_todos(client):
    """测试任务搜索"""
    client.post('/api/todos',
               data=json.dumps({'title': '购买牛奶', 'description': '去超市'}),
               content_type='application/json')
    client.post('/api/todos',
               data=json.dumps({'title': '写作业', 'description': '数学作业'}),
               content_type='application/json')

    response = client.get('/api/todos?search=牛奶')
    data = json.loads(response.data)
    assert data['success'] is True
    assert len(data['data']) == 1
    assert data['data'][0]['title'] == '购买牛奶'


def test_get_stats(client):
    """测试统计接口"""
    # 创建任务
    client.post('/api/todos',
               data=json.dumps({'title': '任务1', 'status': 'pending', 'priority': 'high'}),
               content_type='application/json')
    client.post('/api/todos',
               data=json.dumps({'title': '任务2', 'status': 'completed', 'priority': 'medium'}),
               content_type='application/json')

    response = client.get('/api/stats')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['total'] == 2
    assert data['data']['status']['pending'] == 1
    assert data['data']['status']['completed'] == 1


def test_complete_todo(client):
    """测试完成任务快捷接口"""
    # 创建任务
    response = client.post('/api/todos',
                          data=json.dumps({'title': '测试任务'}),
                          content_type='application/json')
    todo_id = json.loads(response.data)['data']['id']

    # 完成任务
    response = client.post(f'/api/todos/{todo_id}/complete')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['status'] == 'completed'


def test_create_todo_with_start_date(client):
    """测试创建任务时设置开始日期"""
    response = client.post('/api/todos',
                          data=json.dumps({
                              'title': '测试任务',
                              'start_date': '2024-03-01T09:00',
                              'due_date': '2024-03-10T18:00'
                          }),
                          content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True

    # 验证任务包含开始日期
    todo_id = data['data']['id']
    response = client.get(f'/api/todos/{todo_id}')
    data = json.loads(response.data)
    assert data['data']['start_date'] == '2024-03-01T09:00'


def test_create_todo_start_date_after_due_date(client):
    """测试开始日期晚于截止日期的验证"""
    response = client.post('/api/todos',
                          data=json.dumps({
                              'title': '测试任务',
                              'start_date': '2024-03-10T09:00',
                              'due_date': '2024-03-01T18:00'
                          }),
                          content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is False
    assert '开始日期' in data['error']


def test_update_todo_start_date(client):
    """测试更新任务的开始日期"""
    # 创建任务
    response = client.post('/api/todos',
                          data=json.dumps({'title': '测试任务'}),
                          content_type='application/json')
    todo_id = json.loads(response.data)['data']['id']

    # 更新开始日期
    response = client.put(f'/api/todos/{todo_id}',
                         data=json.dumps({'start_date': '2024-04-01T09:00'}),
                         content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['start_date'] == '2024-04-01T09:00'
