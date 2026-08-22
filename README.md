# GTA V Car Radio Music

> 上车自动播放，下车自动暂停 —— 用 PyLoaderV（Python）为 GTA V 实现"车载音乐"联动。
> 无需安装任何第三方 Python 库，仅使用标准库。

当玩家进入载具，脚本等效按下系统的**媒体播放键**；下车时等效按下**暂停键**。

> ### ⚠ 控制的是你电脑上的音乐播放器，不是游戏内电台
>
> 本脚本控制的是**电脑上正在运行的音乐软件**（网易云音乐、QQ音乐、酷狗、
> Spotify、浏览器网页音乐等），与游戏自带的电台（收音机）无关。
> 支持的播放器 = 支持 Windows"系统媒体键"的播放器
> （绝大多数主流播放器都支持，可用键盘 Fn+播放键 验证）。

兼容 GTA V **传承版（Legacy）**与**增强版（Enhanced）**。

---

## 目录

- [使用教程](#使用教程)
  - [功能特性](#功能特性)
  - [环境要求](#环境要求)
  - [安装步骤](#安装步骤)
  - [配置项](#配置项)
  - [使用说明](#使用说明)
  - [常见问题 FAQ](#常见问题-faq)
- [技术说明](#技术说明)
  - [工作原理](#工作原理)
  - [媒体键注入方案（含实测结论）](#媒体键注入方案含实测结论)
  - [防抖状态机与命令决策](#防抖状态机与命令决策)
  - [gta API 签名对照](#gta-api-签名对照)
  - [项目结构](#项目结构)

---

# 使用教程

## 功能特性

- 进入任意载具（驾驶/乘坐）→ 自动播放**电脑上的音乐播放器**（网易云音乐、QQ音乐、Spotify、浏览器网页音乐等）
- 离开载具 → 自动暂停音乐
- 不干预游戏内电台（收音机），游戏内音频完全不受影响
- 进出车动画期间**防抖**（连续 4 帧确认状态才触发，可配置），不误触发
- 游戏暂停菜单（Esc）打开时不触发
- 屏幕提示 + 日志记录（可分别开关）
- 热键手动重同步播放状态（默认 F8），解决"方向失步"
- 纯标准库实现（`ctypes`），零第三方依赖

## 环境要求

| 组件 | 说明 |
|---|---|
| GTA V | 传承版（Legacy）或 增强版（Enhanced）均可 |
| ScriptHookV | 版本需匹配游戏版本；Enhanced 需 **v1.0.1158.13 及以上** |
| PyLoaderV | 0.7。将 Python 3.12 运行时嵌入游戏 |

> 游戏文件版本查看方式：游戏根目录 `GTA5_Enhanced.exe` 属性 → 详细信息 → 文件版本（如 `1.0.1158.13`），ScriptHookV 官方页面会标明对应支持版本。

## 下载资源

> 下载优先级：**网盘打包版**（首选）→ **GitHub Releases**（备选）→ **官网单独下载**（兜底）。
> 网盘与 GitHub Releases 均为**一站式打包**（含 ScriptHookV、PyLoaderV、主脚本），省去到处找文件。

**首选：网盘打包版（蓝奏云，无需登录）**
包含全部所需文件：`ScriptHookV 3889.0/1158.13`（传承版+增强版通用）、`PyLoaderV 0.7`、`car_radio_music.py` 主脚本。

> https://wwbuf.lanzout.com/b00tcq84qh
> 提取码：`1234`（蓝奏云，无需登录）

**备选：GitHub Releases**
包含同样内容的一站式压缩包（与网盘打包版一致，网盘失效时使用）：

> https://github.com/SiverKing/GTA5_CarRadioMusicMod/releases

> 💡 **强烈建议使用打包版**：打包版内的 PyLoaderV `pyscript` 已预先清理，
> 高危示例脚本 `army_at_6stars.py`（6 星通缉刷兵，**在增强版上会导致游戏闪退**）
> 已改为 `.bak` 停用，开箱即用、无需额外处理。

**兜底：官网单独下载**

| 组件 | 官方地址 | 说明 |
|---|---|---|
| ScriptHookV | https://www.dev-c.com/gtav/scripthookv/ | 下载 zip 后取 `bin` 文件夹内文件 |
| PyLoaderV | https://www.gta5-mods.com/tools/pyloader-python-scripts-for-gta-v-enhanced | 页面下载 `pyloaderv-0.7`，取压缩包内文件 |
| 主脚本 | 本仓库 `car_radio_music.py` | 本项目根目录 |

> 注意：打包版内的 ScriptHookV 为 **3889.0/1158.13** 版本。若你的游戏更新到更高版本导致脚本失效，请到官网下载匹配版本替换。

## 安装步骤

> 以下均为 **游戏根目录**（`GTA5.exe` / `GTA5_Enhanced.exe` 所在目录）。
> 请先完全关闭游戏再操作，DLL 只在游戏启动时加载。
>
> 找游戏目录（Steam 版）：打开 Steam → 右键游戏 → **管理** → **浏览本地文件**。

### 第 1 步：安装 ScriptHookV

1. 下载：优先[网盘打包版](#下载资源)（内含 ScriptHookV）；网盘失效则从官方 [Script Hook V](https://www.dev-c.com/gtav/scripthookv/) 下载 zip（含 ASI 加载器）。
2. 解压后进入 `bin` 文件夹，按你的游戏版本复制：

| 游戏版本 | 需要复制的文件 | 说明 |
|---|---|---|
| **传承版 Legacy** | `ScriptHookV.dll`、`dinput8.dll` | `dinput8.dll` 即 ASI 加载器 |
| **增强版 Enhanced** | `ScriptHookV.dll`、`xinput1_4.dll`、`args.txt` | **`xinput1_4.dll` 才是 Enhanced 的 ASI 加载器**；`args.txt` 用于禁用内置反作弊 BattlEye |

> 为什么增强版不用 `dinput8.dll`？增强版游戏进程**不再加载** `dinput8.dll`（详见[技术说明](#媒体键注入方案含实测结论)下方"Enhanced 的 ASI 加载机制"）。若缺失 `xinput1_4.dll` 与 `args.txt`，脚本会静默不生效且无任何日志。

### 第 2 步：安装 PyLoaderV

优先使用[网盘打包版](#下载资源)（内含 PyLoaderV 0.7）；网盘失效则到 [PyLoaderV 官方页面](https://www.gta5-mods.com/tools/pyloader-python-scripts-for-gta-v-enhanced) 下载。

把 PyLoaderV 0.7 压缩包解压后，复制以下内容到游戏根目录：

```
PyloaderV.asi        ← 加载器主程序
PyloaderV.ini        ← 配置（重载键、日志等）
pyscript/            ← 放 .py 脚本的文件夹（连同示例一起复制即可）
shvpy_runtime/       ← 嵌入式 Python 3.12 运行时（不要改名）
```

> 自带示例 `hello.py`、`vehicle_demo.py` 可保留可删除，不影响功能。

> ⚠ **如果是从 PyLoaderV 官网（gta5-mods.com）下载的**，其 `pyscript\` 自带示例脚本，
> 请务必删除（或改为 `.bak` 后缀），**尤其是 `army_at_6stars.py`**——
> 它会持续刷兵并对实体调用大量原生函数，在增强版（Enhanced）上**实测会导致游戏闪退**。
> 使用本项目的网盘/GitHub Releases 打包版则无需处理（已预先停用）。

### 第 3 步：放置本脚本

把 `car_radio_music.py` 复制到游戏根目录的 `pyscript\` 文件夹内。

### 第 4 步：启动与验证

1. 启动游戏，进入**故事模式**（ScriptHookV 在 GTA 在线模式会主动关闭游戏，请勿在在线模式使用）。
2. 进入游戏后应看到加载提示；按 `F9` 可热重载所有脚本（PyloaderV.ini 可改键）。
3. 确认游戏根目录出现日志：`ScriptHookV.log`、`PyloaderV.log`。
4. 打开音乐软件（网易云 / QQ音乐 / Spotify / 浏览器等，需支持系统媒体键），上车 / 下车测试。

## 配置项

全部配置位于 `car_radio_music.py` 文件顶部，修改后进游戏按 `F9` 热重载生效。

| 常量 | 默认值 | 说明 |
|---|---|---|
| `DEBOUNCE_FRAMES` | `4` | 防抖帧数：连续 N 帧确认同一状态才触发（3~5 推荐） |
| `MEDIA_MODE` | `"vk"` | 媒体命令方式，见[技术说明](#媒体键注入方案含实测结论)。`"vk"`（默认，实测有效）或 `"appcommand"`（实验性） |
| `USE_MAP_VIRTUAL_KEY` | `True` | 仅 `"appcommand"` 模式：是否用 `MapVirtualKeyW(命令码, 3)` 转换 wScan |
| `MANAGED_PLAYING_INIT` | `None` | 加载时认为音乐的播放状态：`None`=未知（首次进车强制发一次播放）；`True`/`False`=可信初始状态 |
| `NOTIFY_ENABLED` | `True` | 上车/下车时屏幕提示（`gta.ui.notify`） |
| `PAUSE_MENU_GUARD` | `True` | 游戏暂停菜单（Esc）打开时不触发任何命令 |
| `LOG_ENABLED` | `True` | 记录到 `PyloaderV.log` |
| `RESYNC_ENABLED` / `RESYNC_VK` | `True` / `0x77` (F8) | 手动重置播放状态的热键（解决方向失步） |

## 使用说明

- **F9**：热重载全部脚本（修改配置或代码后使用）
- **F8**：重置"我们管理的播放状态"为未知，下次进车会强制发一次播放
- 屏幕提示：`~g~音乐播放` / `~y~音乐已暂停`
- 日志：`PyloaderV.log`（与 `PyloaderV.asi` 同目录），所有 `gta`/`ctypes` 调用失败只记日志、不弹窗

> 前置条件：电脑上需有正在运行且**支持系统媒体键**的音乐播放器
> （如网易云音乐、QQ音乐、Spotify、浏览器网页播放）。可用键盘
> 的 Fn+播放键 快速验证：能控制播放/暂停即可。

> 💡 **建议关闭游戏内电台**：进游戏后 暂停菜单 → 设置 → **游戏** → **声音** → **电台**
> 设为 **无电台**，否则游戏自带电台会和你的音乐软件**重复播放**。
> 注意：增强版的设置界面为 设置 → 游戏 → 声音（路径相同）。

## 常见问题 FAQ

**Q：进游戏完全没反应，也没有任何日志？**
A：说明 ASI 加载链没跑起来。按顺序检查：
1. 游戏根目录是否存在 `ScriptHookV.log`（游戏启动后应生成）——没有则 ScriptHookV 未加载：
   - 增强版：确认 `xinput1_4.dll` 和 `args.txt` 已复制（`dinput8.dll` 在增强版无效！）
   - 传承版：确认 `dinput8.dll` 已复制
   - 检查 ScriptHookV 版本是否匹配当前游戏版本
2. 有 `ScriptHookV.log` 但无 `PyloaderV.log`：确认 `PyloaderV.asi`、`shvpy_runtime/` 就位。
3. 有 `PyloaderV.log` 但脚本未加载：查看日志中的语法错误，确认 `pyscript\car_radio_music.py` 路径正确。

**Q：游戏玩着玩着闪退？**
A：最常见原因是 PyLoaderV 自带的示例脚本 `army_at_6stars.py`（6 星通缉刷兵）——增强版上**实测会导致闪退**。将其从 `pyscript\` 删除（或改为 `.bak` 后缀）即可。使用本项目打包版（网盘/GitHub Releases）无需处理，已预先停用。

**Q：方向反了（该播的暂停了、该停的播了）？**
A：Windows 只有"播放/暂停切换键"，脚本靠维护的播放状态保证方向。若你手动切过音乐状态（或手机/浏览器播放），状态会失步。按 **F8** 重置，下次进车会强制发一次播放；也可设置 `MANAGED_PLAYING_INIT = True/False` 匹配实际状态。

**Q：音乐软件不响应？**
A：确认音乐软件支持系统媒体键（先手动按键盘上的 Fn+播放键/媒体键试试，能控制就行）。SendInput 注入的键与真实按键完全等效。

**Q：控制的是游戏内电台吗？**
A：不是。本脚本控制的是**电脑上的音乐播放器**（网易云音乐、QQ音乐、Spotify、浏览器等），游戏内电台/收音机不受任何影响。若电脑上没有正在运行的音乐软件，或软件不支持系统媒体键，则不会有任何效果。

**Q：游戏内电台和音乐软件同时响？**
A：把游戏电台关掉即可：暂停菜单 → 设置 → 游戏 → 声音 → 电台 → 选"无电台"。

**Q：`PyloaderV.log` 出现 `send_key: SendInput 异常`？**
A：SendInput 被拦截（如游戏以管理员身份运行、杀毒软件/反作弊 UIPI 限制）。请让游戏与脚本以相同权限运行。

**Q：杀毒软件报毒 / 文件被删？**
A：`dinput8.dll`、`xinput1_4.dll`、`PyloaderV.asi` 等加载器常被误报。请从官方渠道下载并在杀毒软件中放行。

**Q：进入 GTA 在线模式？**
A：ScriptHookV 检测到在线模式会主动关闭游戏。本脚本仅用于故事模式 / 单人游戏。

---

# 技术说明

## 工作原理

```
on_tick（每帧）
   │  PAUSE_MENU_GUARD：暂停菜单打开 → 跳过
   ▼
读取玩家状态：gta.player.current().ped.is_in_vehicle()
   ▼
防抖状态机 debounce_state()：连续 DEBOUNCE_FRAMES 帧同一状态才确认
   ▼ （确认到状态切换）
命令决策 decide_command()：期望状态（在车=播放 / 下车=暂停）≠ 管理状态 → 发命令
   ▼
send_media_command() → ctypes.SendInput 注入媒体键（DOWN + UP 各一次）
   ▼
更新管理状态 _managed_playing = 确认值
```

- 轮询间隔：`INTERVAL_MS = 0`（每帧），单个原生调用开销可忽略
- 玩家不可用（加载/死亡切换，`PLAYER_PED_ID` 返回 0）时跳过本帧，不计入防抖
- 所有 `gta` 调用与 `ctypes` 调用均包 `try/except`，失败仅记日志

## 媒体键注入方案（含实测结论）

### 结论

Windows 没有可注入的"独立播放/暂停"虚拟键，**唯一可靠途径是注入 `VK_MEDIA_PLAY_PAUSE`（0xB3）切换键**，方向正确性由脚本维护的播放状态保证（仅当"期望方向 ≠ 当前管理状态"时按下）。默认 `MEDIA_MODE = "vk"` 即此方案。

### 原方案（APPCOMMAND 扫描码通道）为何失效

初版设计尝试用 `SendInput` 的 `KEYEVENTF_SCANCODE` 通道直接发送 APPCOMMAND 独立命令（`wScan = MapVirtualKey(命令码, 3)` + `KEYEVENTF_SCANCODE|KEYEVENTF_EXTENDEDKEY`，`APPCOMMAND_MEDIA_PLAY=46` / `PAUSE=47`），以彻底规避状态失步。经本机（Windows 10/11 x64）低层键盘钩子（`WH_KEYBOARD_LL`）实测，系统把 `wScan` 当作**硬件扫描码**解码，结果如下：

| 注入方式 | 系统解码结果 | 结论 |
|---|---|---|
| `wScan=MapVirtualKey(46,3)` + SCANCODE + EXTENDED | `VK 0xFF`（无效） | 无效 |
| `wScan=46`（PLAY）+ SCANCODE | `VK 0x43`（字母 C） | 会打出 "C" |
| `wScan=46` + SCANCODE + EXTENDED | `VK 0xAE`（音量减） | 会降低音量 |
| `wScan=14`（原"PLAY"）+ SCANCODE | `VK 0x08`（退格） | 会在聊天框删字 |
| `wScan=47`（PAUSE） | `VK 0xFF`（无效） | 无效 |
| **`wVk=0xB3` + `wScan=0` + 无标志** | **`VK 0xB3`（播放/暂停键）** | **有效（本脚本默认）** |
| `wScan=0x22` + SCANCODE + EXTENDED（硬件扫描码 E0 22） | `VK 0xB3` | 有效（等效真实按键） |

> 注意：`APPCOMMAND_MEDIA_PLAY=46`、`APPCOMMAND_MEDIA_PAUSE=47`、`APPCOMMAND_MEDIA_PLAY_PAUSE=14`（WinUser.h）——`14` 是切换键而非独立播放。原方案描述的"PLAY=14"为误传。
> 代码中保留了 `MEDIA_MODE = "appcommand"` 分支（按原规格实现，含 `MapVirtualKeyW` 转换），仅供实验，默认关闭。

### Enhanced 的 ASI 加载机制

实测解析 `GTA5_Enhanced.exe`（v1.0.1158.13）PE 导入表：**不再导入 `dinput8.dll`**，因此传承版的经典加载器在增强版上永远不会被加载（无任何日志、静默失效）。增强版游戏**静态导入 `XINPUT1_4.dll`**，故 ScriptHookV 官方包为其提供了 `xinput1_4.dll` 代理 DLL：放至游戏根目录后，Windows 优先从应用目录加载同名 DLL，加载器随即接管并加载全部 `.asi` 插件。此外增强版内置 BattlEye 反作弊，官方包同时提供 `args.txt`（`-nobattleye -noBE`）将其禁用——两者缺一不可。

## 防抖状态机与命令决策

纯逻辑函数（不依赖 `gta` / `ctypes`），可在游戏外直接单测：

```python
def debounce_state(observed, state, threshold=DEBOUNCE_FRAMES):
    """观察值连续 threshold 帧不变才算确认切换。
    返回 (changed, confirmed)；首帧仅记录基准，不触发。"""

def decide_command(in_car, managed_playing):
    """根据确认后的载具状态与管理播放状态，决定语义命令。
    返回 "PLAY" / "PAUSE" / None（不发）。"""
```

关键语义：

- **防抖**：观察值与 `pending` 不同则重置计数；计数达到 `threshold` 且与 `confirmed` 不同才确认并返回 `changed=True`，此后稳定帧不再触发。进出车动画期间的抖动帧会被自然过滤。
- **决策**：`managed_playing` 为 `None`（未知）时进车强制 `PLAY`（保证"上车自动播放"成立），下车不动作；否则仅在"在车且非播放 → PLAY"、"下车且播放 → PAUSE"时返回命令，其余情况 `None`。
- 发送成功后 `_managed_playing = confirmed`；发送失败保持原状态（下次不会重复刷命令）。

## gta API 签名对照

以下签名均已对照 PyLoaderV 0.7 随包源码（`shvpy_runtime/pylib/gta/*.py`）核对：

| 使用 | 定义 | 源码位置 |
|---|---|---|
| `gta.player.current()` | `Player(PLAYER_ID())` | `player.py:47` |
| `Player.ped` | `Ped(PLAYER_PED_ID())` | `player.py:27` |
| `Ped.is_in_vehicle(None)` | `IS_PED_IN_ANY_VEHICLE(handle, False)` → bool | `ped.py:56` |
| `IS_PED_IN_ANY_VEHICLE(ped, atGetIn)` | 原生函数 | `natives/ped.py:1084` |
| `IS_PAUSE_MENU_ACTIVE()` | 原生函数（HUD 命名空间） | `natives/hud.py:1108` |
| `gta.log(level, message)` | 日志，level ∈ debug/info/warn/error | 内置模块 |
| `gta.ui.notify(message)` | 左上角 ticker 提示，支持 `~g~` 等颜色码 | `ui.py:15` |

回调约定（PyLoaderV 宿主调用）：`on_start()`、`on_tick()`（周期由模块级 `INTERVAL_MS` 决定，`0`=每帧）、`on_key_down(vk, down, shift, ctrl, alt)`、`on_aborted()`。

## 项目结构

```
├── car_radio_music.py     # 主脚本：纯逻辑 + ctypes 媒体命令 + gta 回调
├── 使用说明.txt           # 面向新手用户的图文安装教程
└── README.md              # 本文档
```

部署时只需将 `car_radio_music.py` 复制到游戏根目录 `pyscript\`。

---

## 免责声明

本脚本仅用于单机故事模式。ScriptHookV 与 PyLoaderV 均为第三方工具，使用风险自负；
请勿在 GTA 在线模式下使用，可能导致封禁。

---

## 版权声明

Copyright (c) 2026 SiverKing — https://github.com/SiverKing/GTA5_CarRadioMusicMod

本项目（含 `car_radio_music.py` 及文档）采用 **MIT License** 授权：

- 允许自由使用、复制、修改、合并、发布、分发、再许可和/或出售本软件副本
- 允许他人基于本项目开发衍生作品
- 必须保留上述版权声明与许可声明
- 本软件按"现状"提供，作者不承担任何明示或默示的担保责任（详见上方免责声明）

第三方组件版权归其各自作者所有：
- ScriptHookV © Alexander Blade，官方发布渠道：dev-c.com
- PyLoaderV © 其作者，官方发布渠道：gta5-mods.com
- 游戏本体 © Rockstar Games

---

## 致谢

本项目建立在以下优秀开源/免费工具之上，特此鸣谢：

| 组件 | 作者 | 说明 |
|---|---|---|
| **ScriptHookV** | Alexander Blade | 让 GTA V 得以运行自定义 `.asi` 脚本的基础框架，本项目的运行基石 |
| **PyLoaderV** | 社区开发者 | 将 Python 3.12 嵌入 GTA V，让脚本能用纯 Python 编写 |

向以上两位开发者以及 GTA 单机模组社区致敬。如果你喜欢他们的工作，请前往官方页面
（dev-c.com、gta5-mods.com）为它们点赞支持。
