# 票智汇 - 快速安装命令

## 虚拟环境已创建完成 ✓

虚拟环境位置：`venv`

---

## 📋 方式一：使用 requirements.txt（推荐）

### 1. 激活虚拟环境
```powershell
.\venv\Scripts\Activate.ps1
```

### 2. 一次性安装所有核心依赖
```powershell
pip install -r requirements.txt
```

### 3. 安装 PyInstaller（打包工具）
```powershell
pip install pyinstaller
```

---

## 📋 方式二：逐个安装（更可控）

### 1. 激活虚拟环境
```powershell
.\venv\Scripts\Activate.ps1
```

### 2. 逐条安装核心依赖
```powershell
# PDF 处理
pip install PyMuPDF

# 数据处理和 Excel
pip install pandas openpyxl

# 二维码识别
pip install pyzbar Pillow

# 配置管理
pip install pydantic-settings python-dotenv
```

### 3. 安装打包工具
```powershell
pip install pyinstaller
```

---

## ✅ 验证安装

```powershell
python -c "import fitz, pyzbar, PIL, pandas, openpyxl, pydantic_settings; print('✓ 安装成功！')"
```

---

## 📦 打包程序

安装完成后，执行以下命令打包：

```powershell
# 带控制台的单文件版本（测试用）
pyinstaller --clean --onefile --console --name InvoiceGenius run.py

# 不带控制台的单文件版本（发布用）
pyinstaller --clean --onefile --windowed --name InvoiceGenius run.py
```

---

## 🔧 常见问题

### 激活脚本被禁止
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 网络连接失败
创建 `%APPDATA%\pip\pip.ini`：
```ini
[global]
index-url = https://pypi.tuna.tsinghua.edu.cn/simple
```

---

## 📊 依赖统计

- **核心依赖**: 7 个包
- **自动依赖**: ~10 个包
- **打包工具**: 1 个包（可选）
- **总计**: ~18 个包

---

**创建时间**: 2026-04-28  
**Python 版本**: 3.12.10  
**虚拟环境**: .venv (已创建)
