# pyproject.toml 配置说明

## 概述

本项目已创建 `pyproject.toml` 文件，用于统一管理项目依赖、构建配置和工具配置。这是 Python 项目的现代化标准配置方式。

## 文件结构

### 1. 构建系统配置

```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"
```

指定项目构建所需的依赖和后端。

### 2. 项目元信息

```toml
[project]
name = "invoice-genius"
version = "1.0.0"
description = "票智汇 - 智能发票 OCR 识别系统"
requires-python = ">=3.12"
authors = [
    {name = "SkyBinbin", email = "3011365@qq.com"}
]
```

包含项目名称、版本、描述、作者等信息。

### 3. 核心依赖

```toml
dependencies = [
    "PyMuPDF>=1.24.0",
    "pandas>=2.0.0",
    "openpyxl>=3.1.0",
    "pydantic-settings>=2.0.0",
    "python-dotenv>=1.0.0",
    "pyzbar>=0.1.9",
    "Pillow>=10.0.0",
]
```

定义项目运行所需的最小必要依赖。

### 4. 可选依赖

```toml
[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-cov>=4.0.0",
    "black>=23.0.0",
    "ruff>=0.1.0",
    "mypy>=1.0.0",
]
build = [
    "pyinstaller>=6.0.0",
]
```

- **dev**: 开发依赖（测试、代码格式化、类型检查）
- **build**: 打包依赖（PyInstaller）
- **all**: 完整依赖（dev + build）

### 5. 工具配置

包含以下工具的配置：
- **setuptools**: 包构建
- **black**: 代码格式化
- **ruff**: 代码检查
- **mypy**: 类型检查
- **pytest**: 测试框架

## 使用方法

### 安装依赖

**方法 1：使用 pyproject.toml（推荐）**

```bash
# 安装核心依赖
pip install -e .

# 安装开发依赖
pip install -e .[dev]

# 安装完整依赖
pip install -e .[all]
```

**方法 2：使用 requirements.txt**

```bash
# 安装核心依赖
pip install -r requirements.txt
```

### 运行程序

```bash
# 方法 1：直接运行
python run.py

# 方法 2：使用入口点（安装后）
invoice-genius
```

### 代码检查

```bash
# 使用 ruff 检查代码
ruff check .

# 使用 mypy 类型检查
mypy src/

# 使用 black 格式化代码
black .
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=src --cov-report=html
```

### 打包程序

```bash
# 使用 PyInstaller 打包
pyinstaller InvoiceGenius.spec
```

## 优势

1. **标准化** - 遵循 Python 项目标准（PEP 517/518/621）
2. **统一管理** - 所有配置集中在一个文件中
3. **可选依赖** - 支持不同场景的依赖需求
4. **工具集成** - 内置代码质量工具配置
5. **易于分发** - 支持 pip install -e . 安装

## 与 requirements.txt 的关系

- `requirements.txt` 仍然保留，用于向后兼容
- 推荐使用 `pyproject.toml` 管理依赖
- `requirements.txt` 只包含核心依赖，与 `pyproject.toml` 保持一致

## 虚拟环境

项目已创建 `.venv` 虚拟环境，包含所有核心依赖。

```bash
# 激活虚拟环境（Windows PowerShell）
.\.venv\Scripts\Activate.ps1

# 运行程序
python run.py
```

## 注意事项

1. 虚拟环境目录 `.venv` 不应提交到 Git
2. 修改依赖后需要重新安装：`pip install -e .`
3. 确保 Python 版本 >= 3.12
4. 使用虚拟环境避免污染全局 Python 环境

## 更新记录

- **2026-04-28**: 创建 pyproject.toml，统一管理项目配置和依赖
