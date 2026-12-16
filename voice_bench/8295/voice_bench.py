# -*- coding: utf-8 -*-
"""
语音指令压测台 · P12M2 朗读版   🐺 哮天犬 for 大人

方式(2026-10-19 起单模式): 点"开始"后, 工具自动把每条指令念出来, 大人不用动口。
  PC朗读: 电脑用 Windows 语音(Huihui)把指令念出声, 车机麦克风照常听到
          -> 走和真人说话完全一样的 ASR->NLU->车控链路。零采购、不碰车机。
          压测时把电脑放在车机麦克风附近、车内保持安静即可。
  ※ 原「车机 node 注入」通道已于 2026-10-19 移除: 实测它对媒体/应用/屏幕类指令会丢失
    (全量 17 条 NO_RESP 里 8 条是通道问题, 换朗读后全部正常), 不能反映车机真实能力。

  - 车机日志: bmlog 滚动归档 /private/bmlog/<boot?>/*aplogcat*.zst(.Z 实为 zstd)
    实时 logcat 抓不到语音日志(logcat 被 mask), 语音日志只进 bmlog 归档。
  - 判定来源(全在归档日志里):
      ASR 结果  : NUI.* / duiplus / XiaoYun 识别出的文本
      TTS 应答  : 小云播报文本
      车控下发  : fusion_aracom VsomeipClient::sendSomeipRequest service:[banma.xxx]
      车控信号  : vapi_client: on notify: ctrl.xxx  {"sigVal":"..."}
  - 判定口径(2026-10-19 定型):
      命中 car_signal_map.json 映射 -> vapisend 回读硬闭环(唯一可信的硬证据)
      无映射(车机没这个功能的信号)  -> 用车机应答判定, 详情标注 [仅靠应答]
      只回了"在呢/来了"            -> NO_RESP [仅唤醒应答]
  - 每条朗读后按时间窗收集日志并自动判定 PASS/FAIL/无应答。

红线: 只 adb pull 归档日志 + ls /private/bmlog + vapisend -get(只读),
      不改车机任何文件/配置。
"""
import os
import sys
import json
import time
import queue
import threading
import subprocess
import tempfile
import csv
import re
import shutil
from collections import deque
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

APP_DIR = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
           else os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(APP_DIR, "config.json")
