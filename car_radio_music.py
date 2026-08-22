# -*- coding: utf-8 -*-
"""
car_radio_music.py — GTA V (Enhanced / Legacy) + PyloaderV 0.7
上车自动播放 / 下车自动暂停音乐

Copyright (c) 2026 SiverKing
https://github.com/SiverKing/GTA5_CarRadioMusicMod

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

原理：
    on_tick 每帧轮询玩家是否在载具内（gta 高层 API Ped.is_in_vehicle()），
    连续 DEBOUNCE_FRAMES 帧确认同一状态才算一次切换（防进出车动画误触发），
    确认切换后通过 ctypes 调用 SendInput 模拟系统媒体键，让当前媒体会话
    （网易云音乐 / QQ音乐 / Spotify / 浏览器等）播放或暂停。

安装：
    把本文件复制到 GTA5 根目录的 pyscript\\ 文件夹，进游戏按 F9 热重载
    （或重启游戏）。日志写在 PyloaderV.log（与 PyloaderV.asi 同目录）。

关于媒体键方案（重要）：
    Windows 没有"独立播放/暂停"的虚拟键，只有切换键 VK_MEDIA_PLAY_PAUSE(0xB3)，
    且 SendInput 的 APPCOMMAND 扫描码通道（wScan=APPCOMMAND 值）经实测会解码成
    错误按键（46→音量减、14→退格、47→无效），所以默认走 VK 切换键方案，
    方向正确性由脚本维护的"播放状态"变量保证：仅在期望方向与实际不符时按键。
    详细实测数据见项目 README.md 附录。

模块内纯逻辑（debounce_state / decide_command）不依赖 gta，
可在游戏外的 Python 环境中直接调用/验证。
"""

try:
    import gta                      # PyloaderV 内置模块（游戏内才有）
    # 注意：宿主不会自动把 pylib 子模块挂到 gta 上，
    # 必须显式导入，否则 gta.player 等属性不存在（AttributeError）
    from gta import player
    from gta import ui
    from gta.natives.hud import IS_PAUSE_MENU_ACTIVE
except Exception:
    gta = player = ui = IS_PAUSE_MENU_ACTIVE = None   # 游戏外（单测）环境

import ctypes

# ============================================================================
# 可配置项（改完在游戏里按 F9 生效）
# ============================================================================

DEBOUNCE_FRAMES = 4                 # 防抖：连续 N 帧同一状态才算切换（3~5 建议）
MEDIA_MODE = "vk"                   # 媒体命令方式：
                                    #   "vk"         默认，VK_MEDIA_PLAY_PAUSE 切换键（实测有效）
                                    #   "appcommand" 实验性，SendInput 扫描码通道发 APPCOMMAND
                                    #                （现代 Windows 上实测失效，见模块头注释）
USE_MAP_VIRTUAL_KEY = True          # 仅 "appcommand" 模式：是否用 MapVirtualKeyW(命令码,3) 转换 wScan
MANAGED_PLAYING_INIT = None         # 脚本加载时认为音乐的播放状态：
                                    #   None=未知（首次进车会强制发一次"播放"）
                                    #   True=正在播放 / False=已暂停（可信时才用）
NOTIFY_ENABLED = True               # 上车/下车时屏幕提示（gta.ui.notify）
PAUSE_MENU_GUARD = True             # 游戏暂停菜单（Esc 菜单）打开时不触发任何命令
LOG_ENABLED = True                  # 用 gta.log 记录状态变化与错误
RESYNC_ENABLED = True               # 允许用热键（默认 F8）重置播放状态，解决方向失步
RESYNC_VK = 0x77                    # F8；0x77=VK_F8，0x78=VK_F9（重载脚本，勿改）

# ============================================================================
# Windows 常量
# ============================================================================

VK_MEDIA_PLAY_PAUSE = 0xB3          # 系统媒体"播放/暂停"切换键（唯一可注入的播放类虚拟键）
APPCOMMAND_MEDIA_PLAY = 46          # 独立播放（WinUser.h；注意 14 是 PLAY_PAUSE 切换）
APPCOMMAND_MEDIA_PAUSE = 47         # 独立暂停
APPCOMMAND_MEDIA_PLAY_PAUSE = 14    # 播放/暂停切换

INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
MAPVK_VSC_TO_VK_EX = 3

# ============================================================================
# 纯逻辑部分（不依赖 gta / ctypes，游戏外可直接单测）
# ============================================================================


def new_state():
    """新建防抖状态。confirmed/pending 取值 None|bool，count 为连续帧计数。"""
    return {"confirmed": None, "pending": None, "count": 0}


def debounce_state(observed, state, threshold=DEBOUNCE_FRAMES):
    """防抖状态机：观察值必须连续 threshold 帧保持不变才算确认切换。

    参数：
        observed  本轮观测值（bool）
        state     状态字典（new_state() 创建），原地更新
        threshold 确认所需的连续帧数（>=1）
    返回：
        (changed, confirmed)
        changed    本帧是否发生了一次"确认过的切换"（只在第 threshold 帧返回 True）
        confirmed  当前确认值（bool；首次调用即初始化，不触发切换）
    """
    if state["confirmed"] is None and state["pending"] is None:
        # 首次调用：只记录基准，不触发任何命令（避免加载瞬间误发）
        state["pending"] = observed
        state["confirmed"] = observed
        state["count"] = 1
        return False, observed

    if observed != state["pending"]:
        state["pending"] = observed
        state["count"] = 1
    else:
        state["count"] += 1

    if state["count"] >= threshold and state["confirmed"] != state["pending"]:
        state["confirmed"] = state["pending"]
        return True, state["confirmed"]
    return False, state["confirmed"]


def decide_command(in_car, managed_playing):
    """根据确认后的载具状态与"我们管理的播放状态"，决定要发的语义命令。

    参数：
        in_car          防抖确认后的玩家是否在载具内（bool）
        managed_playing 我们相信的音乐播放状态：None=未知，True/False=播放/暂停
    返回：
        "PLAY" / "PAUSE" / None（不发命令）。
    规则：只在期望方向（在车=播放、不在车=暂停）与实际不符时返回命令，
    从而保证切换键（VK_MEDIA_PLAY_PAUSE）按下方向的正确性。
    未知状态时：进车强制 PLAY（保证"上车自动播放"生效），下车不动。
    """
    if managed_playing is None:
        return "PLAY" if in_car else None
    if in_car and not managed_playing:
        return "PLAY"
    if not in_car and managed_playing:
        return "PAUSE"
    return None


# ============================================================================
# 媒体命令发送（ctypes + 标准库，全部 try/except 防崩溃）
# ============================================================================


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_size_t),   # ULONG_PTR
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long), ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong), ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_size_t),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_ushort),
        ("wParamH", ctypes.c_ushort),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("u", _INPUT_UNION)]


_user32 = None


def _get_user32():
    global _user32
    if _user32 is None:
        u = ctypes.windll.user32
        u.SendInput.restype = ctypes.c_uint
        u.SendInput.argtypes = (ctypes.c_uint, ctypes.POINTER(INPUT), ctypes.c_int)
        u.MapVirtualKeyW.restype = ctypes.c_uint
        u.MapVirtualKeyW.argtypes = (ctypes.c_uint, ctypes.c_uint)
        _user32 = u
    return _user32


def send_key(vk=0, scan=0, flags=0):
    """向系统输入流注入一次按键（DOWN + UP 各一条）。

    返回 True 表示 SendInput 成功插入 2 条事件。
    """
    try:
        inputs = (INPUT * 2)()
        for i, is_up in enumerate((False, True)):
            inputs[i].type = INPUT_KEYBOARD
            inputs[i].u.ki.wVk = vk
            inputs[i].u.ki.wScan = scan
            inputs[i].u.ki.dwFlags = flags | (KEYEVENTF_KEYUP if is_up else 0)
            inputs[i].u.ki.time = 0
            inputs[i].u.ki.dwExtraInfo = 0
        u = _get_user32()
        sent = u.SendInput(2, inputs, ctypes.sizeof(INPUT))
        return sent == 2
    except Exception:
        _log("error", "send_key: SendInput 异常，已忽略")
        return False


