"""
Flask 应用路由
"""
from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
import os

from .models import init_db
from .services import TodoService, ExcelService


def create_app():
    """创建 Flask 应用"""
    app = Flask(__name__,
                template_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates'),
                static_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static'))

    CORS(app)

    # 初始化数据库
    init_db()

    # ============ 页面路由 ============

    @app.route('/')
    def index():
        """首页 - 任务看板"""
        return render_template('index.html')

    @app.route('/list')
    def list_view():
        """任务列表视图"""
        return render_template('index.html', view='list')

    @app.route('/stats')
    def stats_view():
        """统计面板"""
        return render_template('index.html', view='stats')

    # ============ API 路由 ============

    @app.route('/api/todos', methods=['GET'])
    def get_todos():
        """获取任务列表"""
        filters = {
            'status': request.args.get('status'),
            'priority': request.args.get('priority'),
            'category': request.args.get('category'),
            'search': request.args.get('search'),
            'limit': request.args.get('limit', type=int, default=100),
            'offset': request.args.get('offset', type=int, default=0)
        }
        result = TodoService.get_todos(filters)
        return jsonify(result)

    @app.route('/api/todos/<int:todo_id>', methods=['GET'])
    def get_todo(todo_id):
        """获取单个任务"""
        result = TodoService.get_todo(todo_id)
        return jsonify(result)

    @app.route('/api/todos', methods=['POST'])
    def create_todo():
        """创建任务"""
        data = request.get_json() or {}
        result = TodoService.create_todo(data)
        return jsonify(result)

    @app.route('/api/todos/<int:todo_id>', methods=['PUT'])
    def update_todo(todo_id):
        """更新任务"""
        data = request.get_json() or {}
        result = TodoService.update_todo(todo_id, data)
        return jsonify(result)

    @app.route('/api/todos/<int:todo_id>', methods=['DELETE'])
    def delete_todo(todo_id):
        """删除任务"""
        result = TodoService.delete_todo(todo_id)
        return jsonify(result)

    @app.route('/api/todos/<int:todo_id>/status', methods=['POST'])
    def update_todo_status(todo_id):
        """更新任务状态"""
        data = request.get_json() or {}
        status = data.get('status')
        result = TodoService.update_status(todo_id, status)
        return jsonify(result)

    @app.route('/api/todos/<int:todo_id>/complete', methods=['POST'])
    def complete_todo(todo_id):
        """完成任务"""
        result = TodoService.update_status(todo_id, 'completed')
        return jsonify(result)

    @app.route('/api/stats', methods=['GET'])
    def get_stats():
        """获取统计信息"""
        result = TodoService.get_stats()
        return jsonify(result)

    # ============ Excel 导入导出 ============

    @app.route('/api/todos/export/excel', methods=['GET'])
    def export_excel():
        """导出任务到 Excel"""
        filepath, error = ExcelService.export_to_excel()

        if error:
            return jsonify({'success': False, 'error': error}), 400

        return send_file(
            filepath,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=os.path.basename(filepath)
        )

    @app.route('/api/todos/import/excel', methods=['POST'])
    def import_excel():
        """从 Excel 导入任务"""
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '没有上传文件'}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({'success': False, 'error': '文件名为空'}), 400

        if not file.filename.endswith(('.xlsx', '.xls')):
            return jsonify({'success': False, 'error': '只支持 .xlsx 或 .xls 文件'}), 400

        # 保存上传的文件
        from .services import UPLOAD_FOLDER
        filename = f'import_{datetime.now().strftime("%Y%m%d_%H%M%S")}_{file.filename}'
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)

        # 导入数据
        count, error = ExcelService.import_from_excel(filepath)

        if error:
            return jsonify({'success': False, 'error': error}), 400

        return jsonify({
            'success': True,
            'message': f'成功导入 {count} 个任务',
            'count': count
        })

    return app


from datetime import datetime
