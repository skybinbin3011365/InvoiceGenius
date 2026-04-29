# 📦 票智汇 - 快速打包命令

## ✅ 打包配置已完成

- **入口文件**: `run.py` ✓
- **配置文件**: `InvoiceGenius.spec` ✓
- **虚拟环境**: `venv` ✓

---

## 🚀 一键打包命令

### 方式 1: 使用 spec 文件（推荐）

```powershell
# 进入项目目录
cd e:\Python\Python3.12\my_python_project\票智汇

# 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 打包（带控制台 - 测试用）
pyinstaller --clean InvoiceGenius.spec

# 打包（不带控制台 - 发布用）
# 需先修改 spec 文件第 83 行：console=False
pyinstaller --clean InvoiceGenius.spec
```

### 方式 2: 直接命令行

```powershell
# 进入项目目录
cd e:\Python\Python3.12\my_python_project\票智汇

# 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 打包带控制台的单文件版本（测试用）
pyinstaller --clean --onefile --console --name InvoiceGenius run.py

# 打包不带控制台的单文件版本（发布用）
pyinstaller --clean --onefile --windowed --name InvoiceGenius run.py
```

---

## 📁 打包结果

```
dist/InvoiceGenius.exe  ← 生成的可执行文件
```

---

## ⚡ 快速验证

```powershell
# 查看生成的文件
ls dist\

# 测试运行
.\dist\InvoiceGenius.exe
```

---

## 🔧 常见错误解决

### 错误："Script file 'run.py' does not exist"

**原因**: 不在项目根目录

**解决**:
```powershell
cd e:\Python\Python3.12\my_python_project\票智汇
```

### 错误："No module named 'xxx'"

**原因**: 虚拟环境未激活或依赖未安装

**解决**:
```powershell
# 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 安装依赖
pip install -r requirements.txt
```

---

## 📊 打包配置说明

### InvoiceGenius.spec

- **第 9 行**: `['run.py']` - 入口文件
- **第 76 行**: `name='InvoiceGenius'` - 程序名称
- **第 83 行**: `console=True` - 是否显示控制台
  - `True` = 显示控制台（测试用）
  - `False` = 不显示控制台（发布用）

### 包含的依赖

✓ PyMuPDF (fitz) - PDF 处理  
✓ pyzbar - 二维码识别  
✓ Pillow (PIL) - 图像处理  
✓ tkinter - GUI 界面  
✓ socket, select, errno - 网络支持  
✓ threading, queue - 多线程支持  

### 排除的依赖

✗ PySide6, PyQt5 等其他 GUI 框架  
✗ torch, tensorflow 等机器学习库  
✗ scipy, sklearn 等科学计算库  
✗ 数据库驱动  
✗ Jupyter 相关  

---

## 📝 完整打包流程

```powershell
# 1. 进入项目目录
cd e:\Python\Python3.12\my_python_project\票智汇

# 2. 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 3. 清理之前的构建
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }

# 4. 打包（带控制台）
pyinstaller --clean InvoiceGenius.spec

# 5. 查看结果
ls dist\

# 6. 测试运行
.\dist\InvoiceGenius.exe
```

---

## ✅ 验证清单

打包前：
- [ ] 虚拟环境已激活
- [ ] 在项目根目录下
- [ ] run.py 存在
- [ ] InvoiceGenius.spec 存在

打包后：
- [ ] dist/InvoiceGenius.exe 已生成
- [ ] 程序可以正常启动
- [ ] 功能测试通过

---

**快速参考**: 保存此文件以便快速查看打包命令
