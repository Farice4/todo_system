"""
业务逻辑服务层
"""
import os
import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from .models import Todo, TodoRepository

# 上传目录
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


class TodoService:
    """待办事项业务逻辑服务"""

    @staticmethod
    def get_todos(filters: Optional[Dict] = None) -> Dict:
        """获取任务列表"""
        filters = filters or {}

        todos = TodoRepository.get_all(
            status=filters.get('status'),
            priority=filters.get('priority'),
            category=filters.get('category'),
            search=filters.get('search'),
            limit=filters.get('limit', 100),
            offset=filters.get('offset', 0)
        )

        return {
            'success': True,
            'data': todos,
            'count': len(todos)
        }

    @staticmethod
    def get_todo(todo_id: int) -> Dict:
        """获取单个任务"""
        todo = TodoRepository.get_by_id(todo_id)

        if not todo:
            return {'success': False, 'error': '任务不存在'}

        return {'success': True, 'data': todo}

    @staticmethod
    def create_todo(data: Dict) -> Dict:
        """创建任务"""
        todo = Todo(
            title=data.get('title', '').strip(),
            description=data.get('description', '').strip() if data.get('description') else None,
            status=data.get('status', 'pending'),
            priority=data.get('priority', 'medium'),
            category=data.get('category') if data.get('category') else None,
            start_date=data.get('start_date') if data.get('start_date') else None,
            due_date=data.get('due_date') if data.get('due_date') else None
        )

        # 验证数据
        valid, error = todo.validate()
        if not valid:
            return {'success': False, 'error': error}

        todo_id = TodoRepository.create(todo)

        return {
            'success': True,
            'data': {'id': todo_id},
            'message': '任务创建成功'
        }

    @staticmethod
    def update_todo(todo_id: int, data: Dict) -> Dict:
        """更新任务"""
        # 检查任务是否存在
        existing = TodoRepository.get_by_id(todo_id)
        if not existing:
            return {'success': False, 'error': '任务不存在'}

        # 验证状态
        if 'status' in data and data['status'] not in Todo.VALID_STATUSES:
            return {'success': False, 'error': f'无效的状态: {data["status"]}'}

        # 验证优先级
        if 'priority' in data and data['priority'] not in Todo.VALID_PRIORITIES:
            return {'success': False, 'error': f'无效的优先级: {data["priority"]}'}

        # 清理数据
        update_data = {}
        for key, value in data.items():
            if value is not None:
                if isinstance(value, str):
                    value = value.strip()
                update_data[key] = value

        success = TodoRepository.update(todo_id, update_data)

        if success:
            return {
                'success': True,
                'data': TodoRepository.get_by_id(todo_id),
                'message': '任务更新成功'
            }
        return {'success': False, 'error': '更新失败'}

    @staticmethod
    def delete_todo(todo_id: int) -> Dict:
        """删除任务"""
        success = TodoRepository.delete(todo_id)

        if success:
            return {'success': True, 'message': '任务删除成功'}
        return {'success': False, 'error': '任务不存在'}

    @staticmethod
    def update_status(todo_id: int, status: str) -> Dict:
        """更新任务状态"""
        if status not in Todo.VALID_STATUSES:
            return {'success': False, 'error': f'无效的状态: {status}'}

        success = TodoRepository.update_status(todo_id, status)

        if success:
            return {
                'success': True,
                'data': TodoRepository.get_by_id(todo_id),
                'message': '状态更新成功'
            }
        return {'success': False, 'error': '任务不存在'}

    @staticmethod
    def get_stats() -> Dict:
        """获取统计数据"""
        stats = TodoRepository.get_stats()
        return {'success': True, 'data': stats}


class ExcelService:
    """Excel 导入导出服务"""

    # 中文表头映射
    COLUMN_MAP = {
        'id': 'ID',
        'title': '任务标题',
        'description': '任务描述',
        'status': '状态',
        'priority': '优先级',
        'category': '分类',
        'start_date': '开始日期',
        'due_date': '截止日期',
        'created_at': '创建时间',
        'updated_at': '更新时间'
    }

    STATUS_MAP = {
        'pending': '待办',
        'in_progress': '进行中',
        'completed': '已完成'
    }

    PRIORITY_MAP = {
        'low': '低',
        'medium': '中',
        'high': '高'
    }

    STATUS_REVERSE = {v: k for k, v in STATUS_MAP.items()}
    PRIORITY_REVERSE = {v: k for k, v in PRIORITY_MAP.items()}

    @classmethod
    def export_to_excel(cls) -> Tuple[Optional[str], Optional[str]]:
        """导出任务到 Excel"""
        try:
            todos = TodoRepository.get_all_for_export()

            if not todos:
                return None, '没有可导出的任务'

            # 转换数据为中文
            for todo in todos:
                todo['status'] = cls.STATUS_MAP.get(todo['status'], todo['status'])
                todo['priority'] = cls.PRIORITY_MAP.get(todo['priority'], todo['priority'])

            # 创建 DataFrame
            df = pd.DataFrame(todos)

            # 重命名列
            df = df.rename(columns=cls.COLUMN_MAP)

            # 生成文件名
            filename = f'todos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
            filepath = os.path.join(UPLOAD_FOLDER, filename)

            # 写入 Excel
            df.to_excel(filepath, index=False, engine='openpyxl')

            return filepath, None

        except Exception as e:
            return None, str(e)

    @classmethod
    def import_from_excel(cls, filepath: str) -> Tuple[int, Optional[str]]:
        """从 Excel 导入任务"""
        try:
            # 读取 Excel
            df = pd.read_excel(filepath, engine='openpyxl')

            if df.empty:
                return 0, '文件为空'

            # 中文列名反向映射
            reverse_map = {v: k for k, v in cls.COLUMN_MAP.items()}

            # 转换列名
            df = df.rename(columns=reverse_map)

            # 转换为字典列表
            todos = df.to_dict('records')

            # 转换状态和价值为英文
            valid_todos = []
            for todo in todos:
                # 跳过没有标题的行
                if not todo.get('title'):
                    continue

                # 转换状态
                status = todo.get('status', '')
                if status in cls.STATUS_REVERSE:
                    todo['status'] = cls.STATUS_REVERSE[status]
                elif status not in Todo.VALID_STATUSES:
                    todo['status'] = 'pending'

                # 转换优先级
                priority = todo.get('priority', '')
                if priority in cls.PRIORITY_REVERSE:
                    todo['priority'] = cls.PRIORITY_REVERSE[priority]
                elif priority not in Todo.VALID_PRIORITIES:
                    todo['priority'] = 'medium'

                # 清理 None 值
                todo = {k: v for k, v in todo.items() if v is not None and not (isinstance(v, float) and math.isnan(v))}

                valid_todos.append(todo)

            # 批量创建
            count = TodoRepository.bulk_create(valid_todos)

            return count, None

        except Exception as e:
            return 0, str(e)


import math  # 用于处理 NaN 检查