def send_media_command(cmd):
    """发送语义命令（"PLAY"/"PAUSE"），具体按键方式由 MEDIA_MODE 决定。"""
    if cmd == "PLAY":
        code = APPCOMMAND_MEDIA_PLAY
    elif cmd == "PAUSE":
        code = APPCOMMAND_MEDIA_PAUSE
    else:
        return False

    if MEDIA_MODE == "appcommand":
        # 原方案：wScan=MapVirtualKey(命令码, MAPVK_VSC_TO_VK_EX)，SCANCODE|EXTENDEDKEY。
        # 注意：现代 Windows 实测会把 wScan 当硬件扫描码解码成错误按键
        # （46→音量减、14→退格、47→无效），因此默认不启用。
        if USE_MAP_VIRTUAL_KEY:
            try:
                scan = _get_user32().MapVirtualKeyW(code, MAPVK_VSC_TO_VK_EX)
            except Exception:
                scan = 0
            scan = scan or code
        else:
            scan = code
        return send_key(vk=0, scan=scan,
                        flags=KEYEVENTF_SCANCODE | KEYEVENTF_EXTENDEDKEY)

    # 默认 "vk" 方案：注入 VK_MEDIA_PLAY_PAUSE（与真实媒体键完全一致，
    # 方向由 decide_command 的"期望 ≠ 实际"判断保证）。
    return send_key(vk=VK_MEDIA_PLAY_PAUSE, scan=0, flags=0)


# ============================================================================
# 游戏接口封装（全部 try/except，调用失败只记日志）
# ============================================================================


def _log(level, message):
    if not LOG_ENABLED:
        return
    try:
        gta.log(level, f"[car_radio_music] {message}")
    except Exception:
        pass


def _notify(message):
    if not NOTIFY_ENABLED:
        return
    try:
        ui.notify(message)
    except Exception:
        pass


def _pause_menu_active():
    """游戏暂停菜单是否打开（打开时不处理，避免切菜单误触发）。"""
    if gta is None or not PAUSE_MENU_GUARD:
        return False
    try:
        return bool(IS_PAUSE_MENU_ACTIVE())
    except Exception:
        return False


def _read_in_car():
    """轮询玩家是否在载具内。返回 bool；玩家不可用（加载中）返回 None。"""
    if gta is None:
        return False
    try:
        ped = player.current().ped
        if not ped.handle:
            return None                    # 加载/死亡切换中，跳过本帧
        return bool(ped.is_in_vehicle())   # IS_PED_IN_ANY_VEHICLE(handle, False)
    except Exception:
        return None


# ============================================================================
# PyloaderV 回调
# ============================================================================

INTERVAL_MS = 0          # 每帧轮询
__priority__ = 50        # 默认加载顺序

_state = new_state()
_managed_playing = MANAGED_PLAYING_INIT


def on_start():
    _log("info", "已加载 (MEDIA_MODE=%s, debounce=%d 帧)" % (MEDIA_MODE, DEBOUNCE_FRAMES))


def on_tick():
    global _managed_playing

    if _pause_menu_active():
        return

    in_car = _read_in_car()
    if in_car is None:
        return                       # 玩家不可用，保持原状态不计数

    changed, confirmed = debounce_state(in_car, _state)
    if not changed:
        return

    cmd = decide_command(confirmed, _managed_playing)
    if cmd is None:
        return

    if send_media_command(cmd):
        _managed_playing = confirmed
        _log("info", "切换: 在车=%s -> 发送 %s (管理状态=%s)" % (confirmed, cmd, _managed_playing))
        if cmd == "PLAY":
            _notify("~g~音乐播放")
        else:
            _notify("~y~音乐已暂停")
    else:
        _log("error", "发送 %s 失败，保持原管理状态" % cmd)


def on_key_down(vk, down, shift, ctrl, alt):
    if RESYNC_ENABLED and down and vk == RESYNC_VK:
        global _managed_playing
        _managed_playing = None
        _log("info", "手动重置播放状态（下次进车将强制发一次播放）")
        _notify("~b~媒体状态已重置")


def on_aborted():
    _log("info", "已卸载")
