# ✅ 虚拟环境创建完成

## 虚拟环境信息

- **位置**: `venv` 文件夹（项目根目录下）
- **完整路径**: `e:\Python\Python3.12\my_python_project\票智汇\venv`
- **Python 版本**: 3.12.10
- **状态**: ✅ 已创建，纯净环境

## 📦 需要安装的依赖

### 核心依赖（7 个，必需）

这些是项目运行所必需的依赖：

1. **PyMuPDF** (>=1.24.0) - PDF 文件解析和文本提取
2. **pandas** (>=2.0.0) - 数据处理和导出
3. **openpyxl** (>=3.1.0) - Excel 文件生成
4. **pyzbar** (>=0.1.9) - 二维码识别
5. **Pillow** (>=10.0.0) - 图像处理
6. **pydantic-settings** (>=2.0.0) - 配置管理
7. **python-dotenv** (>=1.0.0) - 环境变量支持

### 打包工具（1 个，可选）

用于打包成可执行文件：

- **pyinstaller** (>=6.0.0) - PyInstaller 打包工具

## 🚀 快速安装命令

### 方式一：一条命令安装所有（推荐）

```powershell
# 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 安装所有依赖（包括打包工具）
pip install PyMuPDF pandas openpyxl pyzbar Pillow pydantic-settings python-dotenv pyinstaller
```

### 方式二：使用 requirements.txt

```powershell
# 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 安装核心依赖
pip install -r requirements.txt

# 单独安装打包工具
pip install pyinstaller
```

### 方式三：逐个安装（更可控）

```powershell
# 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 1. PDF 处理
pip install PyMuPDF

# 2. 数据处理和 Excel 导出
pip install pandas openpyxl

# 3. 二维码识别
pip install pyzbar Pillow

# 4. 配置管理
pip install pydantic-settings python-dotenv

# 5. 打包工具（可选）
pip install pyinstaller
```

## ✅ 验证安装

安装完成后，运行以下命令验证：

```powershell
python -c "import fitz, pyzbar, PIL, pandas, openpyxl, pydantic_settings; print('✓ 所有依赖安装成功！')"
```

## 📊 依赖统计

- **核心依赖**: 7 个包
- **自动依赖**: ~10 个包（由 pip 自动安装）
- **打包工具**: 1 个包（可选）
- **总计**: ~18 个包
- **虚拟环境大小**: 预计 200-300 MB

## 🎯 打包程序

安装完成后，执行以下命令打包：

```powershell
# 带控制台的单文件版本（测试用）
pyinstaller --clean --onefile --console --name InvoiceGenius run.py

# 不带控制台的单文件版本（发布用）
pyinstaller --clean --onefile --windowed --name InvoiceGenius run.py
```

## ⚠️ 注意事项

1. **必须先激活虚拟环境**再安装依赖
2. **不要在全局环境中安装**这些依赖
3. 安装过程需要网络连接
4. 如果遇到网络问题，配置清华镜像源（见下方）

## 🔧 常见问题

### 问题 1: 激活脚本被禁止运行

**错误**: `无法加载文件，因为在此系统上禁止运行脚本`

**解决方案**:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 问题 2: 网络连接失败

**错误**: `getaddrinfo failed` 或 `Could not fetch URL`

**解决方案**: 配置清华镜像源

创建文件：`%APPDATA%\pip\pip.ini`

内容：
```ini
[global]
index-url = https://pypi.tuna.tsinghua.edu.cn/simple
trusted-host = pypi.tuna.tsinghua.edu.cn
```

### 问题 3: pyzbar 安装失败

**原因**: 缺少 Visual C++ Redistributable

**解决方案**: 下载安装
- 地址：https://aka.ms/vs/17/release/vc_redist.x64.exe

## 📁 文件结构

```
票智汇/
├── venv/              ← 虚拟环境文件夹（已创建）
│   ├── Scripts/       ← 包含激活脚本和可执行文件
│   ├── Lib/           ← 安装的依赖包
│   └── pyvenv.cfg     ← 配置文件
├── src/               ← 源代码
├── run.py             ← 主程序入口
├── requirements.txt   ← 依赖清单
└── ...
```

## 📝 下一步

1. **激活虚拟环境**: `.\venv\Scripts\Activate.ps1`
2. **安装依赖**: `pip install -r requirements.txt`
3. **验证安装**: `python -c "import fitz; print('OK')"`
4. **打包程序**: `pyinstaller --onefile run.py`

## 📞 需要帮助？

如果安装过程中遇到任何问题，请查看：
- `INSTALL_GUIDE.md` - 详细安装指南
- `QUICK_INSTALL.md` - 快速参考
- `VENV_GUIDE.md` - 虚拟环境使用说明

---

**创建时间**: 2026-04-28  
**Python 版本**: 3.12.10  
**虚拟环境**: venv ✓  
**状态**: 准备就绪，等待安装依赖
