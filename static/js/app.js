/**
 * 中文待办事项管理系统 - 前端应用
 */

// 全局状态
let currentView = 'board';
let todos = [];
let categories = new Set();
let statusChart = null;
let priorityChart = null;

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    loadTodos();
});

// ============ 数据加载 ============

async function loadTodos() {
    showLoading(true);

    try {
        const response = await fetch('/api/todos');
        const result = await response.json();

        if (result.success) {
            todos = result.data;
            updateCategories();
            renderCurrentView();
        } else {
            showToast('加载任务失败', 'error');
        }
    } catch (error) {
        showToast('网络错误', 'error');
        console.error(error);
    } finally {
        showLoading(false);
    }
}

function updateCategories() {
    categories.clear();
    todos.forEach(todo => {
        if (todo.category) {
            categories.add(todo.category);
        }
    });

    // 更新分类筛选器
    const categorySelect = document.getElementById('filter-category');
    const currentValue = categorySelect.value;
    categorySelect.innerHTML = '<option value="">所有分类</option>';
    categories.forEach(category => {
        const option = document.createElement('option');
        option.value = category;
        option.textContent = category;
        categorySelect.appendChild(option);
    });
    categorySelect.value = currentValue;
}

function getFilteredTodos() {
    const search = document.getElementById('search-input').value.toLowerCase();
    const priority = document.getElementById('filter-priority').value;
    const category = document.getElementById('filter-category').value;

    return todos.filter(todo => {
        if (search && !todo.title.toLowerCase().includes(search) &&
            !(todo.description && todo.description.toLowerCase().includes(search))) {
            return false;
        }
        if (priority && todo.priority !== priority) {
            return false;
        }
        if (category && todo.category !== category) {
            return false;
        }
        return true;
    });
}

// ============ 视图切换 ============

function switchView(view) {
    currentView = view;

    // 更新按钮状态
    ['board', 'list', 'stats'].forEach(v => {
        const btn = document.getElementById(`btn-${v}`);
        if (btn) {
            if (v === view) {
                btn.classList.remove('text-gray-700', 'hover:bg-white/50');
                btn.classList.add('bg-indigo-600', 'text-white');
            } else {
                btn.classList.add('text-gray-700', 'hover:bg-white/50');
                btn.classList.remove('bg-indigo-600', 'text-white');
            }
        }
    });

    // 更新移动端选择器
    const mobileSelect = document.getElementById('mobile-view-select');
    if (mobileSelect) {
        mobileSelect.value = view;
    }

    // 隐藏所有视图
    document.getElementById('view-board').classList.add('hidden');
    document.getElementById('view-list').classList.add('hidden');
    document.getElementById('view-stats').classList.add('hidden');

    // 显示当前视图
    document.getElementById(`view-${view}`).classList.remove('hidden');

    // 渲染视图
    renderCurrentView();
}

function renderCurrentView() {
    const filteredTodos = getFilteredTodos();

    if (currentView === 'board') {
        renderBoardView(filteredTodos);
    } else if (currentView === 'list') {
        renderListView(filteredTodos);
    } else if (currentView === 'stats') {
        renderStatsView();
    }
}

function renderBoardView(filteredTodos) {
    // 清空列
    ['pending', 'in_progress', 'completed'].forEach(status => {
        document.getElementById(`column-${status}`).innerHTML = '';
    });

    // 统计数量
    const counts = { pending: 0, in_progress: 0, completed: 0 };

    filteredTodos.forEach(todo => {
        counts[todo.status]++;
        const card = createTaskCard(todo);
        document.getElementById(`column-${todo.status}`).appendChild(card);
    });

    // 更新计数
    document.getElementById('count-pending').textContent = counts.pending;
    document.getElementById('count-in_progress').textContent = counts.in_progress;
    document.getElementById('count-completed').textContent = counts.completed;
}