COMMANDS_PATH = os.path.join(APP_DIR, "commands.json")
RESULTS_DIR = os.path.join(APP_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

# 车机侧
DEV_TMP = "/data/local/tmp"           # 可写 tmpfs 中转站(红线安全区)
BMLOG_ROOT = "/private/bmlog"         # bmlog 归档根目录(只读拉取)

SEED_COMMANDS = [
    "打开座椅加热", "关掉座椅加热", "打开座椅按摩", "关闭座椅按摩",
    "打开主副驾便利进出", "关闭主副驾便利进出", "打开座椅页面", "关闭座椅页面",
    "打开方向盘加热", "关闭方向盘加热", "打开座椅通风", "关闭座椅通风",
    "开启零重力模式", "取消零重力模式", "副驾座椅加热温度调高", "副驾座椅加热温度调低",
    "副驾座椅按摩重一点", "副驾座椅按摩轻一点", "副驾座椅通风调低一档", "副驾打开座椅折叠",
    "副驾退出座椅折叠", "座椅按摩最轻", "座椅按摩最重", "主驾打开主驾肩部座椅按摩",
    "主驾座椅加热调到最低", "主驾座椅加热调到最高", "主驾座椅通风调到最低", "主驾座椅通风调到最高",
    "主驾座椅加热调到指定档位", "主驾座椅通风调到指定档位", "主驾座椅调到最前", "主驾座椅调到最上",
    "主驾座椅调到最下", "主驾座椅调到最后", "左前座椅往前移", "左前座椅往前一点",
    "把左前座椅往后移", "打开看看新闻", "关闭看看新闻", "打开爱奇艺应用",
    "关闭爱奇艺应用", "打开bilibili", "关闭bilibili", "播放音乐",
    "暂停播放", "恢复播放", "下一首", "上一个",
    "关闭音乐", "打开空调界面", "打开吹脸模式", "打开吹脚模式",
    "打开吹窗模式", "外循环", "内循环", "自动循环",
    "打开后排出风", "关闭后排出风", "温度低一点", "副驾温度调节到20度",
    "副驾温度调节到最低", "空调风量大一点", "空调风量调到5挡", "关闭AC",
    "打开AC", "打开温度分区", "关闭温度分区", "打开舒适模式",
    "打开节能模式", "打开运动模式", "打开雪地模式", "打开个性化模式",
    "关闭空调",
]

DEFAULT_CONFIG = {
    "adb_path": "adb",
    "conn_mode": "wifi",
    "wifi_ip": "192.168.100.1",      # 新车热点网关(旧 192.168.43.1 已失效)
    "wifi_port": 9555,
    "auto_connect": True,
    "readback_sec": 7.0,             # 朗读后等待 bmlog 归档补全的轮询秒数
    "interval_sec": 1.5,             # 指令间额外间隔
    "bmlog_poll_ms": 2500,           # 日志归档轮询周期
    "verify_carctrl": True,          # 车控类: 是否要求看到车控下发/信号变化
    "vapi_verify": True,             # 车控类: 命中映射表的指令用 vapisend -get 回读信号做硬闭环(只读)
    # 下发方式: 2026-10-19 起只剩 speak(PC朗读)。node 注入通道已移除——
    # 实测它对媒体/应用/屏幕类指令会丢失(误报车机无应答), 车控类虽有效但没必要冒这个风险。
    "inject_mode": "speak",
    "pc_wake_word": "你好智己",       # PC朗读时每条指令前先念的唤醒词(留空=不唤醒)。8295=智己车机, 原生唤醒词为"你好智己"
    "pc_wait_sec": 6.0,              # PC朗读后等车机执行+应答的秒数
    "wake_gap_sec": 2.5,             # 唤醒词念完到念指令的间隔(车机应答TTS会被麦克风拾音, 太短会吞指令)
    # 临时工作目录(拉取的 bmlog 归档/注入 JS 落这里)。建议放 D 盘固定路径, 避免堆 C 盘 Temp。
    # 留空则用系统 Temp。每次会话在其下建 voicebench_<时间戳> 子目录, 关窗自动删。
    "cache_dir": r"D:\压测缓存\voicebench",
    # 实时 logctl 流(2026-09-01): True=车机端 grep 实时过滤(秒级); False=只用 bmlog 归档(有滚动延迟)
    # 8295 使用 YunOS 专用 host 传输。设备枚举、shell、vapisend 和归档拉取
    # 都必须走 `adb -host`，否则普通 `adb devices` 可能看不到车机。
    "use_host": True,
    "use_live": True,
}


class PcSpeaker:
    """PC 端朗读(方案A): 用 Windows SAPI(Huihui 中文)把指令念出声, 车机麦克风听到。
    在压测子线程里 new(不跨线程共享); SAPI Speak 同步阻塞, 念完才返回。零采购、不碰车机。"""
    def __init__(self):
        self.ok = False
        self.engine = None
        self.err = "\u672a\u521d\u59cb\u5316"
        try:
            import pythoncom
            import win32com.client as wc
            pythoncom.CoInitialize()
            voice = wc.Dispatch("SAPI.SpVoice")
            zh = None
            for v in voice.GetVoices():
                d = v.GetDescription()
                if any(k in d for k in ("Chinese", "中文", "Huihui", "Yaoyao",
                                        "Kangkang", "Xiaoxiao", "Yunxi", "Hanhan")):
                    zh = v
                    break
            if zh is not None:
                voice.Voice = zh
                self.voice_name = zh.GetDescription()
            else:
                self.voice_name = voice.Voice.GetDescription()
            voice.Rate = 0
            voice.Volume = 100
            # 2026-10-19 (移植自海外台 2026-09-04): 强制朗读输出到「耳机」,
            # 不跟随 Windows 默认播放设备 —— 外接音箱插在耳机孔上时必须这样指定,
            # 否则 SAPI 跟着系统默认走, 声音会从笔记本内置喇叭出来。
            self.out_name = "跟随系统默认"
            hit = None
            try:
                aos = voice.GetAudioOutputs()
                for i in range(aos.Count):
                    t = aos.Item(i)
                    d = t.GetDescription()
                    if any(k in d for k in ("耳机", "Headphone", "Headphones",
                                            "Headset", "Earphone", "Earphones")):
                        hit = t
                        break
                if hit is not None:
                    voice.AudioOutput = hit
                    self.out_name = hit.GetDescription()
            except Exception as e:
                self.out_name = "默认(设置耳机失败: %s)" % str(e)[:60]
            self.engine = voice
            self.ok = True
            # 2026-10-19 (移植): 记住"是否强制指定了输出设备"。
            # 坑: 耳机端点可能"列表里有但打不开"(Realtek 前面板耳机), 此时强制
            # AudioOutput=耳机 会让 Speak 直接报 COM 错误(-2147352567) → 整轮全哑。
            # 所以 say() 里做"失败一次就回落默认输出并重试"的自愈。
            self._forced_out = None
            if hit is not None:
                try:
                    self._forced_out = hit.GetDescription()
                except Exception:
                    self._forced_out = "耳机"
        except Exception as e:
            self.err = str(e)

    def say(self, text):
        if not self.ok:
            return -1, getattr(self, "err", "TTS unavailable")
        try:
            self.engine.Speak(str(text), 0)
            return 0, ""
        except Exception as e:
            first = str(e)
            # 2026-10-19 (移植): 强制耳机输出失败 → 回落系统默认输出并重试一次
            if getattr(self, "_forced_out", None):
                for e2 in (self.engine,):
                    if e2 is None:
                        continue
                    try:
                        e2.AudioOutput = None
                    except Exception:
                        pass
                self._forced_out = None
                self.out_name = "跟随系统默认(耳机不可用, 已自动回落)"
                try:
                    self.engine.Speak(str(text), 0)
                    return 0, ""
                except Exception as e3:
                    return -1, "%s / 回落默认输出仍失败: %s" % (first[:80], str(e3)[:80])
            return -1, first



REFUSE_WORDS = ["不支持", "无法", "不能", "没听懂", "抱歉", "sorry", "没找到", "不可以", "没有办法",
                "暂不支持", "搞不定"]

# 2026-10-19: 车机"条件不满足/需手动操作"话术 —— 与"语音拒绝"分开统计, 报告里一眼看得出
# 是环境/前置条件问题还是车机能力问题(实测: 宠物模式电源不满足/后视镜要用手动滚轮/
# 雨刮维护要在中控屏操作/小憩没开/洗车模式现在是关的 等)
CONDITION_WORDS = ["开启失败", "不满足", "没有开", "没开", "手动操作", "中控屏", "中枢屏",
                   "滚轮", "退出后再", "注意事项", "现在是关", "先打开"]

# 2026-10-19 实测: 车机常常只回一句"唤醒应答"(在呢/来了/下午好/我在呢), 完全没有回复指令内容。
# 这种情况不能算 PASS(它不是"应答了指令"), 应记 NO_RESP 并标明"仅唤醒应答"。
WAKE_ONLY_WORDS = ("在呢", "来了", "下午好", "我在呢", "我来了", "你好呀", "在的", "我在", "我来啦")


def _wake_only(tts_list):
    """TTS 是否只有一句唤醒应答(没有任何指令相关内容)。"""
    if len(tts_list) != 1:
        return False
    t = (tts_list[0] or "").strip()
    if not t or len(t) > 8:
        return False
    return any(w in t for w in WAKE_ONLY_WORDS)

# 2026-10-19: "已在边界值"话术 —— 车机说"已经是最暗了/已经最高了"说明该属性已到极限,
# 无法再调属【预期内的正常行为】, 不能当车机缺陷提报(实测: 氛围灯调到最低档)。
# 海外版只处理了英文 already at the minimum, 这里补中文。
BOUNDARY_WORDS = ["已经是最", "已经最", "已经是最高", "已经最高", "已经最低", "已经最暗",
                  "已经最亮", "已经是最大", "已经是最小", "已达最", "已经在最", "已是最高",
                  "已经到最", "已经开到最", "已经关到最"]

# 车控失败硬特征(日志里出现即 FAIL, 优先级最高)
RE_FAIL_HARD = re.compile(r'Action://Error|skyeye dm failed|result_code["\s:=-]+-\d', re.IGNORECASE)

# 持续上报的传感器/遥测噪声信号: 空闲也刷屏, 不能作为车控证据
TELEMETRY_DENY = {
    "ctrl.sys.elec_motor_speed", "ctrl.sys.real_time_vibra_filter",
    "ctrl.bms.elec_sys_voltage", "ctrl.bms.powertrain_current", "ctrl.bms.powertrain_voltage",
    "ctrl.ac.inside_temperature", "ctrl.ac.outside_temperature",
    "ctrl.ac.outside_humidity", "ctrl.ac.pm25", "ctrl.ac.air_quality",
    # 2026-08-31 实测空闲窗口持续刷屏的 custom 信号(非车控动作)
    "ctrl.custom.536872145", "ctrl.custom.536872063", "ctrl.custom.536872064",
    "ctrl.custom.536872147", "ctrl.custom.536872177", "ctrl.custom.536872243", "ctrl.custom.536872247",
    # 2026-10-19 实测: 方向盘角度是【传感器值】(人扶方向盘/车辆微动就一直在变),
    # 前缀 ctrl.steer 会把它当执行器信号 -> 任何指令窗口都能凭空凑出"信号变化" -> 假 PASS。
    # 注意只排角度, 同域的 smart_heating_switch(方向盘加热) 是真车控信号, 要保留。
    "ctrl.steering_wheel.angle",
}

# vapisend 回读硬闭环映射(高置信度, 已实测): (指令正则, VAPI信号, 期望值集合)
# 大人可在同目录 car_signal_map.json 里追加: [{"match":"正则","signal":"ctrl.xxx","expect":["值"]}]
BUILTIN_VAPI_MAP = [
    (r"舒适模式",     "ctrl.drive_mode", {"3"}),
    (r"节能模式|经济模式", "ctrl.drive_mode", {"1", "2"}),
    (r"运动模式",     "ctrl.drive_mode", {"4"}),
    (r"雪地模式",     "ctrl.drive_mode", {"10"}),
    (r"个性化模式",   "ctrl.drive_mode", {"7"}),
]


# 车控执行器信号前缀白名单: 只有这些前缀的 ctrl 信号变化才算"车控动作证据"。
# 陌生的 ctrl.custom.5xxxxxxx / ctrl.sys.* 遥测(车速/电压/振动/温度)持续跳变, 一律不算。
ACTUATOR_PREFIXES = (
    "ctrl.drive_mode", "ctrl.window", "ctrl.powerwindow", "ctrl.seat", "ctrl.hvac",
    "ctrl.climate", "ctrl.esp", "ctrl.brake",
    "ctrl.ac.compressor", "ctrl.ac.ac_switch", "ctrl.ac.wind", "ctrl.ac.air_out",
    "ctrl.ac.power", "ctrl.ac.left_temp", "ctrl.ac.right_temp", "ctrl.ac.temp",
    # 2026-10-19 补(P12M2 实测信号名; 原白名单对不上, 温度/同步/eco 明明跳变却被过滤 → 假 FAIL):
    "ctrl.ac.driver_temperature", "ctrl.ac.passenger_temperature", "ctrl.ac.dual_ctrl_status",
    "ctrl.ac.eco_switch", "ctrl.ac.loop_mode", "ctrl.ac.front_blower_level",
    "ctrl.ac.driver_air_mode", "ctrl.ac.passenger_air_mode", "ctrl.ac.rr_vent_shutoff_ctrl",
    "ctrl.light",   # 灯光域(雾灯/近光/DRL 等; 原来只有 ctrl.lamp 对不上真实信号)
    "ctrl.mirror", "ctrl.door", "ctrl.sunroof", "ctrl.ambient", "ctrl.lamp",
    "ctrl.steer", "ctrl.wiper", "ctrl.chassis", "ctrl.bms.power_recycle",
    "ctrl.sys.auto_hold", "ctrl.driving",
)

def _is_actuator_signal(sig):
    """是否车控执行器信号(值得作为车控动作证据)。命中白名单前缀即算;
    白名单外的 ctrl.custom.* / ctrl.sys.遥测 一律不算。"""
    if sig in TELEMETRY_DENY:
        return False
    return sig.startswith(ACTUATOR_PREFIXES)


def load_vapi_map():
    """内置映射 + 可选 car_signal_map.json(大人扩展用)。
    返回 [(regex, signal, set(expect), expect_group)]。
    expect_group: 期望值从正则捕获组取(如 "温度调到(\\d+)度" 取组1=25), 支持动态指令。
    2026-10-19: JSON 显式配置排在内置之前 —— "空调切换到经济模式"要命中 JSON 的
    eco_switch(AC经济)而不是内置 drive_mode 的"经济模式"(驾驶模式), 顺序不能反。"""
    m = []
    extra = os.path.join(APP_DIR, "car_signal_map.json")
    if os.path.exists(extra):
        try:
            for item in json.load(open(extra, encoding="utf-8")):
                m.append((re.compile(item["match"]), item["signal"],
                          set(str(x) for x in item.get("expect", [])), item.get("expect_group")))
        except Exception:
            pass
    m.extend((re.compile(p), s, set(e), None) for p, s, e in BUILTIN_VAPI_MAP)
    return m


def vapi_value_ok(vval, expect):
    """vapisend 回读值是否符合期望。
    expect 为空 -> 只要读到就算过; 含 '!0' -> 非0/非空 即过(开类); 否则精确匹配。"""
    expect = set(expect or [])
    if not expect:
        return True
    v = str(vval).strip()
    if "!0" in expect:
        return v not in ("0", "", "off", "OFF", "-1")
    return v in expect

# 判定: 车控信号(只认 ctrl. 开头; 排除持续传感器噪声)
RE_SIG_NOTIFY = re.compile(r'on notify:\s*(ctrl\.[a-z0-9_.]+),\s*value:\s*\{\s*"sigVal"\s*:\s*"?([^",}]*)"?')
RE_SOMEIP = re.compile(r'VsomeipClient::sendSomeipRequest\s*service:\[([^\]]+)\]')
# 车控 SOA 证据: 发送侧 sendSomeipRequest service:[banma.x], 或接收侧 [banma.x.Y][Event] onEvent/handle event
RE_SOA_SEND = re.compile(r'sendSomeipRequest\s*service:\[(banma\.[A-Za-z0-9_.]+)\]')
# 只认"车控主动下发": sendSomeipRequest(IVI 发起) 或 client handle event begin(车控执行事件, 非订阅心跳)
RE_SOA_EVT = re.compile(r'fusion_aracom:.*?\[(banma\.[A-Za-z0-9_.]+)\].*?(?:sendSomeipRequest|client handle event begin)')
# 服务-指令语义相关性: 指令含关键词时, 对应服务事件才算数(排除无关常驻心跳)
SVC_RELEVANCE = [
    (r'座椅|按摩|加热|通风|零重力|便利进出', ['seat', 'Seat', 'comfort', 'Comfort']),
    (r'空调|温度|风量|循环|出风|吹|AC|制冷', ['aircondition', 'AirCondition', 'hvac', 'HVAC', 'ACSystem', 'climate', 'Climate']),
    (r'模式', ['DrivingMode', 'drivemode', 'DriveMode']),
    (r'车窗', ['window', 'Window', 'PowerWindow', 'powerwindow']),
    (r'后视镜', ['mirror', 'Mirror']),
    (r'氛围灯|灯', ['AmbientLamp', 'ambient', 'Lighting', 'Light']),
    # 2026-10-19 补: 方向盘加热等走热管理服务, 不补则 rel_kws 为空会把真证据也滤掉
    (r'方向盘', ['steer', 'Steer', 'Wheel', 'wheel', 'TMS', 'tms', 'hvac', 'HVAC', 'thermal', 'Thermal']),
]

# 2026-10-19 假绿修复: 具体灯具指令(近光/远光/雾灯/示宽/大灯)不能把"灯"笼统映射到氛围灯服务。
# 实测: 「打开近光灯」窗口里 banma.smartambientlampsc.SmartAmbientLamp 常驻发送,
#       被当车控证据 -> 假 PASS。这类指令要排除氛围灯服务, 只认真正的灯具服务。
SPECIFIC_LAMP_RE = re.compile(r'近光|远光|雾灯|示宽|大灯|转向灯|日行灯|行车灯|远光灯')

# 2026-10-19 实测(不发任何指令、静默抓流 20 秒): 以下服务仍在周期性发送 sendSomeipRequest,
# 属"常驻心跳", 绝不能当车控证据(否则任何指令都会假绿)。
#   banma.smartambientlampsc.SmartAmbientLamp -> 20 秒 422 次(约 21 Hz), 占窗口 100%
#   banma.vehcertmanagersc.VehCertManager     -> 车辆证书管理, 每个判定窗口都能见到
HEARTBEAT_SERVICES = (
    "banma.smartambientlampsc.SmartAmbientLamp",
    "banma.vehcertmanagersc.VehCertManager",
)

# 2026-10-19 实测: 这些指令域【车机上没有可读的 vapi 信号】——
#   氛围灯颜色/亮度/切换(仅 switch / breath_mode / intelligent_mode 有信号)
#   阅读灯全部(roofspot_led / dlp_scene 实测不随指令变化)
# 既不能靠信号判定, 也不能因"没看到信号"就判 FAIL(车机 UI 可能已经变了)。
# 处理: 判 PASS 但详情明确标注"仅应答判定·无信号可依·需目视", 且不进提报表(无法确证是缺陷)。
ATTRIBUTE_CMD_RE = re.compile(r'颜色|紫色|极光|蓝|红|绿|亮度|亮一点|暗一点|柔和|明亮|最亮|最暗|'
                              r'调高|调低|快一点|慢一点|换成|多色|调到.*档|档位')
NO_SIGNAL_SCOPE_RE = re.compile(r'氛围灯|阅读灯')

# 2026-10-19 假绿修复(实测): 信号变化原来【不看语义】, 任何 ctrl.* 变化都算车控证据。
# 实测「折叠后视镜」靠窗口里 ctrl.seat.control_status 变化判了 PASS(那是座椅在动)。
# 现在信号也要过域相关性: 只有与指令语义同域的信号变化才算证据。
# 顺序敏感: "座椅记忆"要同时允许 seat + mirror(记忆调用会联动后视镜)。
SIG_DOMAIN_RE = [
    (r'座椅记忆|恢复.*记忆',       ['ctrl.seat.', 'ctrl.mirror.']),
    (r'座椅|按摩|加热|通风|零重力|便利进出|腿托|靠背', ['ctrl.seat.']),
    (r'方向盘',                   ['ctrl.steering_wheel.']),
    (r'空调|温度|风量|循环|出风|吹|AC|制冷|压缩机', ['ctrl.ac.']),
    (r'车窗',                     ['ctrl.window.']),
    (r'天窗',                     ['ctrl.sunroof.']),
    (r'后视镜',                   ['ctrl.mirror.']),
    (r'车门|后备箱',               ['ctrl.door.']),
    (r'雨刮|雨刷',                 ['ctrl.wiper.']),
    (r'氛围灯|氛围',               ['ctrl.ambient_light.']),
    (r'灯|近光|远光|雾灯|日行|示宽|大灯', ['ctrl.light.', 'ctrl.ambient_light.']),
    (r'悬架|悬挂|底盘',            ['ctrl.vmc.']),
    (r'驾驶模式|运动模式|舒适模式|雪地模式|个性化模式|节能模式|经济模式', ['ctrl.drive_mode.']),
    (r'能量回收',                  ['ctrl.bms.']),
    (r'自动驻车',                  ['ctrl.sys.']),
]


def signal_domains_for(cmd):
    """该指令允许哪些信号域作为证据; 空列表=任何域都不算(非车控指令)。"""
    for pat, doms in SIG_DOMAIN_RE:
        if re.search(pat, cmd):
            return doms
    return []


RE_TTS_CONTENT = re.compile(r'"content"\s*:\s*"((?:[^"\\]|\\.)*)"')
# 日志行头时间戳
RE_TSTAMP = re.compile(r'^(\d\d-\d\d \d\d:\d\d:\d\d\.\d{3})')
# 关心的日志 tag / 内容(其余 GNSS/传感器噪声丢弃)
VOICE_RX = re.compile(
    r"NUI\.|Nui\.|duiplus|ANUISpeech|XiaoYun|CAF-VoiceManager|VoiceWorker|magiccubed|jarvisd\b|\bjarvis\b|"
    r"fusion_aracom|vehicle_function|vapi_client:\s*on notify:\s*ctrl|"
    r"play tts|tts\b|TTS|asr|ASR|nlu|NLU|nlg|NLG|intent|dialog|wakeup|wake_up|Wakeup|"
    r"voice_handleASR|OrchAsr|skyeye dm failed|result_code|Action://Error",
    re.IGNORECASE)



# 实时 logctl 流过滤器(2026-09-01 按大人给的诊断工具 grep 改)。
# 旧版靠 bmlog 归档(30~60s 才 flush 一个 zstd 大帧), lag 大; VOICE_RX 太宽把噪声也带进来。
# 实时流改用车机端精确锚点, 只回传命中行, 秒级出日志:
#   唤醒:voice_handleASRKeyWord/ASREvent wakeup  ASR:OrchAsr4BMSp/remote dialog result
#   语音态机:_setXiaoyunShow/_setXiaoyunHide  TTS:play tts:  车控:sendSomeipRequest/vapi_client on notify
LIVE_FILTER = re.compile(
    r"voice_handleASRKeyWord|ASREvent wakeup|OrchAsr4BMSp|remote dialog result|"
    r"_setXiaoyunShow|_setXiaoyunHide|play tts:|sendSomeipRequest|"
    r"vapi_client:\s*on notify:\s*ctrl\.(?:seat|window|powerwindow|mirror|door|sunroof|esp|brake|steer|"
    r"driving|drive_mode|bms\.power_recycle|sys\.auto_hold|"
    r"ac\.(?:compressor|blower|loop|air_mode|vent|wind|temp|driver|passenger|rr_))",
    re.IGNORECASE)

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(default, dict):
                m = dict(default)
                m.update(data)
                return m
            return data
        except Exception:
            return default
    return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def no_window_flag():
    return 0x08000000 if os.name == "nt" else 0


def now_hms():
    return datetime.now().strftime("%H:%M:%S")


# ==================== 问题提报(全自动, 2026-10-19 移植自海外版) ====================
# 压测结束后自动把 FAIL / 无应答 的用例整理成"可提报的缺陷表单"。
# 国内版差异(按大人 2026-10-19 要求): 版本块只自动填【故障时间】,
#   M核 / A核 / SOC / 前置条件 一律留空人工填写(不自动抓版本, 避免抓错)。
REPORT_SHEET = "问题提报"
# 可选模板: 桌面或程序目录下的同名工作簿, 有则覆盖其「问题提报」页; 没有就只归档独立文件
REPORT_TEMPLATE = "压测问题提报模板.xlsx"
REPORT_HEADERS = ["序号", "问题描述（现象）", "问题分类", "版本/现场信息（待填）", "操作步骤",
                  "预期结果", "实际结果", "用例序号&指令", "信号证据",
                  "车机应答（TTS）", "判定详情（原始）"]
REPORT_TS_FMT = "%Y-%m-%d %H:%M:%S"        # 结果末列记录"指令发出时刻"的格式
# 纳入「问题提报」的结果状态: FAIL(判定失败) + NO_RESP(车机无应答/仅唤醒)。
# PASS=正常、ERR=测试链路问题(朗读失败/日志不可用) -> 都不提报。
ISSUE_STATUSES = ("FAIL", "NO_RESP")


def _fnum(s):
    """把 sigVal 字符串解析成 float, 失败返回 None。"""
    if s is None:
        return None
    s = str(s).strip().rstrip("%").strip()
    if s == "" or s.lower() in ("null", "none", "nan"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _num_cn(v):
    """数值去掉多余的 .0: 19.0 -> 19, 17.5 -> 17.5"""
    try:
        return "%g" % float(v)
    except Exception:
        return str(v)


def _fault_time_of(row):
    """从结果行取"指令发出时刻"(国内版第 6 列; 兼容旧版无时间戳的结果 -> 空)。"""
    try:
        return str(row[5]).strip() if len(row) > 5 else ""
    except Exception:
        return ""


def _tts_short(t, keep=3):
    """TTS 原始串 -> 只留指令回复(去掉唤醒语与重复形态)。"""
    parts = [p.strip() for p in re.split(r"\s*/\s*", t or "") if p.strip()]
    out, seen = [], set()
    for p in parts:
        p = re.sub(r"^\(\+\d+更早\)\s*", "", p)
        p = re.sub(r"^\)?\s*:?\s*(Tts文本:)?\s*", "", p).strip()
        if not p or p in ("我在呢", "在呢", "你好", "嗯嗯"):
            continue
        if p not in seen:
            seen.add(p); out.append(p)
    return " | ".join(out[:keep])


# 信号名 -> 人话(提报表里不出现 driver_temperature 这种内部名字)
SIG_CN = {
    "driver_temperature": "主驾温度", "passenger_temperature": "副驾温度",
    "front_blower_level": "空调风量", "rear_blower_level": "后排风量",
    "power_status": "空调开关", "rear_power_status": "后排空调",
    "auto_mode": "自动空调", "compressor_switch": "空调压缩机", "eco_switch": "空调节能模式",
    "dual_ctrl_status": "双区温度同步", "loop_mode": "内外循环",
    "driver_air_mode": "主驾出风模式", "passenger_air_mode": "副驾出风模式",
    "front_defrost": "前风挡除霜", "rear_defrost": "后风挡除霜",
    "driver_heating": "主驾座椅加热", "passenger_heating": "副驾座椅加热",
    "driver_ventilation": "主驾座椅通风", "passenger_ventilation": "副驾座椅通风",
    "driver_ctrl": "主驾（左前）车窗", "passenger_ctrl": "副驾（右前）车窗",
    "rear_left_ctrl": "左后车窗", "rear_right_ctrl": "右后车窗",
    "front_fog_light_switch": "前雾灯", "rear_fog_light_switch": "后雾灯",
    "low_beam_switch": "近光灯", "auto_fold_switch": "后视镜自动折叠",
}
_SWITCH_SIGS = {"power_status", "rear_power_status", "auto_mode", "compressor_switch",
                "eco_switch", "dual_ctrl_status", "front_defrost", "rear_defrost",
                "front_fog_light_switch", "rear_fog_light_switch", "low_beam_switch",
                "auto_fold_switch"}
_SEAT_LVL = {0: "关闭", 1: "低档", 2: "中档", 3: "高档"}
_AIRMODE_CN = {0: "吹面", 1: "吹面+吹脚", 2: "吹脚", 3: "吹脚+除霜", 4: "除霜",
               5: "吹面+吹脚+除霜", 6: "吹面+除霜", 7: "自动"}
_LOOP_CN = {"2": "自动内循环", "0": "内循环", "1": "外循环"}


def _sig_cn(sig):
    """ctrl.ac.driver_temperature -> 主驾温度(取末段查表)。"""
    s = str(sig or "")
    key = s.split(".")[-1] if "." in s else s
    return SIG_CN.get(key, key or s)


def _val_cn(sig, v):
    """信号值 -> 带单位的人话: 17.5 -> 17.5℃ / 1 -> 开启 / 100 -> 100%"""
    key = str(sig or "").split(".")[-1]
    s = str(v)
    if "temperature" in key:
        return _num_cn(v) + "℃"
    if "window" in key or key.endswith("_ctrl"):
        return _num_cn(v) + "%"
    if "heating" in key or "ventilation" in key:
        try:
            return _SEAT_LVL.get(int(float(v)), _num_cn(v))
        except Exception:
            return _num_cn(v)
    if key in _SWITCH_SIGS:
        return {"0": "关闭", "1": "开启", "2": "关闭"}.get(s, _num_cn(v))
    if "blower" in key:
        return _num_cn(v) + " 档"
    if "air_mode" in key:
        try:
            return _AIRMODE_CN.get(int(float(v)), _num_cn(v))
        except Exception:
            return _num_cn(v)
    if key == "loop_mode":
        return _LOOP_CN.get(s, _num_cn(v))
    return _num_cn(v)


def _scene_cn(sig):
    """按信号给问题描述加场景前缀。"""
    key = str(sig or "").split(".")[-1]
    if "temperature" in key:
        return "【语音-空调温度】"
    if "window" in key or key.endswith("_ctrl"):
        return "【语音-车窗】"
    if "heating" in key or "ventilation" in key:
        return "【语音-座椅】"
    if key.startswith("ac") or key.startswith("hvac") or "blower" in key or "defrost" in key:
        return "【语音-空调】"
    if "light" in key or "lamp" in key:
        return "【语音-灯光】"
    if "mirror" in key:
        return "【语音-后视镜】"
    return "【语音】"


def _scene_by_cmd(cmd):
    """没拿到信号时(如无应答), 按指令内容猜场景。"""
    c = (cmd or "").lower()
    if re.search(r"车窗|window", c):
        return "【语音-车窗】"
    if re.search(r"座椅|通风|加热|按摩|seat|heating|ventilat", c):
        return "【语音-座椅】"
    if re.search(r"温度|度|℃|空调|风量|风扇|除霜|除雾|吹|制冷|ac\b|temperature|climate", c):
        return "【语音-空调】"
    if re.search(r"灯|light|lamp", c):
        return "【语音-灯光】"
    if re.search(r"后视镜|mirror|天窗|sunroof|车门|后备箱|trunk|door", c):
        return "【语音-车身】"
    return "【语音】"


def _parse_hard_sig(detail):
    """从国内判定详情里提取回读证据。
    国内格式: '[回读OK] ctrl.ac.driver_temperature=25 ✓ | ...'
              '[回读不符] ctrl.seat.driver_heating=0,期望非0 ✗ | ...'
    返回 [{"sig":..., "val":..., "exp":..., "ok":bool}]"""
    out = []
    for m in re.finditer(r"\[回读(OK|不符)\]\s*(ctrl\.[\w.]+)\s*=\s*([^,，\s✗|]+)(?:[,，]\s*期望([^✗|]+))?",
                         detail or ""):
        out.append({"ok": m.group(1) == "OK", "sig": m.group(2).strip(),
                    "val": m.group(3).strip(), "exp": (m.group(4) or "").strip()})
    return out


def _classify_fail(detail, tts):
    """给 FAIL 归因, 便于区分真缺陷与判定口径/误判。"""
    d = detail or ""
    # 0) 已在边界值: "已经是最暗了/已经最高了" -> 预期内行为, 非车机缺陷
    if any(w in (tts or "") for w in BOUNDARY_WORDS):
        return "判定口径（已在边界值）"
    if "语义错路由" in d:
        return "真缺陷（语义错路由）"
    if "条件不满足" in d or "需手动" in d:
        return "疑似误判（条件不满足/需手动）"
    if "语音拒绝" in d:
        return "真缺陷（语音拒绝）"
    if "对话被取消" in d:
        return "真缺陷（对话取消）"
    if "车控报错" in d:
        return "真缺陷（车控报错）"
    if "回读不符" in d:
        hs = _parse_hard_sig(d)
        if hs and any(h["val"] not in ("0", "") for h in hs):
            return "真缺陷（未达目标值）"
        return "真缺陷（信号未变化）"
    if "有应答但未见车控" in d:
        return "真缺陷（有应答但车控未下发/信号未变）"
    return "待确认"


def _classify_issue(status, detail, tts):
    """给要提报的结果归因。无应答单独成类, 其余走 FAIL 的归因规则。"""
    if str(status).strip().upper() == "NO_RESP":
        return "真缺陷（无应答）"
    return _classify_fail(detail, tts)


def _is_issue_row(row):
    """该结果行是否要进"问题提报"。"""
    return str(row[2] if len(row) > 2 else "").strip().upper() in ISSUE_STATUSES


def _fmt_fault_time(t_fire, conv=None):
    """故障时间文案: 「说出指令的时刻」。读不到时刻时返回 "", 留空待填。"""
    s = (t_fire or "").strip()
    if not s:
        return ""
    try:
        datetime.strptime(s, REPORT_TS_FMT)
        return s
    except Exception:
        return s


def _ver_block(t_fire="", conv=None):
    """版本/现场信息块(国内规范 2026-10-19):
    M核 / A核 / SOC / 前置条件 一律留空人工填写; 仅【故障时间】自动填。
    冒号规范: M核/A核/前置条件/故障时间为全角「：」, SOC 为半角「:」。"""
    return "\n".join([
        "M核：",
        "A核：",
        "SOC:",
        "前置条件：",
        "故障时间：" + _fmt_fault_time(t_fire, conv),
    ])


def build_fail_report_rows(results):
    """results(压测结果行) -> 提报表的行列表。收 FAIL + NO_RESP; PASS/ERR 不收。"""
    rows = []
    for r in results:
        if not _is_issue_row(r):
            continue
        status = str(r[2] if len(r) > 2 else "").strip().upper()
        seq = r[0] if len(r) > 0 else ""
        cmd = r[1] if len(r) > 1 else ""
        detail = r[3] if len(r) > 3 else ""
        tts = r[4] if len(r) > 4 else ""
        t_fire = _fault_time_of(r)
        tts_s = _tts_short(tts)
        kind = _classify_issue(status, detail, tts)
        hs = _parse_hard_sig(detail)
        h0 = hs[0] if hs else None
        sig = h0["sig"] if h0 else ""
        name = _sig_cn(sig) if sig else ""
        scn = _scene_cn(sig) if sig else _scene_by_cmd(cmd)

        if kind.startswith("判定口径（已在边界"):
            desc = ("%s“%s”没有生效：车机应答「%s」，说明该属性已在极限值，无法继续调整"
                    "（属预期内的边界行为，非车机缺陷）" % (scn, cmd, tts_s or "-"))
            expect = "若该属性已在极限值，保持不动即属正常"
            actual = "车机应答「%s」；对应信号未发生变化" % (tts_s or "(无)")
        elif kind.startswith("真缺陷（信号未变化"):
            desc = "%s%s没有任何变化：说“%s”后，始终为 %s" % (
                scn, name, cmd, _val_cn(sig, h0["val"]))
            expect = "%s应按指令动作（期望 %s）" % (name, h0["exp"] or "发生变化")
            actual = "%s始终保持 %s，未发生任何变化；车机应答：%s" % (
                name, _val_cn(sig, h0["val"]), tts_s or "(无)")
        elif kind.startswith("真缺陷（未达目标值"):
            desc = "%s%s没达到目标值：说“%s”后，回读为 %s（期望 %s）" % (
                scn, name, cmd, _val_cn(sig, h0["val"]), h0["exp"] or "-")
            expect = "%s应达到 %s" % (name, h0["exp"] or "期望值")
            actual = "%s实际为 %s；车机应答：%s" % (
                name, _val_cn(sig, h0["val"]), tts_s or "(无)")
        elif kind.startswith("真缺陷（有应答但车控"):
            desc = "%s“%s”车机有应答，但未见车控下发或信号变化" % (scn, cmd)
            expect = "车机执行“%s”，对应执行器信号跳变到期望值" % cmd
            actual = "未见车控下发/信号变化；车机应答：「%s」" % (tts_s or "(无)")
        elif kind.startswith("真缺陷（语音拒绝"):
            desc = "%s“%s”被车机明确拒绝执行：话术表明暂不支持/能力未上线" % (scn, cmd)
            expect = "车机应正确执行“%s”，或清晰说明不支持的原因" % cmd
            actual = "车机未执行该指令，应答话术为「%s」" % (tts_s or "(无)")
        elif kind.startswith("真缺陷（对话取消"):
            desc = "%s“%s”触发车机主动取消对话，未执行也未给出有效应答" % (scn, cmd)
            expect = "车机应答并执行“%s”，或明确告知不支持" % cmd
            actual = "车机响应中触发对话取消；应答：「%s」" % (tts_s or "(无)")
        elif kind.startswith("真缺陷（车控报错"):
            desc = "%s“%s”车控指令下发后车端报错，动作实际未执行" % (scn, cmd)
            expect = "车控指令被车机接收并执行，对应执行器信号跳变到期望值"
            actual = "车控下发后车端报错，未真正执行；车机应答：「%s」" % (tts_s or "(无)")
        elif kind.startswith("真缺陷（无应答"):
            desc = "%s“%s”说出后，车机没有任何应答（既没回复也没执行）" % (scn, cmd)
            expect = "车机应答并执行“%s”（至少给出语音反馈）" % cmd
            actual = "全程没有车机应答（TTS 为空）"
        elif kind.startswith("疑似误判"):
            desc = "%s“%s”的判定可能偏严：车机应答属条件不满足/需手动操作，需人工复核" % (scn, cmd)
            expect = "车机执行“%s”并给出对应应答" % cmd
            actual = "车机应答：「%s」；是否属能力边界需人工确认" % (tts_s or "(无)")
        else:
            desc = "%s“%s”的执行结果与预期不符" % (scn, cmd)
            expect = "车机应正确执行指令，且应答与指令语义一致"
            actual = "车机未按预期执行；应答：「%s」" % (tts_s or (detail or "")[:120])

        step = ("1. 唤醒车机（你好智己）\n"
                "2. 说出指令：“%s”\n"
                "3. 车机执行后读取车控信号（vapisend -get / logctl）" % cmd)
        if t_fire:
            step += "\n[发生时刻] " + _fmt_fault_time(t_fire)
        if hs:
            ev = "；".join("%s 回读 %s%s" % (
                _sig_cn(h["sig"]), _val_cn(h["sig"], h["val"]),
                ("（期望 %s）" % h["exp"]) if h["exp"] else "") for h in hs)
        else:
            ev = "（本条未做车控硬闭环回读）"
        rows.append([len(rows) + 1, desc, kind, _ver_block(t_fire), step, expect, actual,
                     "#%s %s（%s）" % (seq, cmd, status), ev, tts_s, detail])
    return rows


def _report_style(ws):
    """提报表统一样式(不保护, 便于工程师编辑提交)。"""
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c in range(1, len(REPORT_HEADERS) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True, size=11)
        cell.fill = PatternFill("solid", fgColor="FCE4D6")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    for i, w in enumerate([6, 44, 26, 22, 40, 34, 46, 30, 34, 40, 60], 1):
        if i <= len(REPORT_HEADERS):
            ws.column_dimensions[get_column_letter(i)].width = w
    for r in range(2, ws.max_row + 1):
        for c in range(1, len(REPORT_HEADERS) + 1):
            cell = ws.cell(row=r, column=c)
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True,
                                       horizontal="center" if c == 1 else "left")
        ws.row_dimensions[r].height = 96
    ws.freeze_panes = "C2"
    ws.protection.sheet = False


def _fill_report_sheet(ws, rows):
    ws.append(REPORT_HEADERS)
    if rows:
        for r in rows:
            ws.append(r)
    else:
        ws.append(["-", "本轮压测无 FAIL 项", "", "", "", "", "", "", "", "", ""])
    _report_style(ws)


def write_fail_report(results, log=None):
    """把 FAIL / 无应答 结果写成「问题提报」表单。
    1) 桌面/程序目录若有模板工作簿, 覆盖其同名 sheet;
    2) 无论成败都另存一份带时间戳的到 results/ 归档。
    返回一段说明文本(供日志显示)。"""
    def _log(s):
        if log:
            try:
                log(s)
            except Exception:
                pass

    try:
        from openpyxl import load_workbook, Workbook
    except Exception as e:
        return "[提报] 跳过：未安装 openpyxl (%s)" % e

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    msgs = []
    rows = build_fail_report_rows(results)
    picked = [r for r in results if _is_issue_row(r)]
    n_fail = sum(1 for r in picked if str(r[2] if len(r) > 2 else "").strip().upper() == "FAIL")
    n_nr = len(picked) - n_fail
    cnt_txt = "%d 条(FAIL %d / 无应答 %d)" % (len(rows), n_fail, n_nr)

    # 0) 本轮没有可提报项: 不动模板, 保留上一次的提报内容(避免全 PASS 轮次把好数据冲掉)
    if not rows:
        return "[提报] 本轮无 FAIL/无应答项，未改动「%s」页（保留上一次的提报内容）" % REPORT_SHEET

    # 1) 写进模板工作簿(若存在)
    cands = [os.path.join(os.path.expanduser("~"), "Desktop", REPORT_TEMPLATE),
             os.path.join(APP_DIR, REPORT_TEMPLATE)]
    tpl = next((p for p in cands if os.path.isfile(p)), None)
    if tpl:
        try:
            wb = load_workbook(tpl)
            if REPORT_SHEET in wb.sheetnames:
                del wb[REPORT_SHEET]
            ws = wb.create_sheet(REPORT_SHEET)
            _fill_report_sheet(ws, rows)
            wb.save(tpl)
            msgs.append("已更新 %s 的「%s」页" % (os.path.basename(tpl), REPORT_SHEET))
        except Exception as e:
            locked = (isinstance(e, PermissionError) or "Permission denied" in str(e)
                      or "被占用" in str(e))
            if locked:
                msgs.append("模板未更新：%s 正被 Excel/WPS 打开，关闭后重跑即可写回"
                            % os.path.basename(tpl))
            else:
                msgs.append("写模板失败(%s)" % str(e)[:60])
            tpl = None

    # 2) 归档一份独立文件
    try:
        wb2 = Workbook()
        ws2 = wb2.active
        ws2.title = REPORT_SHEET
        _fill_report_sheet(ws2, rows)
        arc = os.path.join(RESULTS_DIR, "问题提报_%s.xlsx" % ts)
        wb2.save(arc)
        msgs.append("归档 %s" % arc)
        if not tpl:
            # 模板写不进去时, 额外放一份到桌面, 保证有可见产物
            desk_dir = os.path.join(os.path.expanduser("~"), "Desktop")
            for nm in ("压测问题提报.xlsx", "压测问题提报_%s.xlsx" % ts):
                try:
                    wb2.save(os.path.join(desk_dir, nm))
                    msgs.append("已放桌面 %s" % nm)
                    break
                except Exception:
                    continue
    except Exception as e:
        msgs.append("归档失败(%s)" % str(e)[:60])

    return "[提报] %s；%s" % (cnt_txt, "；".join(msgs))



class LiveCatcher:
    """实时 logctl 流(2026-09-01): 常驻 `adb -host shell logctl | grep -iE <锚点>`,
    在【车机端】过滤、只把命中行吐回 PC, 秒级出日志。
    logctl 是实时流, grep 拦在源头, 不等 bmlog 归档/不 pull/不解压,
    所以能像大人的诊断工具那样“快速打印”。只读不碰车(kill 本地 adb 即断流)。"""
    # 车机端 grep(不支持负向断言): 语音锚点全收; vapi 只收执行器动作信号。
    # ac 只收 compressor/blower/loop/air_mode/vent/temperature(分区设定) 等动作, 排除 inside/outside/pm25 遥测。
    GREP = ('voice_handleASRKeyWord|ASREvent wakeup|OrchAsr4BMSp|remote dialog result|'
            '_setXiaoyunShow|_setXiaoyunHide|play tts:|sendSomeipRequest|'
            r'vapi_client: on notify: ctrl\.(seat|window|powerwindow|mirror|door|sunroof|esp|brake|steer|'
            r'driving|drive_mode|bms\.power_recycle|sys\.auto_hold|ac\.(compressor|blower|loop|air_mode|vent|wind|temp|driver|passenger|rr_))')

    def __init__(self, eng):
        self.eng = eng
        self.proc = None
        self.thr = None
        self.buf = deque()
        self.lock = threading.Lock()
        self.ok = False
        self.err = ""
        self._stopping = False
        self._host = False
        self._saw_raw = False

    def _spawn(self, host=False):
        cfg = self.eng.cfg
        cmd = [cfg["adb_path"]]
        if host:
            cmd += ["-host"]
        if self.eng._serial:
            cmd += ["-s", self.eng._serial]
        cmd += ["shell", "logctl | grep -iE '%s'" % self.GREP]
        try:
            return subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                bufsize=0, creationflags=no_window_flag())
        except Exception as e:
            self.err = str(e)
            return None

    def _reader(self):
        while True:
            if self._stopping:
                return
            p = self.proc
            if p is None:
                return
            line = p.stdout.readline()
            if not line:
                if self._stopping:
                    return
                time.sleep(1.0)
                if self._stopping:
                    return
                self._restart()
                continue
            try:
                s = line.decode('utf-8', 'replace').rstrip('\r\n')
            except Exception:
                continue
            self._saw_raw = True
            if not LIVE_FILTER.search(s):
                continue
            # 过滤掉 grep 命令自身在日志里的回显(YDBD_ydb: adb shell command:shell:logctl ...)
            if 'YDBD_ydb' in s and 'logctl' in s and 'grep' in s:
                continue
            with self.lock:
                self.buf.append((time.time(), s))
                cutoff = time.time() - 1800
                while self.buf and self.buf[0][0] < cutoff:
                    self.buf.popleft()

    def _restart(self):
        try:
            if self.proc:
                self.proc.kill()
        except Exception:
            pass
        self.proc = self._spawn(host=self._host)

    def start(self, probe_sec=4.0):
        """起 8295 的 YunOS host 流。

        8295 的语音日志必须从 `adb -host shell` 读取；普通 adb 设备视图
        可能为空，不能先启动普通通道再把它当成有效日志链路。
        """
        self._stopping = False
        self._host = True
        self.proc = self._spawn(host=True)
        if self.proc is None:
            return False
        self.thr = threading.Thread(target=self._reader, daemon=True)
        self.thr.start()
        # 等进程吐出第一行(grep 回显/任何实时行), 证明 host 管道活着。
        deadline = time.time() + probe_sec
        alive = False
        while time.time() < deadline:
            if self.proc is None or self._stopping:
                break
            if self.proc.poll() is not None:
                break
            try:
                # 非阻塞探一下有没有字节到达
                import select as _sel
                if os.name != 'nt':
                    r, _, _ = _sel.select([self.proc.stdout], [], [], 0.3)
                    if r:
                        alive = True
                        break
                else:
                    # Windows 无 select on pipe: 读线程进了 buf 即活
                    time.sleep(0.3)
                    if self.buf or self._saw_raw:
                        alive = True
                        break
            except Exception:
                time.sleep(0.3)
        # Windows/兜底: 进程还活着就算通(读线程已在跑, 有日志会自己进 buf)
        if (not alive) and self.proc is not None and self.proc.poll() is None:
            alive = True
        if alive:
            self.ok = True
            return True
        self.stop()
        return False

    def lines_since(self, ts_epoch, pre_clear=False):
        with self.lock:
            if pre_clear:
                self.buf.clear()
                return []
            return [s for t, s in list(self.buf) if t >= ts_epoch]

    def clear(self):
        with self.lock:
            self.buf.clear()

    def stop(self):
        self._stopping = True
        try:
            if self.proc:
                self.proc.kill()
        except Exception:
            pass
        self.proc = None


