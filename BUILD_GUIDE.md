# 票智汇 - 打包指南

## 📦 打包配置文件已创建

**带控制台版本**: [`InvoiceGenius.spec`](file:///e:/Python/Python3.12/my_python_project/票智汇/InvoiceGenius.spec)

**无控制台版本**: [`InvoiceGenius_NoConsole.spec`](file:///e:/Python/Python3.12/my_python_project/票智汇/InvoiceGenius_NoConsole.spec)

**入口文件**: [`run.py`](file:///e:/Python/Python3.12/my_python_project/票智汇/run.py)

**应用图标**: [`InvoiceGenius.ico`](file:///e:/Python/Python3.12/my_python_project/票智汇/InvoiceGenius.ico)

---

## ✅ 打包前准备

### 1. 确认虚拟环境已激活

```powershell
# 检查是否已激活虚拟环境
# 激活后命令行前缀会显示 (venv)
```

如果未激活，执行：

```powershell
.\venv\Scripts\Activate.ps1
```

### 2. 确认在项目根目录

```powershell
# 查看当前目录
pwd

# 应该显示：e:\Python\Python3.12\my_python_project\票智汇
```

如果不在项目目录，执行：

```powershell
cd e:\Python\Python3.12\my_python_project\票智汇
```

### 3. 验证文件存在

```powershell
# 检查 run.py 是否存在
ls run.py

# 检查 spec 文件是否存在
ls InvoiceGenius.spec
ls InvoiceGenius_NoConsole.spec
```

---

## 🚀 打包命令

### 方式一：使用 spec 文件（推荐）

```powershell
# 带控制台的单文件版本（测试用 - 可以看到详细日志）
pyinstaller --clean InvoiceGenius.spec

# 不带控制台的单文件版本（发布用 - 无控制台窗口）
pyinstaller --clean InvoiceGenius_NoConsole.spec
```

### 方式二：使用命令行参数

```powershell
# 带控制台的单文件版本（测试用）
pyinstaller --clean --onefile --console --name InvoiceGenius_Console --icon=InvoiceGenius.ico run.py

# 不带控制台的单文件版本（发布用）
pyinstaller --clean --onefile --windowed --name InvoiceGenius --icon=InvoiceGenius.ico run.py
```

---

## 📁 打包结果

打包完成后，会在以下位置生成文件：

```
票智汇/
├── build/                        ← 临时构建文件（可删除）
├── dist/                         ← 生成的可执行文件
│   ├── InvoiceGenius_Console.exe ← 带控制台版本（测试用）
│   └── InvoiceGenius.exe         ← 无控制台版本（发布用）
├── InvoiceGenius.spec            ← 带控制台版本打包配置
├── InvoiceGenius_NoConsole.spec  ← 无控制台版本打包配置
├── InvoiceGenius.ico             ← 应用图标
└── run.py                        ← 入口文件
```

### 测试程序

```powershell
# 运行带控制台的版本（查看日志）
.\dist\InvoiceGenius_Console.exe

# 运行无控制台的版本（正式使用）
.\dist\InvoiceGenius.exe
```

---

## 🔧 常见问题解决

### 问题 1: "Script file 'run.py' does not exist"

**原因**: 当前目录不正确

**解决方案**:

```powershell
# 1. 进入项目根目录
cd e:\Python\Python3.12\my_python_project\票智汇

# 2. 验证文件存在
ls run.py

# 3. 重新执行打包
pyinstaller --clean InvoiceGenius.spec
```

### 问题 2: "No module named 'xxx'"

**原因**: 虚拟环境未激活或依赖未安装

**解决方案**:

```powershell
# 1. 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 2. 安装依赖
pip install -r requirements.txt

# 3. 重新打包
pyinstaller --clean InvoiceGenius.spec
```

### 问题 3: 打包后程序无法启动

**原因**: 缺少依赖或打包配置不完整

**解决方案**:

1. 检查 spec 文件中的 `hiddenimports` 是否包含所有必需的模块
2. 使用带控制台的版本查看详细错误信息
3. 检查程序日志输出

### 问题 4: "Failed to load dynlib/dll 'libiconv.dll'"

**原因**: pyzbar 的 DLL 文件未正确打包

**解决方案**:

spec 文件已配置自动复制 DLL 文件，确保虚拟环境中已安装 pyzbar：

```powershell
pip install pyzbar
```

---

## 📊 打包配置说明

### InvoiceGenius.spec 关键配置

```python
# 入口文件
['run.py']

# 应用程序名称（生成的 exe 文件名）
name='InvoiceGenius_Console'

# 是否显示控制台窗口
console=True  # 带控制台版本

# 是否单文件
# 使用 --onefile 参数或 spec 文件配置

# 图标配置
icon='InvoiceGenius.ico'
```

### InvoiceGenius_NoConsole.spec 关键配置

```python
# 应用程序名称
name='InvoiceGenius'

# 是否显示控制台窗口
console=False  # 无控制台版本

# 图标配置
icon='InvoiceGenius.ico'
```

### 包含的依赖

spec 文件中已配置以下必需依赖：

- **fitz** (PyMuPDF) - PDF 处理
- **pyzbar** - 二维码识别
- **PIL** (Pillow) - 图像处理
- **tkinter** - GUI 界面
- **dotenv** - 环境变量配置

### 排除的依赖

为减小文件大小，已排除以下不必要的库：

- PySide2, PySide6, PyQt5, PyQt6 (其他 GUI 框架)
- torch, tensorflow, keras (机器学习库)
- scipy, sklearn (科学计算库)
- IPython, Jupyter (交互式工具)
- pydantic_settings, pydantic_core (已移除依赖)

---

## 🎯 打包最佳实践

### 1. 先测试后发布

```powershell
# 步骤 1: 打包带控制台的版本（测试）
pyinstaller --clean InvoiceGenius.spec

# 步骤 2: 测试运行
.\dist\InvoiceGenius_Console.exe

# 步骤 3: 确认无误后，打包发布版本
pyinstaller --clean InvoiceGenius_NoConsole.spec
```

### 2. 清理临时文件

```powershell
# 删除构建缓存
Remove-Item -Recurse -Force build
Remove-Item -Recurse -Force dist

# 重新打包
pyinstaller --clean InvoiceGenius.spec
```

### 3. 验证文件大小

```powershell
# 查看生成的 exe 文件大小
ls dist\*.exe

# 预期大小：约 50-100 MB（单文件模式）
```

---

## 📝 完整的打包流程（复制粘贴）

```powershell
# 1. 进入项目目录
cd e:\Python\Python3.12\my_python_project\票智汇

# 2. 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 3. 验证文件存在
ls run.py
ls InvoiceGenius.spec
ls InvoiceGenius_NoConsole.spec

# 4. 清理之前的构建（如果有）
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }

# 5. 打包带控制台的版本（测试）
pyinstaller --clean InvoiceGenius.spec

# 6. 打包无控制台的版本（发布）
pyinstaller --clean InvoiceGenius_NoConsole.spec

# 7. 查看打包结果
ls dist\

# 8. 测试运行（可选）
.\dist\InvoiceGenius_Console.exe
```

---

## ✅ 验证清单

打包前请确认：

- [ ] 虚拟环境已激活
- [ ] 在项目根目录下
- [ ] run.py 文件存在
- [ ] InvoiceGenius.spec 文件存在
- [ ] InvoiceGenius_NoConsole.spec 文件存在
- [ ] InvoiceGenius.ico 图标文件存在
- [ ] 所有依赖已安装（`pip list` 检查）

打包后请确认：

- [ ] dist 目录生成了 InvoiceGenius_Console.exe
- [ ] dist 目录生成了 InvoiceGenius.exe
- [ ] 文件大小合理（约 50-100 MB）
- [ ] 程序可以正常启动
- [ ] GUI 界面显示正常
- [ ] 功能测试通过
- [ ] 应用图标显示正确

---

**创建时间**: 2026-04-29  
**版本**: 1.1.0  
**入口文件**: run.py  
**配置文件**: InvoiceGenius.spec, InvoiceGenius_NoConsole.spec  
**输出目录**: dist/