function renderListView(filteredTodos) {
    const tbody = document.getElementById('list-tbody');
    tbody.innerHTML = '';

    filteredTodos.forEach(todo => {
        const row = document.createElement('tr');
        row.className = 'hover:bg-white/30 transition-colors';

        const priorityLabels = { low: '低', medium: '中', high: '高' };
        const priorityColors = { low: 'bg-green-100 text-green-800', medium: 'bg-amber-100 text-amber-800', high: 'bg-red-100 text-red-800' };

        const statusLabels = { pending: '待办', in_progress: '进行中', completed: '已完成' };
        const statusColors = { pending: 'bg-gray-100 text-gray-800', in_progress: 'bg-amber-100 text-amber-800', completed: 'bg-green-100 text-green-800' };

        row.innerHTML = `
            <td class="px-6 py-4">
                <div class="font-medium text-gray-800">${escapeHtml(todo.title)}</div>
                <div class="text-sm text-gray-500">${todo.description ? escapeHtml(todo.description.substring(0, 50)) + '...' : ''}</div>
            </td>
            <td class="px-6 py-4">
                <span class="px-2 py-1 text-xs rounded-full ${priorityColors[todo.priority]}">${priorityLabels[todo.priority]}</span>
            </td>
            <td class="px-6 py-4 text-gray-600">${todo.category || '-'}</td>
            <td class="px-6 py-4 text-gray-600">${todo.start_date ? formatDate(todo.start_date) : '-'}</td>
            <td class="px-6 py-4 text-gray-600">${todo.due_date ? formatDate(todo.due_date) : '-'}</td>
            <td class="px-6 py-4">
                <span class="px-2 py-1 text-xs rounded-full ${statusColors[todo.status]}">${statusLabels[todo.status]}</span>
            </td>
            <td class="px-6 py-4">
                <button onclick="editTodo(${todo.id})" class="text-indigo-600 hover:text-indigo-800 mr-3">
                    <i class="fas fa-edit"></i>
                </button>
                <button onclick="deleteTodo(${todo.id})" class="text-red-600 hover:text-red-800">
                    <i class="fas fa-trash"></i>
                </button>
            </td>
        `;

        tbody.appendChild(row);
    });
}

async function renderStatsView() {
    try {
        const response = await fetch('/api/stats');
        const result = await response.json();

        if (result.success) {
            const stats = result.data;

            // 更新数字卡片
            document.getElementById('stat-total').textContent = stats.total;
            document.getElementById('stat-completed').textContent = stats.status.completed || 0;
            document.getElementById('stat-in_progress').textContent = stats.status.in_progress || 0;
            document.getElementById('stat-pending').textContent = stats.status.pending || 0;

            // 渲染图表
            renderCharts(stats);
        }
    } catch (error) {
        console.error(error);
    }
}

