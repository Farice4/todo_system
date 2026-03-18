"""
模型测试
"""
import pytest
from app.models import Todo, TodoRepository


def test_todo_validation():
    """测试任务验证"""
    # 有效任务
    todo = Todo(title='测试任务')
    valid, error = todo.validate()
    assert valid is True
    assert error == ''

    # 空标题
    todo = Todo(title='')
    valid, error = todo.validate()
    assert valid is False
    assert '标题' in error

    # 空白标题
    todo = Todo(title='   ')
    valid, error = todo.validate()
    assert valid is False

    # 无效状态
    todo = Todo(title='测试', status='invalid')
    valid, error = todo.validate()
    assert valid is False

    # 无效优先级
    todo = Todo(title='测试', priority='invalid')
    valid, error = todo.validate()
    assert valid is False


def test_todo_to_dict():
    """测试转换为字典"""
    todo = Todo(
        id=1,
        title='测试任务',
        description='描述',
        status='pending',
        priority='high'
    )

    data = todo.to_dict()
    assert data['id'] == 1
    assert data['title'] == '测试任务'
    assert data['description'] == '描述'
    assert data['status'] == 'pending'
    assert data['priority'] == 'high'


def test_todo_valid_statuses():
    """测试有效状态"""
    assert 'pending' in Todo.VALID_STATUSES
    assert 'in_progress' in Todo.VALID_STATUSES
    assert 'completed' in Todo.VALID_STATUSES


def test_todo_valid_priorities():
    """测试有效优先级"""
    assert 'low' in Todo.VALID_PRIORITIES
    assert 'medium' in Todo.VALID_PRIORITIES
    assert 'high' in Todo.VALID_PRIORITIES


def test_todo_with_start_date():
    """测试包含开始日期的任务"""
    todo = Todo(title='测试任务', start_date='2024-01-01T09:00')
    data = todo.to_dict()
    assert data['start_date'] == '2024-01-01T09:00'


def test_todo_date_validation():
    """测试日期验证：开始日期不能晚于截止日期"""
    # 开始日期早于截止日期 - 有效
    todo = Todo(
        title='测试任务',
        start_date='2024-01-01T09:00',
        due_date='2024-01-10T18:00'
    )
    valid, error = todo.validate()
    assert valid is True
    assert error == ''

    # 开始日期晚于截止日期 - 无效
    todo = Todo(
        title='测试任务',
        start_date='2024-01-10T09:00',
        due_date='2024-01-01T18:00'
    )
    valid, error = todo.validate()
    assert valid is False
    assert '开始日期' in error

    # 只有开始日期 - 有效
    todo = Todo(title='测试任务', start_date='2024-01-01T09:00')
    valid, error = todo.validate()
    assert valid is True

    # 只有截止日期 - 有效
    todo = Todo(title='测试任务', due_date='2024-01-10T18:00')
    valid, error = todo.validate()
    assert valid is True
