# 《FLOWERS 春篇》Windows 11 解压、排错与脱壳运行指南

> **核心结论**：本问题的根本解决办法**只需使用第 4 节的最终方案（完整提取 6 个内嵌文件 + 无壳版 `FLOWERS_CHS_new.exe`）**，与 DirectX / VC++ 运行库、Locale Emulator 以及是否使用纯英文路径**均无关**。

---

## 1. 压缩包解压
- 原压缩包 `FLOWERS 春篇.7z` 与 `[140418][Innocent Grey] FLOWERS 春篇.rar` 已分别解压。
- 首次运行前需双击安装目录下的 `FLOWERS.TTF` 字体，否则游戏内文字无法正常显示。

---

## 2. 试错排查经历（均未能解决汉化版崩溃）
在定位到真正原因前，曾依次尝试以下常规排查手段，但 `FLOWERS_CHS.exe` 依然报 `Microsoft Visual C++ Runtime Library: Runtime Error!`（事件日志异常代码 `0x40000015`，偏移 `0x00021c45`）：
1. **改纯英文路径**：将中文目录改为 `FLOWERS_7z` / `FLOWERS_rar` —— 依然报错。
2. **补齐运行库**：检查 DirectX 9（`d3dx9_43.dll`）已存在，并通过 `winget` 补装 VC++ 2010 / 2012 / 2013 (x86) —— 依然报错。
3. **使用 Locale Emulator（日语环境）**：下载并安装 `Locale.Emulator.2.5.0.1`，通过 `LEProc.exe` 以日语环境启动 `FLOWERS_CHS.exe` —— 依然报错（但日文原版 `FLOWERS.exe` 可正常启动）。
4. **兼容模式与管理员权限**：开启 Windows 8 兼容模式 + 以管理员身份运行 —— 依然报错。
5. **关闭系统内存保护（Exploit Protection）**：在管理员 PowerShell 中通过 `Set-ProcessMitigation` 关闭 `FLOWERS_CHS.exe` 的 `DEP` 与 `ForceRelocateImages` —— 依然报错。

---

## 3. 根本原因
- `FLOWERS_CHS.exe` 使用 **2016 年老版本 Enigma Virtual Box（`.enigma1` / `.enigma2`）** 封壳，其虚拟文件系统 Hook 与新版 Windows 11 底层 API 不兼容，导致启动即崩溃。
- 即使在不使用 Locale Emulator、且位于非纯英文路径（如 `D:\Galgame\flowers\FLOWERS_中文测试\`），和不含2.4运行库的情况下，只要去掉该 EVB 外壳并完整释放内嵌文件即可正常运行。

---

## 4. 最终解决方案（脱壳 + 完整资源提取）
1. **完整提取内嵌汉化资源（共 6 个文件）**
   - 从 `FLOWERS_CHS.exe` 的 `.enigma1` 节区提取全部 6 个文件到游戏目录：
     - `data00.iga`（1,434,853 字节）— 汉化脚本
     - `data01.iga`（5,702,457 字节）— 立绘补丁
     - `data02.iga`（1,600,227 字节）— 背景补丁
     - `data03.iga`（9,537,735 字节）— UI / 标题按钮 / 存档界面（此前漏提会导致标题按钮白块、无文字）
     - `data04.iga`（7,124,837 字节）— 音频补丁
     - `IGPatch.dll`（148,480 字节）— 汉化补丁核心库
2. **生成无壳主程序 `FLOWERS_CHS_new.exe`**
   - 基于可正常运行的日文原版 `FLOWERS.exe`，关闭 ASLR（清除 `IMAGE_DLLCHARACTERISTICS_DYNAMIC_BASE`），并添加 `.patch` 节区在入口处调用 `LoadLibraryA("IGPatch.dll")` 后跳转回原版入口 `0x176d0`，彻底绕过 Enigma Virtual Box 外壳。
3. **高 DPI 缩放设置（可选，若遇黑屏/渲染异常）**
   - 右键 `FLOWERS_CHS_new.exe` → **属性** → **兼容性** → **更改高 DPI 设置** → 勾选 **“替代高 DPI 缩放行为”**（缩放执行：**应用程序**）。

---

## 5. 日常使用与注意事项
- **启动游戏**：直接双击运行 `FLOWERS_CHS_new.exe` 即可（无需 Locale Emulator，也不限制纯英文路径）。
- **存档位置**：汉化版存档与配置保存在 `save_chs\`，日文原版保存在 `save\`，两者互不通用。
- **若遇到画面卡死/无法关闭**：按 `Ctrl + Shift + Esc` 打开任务管理器结束 `FLOWERS_CHS_new.exe` 即可。