function renderCharts(stats) {
    // 状态分布图
    const statusCtx = document.getElementById('statusChart').getContext('2d');
    if (statusChart) statusChart.destroy();

    statusChart = new Chart(statusCtx, {
        type: 'doughnut',
        data: {
            labels: ['待办', '进行中', '已完成'],
            datasets: [{
                data: [
                    stats.status.pending || 0,
                    stats.status.in_progress || 0,
                    stats.status.completed || 0
                ],
                backgroundColor: ['#9CA3AF', '#F59E0B', '#10B981'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });

    // 优先级分布图
    const priorityCtx = document.getElementById('priorityChart').getContext('2d');
    if (priorityChart) priorityChart.destroy();

    priorityChart = new Chart(priorityCtx, {
        type: 'bar',
        data: {
            labels: ['高', '中', '低'],
            datasets: [{
                label: '任务数',
                data: [
                    stats.priority.high || 0,
                    stats.priority.medium || 0,
                    stats.priority.low || 0
                ],
                backgroundColor: ['#EF4444', '#F59E0B', '#10B981'],
                borderWidth: 0,
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                }
            },
            plugins: {
                legend: {
                    display: false
                }
            }
        }
    });
}

// ============ 任务卡片 ============

function createTaskCard(todo) {
    const card = document.createElement('div');
    card.className = 'glass rounded-xl p-4 cursor-move hover:shadow-lg transition-all animate-slide-in';
    card.draggable = true;
    card.dataset.id = todo.id;

    const priorityColors = { low: 'bg-green-500', medium: 'bg-amber-500', high: 'bg-red-500' };
    const priorityLabels = { low: '低', medium: '中', high: '高' };

    card.innerHTML = `
        <div class="flex items-start justify-between mb-2">
            <h4 class="font-medium text-gray-800 flex-1 pr-2">${escapeHtml(todo.title)}</h4>
            <span class="w-2 h-2 rounded-full ${priorityColors[todo.priority]} flex-shrink-0" title="优先级: ${priorityLabels[todo.priority]}"></span>
        </div>
        ${todo.description ? `<p class="text-sm text-gray-600 mb-2 line-clamp-2">${escapeHtml(todo.description)}</p>` : ''}
        <div class="flex items-center justify-between text-xs text-gray-500">
            <div class="flex items-center space-x-2">
                ${todo.category ? `<span class="px-2 py-1 bg-indigo-100 text-indigo-700 rounded">${escapeHtml(todo.category)}</span>` : ''}
                ${todo.start_date ? `<span><i class="far fa-play-circle mr-1"></i>${formatDate(todo.start_date)}</span>` : ''}
                ${todo.due_date ? `<span><i class="far fa-clock mr-1"></i>${formatDate(todo.due_date)}</span>` : ''}
            </div>
            <div class="flex space-x-2">
                <button onclick="event.stopPropagation(); editTodo(${todo.id})" class="text-indigo-600 hover:text-indigo-800">
                    <i class="fas fa-edit"></i>
                </button>
                <button onclick="event.stopPropagation(); deleteTodo(${todo.id})" class="text-red-600 hover:text-red-800">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </div>
    `;

    // 拖拽事件
    card.addEventListener('dragstart', (e) => {
        card.classList.add('dragging');
        e.dataTransfer.setData('text/plain', todo.id);
    });

    card.addEventListener('dragend', () => {
        card.classList.remove('dragging');
    });

    // 点击编辑
    card.addEventListener('click', () => editTodo(todo.id));

    return card;
}

// ============ 拖拽功能 ============

function allowDrop(e) {
    e.preventDefault();
}

function dragEnter(e) {
    e.preventDefault();
    e.currentTarget.classList.add('drag-over');
}

function dragLeave(e) {
    e.currentTarget.classList.remove('drag-over');
}

async function drop(e, status) {
    e.preventDefault();
    e.currentTarget.classList.remove('drag-over');

    const todoId = e.dataTransfer.getData('text/plain');
    if (!todoId) return;

    try {
        const response = await fetch(`/api/todos/${todoId}/status`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status })
        });

        const result = await response.json();

        if (result.success) {
            showToast('状态更新成功', 'success');
            loadTodos();
        } else {
            showToast(result.error || '更新失败', 'error');
        }
    } catch (error) {
        showToast('网络错误', 'error');
    }
}

// ============ 任务操作 ============

function openModal() {
    document.getElementById('todo-form').reset();
    document.getElementById('todo-id').value = '';
    document.getElementById('modal-title').textContent = '新建任务';
    document.getElementById('modal').classList.add('show');
}

function closeModal() {
    document.getElementById('modal').classList.remove('show');
}

function editTodo(id) {
    const todo = todos.find(t => t.id === id);
    if (!todo) return;

    document.getElementById('todo-id').value = todo.id;
    document.getElementById('todo-title').value = todo.title;
    document.getElementById('todo-description').value = todo.description || '';
    document.getElementById('todo-priority').value = todo.priority;
    document.getElementById('todo-category').value = todo.category || '';
    document.getElementById('todo-status').value = todo.status;

    if (todo.start_date) {
        const date = new Date(todo.start_date);
        document.getElementById('todo-start-date').value = date.toISOString().slice(0, 16);
    } else {
        document.getElementById('todo-start-date').value = '';
    }

    if (todo.due_date) {
        const date = new Date(todo.due_date);
        document.getElementById('todo-due-date').value = date.toISOString().slice(0, 16);
    } else {
        document.getElementById('todo-due-date').value = '';
    }

    document.getElementById('modal-title').textContent = '编辑任务';
    document.getElementById('modal').classList.add('show');
}

async function saveTodo(e) {
    e.preventDefault();

    const id = document.getElementById('todo-id').value;
    const data = {
        title: document.getElementById('todo-title').value,
        description: document.getElementById('todo-description').value,
        priority: document.getElementById('todo-priority').value,
        category: document.getElementById('todo-category').value,
        status: document.getElementById('todo-status').value,
        start_date: document.getElementById('todo-start-date').value || null,
        due_date: document.getElementById('todo-due-date').value || null
    };

    try {
        const url = id ? `/api/todos/${id}` : '/api/todos';
        const method = id ? 'PUT' : 'POST';

        const response = await fetch(url, {
            method,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (result.success) {
            showToast(id ? '任务更新成功' : '任务创建成功', 'success');
            closeModal();
            loadTodos();
        } else {
            showToast(result.error || '操作失败', 'error');
        }
    } catch (error) {
        showToast('网络错误', 'error');
    }
}

async function deleteTodo(id) {
    if (!confirm('确定要删除这个任务吗？')) return;

    try {
        const response = await fetch(`/api/todos/${id}`, { method: 'DELETE' });
        const result = await response.json();

        if (result.success) {
            showToast('任务删除成功', 'success');
            loadTodos();
        } else {
            showToast(result.error || '删除失败', 'error');
        }
    } catch (error) {
        showToast('网络错误', 'error');
    }
}

// ============ Excel 导入导出 ============

async function exportExcel() {
    try {
        const response = await fetch('/api/todos/export/excel');

        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `todos_${new Date().toISOString().slice(0, 10)}.xlsx`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            showToast('导出成功', 'success');
        } else {
            showToast('导出失败', 'error');
        }
    } catch (error) {
        showToast('网络错误', 'error');
    }
}

async function importExcel(input) {
    const file = input.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch('/api/todos/import/excel', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();

        if (result.success) {
            showToast(`成功导入 ${result.count} 个任务`, 'success');
            loadTodos();
        } else {
            showToast(result.error || '导入失败', 'error');
        }
    } catch (error) {
        showToast('网络错误', 'error');
    }

    input.value = '';
}

// ============ 筛选功能 ============

function filterTodos() {
    renderCurrentView();
}

// ============ 暗黑模式 ============

function toggleDarkMode() {
    document.body.classList.toggle('dark');
    const isDark = document.body.classList.contains('dark');

    if (isDark) {
        document.getElementById('app-body').classList.remove('from-indigo-100', 'via-purple-50', 'to-pink-100');
        document.getElementById('app-body').classList.add('from-gray-900', 'via-gray-800', 'to-gray-900', 'text-white');
        document.getElementById('dark-mode-icon').classList.remove('fa-moon');
        document.getElementById('dark-mode-icon').classList.add('fa-sun');

        // 更新 glass 样式
        document.querySelectorAll('.glass').forEach(el => {
            el.classList.remove('glass');
            el.classList.add('glass-dark');
        });
    } else {
        document.getElementById('app-body').classList.add('from-indigo-100', 'via-purple-50', 'to-pink-100');
        document.getElementById('app-body').classList.remove('from-gray-900', 'via-gray-800', 'to-gray-900', 'text-white');
        document.getElementById('dark-mode-icon').classList.add('fa-moon');
        document.getElementById('dark-mode-icon').classList.remove('fa-sun');

        // 恢复 glass 样式
        document.querySelectorAll('.glass-dark').forEach(el => {
            el.classList.remove('glass-dark');
            el.classList.add('glass');
        });
    }
}

// ============ 工具函数 ============

function showLoading(show) {
    document.getElementById('loading').style.display = show ? 'flex' : 'none';
}

function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <i class="fas ${type === 'success' ? 'fa-check-circle' : 'fa-exclamation-circle'} mr-2"></i>
        ${message}
    `;

    container.appendChild(toast);

    // 触发动画
    setTimeout(() => toast.classList.add('show'), 10);

    // 自动移除
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => container.removeChild(toast), 300);
    }, 3000);
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('zh-CN', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// 点击模态框外部关闭
document.getElementById('modal').addEventListener('click', function(e) {
    if (e.target === this) {
        closeModal();
    }
});