class Engine:
    def __init__(self, app):
        self.app = app
        self.cfg = app.cfg
        self.stop_flag = threading.Event()
        # 实时 logctl 流(2026-09-01): None=未启 / False=本轮不可用 / 对象=在用
        self.live = None
        self.running = False
        # 归档已处理游标: {归档文件名: 已消费行数}
        self._cursor = {}
        # 归档内容缓存: {归档文件名: [解压后行]} 归档一旦滚动不可变, 拉一次即可
        self._arc_cache = {}
        # 活归档(.Z)增量拉取状态: {文件名: {local:本地拼接流路径, rsz:已拉到的远端字节数}}
        self._live_state = {}
        # 目标设备序列号(连接成功后锁定); adb 有多个设备时必须 -s 指定, 否则命令全失败
        self._serial = None

    # ---------- adb 基础 ----------
    def run_cmd(self, args, timeout=40):
        cmd = [self.cfg["adb_path"]]
        # 8295 的设备和 vapi 都挂在 YunOS host transport 下。
        # 参数顺序固定为 `adb -host -s <serial> <subcommand>`。
        host_subcommands = ("devices", "shell", "pull", "push")
        if args and args[0] in host_subcommands and self.cfg.get("use_host", True):
            cmd += ["-host"]
        # 针对操作设备的子命令自动加 -s <serial>
        if args and args[0] in ("shell", "pull", "push") and self._serial:
            cmd += ["-s", self._serial]
        cmd += args
        try:
            p = subprocess.run(cmd, capture_output=True, timeout=timeout,
                               creationflags=no_window_flag())
            out = (p.stdout or b"").decode("utf-8", "replace")
            err = (p.stderr or b"").decode("utf-8", "replace")
            return p.returncode, out + err
        except subprocess.TimeoutExpired:
            return -1, "[超时] " + " ".join(args)
        except FileNotFoundError:
            return -1, "[找不到 adb] 请在 config.json 指定 adb_path"
        except Exception as e:
            return -1, "[错误] %s" % e

    def devices(self):
        rc, out = self.run_cmd(["devices"], timeout=15)
        devs = []
        for line in out.splitlines():
            line = line.strip()
            if line.endswith("\tdevice") or (line.endswith("device") and ":" in line):
                serial = line.split("\t")[0].split()[0]
                if serial and serial not in devs:
                    devs.append(serial)
        return devs, out

    def _lock_serial(self, target=None):
        """锁定要操作的设备序列号: 优先 target(热点地址), 否则取唯一在线设备。"""
        devs, _ = self.devices()
        if target and target in devs:
            self._serial = target
        elif len(devs) == 1:
            self._serial = devs[0]
        elif target and not devs:
            self._serial = None
        elif devs:
            # 多个设备且无 target: 优先非 emu 的第一个, 避免 adb 报 more than one device
            self._serial = devs[0]
        else:
            self._serial = None
        return self._serial

    def auto_connect(self):
        """WiFi 模式下确保已连热点; 返回 (ok, msg)。

        `connect` 之后仍使用 host transport 重新枚举设备，不能用普通
        `adb devices` 判断连接是否成功。
        """
        if self.cfg.get("conn_mode", "wifi") != "wifi":
            devs, _ = self.devices()
            self._lock_serial()
            return (True, "USB 模式, 当前设备: " + (self._serial or "(无)"))
        ip, port = self.cfg["wifi_ip"], int(self.cfg["wifi_port"])
        target = "%s:%d" % (ip, port)
        devs, _ = self.devices()
        if target not in devs:
            rc, out = self.run_cmd(["connect", target], timeout=20)
            time.sleep(1.0)
        devs, _ = self.devices()
        if any(d == target for d in devs):
            self._serial = target   # 锁定配置里的车机
            return True, "已连接 %s" % target
        # 配置 IP 连不上, 但只要有别的设备在线(已连热点/USB), 不中止, 直接用那台
        online = [d for d in devs if d not in ("host",)]
        if online:
            self._lock_serial(online[0] if len(online) == 1 else None)
            return True, "未连 %s, 改用在线设备 %s" % (target, ", ".join(online))
        return False, "连接失败 %s（且无其它在线设备, 请先连车机热点）" % target

    # ---------- vapisend 回读(只读硬闭环) ----------
    # vapisend 输出 PARAM 是转义 JSON: \"sigName\":\"xxx\",\"sigVal\":\"25\"
    # 2026-10-19 血泪修复: 原来用一条正则同时抓 sigName+sigVal, 字符类
    # [^\\"}\\]] 多写一个反斜杠 -> 类实际只排除 \ " }, 后面的 ] 变类外字面量+*,
    # 每组只捕获 1 个字符! 单位数(0/1/3)恰好正常所以长期没发现, 实测 25→"2"、20→"2"。
    # 正确姿势(与海外台一致): 先 out.replace('\\"','"') 反转义成普通 JSON,
    # 再分别 findall sigName/sigVal, 按出现顺序 zip 配对。
    RE_VAPI_NAME = re.compile(r'"sigName"\s*:\s*"([^"]+)"')
    RE_VAPI_VAL = re.compile(r'"sigVal"\s*:\s*"([^"]*)"')

    def vapi_get(self, signal, timeout_ms=3000):
        """vapisend -get 只读信号值。返回 (0=ok, sigVal字符串); 失败 (-1, 输出片段)。只读, 不碰车。"""
        rc, out = self.run_cmd(["shell", "vapisend", "-get", signal, str(timeout_ms)], timeout=15)
        if rc != 0 or '"RESULT":0' not in out:
            return -1, out.strip()[-120:]
        fixed = out.replace('\\"', '"')
        names = self.RE_VAPI_NAME.findall(fixed)
        vals = self.RE_VAPI_VAL.findall(fixed)
        for nm, vv in zip(names, vals):
            if nm == signal:
                return 0, vv.strip()
        if vals:
            return 0, vals[0].strip()
        return -1, out.strip()[-120:]

    def probe_log_pipeline(self):
        """检测 bmlog 归档拉取链路是否可用。返回 True/False。"""
        try:
            dirs = self._bmlog_dirs()
            if not dirs:
                return False
            names = self._list_aplogs(dirs[0])
            return bool(names)
        except Exception:
            return False

    # ---------- bmlog 归档 ----------
    def _bmlog_dirs(self):
        """返回 bmlog 下各 boot 目录(如 /private/bmlog/83), 新->旧"""
        rc, out = self.run_cmd(["shell", "ls %s" % BMLOG_ROOT], timeout=20)
        dirs = []
        for token in out.split():
            t = token.strip()
            if re.fullmatch(r"\d{2,3}", t):
                dirs.append((int(t), "%s/%s" % (BMLOG_ROOT, t)))
        # boot 计数越大越新
        return [p for _, p in sorted(dirs, reverse=True)]

    def _list_aplogs(self, bdir):
        """列目录下 aplogcat 归档, 返回 [(文件名, 时间排序串)] 按文件名时间排序(新在后)"""
        rc, out = self.run_cmd(["shell", "ls %s" % bdir], timeout=20)
        names = [t.strip() for t in out.split() if "aplogcat" in t]
        names.sort()
        return names

    # ---------- 归档拉取/解压辅助 ----------
    @staticmethod
    def _safe_remove(p):
        try:
            os.remove(p)
        except Exception:
            pass

    def _stage_remote(self, bdir, name, tmp_remote, tail_from=None):
        """把归档复制到 tmpfs。tail_from=None 用 cat 全量; 否则 tail -c +N 取偏移后字节。
        ★ 坑(2026-08-31 实测): 该车 /bin/cp 是 busybox, 复制【正在写的活归档 .Z】会
          rc=0 却产出 0 字节(冻结 .zst 正常)。改用 cat/tail 流式重定向绕开。
        全程只读车机原归档, 只往 /data/local/tmp(tmpfs) 写临时副本。返回 True/False。"""
        src = "%s/%s" % (bdir, name)
        if tail_from is None:
            cmd = "cat %s > %s" % (src, tmp_remote)
        else:
            cmd = "tail -c +%d %s > %s" % (int(tail_from), src, tmp_remote)
        rc, _ = self.run_cmd(["shell", cmd], timeout=30)
        if rc != 0:
            return False
        _rc, _sz = self.run_cmd(["shell", "wc -c < %s" % tmp_remote], timeout=10)
        try:
            if int((_sz or "0").strip().split()[-1]) == 0:
                self.run_cmd(["shell", "rm -f %s" % tmp_remote], timeout=10)
                return False
        except Exception:
            pass
        return True

    def _remote_size(self, bdir, name):
        rc, out = self.run_cmd(["shell", "wc -c < %s/%s" % (bdir, name)], timeout=10)
        try:
            return int((out or "0").strip().split()[-1])
        except Exception:
            return None

    def _zstd_filter(self, local):
        """解压本地 zstd(可能是多帧拼接流)并过滤语音行。
        活归档末尾帧可能写一半 -> 解码到坏尾即停, 已解出部分有效(下轮增量会补齐)。"""
        import zstandard as zstd
        dctx = zstd.ZstdDecompressor()
        chunks = []
        try:
            with open(local, "rb") as ff:
                reader = dctx.stream_reader(ff)
                while True:
                    try:
                        chunk = reader.read(65536)
                    except Exception:
                        break  # 末尾活归档半帧解码失败, 已读内容有效
                    if not chunk:
                        break
                    chunks.append(chunk)
        except Exception:
            pass
        data = b"".join(chunks)
        return [ln for ln in data.decode("utf-8", "replace").splitlines() if VOICE_RX.search(ln)]

    def _reset_live_state(self):
        for _n, st in list(self._live_state.items()):
            self._safe_remove(st.get("local", ""))
            self._live_state.pop(_n, None)

    def _fetch_frozen(self, bdir, name, tmp_remote, suffix):
        """冻结 .zst 归档全量拉取(只读): cat 到 tmpfs -> pull -> 解压过滤。"""
        if name in self._arc_cache:
            return self._arc_cache[name]
        if not self._stage_remote(bdir, name, tmp_remote):
            return None
        local = os.path.join(self.app.workdir, "_vb_pull_%s.zst" % suffix)
        lines = None
        try:
            rc, _ = self.run_cmd(["pull", tmp_remote, local], timeout=90)
            if rc == 0 and os.path.exists(local):
                lines = self._zstd_filter(local)
                self._arc_cache[name] = lines
        except Exception as e:
            self.app.log_line("  [冻结归档解压失败] %s: %s" % (name, e))
        finally:
            self._safe_remove(local)
            self.run_cmd(["shell", "rm -f %s" % tmp_remote], timeout=15)
        return lines

    def _live_update(self, bdir, name, tmp_remote, suffix):
        """活归档【正确增量】: 车机整个 .Z 是【一个 zstd 大帧】, 帧头在 byte 0,
        帧没结束前只拉尾部字节没有帧头解不了(Unknown frame descriptor)。所以:
          - 网络: 只 tail -c +rsz 传【新增字节】(慢热点下省流量);
          - 本地: 保留从 byte 0 开始的完整副本, 把增量 append 上去;
          - 解码: 每次从本地副本 byte 0 流式解码(有帧头上下文), 末尾在写的半帧容错跳过。
        返回【全量】语音行(交给上层用行游标取新增)。首次: 全量 pull。"""
        st = self._live_state.get(name)
        local = os.path.join(self.app.workdir, "_vb_live_%s.zst" % suffix)
        if st is None:
            self._reset_live_state()
            if not self._stage_remote(bdir, name, tmp_remote):
                return None
            try:
                rc, _ = self.run_cmd(["pull", tmp_remote, local], timeout=90)
                if rc != 0 or not os.path.exists(local):
                    self._safe_remove(local)
                    return None
                rsz = self._remote_size(bdir, name)
                st = {"local": local, "rsz": rsz if rsz else os.path.getsize(local)}
                self._live_state[name] = st
                return self._zstd_filter(local)
            finally:
                self.run_cmd(["shell", "rm -f %s" % tmp_remote], timeout=15)
        # 增量: 拉 rsz 之后的字节 append
        rsz_now = self._remote_size(bdir, name)
        if rsz_now is not None and rsz_now > st["rsz"]:
            if self._stage_remote(bdir, name, tmp_remote, tail_from=st["rsz"] + 1):
                inc_local = os.path.join(self.app.workdir, "_vb_inc_%s" % suffix)
                try:
                    rc, _ = self.run_cmd(["pull", tmp_remote, inc_local], timeout=60)
                    if rc == 0 and os.path.exists(inc_local):
                        with open(local, "ab") as fout, open(inc_local, "rb") as fin:
                            fout.write(fin.read())
                        st["rsz"] = rsz_now
                except Exception as e:
                    self.app.log_line("  [活归档增量失败] %s: %s" % (name, e))
                finally:
                    self._safe_remove(inc_local)
                    self.run_cmd(["shell", "rm -f %s" % tmp_remote], timeout=15)
        return self._zstd_filter(local)

    def _transfer_rolled_live(self, frozen_name):
        """活归档滚成冻结文件: 用本地完整副本解码出全量行, 交给调用方按游标取新增。
        返回行列表(None 表示没跟踪过这个名字)。不重新 pull。"""
        st = self._live_state.pop(frozen_name, None)
        if not st:
            return None
        lines = []
        try:
            if os.path.exists(st.get("local", "")):
                # 滚动后帧已写完整, _zstd_filter 能解到文件真正结尾
                lines = self._zstd_filter(st["local"])
        except Exception:
            lines = []
        self._safe_remove(st.get("local", ""))
        return lines

    def collect_new_lines(self):
        """轮询返回新增语音行。
        冻结 .zst: arc_cache 命中则跳过; 刚由活归档滚成的用本地副本交接(不重拉);
                  其余没见过的全量拉一次。
        活归档 .Z:  _live_update 增量网络+本地完整解码, 行游标取新增。"""
        hits = []
        dirs = self._bmlog_dirs()
        if not dirs:
            return hits
        bdir = dirs[0]
        names = self._list_aplogs(bdir)
        for name in names:
            suffix = "%x" % (abs(hash(name)) % 0xFFFFFF)
            tmp_remote = "%s/_vb_%s" % (DEV_TMP, suffix)
            frozen = not name.endswith(".Z")
            if frozen:
                if name in self._arc_cache:
                    continue
                # 刚由活归档滚成? 本地副本交接
                rolled = self._transfer_rolled_live(name)
                if rolled is not None:
                    lines = rolled
                else:
                    lines = self._fetch_frozen(bdir, name, tmp_remote, suffix)  # 没跟踪过 -> 全量
                if lines:
                    self._arc_cache[name] = lines
                    start = self._cursor.get(name, 0)
                    for ln in lines[start:]:
                        hits.append(ln.rstrip(chr(10)))
                    self._cursor[name] = len(lines)
            else:
                lines = self._live_update(bdir, name, tmp_remote, suffix)
                if lines:
                    start = self._cursor.get(name, 0)
                    if len(lines) > start:
                        for ln in lines[start:]:
                            hits.append(ln.rstrip(chr(10)))
                        self._cursor[name] = len(lines)
        # 清理已不在目录的跟踪状态/本地文件
        live = set(names)
        for k in list(self._cursor.keys()):
            if k not in live:
                del self._cursor[k]
        for k in list(self._live_state.keys()):
            if k not in live:
                st = self._live_state.pop(k, None)
                if st:
                    self._safe_remove(st.get("local", ""))
        return hits

    def _all_voice_lines(self):
        """拉最新 boot 目录下所有归档的语音行(.zst 冻结走缓存, .Z 活归档现拉)。"""
        out = []
        dirs = self._bmlog_dirs()
        if not dirs:
            return out
        for name in self._list_aplogs(dirs[0]):
            lines, frozen = self._fetch_archive(dirs[0], name)
            if lines:
                out.extend(lines)
        return out

    @staticmethod
    def _line_ts(ln):
        """解析 'MM-DD HH:MM:SS.mmm' -> datetime(年取当前年); 失败 None"""
        m = RE_TSTAMP.match(ln)
        if not m:
            return None
        try:
            year = datetime.now().year
            return datetime.strptime("%d %s" % (year, m.group(1)), "%Y %m-%d %H:%M:%S.%f")
        except Exception:
            return None

    def snapshot_window(self, t0, t1):
        """拉一次日志, 只返回时间戳落在 [t0, t1] 内的语音行。"""
        res = []
        for ln in self._all_voice_lines():
            ts = self._line_ts(ln)
            if ts is not None and t0 <= ts <= t1:
                res.append(ln)
        return res

    def baseline(self):
        """建立车控信号基线: 返回 {ctrl.signal: sigVal}"""
        base = {}
        self._cursor = {}
        for ln in self.collect_new_lines():
            m = RE_SIG_NOTIFY.search(ln)
            if m:
                base[m.group(1)] = m.group(2)
        return base

    # 证据关键词: 出现任一说明注入的语音确实被 ASR/语音/车控处理了
    EVIDENCE_RX = re.compile(r"AsrdService|duiplus|XiaoYun|sendSomeipRequest|Nui\.duiplus|TTS|TtsService|vapi_client: on notify")

    def collect_window(self, t0):
        """注入/朗读后收集本条触发的语音/车控日志行, 返回行列表。
        车机 bmlog 按 ~30-60s 滚动时才 flush 一个 zstd 大帧; 帧没 flush 前归档 tail 里
        新增字节解不出内容。所以【归档 lag 永远追不到实时】, 不能靠 lag 收敛。改策略:
          每轮增量拉取累积; 一旦 (a) 见过注入后的【证据行】(ASR/TTS/SOA/信号) 且
          (b) 又看到归档内容被 flush(本轮新增了比证据更新的行, 即滚动补齐) -> 证据齐, 退出;
          否则轮询到 deadline(= 注入后允许语音执行+flush 的时长) 退出。
        全程有明确上限, 停止键(stop_flag)立即生效, 绝不死循环。"""
        deadline = time.time() + max(20.0, float(self.cfg.get("readback_sec", 12.0)) + 8.0)
        t_start = t0.timestamp() - 1.0
        win = []
        last_ts = None
        evidence_ts = None
        while True:
            added = 0
            for ln in self.collect_new_lines():
                ts = self._line_ts(ln)
                if ts is not None and ts.timestamp() >= t_start:
                    win.append(ln)
                    added += 1
                    if self.EVIDENCE_RX.search(ln):
                        evidence_ts = ts
                if ts is not None:
                    if last_ts is None or ts > last_ts:
                        last_ts = ts
            # 证据已出现, 且之后又 flush 出新行(滚动补齐) -> 判定材料齐了
            if evidence_ts is not None and last_ts is not None and last_ts > evidence_ts and added > 0:
                break
            lag = (datetime.now() - last_ts).total_seconds() if last_ts is not None else 999.0
            if lag <= 3.0 and evidence_ts is not None:
                break  # 归档已追近实时(极少, 滚动刚完成时)
            if self.stop_flag.is_set():
                break
            if time.time() >= deadline:
                if evidence_ts is None:
                    self.app.log_line("  [日志] 时间窗内未见语音/车控证据(归档未 flush 或该条无应答), 本条按无证据判定")
                break
            self._interruptible_sleep(1.5)
        return win

    def vapi_map_for(self, cmd, vmap):
        """返回命中的 (regex, signal, expect), 无命中 None。
        expect_group 非空时, 期望值取正则对应捕获组(动态指令, 如"温度调到25度"→{"25"})。"""
        for entry in vmap:
            rx, sig, expect, grp = (list(entry) + [None] * 4)[:4]
            m = rx.search(cmd)
            if m:
                if grp:
                    try:
                        expect = {str(m.group(int(grp)))}
                    except Exception:
                        pass
                return rx, sig, expect
        return None

    # ---------- 实时 logctl 流(2026-09-01, 代替 bmlog 归档慢链路) ----------
    def start_log_capture(self):
        """先试实时 logctl 流(秒级、车机端 grep)。成功 True; 失败 False(回退归档)。"""
        if not bool(self.cfg.get("use_live", True)):
            return False
        live = LiveCatcher(self)
        try:
            if live.start():
                self.live = live
                self.app.log_line("[判定] 已接实时 logctl 流(adb -host，车机端 grep 过滤, 秒级出日志)")
                return True
            self.app.log_line("[判定] 实时 logctl 流 5s 内无命中, 回退 bmlog 归档")
        except Exception as e:
            self.app.log_line("[判定] 实时流启动异常(%s), 回退 bmlog 归档" % e)
        self.live = None
        return False

    def live_baseline(self):
        """实时流基线: 清缓冲后采 2s 信号。"""
        base = {}
        if not self.live:
            return base
        self.live.lines_since(0, pre_clear=True)
        end = time.time() + 2.0
        while time.time() < end:
            time.sleep(0.3)
        for ln in self.live.lines_since(0):
            m = RE_SIG_NOTIFY.search(ln)
            if m:
                base[m.group(1)] = m.group(2)
        return base

    def stop_log_capture(self):
        if self.live:
            try:
                self.live.stop()
            except Exception:
                pass
            self.live = None

    def collect_window_live(self, t_fire):
        """从实时流取本条窗口的行。实时到不等归档: 看到应答 TTS(再等 1s 收 SOA/信号)
        或硬失败即提前收; 否则到 readback 超时。"""
        win = []
        if not self.live:
            return win
        start_epoch = t_fire.timestamp() - 1.0
        max_wait = max(6.0, float(self.cfg.get("readback_sec", 6.0)) + 4.0)
        deadline = time.time() + max_wait
        tts_seen = None
        while time.time() < deadline:
            if self.stop_flag.is_set():
                break
            for ln in self.live.lines_since(start_epoch):
                if ln in win:
                    continue
                win.append(ln)
                if RE_FAIL_HARD.search(ln):
                    self._live_grace(start_epoch, win, 1.0)
                    return win
                # 应答 TTS: play tts 且不是唤醒回铃(回铃行含 wakeup)
                if "play tts:" in ln and "wakeup" not in ln:
                    tts_seen = time.time()
            if tts_seen is not None and time.time() - tts_seen >= 1.0:
                self._live_grace(start_epoch, win, 0.6)
                break
            time.sleep(0.25)
        return win

    def _live_grace(self, start_epoch, win, secs):
        end = time.time() + secs
        while time.time() < end:
            if self.stop_flag.is_set():
                return
            time.sleep(0.15)
            for ln in self.live.lines_since(start_epoch):
                if ln not in win:
                    win.append(ln)

    # ---------- 判定 ----------
    @staticmethod
    def _tts_texts(lines):
        out = []
        for ln in lines:
            for c in RE_TTS_CONTENT.findall(ln):
                c2 = re.sub(r"</?emo[^>]*>", "", c)
                c2 = c2.replace('\\"', '"').replace("\\n", " ").strip()
                # 只要像中文应答(含汉字)
                if c2 and re.search(r"[一-鿿]", c2):
                    out.append(c2)
        return out

    @staticmethod
    def _asr_texts(lines):
        """尽力提取 ASR 识别文本(不同 tag 字段名不一, 宽松匹配常见字段)"""
        texts = []
        for ln in lines:
            for pat in [r'"(?:asr_text|asrText|text|result|recognition|voice_text)"\s*:\s*"((?:[^"\\]|\\.)*)"',
                        r"(?:asr|ASR|识别)[^\"']{0,20}[\"']([^\"']{2,40})[\"']"]:
                for t in re.findall(pat, ln):
                    t = t.replace('\\"', '"').strip()
                    if len(re.findall(r"[一-鿿]", t)) >= 4 and len(t) <= 40:
                        texts.append(t)
        return texts

    def judge(self, cmd, lines, baseline=None, verify_carctrl=True, has_mapping=False):
        """按时间窗日志判定。返回 (status, detail, tts_text)。
        车控证据 = SOME/IP 下发, 或非遥测噪声的 ctrl 信号变化/出现。传感器噪声一律不算。"""
        baseline = baseline or {}
        text = "\n".join(lines)
        tts = self._tts_texts(lines)
        asr = self._asr_texts(lines)
        soa_send_raw = RE_SOA_SEND.findall(text)
        soa_evt_raw = RE_SOA_EVT.findall(text)
        # 2026-10-19 实测(静默 20 秒抓流): banma.smartambientlampsc.SmartAmbientLamp 在
        # 【不发任何指令】的窗口里仍以 ~21 次/秒 发送 sendSomeipRequest(422 次/20s),
        # 是彻头彻尾的常驻心跳。它一旦被当车控证据, 任何指令(含氛围灯自身)都会假绿。
        # 这里先从证据里剔除, 原始列表保留供详情展示。
        soa_send = [s for s in soa_send_raw if not any(h in s for h in HEARTBEAT_SERVICES)]
        soa_evt = [s for s in soa_evt_raw if not any(h in s for h in HEARTBEAT_SERVICES)]
        # 发送侧(sendSomeipRequest)一律算车控动作; 事件侧需与指令语义相关才算(排除无关心跳)
        rel_kws = []
        for pat, kws in SVC_RELEVANCE:
            if re.search(pat, cmd):
                rel_kws.extend(kws)
        # 2026-10-19: 具体灯具指令排除氛围灯服务(否则 SmartAmbientLamp 常驻发送会造成假 PASS)
        if SPECIFIC_LAMP_RE.search(cmd):
            rel_kws = [k for k in rel_kws if "ambient" not in k.lower()]
        # 2026-10-19 假绿修复: 发送侧(sendSomeipRequest)原来一律算车控证据,
        # 实测窗口内氛围灯/车辆证书管理等无关服务常驻发送, AC 指令什么都没干也能判 PASS。
        # 现在发送侧与事件侧一样过语义相关性: 命中关键词的服务才算; 关键词为空(非车控指令)则一律不算。
        if rel_kws:
            soa_send = [svc for svc in soa_send if any(k in svc for k in rel_kws)]
        else:
            soa_send = []
        evt_kept = [svc for svc in soa_evt if any(k in svc for k in rel_kws)] if rel_kws else []
        someip = sorted(set(soa_send) | set(evt_kept))
        # 车控信号: 过滤遥测噪声; 只保留相对基线变化或新出现的执行器信号
        # 2026-10-19: 还要过【域相关性】—— 只在指令语义对应的信号域里找变化,
        # 否则别的域在动(座椅/方向盘)也会被当本条证据(实测「折叠后视镜」被座椅状态兜过)。
        allow_doms = signal_domains_for(cmd)
        sig_changed = []
        sig_offtopic = []          # 域不相关的变化, 只展示不当证据
        for ln in lines:
            m = RE_SIG_NOTIFY.search(ln)
            if not m:
                continue
            sig, val = m.group(1), m.group(2)
            if not _is_actuator_signal(sig):
                continue
            if sig in baseline:
                if baseline[sig] == val:
                    continue
                item = "%s:%s→%s" % (sig, baseline[sig], val)
            else:
                item = "%s=%s" % (sig, val)
            if allow_doms and sig.startswith(tuple(allow_doms)):
                sig_changed.append(item)
            else:
                sig_offtopic.append(item)
        sig_changed = sorted(set(sig_changed))
        sig_offtopic = sorted(set(sig_offtopic))
        tts_refuse = any(any(w in t for w in REFUSE_WORDS) for t in tts)
        wake_only = _wake_only(tts)
        hard_fail = bool(RE_FAIL_HARD.search(text))
        tts_text = " / ".join(tts[-2:])

        is_car = bool(re.search(r"座椅|空调|温度|风量|循环|AC|出风|吹|加热|通风|按摩|方向盘|"
                                r"模式|车窗|后视镜|零重力|便利进出|后排出风|"
                                # 2026-10-19 补: 灯具类也是车控(实测"打开近光灯"因不在词表,
                                # 被当媒体类走了"有应答即 PASS"分支 -> 假 PASS)
                                r"灯|日光|天窗|车门|后备箱|雨刮|雨刷|HUD|氛围|"
                                r"悬架|悬挂|底盘|后视镜|座椅记忆", cmd))
        # 2026-10-19: "循环/模式"误把媒体指令当天控 → 假 FAIL(实测: 切换到单曲循环、2D/3D模式)。
        # 播放类(单曲/随机/顺序/歌单/音乐/列表)与 2D/3D/地图/导航 模式属于媒体/界面设置, 不算车控。
        if is_car and re.search(r"播放|单曲|随机|顺序|歌单|音乐|列表|2D|3D|二D|三D|地图|导航", cmd):
            is_car = False
        cond_fail = any(any(w in t for w in CONDITION_WORDS) for t in tts)
        detail_parts = []
        if tts:
            detail_parts.append("应答: " + tts_text)
        if asr:
            detail_parts.append("识别: " + " / ".join(asr[-2:]))
        if someip:
            detail_parts.append("车控SOA✓: " + ", ".join(someip[:3]))
        if sig_changed:
            detail_parts.append("信号: " + "; ".join(sig_changed[:4]))
        if sig_offtopic:
            detail_parts.append("他域信号(不算证据): " + "; ".join(sig_offtopic[:2]))
        detail = " | ".join(detail_parts) if detail_parts else "未抓到 ASR/TTS/车控日志"

        # 1) 硬失败特征优先(且无任何车控证据)
        if hard_fail and not (someip or sig_changed):
            return "FAIL", "[车控报错] " + detail, tts_text
        # 2) TTS 明确拒绝
        if tts_refuse:
            return "FAIL", "[语音拒绝] " + detail, tts_text
        # 2.5) 2026-10-19: 条件不满足/需手动(宠物模式电源不满足、后视镜要手动滚轮、
        #      雨刮维护要在中控屏操作、小憩没开、洗车模式现在是关的...) —— 与能力拒绝分开统计
        if cond_fail:
            return "FAIL", "[条件不满足/需手动] " + detail, tts_text
        # 2.8) 仅唤醒应答: 车机只回了"在呢/来了/下午好", 完全没回复指令内容 -> 算无应答
        #      (有车控证据时不算, 说明实际执行了)
        if wake_only and not (someip or sig_changed):
            return "NO_RESP", "[仅唤醒应答·未回复指令] " + detail, tts_text
        # 3) 车控类: 先看有没有硬证据; 没有则按【该指令有无可用信号】分流
        #    2026-10-19(大人要求): 能找到 vapi 信号的就用信号硬闭环;
        #    车机上压根没有对应信号的, 就用车机应答判定 —— 不再一律判 FAIL。
        if is_car and verify_carctrl:
            if someip or sig_changed:
                return "PASS", detail, tts_text
            if tts:
                if has_mapping:
                    # 有映射: 后面会用 vapisend 回读覆盖成 PASS/FAIL。
                    # 属性类(颜色/亮度/档位)即使开关对上, 属性本身也验证不了 -> 标注需目视。
                    mark = "[待回读校验]"
                    if ATTRIBUTE_CMD_RE.search(cmd):
                        mark = "[待回读校验·属性需目视]"
                    return "PASS", mark + " " + detail, tts_text
                # 无映射 = 车机上没有该功能的信号, 只能信车机应答
                return "PASS", "[仅靠应答·无信号可依] " + detail, tts_text
            return "NO_RESP", detail, tts_text
        # 4) 媒体/应用类(车机上没有信号): 有应答/识别即过
        if tts or asr or someip or sig_changed:
            return "PASS", "[仅靠应答·媒体/应用] " + detail, tts_text
        return "NO_RESP", detail, tts_text

    # ---------- 主流程(自动注入, 不拉日志) ----------
    def run_batch(self, items, start_offset=0, prior_results=None):
        self.running = True
        self.stop_flag.clear()
        if start_offset == 0 and self.cfg.get("auto_connect", True):
            self.app.log_line("[连接] 自动连接热点 ...")
            ok, msg = self.auto_connect()
            self.app.log_line("[连接] " + msg)
            if not ok:
                self.app.log_line("[中止] 未能连接车机。请确认已连车机热点。")
                self.app.finish_run(list(prior_results or []), stopped=True)
                return
        # 2026-10-19(大人要求): node 注入通道已【移除】。
        # 实测它对媒体/应用/屏幕类指令会丢失: 全量 17 条 NO_RESP 里有 8 条是注入通道问题,
        # 换朗读后全部正常; 「打开车窗」注入下 driver_ctrl 恒 0、朗读下 100。
        # 为保证数据一致性与真实性, 一律走 PC 朗读(真实语音链路)。
        devs, _ = self.devices()
        if devs:
            self.app.log_line("[设备] " + ", ".join(devs))
        else:
            self.app.log_line("[设备] 未发现 adb 设备")
        speaker = PcSpeaker()
        if not speaker.ok:
            self.app.log_line("[中止] PC 朗读不可用: " + str(getattr(speaker, "err", "")))
            self.app.finish_run(list(prior_results or []), stopped=True)
            return
        self._speaker = speaker
        wake = str(self.cfg.get("pc_wake_word", "")).strip()
        if start_offset == 0:
            tip = "PC 朗读 (语音 %s, 输出 %s) — 电脑念指令、车机麦克风听" % (
                speaker.voice_name, getattr(speaker, "out_name", "?"))
            if wake:
                tip += "；每条先念唤醒词【%s】" % wake
            self.app.log_line("[方式] " + tip)
            self.app.log_line("[提示] 请把电脑放在车机麦克风附近、车内保持安静")

        results = list(prior_results or [])
        interval = float(self.cfg.get("interval_sec", 1.5))
        total = len(items)
        ok_n = 0
        # ---- 车控判定接线(2026-08-31): 日志证据 + vapisend 只读回读 ----
        verify_on = bool(self.cfg.get("verify_carctrl", True))
        # 2026-10-19: 去掉 and use_inject —— vapisend -get 是纯只读, 不碰车,
        # PC 朗读模式下也应开回读硬闭环(海外版同款修复), 否则朗读模式没有任何硬证据。
        vapi_on = bool(self.cfg.get("vapi_verify", True))
        live_ok = False
        vmap = load_vapi_map() if vapi_on else []
        log_ok = False
        sig_base = {}
        if verify_on:
            live_ok = self.start_log_capture()
            if live_ok:
                try:
                    sig_base = self.live_baseline()
                except Exception:
                    sig_base = {}
                tail = "；vapisend 回读硬闭环已开(%d 条映射)" % len(vmap) if vapi_on else ""
                self.app.log_line("[判定] 实时流判定中, 车控类要求 SOME/IP下发或信号变化" + tail)
        log_ok = False
        if verify_on and not live_ok:
            log_ok = self.probe_log_pipeline()
            if log_ok:
                try:
                    sig_base = self.baseline()
                except Exception:
                    log_ok = False
                mode_note = ""  # 2026-10-19 起朗读模式也回读 vapi, 不再是"不可回读"
                self.app.log_line("[判定] 已接 bmlog 归档日志链路(非实时, 有滚动延迟) " + mode_note)
            else:
                self.app.log_line("[判定][警告] 日志链路不可用, 本轮回退为【注入即PASS/仅确认念出】, 不判车控")
        if start_offset > 0:
            for r in results:
                if len(r) >= 3 and r[2] == "PASS":
                    ok_n += 1
            for _ in range(start_offset):
                self.app.tick()
        for idx, (seq, cmd) in enumerate(items, 1):
            if idx <= start_offset:
                continue
            if self.stop_flag.is_set():
                self.app.log_line("[停止] 用户中止")
                break
            self.app.show_prompt(idx, total, cmd)
            fired = False
            fire_detail = ""
            t_fire = datetime.now()
            # 2026-10-19: node 注入分支已移除, 一律 PC 朗读
            self.app.log_line("── [%d/%d] #%s  %s  (PC朗读)" % (idx, total, seq, cmd))
            wake = str(self.cfg.get("pc_wake_word", "")).strip()
            err = ""
            try:
                if wake:
                    _rc, _e = speaker.say(wake)
                    if _rc != 0:
                        err = _e
                    # 2026-10-19 实测: 唤醒应答 TTS 从车机自己的喇叭播出, 会被车机麦克风拾音,
                    # 0.8s 间隔时指令与自己的 TTS 重叠 -> 指令丢失(车机无响应/不执行)。
                    # 实测 2.5s 间隔可稳定识别执行; 可用 config wake_gap_sec 调整。
                    self._interruptible_sleep(float(self.cfg.get("wake_gap_sec", 2.5)))
                if not err:
                    _rc, _e = speaker.say(cmd)
                    if _rc != 0:
                        err = _e
            except Exception as _ex:
                err = str(_ex)
            if err:
                status, detail, tts = "ERR", "朗读失败: " + str(err)[:120], ""
            else:
                fired = True
                wait_s = float(self.cfg.get("pc_wait_sec", 6.0))
                fire_detail = "已朗读,等车机执行%.0fs" % wait_s
                if not (verify_on and live_ok):
                    self._interruptible_sleep(wait_s)

            if fired:
                # --- 收集本条时间窗日志并判定(实时流优先, 回退归档) ---
                win = []
                if verify_on and live_ok:
                    try:
                        win = self.collect_window_live(t_fire)
                    except Exception as _e:
                        self.app.log_line("  [实时日志异常] %s" % _e)
                        win = []
                elif verify_on and log_ok:
                    try:
                        win = self.collect_window(t_fire)
                    except Exception as _e:
                        self.app.log_line("  [日志异常] %s" % _e)
                        win = []
                if not (verify_on and (log_ok or live_ok)):
                    # 2026-10-19 假绿修复: 日志链路不可用=无法验证, 绝不能记 PASS(会给整轮制造假数据),
                    # 改记 ERR, 让这一轮一眼看得出无效。
                    status, detail, tts = "ERR", fire_detail + "(未判车控:日志链路不可用)", ""
                else:
                    # 2026-10-19: 先算映射命中, judge 才知道"这条指令有没有信号可依"
                    hit = self.vapi_map_for(cmd, vmap) if vapi_on else None
                    status, detail, tts = self.judge(cmd, win, sig_base, verify_on,
                                                     has_mapping=bool(hit))
                    # --- 命中 vapi 映射: 只读回读信号做硬闭环 ---
                    if hit:  # 2026-10-19: 去掉 and use_inject, 朗读模式同样只读回读
                        _rx, vsig, expect = hit
                        self._interruptible_sleep(2.0)  # 等执行器到位
                        vrc, vval = self.vapi_get(vsig)
                        # 回读有结果时, 清掉 judge 阶段占位标记(它只是"等回读"的临时态)
                        _clean = re.sub(r"\[(待回读校验(?:·属性需目视)?|仅唤醒应答·未回复指令|"
                                        r"仅靠应答·[^\]]*)\]\s*", "", detail)
                        if vrc == 0:
                            if vapi_value_ok(vval, expect):
                                status = "PASS"
                                detail = "[回读OK] %s=%s ✓ | " % (vsig, vval) + _clean
                            else:
                                exp_show = "/".join(sorted(expect)) or "读到即可"
                                status = "FAIL"
                                detail = "[回读不符] %s=%s,期望%s ✗ | " % (vsig, vval, exp_show) + _clean
                        else:
                            detail = "[回读失败] %s | " % vsig + detail
                if status == "PASS":
                    ok_n += 1
            self.app.log_line("  -> %s | %s" % (status, detail))
            # 2026-10-19 移植海外版"问题提报": 末列记录【指令发出时刻】, 供提报表自动填「故障时间」
            results.append([seq, cmd, status, detail, tts, t_fire.strftime(REPORT_TS_FMT)])
            self.app.tick()
            self.app.hide_prompt()
            if idx < total and not self.stop_flag.is_set():
                time.sleep(interval)
        self.stop_log_capture()
        self.running = False
        stopped = self.stop_flag.is_set() and len(results) < total
        if stopped:
            self.app._paused_items = items
            self.app._paused_offset = len(results)
            self.app._paused_results = results
            self.app.log_line("[暂停] 已停在第 %d/%d 条；成功注入累计 %d 条。再点「继续压测」接着跑。"
                              % (len(results), total, ok_n))
        else:
            self.app.log_line("[完成] 成功注入 %d/%d 条" % (ok_n, len(results)))
        self.app.finish_run(results, stopped=stopped)

    def _interruptible_sleep(self, secs):
        """可被停止键打断的等待。"""
        end = time.time() + max(0.0, float(secs))
        while time.time() < end:
            if self.stop_flag.is_set():
                return
            time.sleep(0.2)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("8295车机 语音指令压测台 · P12M2 跟读版   🐺 哮天犬")
        self.geometry("1200x820")
        self.minsize(1040, 720)
        self.cfg = load_json(CONFIG_PATH, DEFAULT_CONFIG)
        cmds = load_json(COMMANDS_PATH, list(SEED_COMMANDS))
        self.commands = cmds if isinstance(cmds, list) else list(SEED_COMMANDS)
        self.engine = Engine(self)
        self.ui_queue = queue.Queue()
        self._last_results = []
        # 断点续跑: _paused_items=整轮条目, _paused_offset=已完成条数, _paused_results=累计结果
        self._paused_items = None
        self._paused_offset = 0
        self._paused_results = []
        # 2026-10-19「仅朗读」通道的线程/停止信号(见 _start_readonly)
        self._ro_thread = None
        self._ro_stop = threading.Event()
        # 工作目录(临时归档/注入JS): 优先 config.cache_dir(建议 D 盘固定路径, 避免堆 C 盘 Temp);
        # 配了就在其下建本次会话子目录, 没配/不可写则回退系统 Temp。
        self.workdir = self._make_workdir()
        try:
            self._cleanup_stale_workdirs()
        except Exception:
            pass
        self._build_ui()
        self._refresh_cmd_list()
        self.after(150, self._poll_queue)
        # 2026-10-19: 启动即检测连接(勾了自动连接就先连), 取代原「刷新设备」按钮
        self.after(600, self._startup_connect)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        pad = {"padx": 6, "pady": 4}
        top = ttk.LabelFrame(self, text="连接 · 8295车机"); top.pack(fill="x", padx=8, pady=(8, 4))
        # 2026-10-19 精简(大人要求):
        #  · 车机 IP + 端口 合并成一个「ip:port」输入框(原来是 2 个标签 + 2 个框, 白占地方)
        #  · 删「刷新设备」按钮 —— 它只刷新显示、不改任何状态; 连接后已自动刷新,
        #    启动时也会自动检测一次, 这个按钮纯属多余
        #  · 状态改成醒目圆点, 一眼看出通没通
        ttk.Label(top, text="车机地址").grid(row=0, column=0, **pad)
        self.addr = tk.StringVar(value="%s:%d" % (
            self.cfg.get("wifi_ip", "192.168.100.1"), int(self.cfg.get("wifi_port", 9555))))
        e_addr = ttk.Entry(top, textvariable=self.addr, width=22)
        e_addr.grid(row=0, column=1, **pad)
        e_addr.bind("<Return>", lambda _e: self._do_connect())    # 回车即连接
        self.btn_conn = ttk.Button(top, text="连接车机", command=self._do_connect, width=10)
        self.btn_conn.grid(row=0, column=2, **pad)
        self.auto_conn = tk.BooleanVar(value=bool(self.cfg.get("auto_connect", True)))
        ttk.Checkbutton(top, text="启动时自动连接", variable=self.auto_conn).grid(row=0, column=3, **pad)
        self.conn_status = ttk.Label(top, text="● 未检测", foreground="#888",
                                     font=("微软雅黑", 9, "bold"))
        self.conn_status.grid(row=0, column=4, sticky="w", **pad)
        top.grid_columnconfigure(4, weight=1)

        # 跟读大字提示条
        self.prompt_lbl = tk.Label(self, text="", font=("微软雅黑", 26, "bold"),
                                   bg="#0d47a1", fg="#ffffff", height=2)
        self.prompt_lbl.pack(fill="x", padx=8, pady=(2, 4))

        body = ttk.Panedwindow(self, orient="horizontal"); body.pack(fill="both", expand=True, padx=8, pady=4)
        left = ttk.Frame(body); body.add(left, weight=3)
        bar = ttk.Frame(left); bar.pack(fill="x", pady=(0, 4))
        ttk.Label(bar, text="指令列表", font=("微软雅黑", 10, "bold")).pack(side="left")
        self.count_lbl = ttk.Label(bar, text="", foreground="#666"); self.count_lbl.pack(side="left", padx=8)
        ttk.Button(bar, text="导入xlsx", command=self._import_xlsx).pack(side="right", padx=4)
        ttk.Button(bar, text="删除选中", command=self._del_cmd).pack(side="right", padx=4)
        lf = ttk.Frame(left); lf.pack(fill="both", expand=True)
        self.cmd_list = tk.Listbox(lf, selectmode="extended", font=("微软雅黑", 10))
        sb = ttk.Scrollbar(lf, orient="vertical", command=self.cmd_list.yview)
        self.cmd_list.configure(yscrollcommand=sb.set)
        self.cmd_list.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        self.cmd_list.bind("<Double-Button-1>", self._edit_cmd)
        # 2026-10-19「意图优先」: 勾了「只跑选中」时改选择 = 改变跑哪些 -> 作废断点
        self.cmd_list.bind("<<ListboxSelect>>", self._on_sel_change)
        af = ttk.Frame(left); af.pack(fill="x", pady=(4, 0))
        ttk.Label(af, text="新指令:").pack(side="left")
        self.new_cmd = tk.StringVar()
        ent = ttk.Entry(af, textvariable=self.new_cmd); ent.pack(side="left", fill="x", expand=True, padx=4)
        ent.bind("<Return>", lambda _: self._add_cmd())
        ttk.Button(af, text="加入", command=self._add_cmd).pack(side="left")

        right = ttk.Frame(body); body.add(right, weight=4)
        pf = ttk.LabelFrame(right, text="执行参数"); pf.pack(fill="x", pady=(0, 4))
        self.readback_sec = tk.DoubleVar(value=float(self.cfg.get("readback_sec", 6.0)))
        self.interval_sec = tk.DoubleVar(value=float(self.cfg.get("interval_sec", 1.5)))
        self.loop_rounds = tk.IntVar(value=1)
        self.verify_car = tk.BooleanVar(value=bool(self.cfg.get("verify_carctrl", True)))
        self.vapi_verify = tk.BooleanVar(value=bool(self.cfg.get("vapi_verify", True)))
        for i, (lbl, var, w) in enumerate([("跟读等待(s)", self.readback_sec, 6),
                                           ("指令间隔(s)", self.interval_sec, 6),
                                           ("循环轮数", self.loop_rounds, 5)]):
            ttk.Label(pf, text=lbl).grid(row=0, column=i*2, padx=4, pady=4, sticky="e")
            ttk.Entry(pf, textvariable=var, width=w).grid(row=0, column=i*2+1, padx=2, pady=4)
        cf = ttk.Frame(pf); cf.grid(row=0, column=6, columnspan=3, rowspan=2, padx=6, sticky="w")
        ttk.Checkbutton(cf, text="车控类要求看到车控下发/信号", variable=self.verify_car).pack(anchor="w", pady=1)
        ttk.Checkbutton(cf, text="vapisend回读硬闭环(命中映射时读回信号校验)", variable=self.vapi_verify).pack(anchor="w", pady=1)
        # 2026-10-19(大人要求): 「下发方式」选择器已移除 —— node 注入通道停用,
        # 固定走 PC 朗读(真实语音链路)。保留 self.inject_mode 变量仅为兼容可能的外部引用。
        self.inject_mode = tk.StringVar(value="speak")
        mf = ttk.Frame(pf); mf.grid(row=1, column=0, columnspan=6, sticky="w", padx=4, pady=(2, 2))
        ttk.Label(mf, text="下发方式:").pack(side="left")
        ttk.Label(mf, text="PC 朗读（电脑念、车机麦克风听）",
                  foreground="#0066cc").pack(side="left", padx=6)
        # PC 朗读参数
        sf = ttk.Frame(pf); sf.grid(row=2, column=0, columnspan=9, sticky="w", padx=4, pady=(0, 4))
        ttk.Label(sf, text="PC朗读:").pack(side="left")
        self.pc_wake = tk.StringVar(value=str(self.cfg.get("pc_wake_word", "你好智己")))
        ttk.Label(sf, text="唤醒词").pack(side="left", padx=(6, 2))
        ttk.Entry(sf, textvariable=self.pc_wake, width=10).pack(side="left")
        self.pc_wait = tk.DoubleVar(value=float(self.cfg.get("pc_wait_sec", 6.0)))
        ttk.Label(sf, text="念后等(s)").pack(side="left", padx=(6, 2))
        ttk.Entry(sf, textvariable=self.pc_wait, width=5).pack(side="left")

        ctl = ttk.Frame(right); ctl.pack(fill="x", pady=4)
        self.sel_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(ctl, text="只跑选中", variable=self.sel_only).pack(side="left")
        # 2026-10-19「意图优先」(移植海外版): 改"跑哪些"即作废断点, 不用弹窗问
        self.sel_only.trace_add("write", lambda *a: self._on_intent_change("「只跑选中」已切换"))
        # 2026-10-19「仅朗读(不判定)」软开关(移植海外版): 车机不在线也能当朗读器用,
        # 只念指令, 不连车机/不判定/不出结果, 与压测流程完全隔离。
        self.readonly_mode = tk.BooleanVar(value=False)
        ttk.Checkbutton(ctl, text="仅朗读(不判定)", variable=self.readonly_mode).pack(side="left", padx=(10, 0))
        self.btn_run = ttk.Button(ctl, text="▶ 开始自动压测", command=self._start); self.btn_run.pack(side="left", padx=6)
        self.btn_restart = ttk.Button(ctl, text="⟲ 重头开始", command=self._restart, state="disabled"); self.btn_restart.pack(side="left", padx=(0, 6))
        self.btn_stop = ttk.Button(ctl, text="■ 停止", command=self._stop, state="disabled"); self.btn_stop.pack(side="left")
        self.progress = ttk.Progressbar(ctl, mode="determinate"); self.progress.pack(side="left", fill="x", expand=True, padx=8)
        self.prog_lbl = ttk.Label(ctl, text="0/0"); self.prog_lbl.pack(side="left")

        tf = ttk.LabelFrame(right, text="结果"); tf.pack(fill="both", expand=True, pady=4)
        cols = ("seq", "cmd", "status", "detail")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=8)
        for c, w, t in [("seq", 60, "序号"), ("cmd", 200, "指令"), ("status", 70, "结果"), ("detail", 480, "判定详情")]:
            self.tree.heading(c, text=t); self.tree.column(c, width=w, anchor="w")
        tsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tsb.set); self.tree.pack(side="left", fill="both", expand=True); tsb.pack(side="right", fill="y")
        self.tree.tag_configure("PASS", background="#e6ffed"); self.tree.tag_configure("FAIL", background="#ffecec")
        self.tree.tag_configure("NO_RESP", background="#fff7e6"); self.tree.tag_configure("ERR", background="#ffecec")

        rb = ttk.Frame(right); rb.pack(fill="x")
        ttk.Button(rb, text="导出CSV", command=self._export_csv).pack(side="right")
        ttk.Button(rb, text="生成问题提报", command=self._gen_fail_report).pack(side="right", padx=4)
        ttk.Button(rb, text="清空结果", command=self._clear_results).pack(side="right", padx=4)
        self.summary_lbl = ttk.Label(rb, text="", font=("微软雅黑", 9, "bold")); self.summary_lbl.pack(side="left")

        lf2 = ttk.LabelFrame(right, text="实时日志"); lf2.pack(fill="both", expand=True, pady=(4, 0))
        self.logbox = scrolledtext.ScrolledText(lf2, height=9, font=("Consolas", 9),
                                                bg="#1e1e1e", fg="#d4d4d4", insertbackground="#fff")
        self.logbox.pack(fill="both", expand=True); self.logbox.configure(state="disabled")

    def _parse_addr(self):
        """解析「ip:port」输入框 -> (ip, port)。格式不对就回退默认, 不打断流程。"""
        raw = (self.addr.get() or "").strip()
        m = re.match(r"^\s*([0-9]+(?:\.[0-9]+){3})\s*:\s*([0-9]+)\s*$", raw)
        if m:
            return m.group(1), int(m.group(2))
        # 只填了 IP(没端口) 也接受
        if re.match(r"^\s*[0-9]+(?:\.[0-9]+){3}\s*$", raw):
            return raw, 9555
        return "192.168.100.1", 9555

    def _collect_cfg(self):
        def num(var, default):
            try:
                return var.get()
            except Exception:
                return default
        _ip, _port = self._parse_addr()
        self.cfg.update({
            "conn_mode": "wifi",
            "wifi_ip": _ip,
            "wifi_port": _port,
            "use_host": True,
            "auto_connect": bool(self.auto_conn.get()),
            "readback_sec": float(num(self.readback_sec, 6.0)),
            "interval_sec": float(num(self.interval_sec, 1.5)),
            "verify_carctrl": bool(self.verify_car.get()),
            "vapi_verify": bool(self.vapi_verify.get()),
            "inject_mode": "speak",          # 2026-10-19: 注入通道已移除, 固定朗读
            "pc_wake_word": self.pc_wake.get().strip(),
            "pc_wait_sec": float(num(self.pc_wait, 6.0)),
        })
        save_json(CONFIG_PATH, self.cfg)

    def _async(self, fn, cb):
        def worker():
            try:
                r = fn()
            except Exception as e:
                r = (-1, str(e))
            self.ui_queue.put(("cb", (cb, r)))
        threading.Thread(target=worker, daemon=True).start()

    def _do_connect(self):
        """连接车机 —— 界面上唯一的连接动作: 解析地址 → adb connect → 自动刷新状态。"""
        ip, port = self._parse_addr()
        self.addr.set("%s:%d" % (ip, port))          # 规范化回显(只填 IP 时补上默认端口)
        self._collect_cfg()
        self.conn_status.configure(text="● 连接中…", foreground="#b8860b")
        self.btn_conn.configure(state="disabled")
        self.log_line("[连接] 正在连接 %s:%d ..." % (ip, port))

        def done(r):
            try:
                self.btn_conn.configure(state="normal")
                msg = r[1] if isinstance(r, (tuple, list)) and len(r) > 1 else str(r)
                self.log_line(msg)
            except Exception:
                pass
            self._do_devices()                       # 连完立即刷新状态(替代原「刷新设备」)

        self._async(lambda: self.engine.auto_connect(), done)

    def _do_devices(self):
        """只读刷新连接状态。不写日志(启动时自动检测, 避免刷屏)。"""
        def show(r):
            devs, out = r
            if devs:
                self.conn_status.configure(text="● 已连接  %s" % ", ".join(devs),
                                           foreground="#0a7d28")
            else:
                self.conn_status.configure(text="● 未连接（请确认电脑已连车机热点）",
                                           foreground="#c00")
        self._async(lambda: self.engine.devices(), show)

    def _startup_connect(self):
        """启动即反映真实连接状态: 勾了「启动时自动连接」就先连一次, 否则只检测。"""
        try:
            if bool(self.auto_conn.get()):
                self._do_connect()
            else:
                self._do_devices()
        except Exception as e:
            self.log_line("[连接] 启动检测失败: %s" % e)

    def _refresh_cmd_list(self):
        self.cmd_list.delete(0, "end")
        for i, c in enumerate(self.commands, 1):
            self.cmd_list.insert("end", "%3d. %s" % (i, c))
        self.count_lbl.configure(text="共 %d 条" % len(self.commands))

    def _persist_commands(self):
        save_json(COMMANDS_PATH, self.commands); self._refresh_cmd_list()
        # 指令列表变了, 旧断点作废
        if self._paused_items is not None and not self.engine.running:
            self._reset_resume(silent=True)

    # ---------- 2026-10-19「意图优先」(移植海外版): 意图一变就作废断点 ----------
    # 设计: 用户改动了"跑哪些"(列表选择 或 「只跑选中」) => 意图已变 =>
    # 自动放弃上次未跑完的断点, 按钮变回「开始压测」, 按当前设置重新跑。
    # 好处: 不需要弹窗问; "继续压测"只在用户没动过选择时才成立, 语义自洽。
    def _drop_resume_if_any(self, why):
        """有断点则作废(幂等); 没有则什么都不做。"""
        if self._paused_items is None:
            return
        n = len(self._paused_items)
        self._reset_resume(silent=True)     # 顺带把按钮文字恢复成「▶ 开始自动压测」
        self.log_line("[断点] %s -> 已作废上次断点(原 %d 条), 将按当前设置重新开始" % (why, n))

    def _on_sel_change(self, _e=None):
        """列表选择变化。只有勾了「只跑选中」时选择才决定跑什么, 才作废断点;
        否则选择只是浏览用的, 动它不该把断点弄丢。"""
        if self.engine.running:
            return
        var = getattr(self, "sel_only", None)
        if var is None or not var.get():
            return
        self._drop_resume_if_any("列表选择已改动")

    def _on_intent_change(self, why):
        """「只跑选中」勾选状态变化等其它意图变化。"""
        if self.engine.running:
            return
        self._drop_resume_if_any(why)

    def _add_cmd(self):
        txt = self.new_cmd.get().strip()
        if not txt:
            self.log_line("[提示] 请先在左下「新指令」框输入内容再点加入")
            return
        if txt in self.commands:
            self.log_line("[提示] 指令已存在: " + txt); self.new_cmd.set(""); return
        self.commands.append(txt); self._persist_commands(); self.new_cmd.set("")
        self.log_line("[已添加] " + txt + "  (共 %d 条)" % len(self.commands))

    def _del_cmd(self):
        idxs = sorted(self.cmd_list.curselection())
        if not idxs:
            messagebox.showinfo("提示", "先在左侧选中要删除的指令(可 Ctrl/Shift 多选)"); return
        for i in reversed(idxs):
            del self.commands[i]
        self._persist_commands()

    def _edit_cmd(self, event=None):
        idxs = sorted(self.cmd_list.curselection())
        if len(idxs) != 1:
            return
        i = idxs[0]; win = tk.Toplevel(self); win.title("编辑指令 #%d" % (i + 1)); win.transient(self)
        ttk.Label(win, text="指令内容:").pack(padx=10, pady=(10, 2), anchor="w")
        var = tk.StringVar(value=self.commands[i])
        e = ttk.Entry(win, textvariable=var, width=42); e.pack(padx=10, pady=4); e.focus_set()
        def save():
            v = var.get().strip()
            if v:
                self.commands[i] = v; self._persist_commands()
            win.destroy()
        ttk.Button(win, text="保存", command=save).pack(pady=8)
        win.bind("<Return>", lambda _: save())

    def _import_xlsx(self):
        path = filedialog.askopenfilename(title="选择指令 xlsx", filetypes=[("Excel", "*.xlsx"), ("所有", "*.*")])
        if not path:
            return
        try:
            from xml.etree import ElementTree as ET
            import zipfile as _zf
            z = _zf.ZipFile(path)
            M = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
            shared = []
            if 'xl/sharedStrings.xml' in z.namelist():
                root = ET.fromstring(z.read('xl/sharedStrings.xml'))
                for si in root.iter(M + 'si'):
                    shared.append(''.join(t.text or '' for t in si.iter(M + 't')))
            han = re.compile(r'[一-鿿]'); added = 0; seen_here = set()
            for sh in [n for n in z.namelist() if re.match(r'xl/worksheets/sheet\d+\.xml', n)]:
                root = ET.fromstring(z.read(sh))
                for c in root.iter(M + 'c'):
                    t = c.get('t'); v = c.find(M + 'v'); isel = c.find(M + 'is'); val = ''
                    if t == 's' and v is not None:
                        val = shared[int(v.text)]
                    elif isel is not None:
                        val = ''.join(x.text or '' for x in isel.iter(M + 't'))
                    val = (val or '').strip()
                    if val and han.search(val) and len(val) >= 3 and not val.isdigit() \
                       and val not in ('指令', '语音指令', '备注') and val not in seen_here:
                        seen_here.add(val)
                        if val not in self.commands:
                            self.commands.append(val); added += 1
            self._persist_commands()
            messagebox.showinfo("导入完成", "新增 %d 条" % added)
        except Exception as e:
            messagebox.showerror("导入失败", str(e))

    def _build_items(self):
        if self.sel_only.get():
            idxs = sorted(self.cmd_list.curselection())
            items = [(i + 1, self.commands[i]) for i in idxs]
        else:
            items = list(enumerate(self.commands, 1))
        rounds = max(1, int(self.loop_rounds.get())); full = []
        for r in range(rounds):
            for seq, cmd in items:
                full.append(("%d-%d" % (r + 1, seq) if rounds > 1 else seq, cmd))
        return full

    def _start(self):
        self._collect_cfg()
        if self.engine.running:
            return
        # 2026-10-19「仅朗读」软开关(移植海外版): 打开 -> 走独立朗读通道,
        # 完全不碰车机/判定/结果(没连车机时也能把压测台当朗读器试听)。
        if bool(self.readonly_mode.get()):
            self._start_readonly()
            return
        # 有断点 => 从断点下一条接着压
        if self._paused_items is not None:
            full = self._paused_items
            offset = self._paused_offset
            if offset >= len(full):
                self._reset_resume()
            else:
                self.progress.configure(maximum=len(full))
                self.btn_run.configure(state="disabled"); self.btn_restart.configure(state="disabled")
                self.btn_stop.configure(state="normal")
                self.log_line("===== 继续压测: 从第 %d/%d 条接着跑 (已完成 %d 条结果保留) ====="
                              % (offset + 1, len(full), offset))
                threading.Thread(
                    target=self.engine.run_batch,
                    args=(full,),
                    kwargs={"start_offset": offset, "prior_results": list(self._paused_results)},
                    daemon=True).start()
                return
        # 全新一轮
        full = self._build_items()
        if not full:
            messagebox.showinfo("提示", "没有可执行的指令"); return
        self._clear_results()
        self.progress.configure(maximum=len(full), value=0)
        self.prog_lbl.configure(text="0/%d" % len(full))
        self.btn_run.configure(state="disabled"); self.btn_restart.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        rounds = max(1, int(self.loop_rounds.get()))
        self.log_line("===== 开始自动压测: %d 条, %d 轮, 共 %d 次 (车机自动念自动执行, 无需动口) ====="
                      % (len(full) // rounds, rounds, len(full)))
        threading.Thread(target=self.engine.run_batch, args=(full,), daemon=True).start()

    # ---------- 2026-10-19 新增(移植海外版): 「仅朗读」通道(不连车机/不判定/不出结果) ----------
    def _start_readonly(self):
        """把压测台当朗读器用: 只用 PC 语音念指令。

        需求: 车机不在线/只想试听语音时, 勾上「仅朗读」再点开始,
        就把指令念出来 —— 不查设备、不唤醒、不判定、不写结果表、不产 CSV/提报。
        念哪几条: 跟「只跑选中」一致(勾了只念选中的, 否则全表)。
        唤醒词: 不念(这是纯试听; 要走完整唤醒流程请关掉本开关跑正常压测)。"""
        th = getattr(self, "_ro_thread", None)
        if th is not None and th.is_alive():
            self.log_line("[仅朗读] 已经在跑了, 等它结束或点「停止」")
            return
        full = self._build_items()
        if not full:
            messagebox.showinfo("提示", "没有可朗读的指令"); return
        rounds = max(1, int(self.loop_rounds.get()))
        # Tk 变量【只能主线程读】, 子线程读会破坏 Tk 内部状态 -> 先取好再传进去
        try:
            interval = max(0.0, float(self.interval_sec.get() or 0.0))
        except Exception:
            interval = 1.0
        # PcSpeaker 必须在【使用它的那条线程】里创建。
        # SAPI 是 COM 对象, 在 UI 线程创建却从工作线程 Speak 会报 COM 错误(-2147352567),
        # 因为 Tk 事件循环不泵 COM/OLE 消息。所以下面 _worker 里再建。
        if getattr(self, "_ro_stop", None) is None:
            self._ro_stop = threading.Event()
        self._ro_stop.clear()
        self.btn_run.configure(state="disabled"); self.btn_restart.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        total = len(full) * rounds
        self.progress.configure(maximum=total, value=0)
        self.prog_lbl.configure(text="0/%d" % total)
        self.log_line("===== 仅朗读模式: %d 条 x %d 轮 = %d 次 (不连车机/不判定/不出结果) ====="
                      % (len(full), rounds, total))
        self.log_line("      唤醒词不念, 纯试听; 要走完整流程请关掉「仅朗读」再跑")

        def _worker():
            sp = PcSpeaker()          # 本线程创建(见上面 COM/STA 说明)
            if not sp.ok:
                self.log_line("[仅朗读] PC 语音不可用: %s" % getattr(sp, "err", ""))
                self.ui_queue.put(("ro_finish", None))
                return
            self.log_line("      指令 voice: %s ｜ 输出: %s" % (
                getattr(sp, "voice_name", "?"), getattr(sp, "out_name", "?")))
            done = 0
            try:
                for _r in range(rounds):
                    if self._ro_stop.is_set():
                        break
                    for _seq, cmd in full:
                        if self._ro_stop.is_set():
                            break
                        text = str(cmd or "").strip()
                        if not text:
                            continue
                        done += 1
                        self.show_prompt_ro(done, total, text)
                        rc, err = sp.say(text)
                        if rc != 0:
                            self.log_line("  [%d/%d] %s  ← 朗读失败: %s" % (done, total, text, err))
                        else:
                            self.log_line("  [%d/%d] %s" % (done, total, text))
                        self.push_prog(done, total)
                        time.sleep(interval)
            finally:
                self.hide_prompt()
                stopped = self._ro_stop.is_set()
                self.log_line("===== 仅朗读结束: 共朗读 %d 条%s ====="
                              % (done, "(中途停止)" if stopped else ""))
                self.ui_queue.put(("ro_finish", None))

        self._ro_thread = threading.Thread(target=_worker, daemon=True)
        self._ro_thread.start()

    def _restart(self):
        """放弃断点, 从头压测。"""
        if self.engine.running:
            return
        self._reset_resume()
        self._start()

    def _reset_resume(self, silent=False):
        """清除断点状态, 按钮恢复为'开始自动压测'。"""
        if self._paused_items is not None and not silent:
            self.log_line("[断点] 已清除, 下一次点击将从头开始压测")
        self._paused_items = None
        self._paused_offset = 0
        self._paused_results = []
        self.btn_run.configure(text="▶ 开始自动压测", state="normal")
        self.btn_restart.configure(state="disabled")

    def _stop(self):
        self.engine.stop_flag.set()
        # 2026-10-19: 「仅朗读」通道也要能停
        try:
            if getattr(self, "_ro_stop", None) is not None:
                self._ro_stop.set()
        except Exception:
            pass
        self.log_line("[请求] 正在停止 ...")

    # 线程->界面
    def tick(self):
        self.ui_queue.put(("tick", None))
    def finish_run(self, results, stopped=False):
        self.ui_queue.put(("finish", (results, stopped)))
    def log_line(self, s):
        self.ui_queue.put(("log", s))
    def show_prompt(self, idx, total, cmd):
        self.ui_queue.put(("prompt", (idx, total, cmd)))
    def show_prompt_ro(self, idx, total, cmd):
        """仅朗读模式的跟读提示条(蓝色, 与压测的绿色"自动执行"区分)。"""
        self.ui_queue.put(("prompt_ro", (idx, total, cmd)))
    def push_prog(self, done, total):
        """仅朗读模式的绝对进度(避免 ttk step 到顶回绕)。"""
        self.ui_queue.put(("prog", (done, total)))
    def hide_prompt(self):
        self.ui_queue.put(("prompt", None))

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                try:
                    if kind == "log":
                        self._append_log(str(payload))
                    elif kind == "tick":
                        # 2026-10-19 修(移植海外版): 原来用 step(), 但 ttk 的 step 到 maximum
                        # 会【回绕到 0】(实测跑完最后一条进度条归零)。改为绝对赋值并夹在 maximum 内。
                        try:
                            mx = float(self.progress["maximum"])
                            cur = float(self.progress["value"])
                            self.progress.configure(value=min(cur + 1.0, mx))
                        except Exception:
                            pass
                        v = int(self.progress["value"])
                        self.prog_lbl.configure(text="%d/%d" % (v, int(self.progress["maximum"])))
                    elif kind == "prog":
                        # 「仅朗读」用绝对进度(直接给完成数, 不靠累加)
                        done, total = payload
                        try:
                            self.progress.configure(maximum=total, value=done)
                            self.prog_lbl.configure(text="%d/%d" % (done, total))
                        except Exception as e:
                            self._append_log("[进度异常] %s" % e)
                    elif kind == "prompt":
                        if payload is None:
                            self.prompt_lbl.configure(text="", bg="#0d47a1", height=2)
                        else:
                            idx, total, cmd = payload
                            self.prompt_lbl.configure(
                                text="🐾 自动执行  [%d/%d]   %s" % (idx, total, cmd), bg="#1b7f3b", height=2)
                    elif kind == "prompt_ro":
                        if payload is None:
                            self.prompt_lbl.configure(text="", bg="#0d47a1", height=2)
                        else:
                            idx, total, cmd = payload
                            self.prompt_lbl.configure(
                                text="🔊 朗读中  [%d/%d]   %s" % (idx, total, cmd),
                                bg="#0b5394", height=2)
                    elif kind == "ro_finish":
                        try:
                            self.btn_run.configure(state="normal")
                            self.btn_restart.configure(state="disabled")
                            self.btn_stop.configure(state="disabled")
                            self.prompt_lbl.configure(text="朗读结束", bg="#0d47a1", height=2)
                        except Exception as e:
                            self._append_log("[仅朗读收尾异常] %s" % e)
                    elif kind == "finish":
                        self._on_finish(payload[0], payload[1])
                    elif kind == "cb":
                        cb, r = payload; cb(r)
                except Exception as e:
                    try:
                        self._append_log("[界面回调异常] %s: %s" % (type(e).__name__, e))
                    except Exception:
                        pass
        except queue.Empty:
            pass
        self.after(120, self._poll_queue)

    def _append_log(self, s):
        ts = now_hms()
        self.logbox.configure(state="normal")
        self.logbox.insert("end", "[%s] %s\n" % (ts, s))
        self.logbox.see("end"); self.logbox.configure(state="disabled")

    def _on_finish(self, results, stopped=False):
        self._last_results = results
        self.tree.delete(*self.tree.get_children())
        cnt = {"PASS": 0, "FAIL": 0, "NO_RESP": 0, "ERR": 0}
        # 2026-10-19: 结果行已扩到 6 列(末列=指令发出时刻), 改索引访问避免解包报错
        for row in results:
            seq, cmd, status, detail = row[0], row[1], row[2], row[3]
            self.tree.insert("", "end", values=(seq, cmd, status, detail), tags=(status,))
            cnt[status] = cnt.get(status, 0) + 1
        total = len(results); ok = cnt.get("PASS", 0)
        rate = (ok / total * 100) if total else 0
        self.summary_lbl.configure(
            text="共 %d  成功 %d  失败 %d  无应答 %d  错误 %d   成功率 %.1f%%"
                 % (total, ok, cnt.get("FAIL", 0), cnt.get("NO_RESP", 0), cnt.get("ERR", 0), rate),
            foreground="#0a7d28" if rate >= 90 else "#c00")
        self.btn_stop.configure(state="disabled")
        self.engine.running = False
        if stopped and self._paused_items is not None and self._paused_offset < len(self._paused_items):
            # 暂停态: 保留断点, 按钮变"继续压测"
            self.btn_run.configure(text="▶ 继续压测 (第%d/%d条)" % (self._paused_offset + 1, len(self._paused_items)),
                                   state="normal")
            self.btn_restart.configure(state="normal")
            self.log_line("===== 已暂停: 已完成 %d 条, 成功 %d (%.1f%%)。点「继续压测」接着跑, 或「重头开始」 ====="
                          % (total, ok, rate))
        else:
            # 全部跑完(或中止时一条都没跑成): 清断点
            self._reset_resume(silent=True)
            self.log_line("===== 结束: 成功 %d/%d (%.1f%%) =====" % (ok, total, rate))
        if results:
            self.log_line("[报告] 已保存: " + self._write_csv(results))
            # 2026-10-19 全自动(移植海外版): 把 FAIL/无应答 项整理成「问题提报」表单
            try:
                self.log_line(write_fail_report(results, log=self.log_line))
            except Exception as _re:
                self.log_line("[提报] 生成失败: %s" % _re)

    def _gen_fail_report(self):
        """手动生成/刷新「问题提报」表单(压测结束后也会自动生成)。"""
        if not self._last_results:
            messagebox.showinfo("提示", "暂无结果可整理，先跑一轮压测"); return
        try:
            msg = write_fail_report(self._last_results, log=self.log_line)
        except Exception as e:
            msg = "[提报] 生成失败: %s" % e
        self.log_line(msg)
        messagebox.showinfo("问题提报", msg)

    def _write_csv(self, results):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(RESULTS_DIR, "压测结果_%s.csv" % ts)
        header = ["序号", "指令", "结果", "判定详情", "TTS应答", "指令发出时刻"]
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            for r in results:
                rr = list(r) + [""] * (len(header) - len(r))
                w.writerow(rr[:len(header)])
        return path

    def _export_csv(self, results=None):
        if not self._last_results:
            messagebox.showinfo("提示", "暂无结果可导出"); return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")], initialfile="压测结果.csv")
        if not path:
            return
        header = ["序号", "指令", "结果", "判定详情", "TTS应答", "指令发出时刻"]
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            for r in self._last_results:
                rr = list(r) + [""] * (len(header) - len(r))
                w.writerow(rr[:len(header)])
        messagebox.showinfo("完成", "已导出: " + path)

    def _clear_results(self):
        self.tree.delete(*self.tree.get_children()); self.summary_lbl.configure(text="")
        self.progress.configure(value=0); self.prog_lbl.configure(text="0/0")

    def _make_workdir(self):
        """建本次会话工作目录。cache_dir 可写 -> 其下 voicebench_<时间戳> 子目录; 否则系统 Temp。"""
        base = str(self.cfg.get("cache_dir", "") or "").strip()
        if base:
            try:
                os.makedirs(base, exist_ok=True)
                wd = os.path.join(base, "voicebench_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
                os.makedirs(wd, exist_ok=True)
                # 探活: 确认真能写
                tf = os.path.join(wd, ".wprobe")
                with open(tf, "w") as f:
                    f.write("ok")
                os.remove(tf)
                return wd
            except Exception as e:
                print("[cache_dir 不可用, 回退系统 Temp] %s: %s" % (base, e))
        return tempfile.mkdtemp(prefix="voicebench_")

    def _cleanup_stale_workdirs(self):
        """清掉 cache_dir / 系统 Temp 里上次崩溃/kill 残留的 voicebench_* 空(或旧)目录。"""
        roots = []
        base = str(self.cfg.get("cache_dir", "") or "").strip()
        if base and os.path.isdir(base):
            roots.append(base)
        roots.append(tempfile.gettempdir())
        for root in roots:
            try:
                for name in os.listdir(root):
                    if not name.startswith("voicebench_"):
                        continue
                    p = os.path.join(root, name)
                    if not os.path.isdir(p) or os.path.abspath(p) == os.path.abspath(self.workdir):
                        continue
                    shutil.rmtree(p, ignore_errors=True)
            except Exception:
                pass

    def _on_close(self):
        try:
            self.engine.stop_flag.set()
            self.engine.stop_log_capture()
            shutil.rmtree(self.workdir, ignore_errors=True)
        except Exception:
            pass
        self._collect_cfg(); self.destroy()


if __name__ == "__main__":
    App().mainloop()
