# 票智汇 - 虚拟环境配置指南

## 已完成的配置

### 1. 创建纯净虚拟环境

已创建 `.venv` 虚拟环境，位于项目根目录下。

### 2. 安装的依赖包

虚拟环境中已安装以下**最小必要依赖**（无冗余）：

```
Package           Version
----------------- -----------
PyMuPDF           1.27.2.3    # PDF 处理
pandas            3.0.2       # 数据处理
openpyxl          3.1.5       # Excel 导出
pydantic-settings 2.14.0      # 配置管理
python-dotenv     1.2.2       # 环境变量
pyzbar            0.1.9       # 二维码识别
Pillow            12.2.0      # 图像处理
```

以及其他自动安装的依赖项（numpy、typing-extensions 等）。

### 3. 依赖说明

**核心依赖（7 个）**：
- `PyMuPDF` - PDF 文件解析和文本提取
- `pandas` - 数据处理和导出
- `openpyxl` - Excel 文件生成
- `pydantic-settings` - 配置管理
- `python-dotenv` - 环境变量支持
- `pyzbar` - 二维码识别
- `Pillow` - 图像处理

**自动依赖（11 个，由 pip 自动安装）**：
- `numpy` - pandas 的数值计算依赖
- `python-dateutil` - 日期处理
- `tzdata` - 时区支持
- `et-xmlfile` - openpyxl 的 XML 处理依赖
- `pydantic` - pydantic-settings 的基础库
- `pydantic-core` - pydantic 的核心库
- `annotated-types` - pydantic 的类型注解
- `typing-inspection` - 类型检查
- `typing-extensions` - 类型扩展
- `six` - Python 2/3兼容库

## 使用方法

### 激活虚拟环境

```bash
# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Windows CMD
.\.venv\Scripts\activate.bat

# Git Bash
source .venv/Scripts/activate
```

### 运行程序

激活虚拟环境后：

```bash
python run.py
```

或者不激活环境直接运行：

```bash
.\.venv\Scripts\python.exe run.py
```

### 打包程序

使用虚拟环境中的 Python 进行打包：

```bash
.\.venv\Scripts\python.exe -m PyInstaller InvoiceGenius.spec
```

## 优势

1. **纯净环境** - 只包含项目必需的依赖，避免冗余
2. **隔离环境** - 不受全局 Python 环境影响
3. **版本可控** - 依赖版本明确，便于复现
4. **体积优化** - 避免打包不必要的库（如 PySide6、torch 等）

## 注意事项

1. 虚拟环境目录 `.venv` 不应提交到 Git
2. 如需重新创建环境，删除 `.venv` 文件夹后重新运行安装命令
3. 确保使用 Python 3.12 版本创建虚拟环境

## 故障排除

### 问题：导入 pydantic-settings 时报错

如果遇到 asyncio 相关的错误，这是 Python 安装本身的问题。建议：
1. 重新安装 Python 3.12
2. 或者使用系统全局已安装的 pydantic-settings

### 问题：无法连接 PyPI

如果遇到网络连接问题，可以配置镜像源：

创建 `pip.ini` 文件（位于项目根目录）：
```ini
[global]
index-url = https://pypi.tuna.tsinghua.edu.cn/simple
trusted-host = pypi.tuna.tsinghua.edu.cn
```

## 更新记录

- 2026-04-28: 创建纯净虚拟环境，只安装必要依赖
- 优化依赖列表，移除版本锁定，使用最小版本约束
