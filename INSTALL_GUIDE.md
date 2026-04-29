# 票智汇 - 虚拟环境依赖安装指南

## 环境说明

- **Python 版本**: 3.12
- **虚拟环境位置**: `venv`
- **操作系统**: Windows 10

## 安装步骤

### 步骤 1: 激活虚拟环境

打开 PowerShell，进入项目目录后执行：

```powershell
.\venv\Scripts\Activate.ps1
```

激活成功后，命令行前缀会显示 `(.venv)`。

### 步骤 2: 安装核心依赖（必需）

以下命令**逐条执行**，每条命令后等待安装完成：

```powershell
# 1. PDF 处理库
pip install PyMuPDF

# 2. 数据处理和 Excel 导出
pip install pandas openpyxl

# 3. 二维码识别
pip install pyzbar Pillow

# 4. 配置管理
pip install pydantic-settings python-dotenv
```

### 步骤 3: 安装打包工具（用于生成可执行文件）

```powershell
# PyInstaller - 打包工具
pip install pyinstaller
```

### 步骤 4: 验证安装

```powershell
# 检查所有依赖是否安装成功
python -c "import fitz, pyzbar, PIL, pandas, openpyxl, pydantic_settings; print('✓ 所有依赖安装成功！')"
```

## 依赖清单

### 核心运行依赖（7 个）

| 包名 | 版本要求 | 用途 |
|------|---------|------|
| PyMuPDF | >=1.24.0 | PDF 文件解析和文本提取 |
| pandas | >=2.0.0 | 数据处理和导出 |
| openpyxl | >=3.1.0 | Excel 文件生成 |
| pyzbar | >=0.1.9 | 二维码识别 |
| Pillow | >=10.0.0 | 图像处理 |
| pydantic-settings | >=2.0.0 | 配置管理 |
| python-dotenv | >=1.0.0 | 环境变量支持 |

### 开发/打包工具（1 个）

| 包名 | 版本要求 | 用途 |
|------|---------|------|
| pyinstaller | >=6.0.0 | 打包为可执行文件 |

### 自动安装的依赖

以上包会自动安装以下依赖项（无需手动安装）：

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

## 快速安装命令（复制粘贴）

如果你想一次性安装所有依赖：

```powershell
pip install PyMuPDF pandas openpyxl pyzbar Pillow pydantic-settings python-dotenv pyinstaller
```

## 验证安装

安装完成后，运行以下命令验证：

```powershell
# 查看已安装的包
pip list

# 查看依赖树
pip show PyMuPDF
pip show pandas
pip show openpyxl
pip show pyzbar
pip show Pillow
pip show pydantic-settings
pip show python-dotenv
pip show pyinstaller
```

## 打包程序

安装完成后，使用以下命令打包程序：

```powershell
# 带控制台的单文件版本（用于测试）
pyinstaller --clean --onefile --console --name InvoiceGenius run.py

# 不带控制台的单文件版本（正式发布）
pyinstaller --clean --onefile --windowed --name InvoiceGenius run.py
```

## 常见问题

### 问题 1: 激活虚拟环境失败

**错误**: `无法加载文件，因为在此系统上禁止运行脚本`

**解决方案**:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 问题 2: 网络连接问题

如果遇到 `getaddrinfo failed` 错误，可以配置清华镜像源：

创建 `%APPDATA%\pip\pip.ini` 文件，内容如下：
```ini
[global]
index-url = https://pypi.tuna.tsinghua.edu.cn/simple
trusted-host = pypi.tuna.tsinghua.edu.cn
```

### 问题 3: pyzbar 安装失败

pyzbar 需要 Visual C++ Redistributable，如果安装失败，请安装：
- 下载地址：https://aka.ms/vs/17/release/vc_redist.x64.exe

## 清理和重新开始

如果需要重新开始：

```powershell
# 1. 停用虚拟环境
deactivate

# 2. 删除虚拟环境
Remove-Item -Recurse -Force venv

# 3. 重新创建
python -m venv venv

# 4. 激活并重新安装
.\venv\Scripts\Activate.ps1
# 然后重复步骤 2
```

## 更新记录

- **2026-04-28**: 创建精简依赖列表，只包含必要的 7 个核心包
