"""
数据库模型 - 待办事项管理
"""
import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional, Any

# 数据库路径
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'todo.db')


def get_db_connection():
    """获取数据库连接"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """初始化数据库表"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'pending',
            priority TEXT DEFAULT 'medium',
            category TEXT,
            start_date DATETIME,
            due_date DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 检查并添加 start_date 列（迁移已有数据库）
    cursor.execute("PRAGMA table_info(todos)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'start_date' not in columns:
        cursor.execute('ALTER TABLE todos ADD COLUMN start_date DATETIME')

    conn.commit()
    conn.close()


class Todo:
    """待办事项模型"""

    VALID_STATUSES = ['pending', 'in_progress', 'completed']
    VALID_PRIORITIES = ['low', 'medium', 'high']

    def __init__(self, id=None, title=None, description=None, status='pending',
                 priority='medium', category=None, start_date=None, due_date=None,
                 created_at=None, updated_at=None):
        self.id = id
        self.title = title
        self.description = description
        self.status = status
        self.priority = priority
        self.category = category
        self.start_date = start_date
        self.due_date = due_date
        self.created_at = created_at
        self.updated_at = updated_at

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'Todo':
        """从数据库行创建 Todo 对象"""
        return cls(
            id=row['id'],
            title=row['title'],
            description=row['description'],
            status=row['status'],
            priority=row['priority'],
            category=row['category'],
            start_date=row['start_date'],
            due_date=row['due_date'],
            created_at=row['created_at'],
            updated_at=row['updated_at']
        )

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'category': self.category,
            'start_date': self.start_date,
            'due_date': self.due_date,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }

    def validate(self) -> tuple[bool, str]:
        """验证数据"""
        if not self.title or not self.title.strip():
            return False, '任务标题不能为空'

        if self.status not in self.VALID_STATUSES:
            return False, f'无效的状态: {self.status}'

        if self.priority not in self.VALID_PRIORITIES:
            return False, f'无效的优先级: {self.priority}'

        # 验证开始日期不晚于截止日期
        if self.start_date and self.due_date:
            try:
                start = datetime.fromisoformat(self.start_date.replace('Z', '+00:00'))
                due = datetime.fromisoformat(self.due_date.replace('Z', '+00:00'))
                if start > due:
                    return False, '开始日期不能晚于截止日期'
            except (ValueError, TypeError):
                pass  # 日期格式错误会在后续处理

        return True, ''


class TodoRepository:
    """待办事项数据访问层"""

    @staticmethod
    def get_all(status: Optional[str] = None, priority: Optional[str] = None,
                category: Optional[str] = None, search: Optional[str] = None,
                limit: int = 100, offset: int = 0) -> List[Dict]:
        """获取任务列表"""
        conn = get_db_connection()
        cursor = conn.cursor()

        query = 'SELECT * FROM todos WHERE 1=1'
        params = []

        if status:
            query += ' AND status = ?'
            params.append(status)

        if priority:
            query += ' AND priority = ?'
            params.append(priority)

        if category:
            query += ' AND category = ?'
            params.append(category)

        if search:
            query += ' AND (title LIKE ? OR description LIKE ?)'
            params.append(f'%{search}%')
            params.append(f'%{search}%')

        query += ' ORDER BY updated_at DESC LIMIT ? OFFSET ?'
        params.extend([limit, offset])

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    @staticmethod
    def get_by_id(todo_id: int) -> Optional[Dict]:
        """根据ID获取任务"""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM todos WHERE id = ?', (todo_id,))
        row = cursor.fetchone()
        conn.close()

        return dict(row) if row else None

    @staticmethod
    def create(todo: Todo) -> int:
        """创建任务"""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO todos (title, description, status, priority, category, start_date, due_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (todo.title, todo.description, todo.status, todo.priority,
              todo.category, todo.start_date, todo.due_date))

        todo_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return todo_id

    @staticmethod
    def update(todo_id: int, todo_data: Dict) -> bool:
        """更新任务"""
        conn = get_db_connection()
        cursor = conn.cursor()

        # 获取现有数据
        cursor.execute('SELECT * FROM todos WHERE id = ?', (todo_id,))
        existing = cursor.fetchone()

        if not existing:
            conn.close()
            return False

        # 构建更新语句
        allowed_fields = ['title', 'description', 'status', 'priority', 'category', 'start_date', 'due_date']
        updates = []
        params = []

        for field in allowed_fields:
            if field in todo_data:
                updates.append(f'{field} = ?')
                params.append(todo_data[field])

        if not updates:
            conn.close()
            return True

        updates.append('updated_at = CURRENT_TIMESTAMP')
        params.append(todo_id)

        query = f"UPDATE todos SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(query, params)

        conn.commit()
        conn.close()

        return True

    @staticmethod
    def delete(todo_id: int) -> bool:
        """删除任务"""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM todos WHERE id = ?', (todo_id,))
        deleted = cursor.rowcount > 0

        conn.commit()
        conn.close()

        return deleted

    @staticmethod
    def update_status(todo_id: int, status: str) -> bool:
        """更新任务状态"""
        if status not in Todo.VALID_STATUSES:
            return False

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE todos SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?
        ''', (status, todo_id))

        updated = cursor.rowcount > 0
        conn.commit()
        conn.close()

        return updated

    @staticmethod
    def get_stats() -> Dict:
        """获取统计信息"""
        conn = get_db_connection()
        cursor = conn.cursor()

        # 总任务数
        cursor.execute('SELECT COUNT(*) FROM todos')
        total = cursor.fetchone()[0]

        # 各状态任务数
        cursor.execute('SELECT status, COUNT(*) FROM todos GROUP BY status')
        status_counts = {row[0]: row[1] for row in cursor.fetchall()}

        # 各优先级任务数
        cursor.execute('SELECT priority, COUNT(*) FROM todos GROUP BY priority')
        priority_counts = {row[0]: row[1] for row in cursor.fetchall()}

        # 各分类任务数
        cursor.execute('SELECT category, COUNT(*) FROM todos WHERE category IS NOT NULL GROUP BY category')
        category_counts = {row[0]: row[1] for row in cursor.fetchall()}

        conn.close()

        return {
            'total': total,
            'status': status_counts,
            'priority': priority_counts,
            'category': category_counts
        }

    @staticmethod
    def get_all_for_export() -> List[Dict]:
        """获取所有任务用于导出"""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM todos ORDER BY created_at DESC')
        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    @staticmethod
    def bulk_create(todos: List[Dict]) -> int:
        """批量创建任务（用于导入）"""
        conn = get_db_connection()
        cursor = conn.cursor()

        count = 0
        for todo_data in todos:
            try:
                cursor.execute('''
                    INSERT INTO todos (title, description, status, priority, category, start_date, due_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    todo_data.get('title', ''),
                    todo_data.get('description', ''),
                    todo_data.get('status', 'pending'),
                    todo_data.get('priority', 'medium'),
                    todo_data.get('category'),
                    todo_data.get('start_date'),
                    todo_data.get('due_date')
                ))
                count += 1
            except Exception:
                continue

        conn.commit()
        conn.close()

        return count
