# AutoBot MCP 优化清单

基于 2026-01-09 任务失败分析的优化建议

## 🔴 高优先级优化

### 1. 网络连接优化
- [ ] 增加超时时间从 5 秒到 15-30 秒
- [ ] 实现指数退避重试策略
- [ ] 添加连接状态检测
- [ ] 实现备用连接方法

**文件**: `main.py`
**位置**: 第 89、130、157、228、314 行等
**优先级**: ⭐⭐⭐⭐⭐

```python
# 修改前
response = requests.get(url, timeout=5)

# 修改后
response = requests.get(url, timeout=30)
```

---

### 2. 智能 UI 元素识别
- [ ] 实现基于文本的元素查找
- [ ] 实现基于资源 ID 的元素查找
- [ ] 添加元素中心坐标计算
- [ ] 减少对固定坐标的依赖

**文件**: `main.py`
**位置**: `get_uilayout()` 函数
**优先级**: ⭐⭐⭐⭐⭐

```python
def find_element_by_keyword(layout_data, keyword):
    """根据关键词查找可点击元素"""
    clickable_elements = []
    def traverse(node):
        if node.get('clickable') and keyword.lower() in node.get('text', '').lower():
            clickable_elements.append(node)
        for child in node.get('children', []):
            traverse(child)
    traverse(layout_data)
    return clickable_elements
```

---

### 3. 下载管理器
- [ ] 实现下载进度监控
- [ ] 验证下载文件完整性
- [ ] 处理下载确认对话框
- [ ] 添加文件大小检查

**文件**: 新增 `download_manager.py`
**优先级**: ⭐⭐⭐⭐⭐

```python
def monitor_download(filename, timeout=60):
    """监控下载进度"""
    import time
    start_time = time.time()
    while time.time() - start_time < timeout:
        if check_download_complete(filename):
            return True
        time.sleep(2)
    return False
```

---

## 🟡 中优先级优化

### 4. 错误处理和验证
- [ ] 每个操作后验证结果
- [ ] 添加详细的错误信息
- [ ] 实现操作回滚机制
- [ ] 记录失败原因

**文件**: `main.py`
**位置**: 所有工具函数
**优先级**: ⭐⭐⭐⭐

```python
def click_with_verify(x, y, expected_element=None):
    """点击并验证结果"""
    before_layout = get_uilayout()
    click(x, y)
    time.sleep(1)
    after_layout = get_uilayout()

    if expected_element:
        if not find_element(after_layout, expected_element):
            raise Exception(f"点击后未找到预期元素: {expected_element}")
    return True
```

---

### 5. 多源下载策略
- [ ] 准备多个 APK 下载源
- [ ] 实现自动切换机制
- [ ] 验证下载源可信度
- [ ] 记录成功的下载源

**文件**: 新增 `download_sources.py`
**优先级**: ⭐⭐⭐⭐

```python
DOWNLOAD_SOURCES = [
    {
        "name": "应用宝官网",
        "url": "https://android.myapp.com",
        "priority": 1
    },
    {
        "name": "APKPure",
        "url": "https://apkpure.com",
        "priority": 2
    },
    # ... 更多来源
]

def download_from_multiple_sources(package_name):
    """尝试从多个源下载"""
    for source in sorted(DOWNLOAD_SOURCES, key=lambda x: x['priority']):
        try:
            result = download_from_source(source, package_name)
            if result:
                return result
        except Exception as e:
            logger.warning(f"从 {source['name']} 下载失败: {e}")
    return None
```

---

### 6. 任务状态管理
- [ ] 实现任务分解
- [ ] 添加检查点保存
- [ ] 支持从失败点恢复
- [ ] 提供任务进度报告

**文件**: 新增 `task_manager.py`
**优先级**: ⭐⭐⭐

```python
class TaskManager:
    def __init__(self):
        self.checkpoints = {}
        self.current_step = 0

    def save_checkpoint(self, step_name):
        """保存检查点"""
        self.checkpoints[step_name] = {
            "timestamp": time.time(),
            "state": capture_state()
        }

    def resume_from_checkpoint(self, step_name):
        """从检查点恢复"""
        if step_name in self.checkpoints:
            restore_state(self.checkpoints[step_name]['state'])
            return True
        return False
```

---

### 7. 改进屏幕准备流程
- [ ] 添加详细日志
- [ ] 实现多次重试
- [ ] 添加设备连接检查
- [ ] 优化超时处理

**文件**: `main.py`
**位置**: `_ensure_screen_ready()` 函数
**优先级**: ⭐⭐⭐

```python
def _ensure_screen_ready(retry_count=3):
    """确保屏幕就绪，带重试"""
    for attempt in range(retry_count):
        try:
            # 原有逻辑
            return True
        except ConnectionTimeout as e:
            logger.warning(f"屏幕准备超时 (尝试 {attempt+1}/{retry_count})")
            if attempt < retry_count - 1:
                time.sleep(2)
            else:
                raise
    return False
```

---

## 🟢 低优先级优化

### 8. 视觉验证
- [ ] 保存关键步骤截图
- [ ] 使用图像识别验证状态
- [ ] 检测加载完成
- [ ] 识别 CAPTCHA

**文件**: 新增 `visual_verification.py`
**优先级**: ⭐⭐

---

### 9. 日志和调试工具
- [ ] 结构化日志格式
- [ ] 记录 UI 元素详情
- [ ] 自动保存截图
- [ ] 日志分析工具

**文件**: `main.py`
**位置**: 日志配置部分
**优先级**: ⭐⭐

```python
# 结构化日志示例
logger.info({
    "event": "click",
    "coordinates": {"x": x, "y": y},
    "target_element": element_text,
    "success": True,
    "timestamp": time.time()
})
```

---

### 10. 性能监控
- [ ] 记录操作耗时
- [ ] 统计成功率
- [ ] 性能瓶颈分析
- [ ] 生成性能报告

**文件**: 新增 `performance_monitor.py`
**优先级**: ⭐

---

## 快速实施指南

### 第一步: 立即修复 (1-2 小时)
1. 修改超时时间: 5秒 → 30秒
2. 添加下载文件大小检查
3. 改进错误日志输出

### 第二步: 短期优化 (1-2 天)
1. 实现智能元素查找
2. 添加下载进度监控
3. 实现多源下载

### 第三步: 长期改进 (1-2 周)
1. 完整的任务状态管理
2. 视觉验证系统
3. 性能监控和分析

---

## 预期改进效果

实施这些优化后，预期可以:

- **成功率提升**: 从 0% 到 80%+
- **平均耗时**: 减少 30-50%
- **用户体验**: 显著改善
- **可维护性**: 大幅提升

---

**最后更新**: 2026-01-09
**维护者**: Claude Code
