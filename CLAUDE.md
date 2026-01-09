# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

AutoBot MCP 是一个基于 Model Context Protocol 的服务器实现，用于远程控制和自动化 Android 设备。项目使用 FastMCP 框架构建，通过 HTTP 接口与 AutoBot 服务通信。

## 开发环境设置

### 安装依赖
```bash
uv sync
```

### 运行 MCP 服务器
```bash
uv run python main.py
```

### 激活虚拟环境
```bash
# Windows
.venv\Scripts\activate

# Linux/Mac
source .venv/bin/activate
```

## 项目架构

### 核心文件结构

- `main.py` - MCP 服务器主入口，定义所有 MCP 工具函数
- `config.yaml` - 配置文件（需要手动创建，从 config.yaml.example 复制）
- `pyproject.toml` - 项目依赖和配置（使用 uv 管理器）

### MCP 工具分类

**设备信息获取:**
- `get_packages()` - 获取所有已安装应用包名
- `get_device_info()` - 获取设备详细信息
- `get_screen_info()` - 获取屏幕信息
- `get_uilayout()` - 获取当前 UI 布局
- `get_screenshot()` - 获取设备截图

**设备控制:**
- `click(x, y)` - 点击屏幕
- `long_click(x, y)` - 长按屏幕
- `swipe(x1, y1, x2, y2, duration)` - 滑动
- `input_text(text)` - 输入文本
- `press_key(key_code)` - 按键模拟

**应用管理:**
- `start_app(package_name)` - 启动应用
- `stop_app(package_name)` - 停止应用
- `get_package_action_intents(package_name)` - 获取应用信息

**系统操作:**
- `execute_adb_shell_command(command)` - 执行 ADB 命令

### HTTP 通信

项目使用 `requests` 库与 AutoBot HTTP API 通信，配置了重试策略：
- 最大重试次数: 3
- 重试间隔: 指数退避
- 超时时间: 10 秒

基础 URL 格式: `http://{ip}:{port}/api`

## 添加新工具

添加新的 MCP 工具函数时，遵循以下模式：

```python
@mcp.tool()
def new_tool_name(param: type) -> return_type:
    """
    工具函数描述（必需，会被 LLM 读取）

    Args:
        param: 参数说明

    Returns:
        返回值说明
    """
    try:
        # 实现逻辑
        response = make_request("METHOD", f"{BASE_URL}/endpoint")
        return result
    except Exception as e:
        return f"Error: {str(e)}"
```

## 配置管理

- 配置文件必须存在才能运行，否则程序会报错退出
- 配置文件示例: `config.yaml.example`
- 配置文件使用 YAML 格式，包含设备 IP 和端口

## 测试

测试 MCP 服务器初始化：
```bash
uv run python -c "from main import mcp; print('MCP initialized successfully')"
```

## 常见问题

1. **连接失败**: 检查设备 IP 地址和端口是否正确，确保设备和电脑在同一网络
2. **配置文件缺失**: 从 `config.yaml.example` 复制并创建 `config.yaml`
3. **依赖安装问题**: 确保使用最新版本的 uv: `uv self update`

## 相关资源

- [FastMCP 文档](https://gofastmcp.com/)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
