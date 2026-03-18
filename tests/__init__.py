"""
测试初始化
"""
import pytest
import os
import sys
import tempfile

# 添加项目目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.models import init_db, get_db_connection


@pytest.fixture
def app():
    """创建测试应用"""
    # 使用临时数据库
    db_fd, db_path = tempfile.mkstemp()

    app = create_app()
    app.config['TESTING'] = True

    # 替换数据库路径
    import app.models
    original_db_path = app.models.DB_PATH
    app.models.DB_PATH = db_path

    with app.app_context():
        init_db()

    yield app

    # 清理
    os.close(db_fd)
    os.unlink(db_path)
    app.models.DB_PATH = original_db_path


@pytest.fixture
def client(app):
    """创建测试客户端"""
    return app.test_client()


@pytest.fixture
def runner(app):
    """创建测试命令行运行器"""
    return app.test_cli_runner()
