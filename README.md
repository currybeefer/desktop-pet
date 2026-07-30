# 桌面宠物 (Desktop Pet)

让你的桌面充满生机！自定义角色在桌面上随意爬行，自动避开打开的窗口。

## 特性

- **自定义角色**：通过配置向导上传照片创建角色，支持多帧动画
- **智能避窗**：自动检测桌面窗口位置，不会跑到窗口下面
- **透明显示**：无边框透明窗口，始终置顶，不影响正常操作
- **拖拽互动**：鼠标拖拽角色移动，右键弹出互动菜单
- **即开即用**：打包成单文件 exe，双击运行，无需安装

## 快速开始（下载 exe）

如果你直接拿到了 `DesktopMonkeyPet.exe`：

1. **双击** `DesktopMonkeyPet.exe` 运行
2. **首次运行**自动弹出配置向导，点击「+ 添加角色」上传照片创建角色
3. 点击「开始!」，角色出现在桌面上开始爬行
4. **右键**桌面空白处或托盘图标打开菜单，可管理角色或退出

> 角色图片会保存在 exe 同目录下的 `assets/` 文件夹中，配置信息保存在 `pets_config.json`，删除这两个文件可重置所有配置。

## 从源码构建

如果你有 Python 环境，也可以从源码直接运行或打包：

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 直接运行（不打包）
```bash
python main.py
```

### 3. 打包成 exe
```bash
build.bat
```

双击运行项目根目录下的 `build.bat`，等待命令行执行完毕。

打包完成后，在 `dist/` 文件夹中找到 `DesktopMonkeyPet.exe`，这就是最终的单文件程序。

你可以把这个 `dist/DesktopMonkeyPet.exe` 复制到任何 Windows 电脑上直接运行，**不需要安装 Python 或任何依赖**。

## 文件结构

```
desktop_pet/
├── main.py              # 主程序
├── config_wizard.py     # 配置向导
├── requirements.txt     # 依赖列表
├── build.bat            # 打包脚本（双击运行即可打包）
├── icon.ico             # 程序图标
├── README.md            # 说明文档
└── assets/              # 角色图片资源
```

## 系统要求

- Windows 10 / Windows 11
- 打包后无需任何运行环境
