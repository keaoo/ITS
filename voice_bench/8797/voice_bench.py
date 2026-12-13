# -*- coding: utf-8 -*-
"""
语音指令压测台 · P12M2 自动注入版   🐺 哮天犬 for 大人

方式(2026-08-31 双模式): 点"开始"后, 工具自动把每条语音文本下发, 大人动口不需要说一个字。
  两种下发方式, 工具按车自动选择, 也可在界面强制指定:
  ① 车机注入(node 框架, EP33L/YunOS 新车): push JS 到车机 /data/local/tmp(tmpfs 安全区)
     -> node --use-framework-jso 跑 UiDevice.sendVoiceText("指令") -> 跑完即删, 不落盘。
  ② PC朗读(P12M2/AliOS 老车, 无 node): 电脑用 Windows 语音(Huihui)把指令念出声,
     车机麦克风照常听到 -> 走和真人说话完全一样的 ASR->NLU->车控链路。零采购、不碰车机。
     压测时把电脑放在车机麦克风附近即可。
  - 车机日志: bmlog 滚动归档 /private/bmlog/<boot?>/*aplogcat*.zst(.Z 实为 zstd)
    实时 logcat 抓不到语音日志(logcat 被 mask), 语音日志只进 bmlog 归档。
  - 判定来源(全在归档日志里):
      ASR 结果  : NUI.* / duiplus / XiaoYun 识别出的文本
      TTS 应答  : 小云播报文本
      车控下发  : fusion_aracom VsomeipClient::sendSomeipRequest service:[banma.xxx]
      车控信号  : vapi_client: on notify: ctrl.xxx / Vehicle.xxx(VSS)  {"sigVal":"..."}
  - 新车 SA8797P: 无 node 注入/无 logctl/bmlog, 改【电脑朗读】下发 + 【logcat】抓 VSS notify 判定闭环。
  - 每条注入/朗读后按时间窗归属该指令并自动判定 PASS/FAIL/无应答。

红线: 只 adb pull 归档日志 + ls /private/bmlog + /data/local/tmp 临时 JS(跑完即删),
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
    "wifi_ip": "10.43.163.118",        # 新车 SA8797P TCP 地址(adb connect 此地址; 连不上则自动改用已在线设备)
    "wifi_port": 9555,
    "auto_connect": True,
    "inject_wait_ms": 8000,         # 车机内 JS 等待语音执行+应答的毫秒
    "readback_sec": 7.0,             # 注入/朗读后等待日志(logcat VSS notify)补全的轮询秒数
    "interval_sec": 1.5,             # 指令间额外间隔
    "bmlog_poll_ms": 2500,           # 日志归档轮询周期
    "verify_carctrl": True,          # 车控类: 是否要求看到车控下发/信号变化
    "vapi_verify": True,             # 车控类: 命中映射表的指令用 vapisend -get 回读信号做硬闭环(只读)
    # 下发方式: auto=自动(有 node 走注入, 没 node 走 PC朗读) / inject=强制车机注入 / speak=强制 PC朗读
    "inject_mode": "auto",
    "pc_wake_word": "你好斑马",       # PC朗读时每条指令前先念的唤醒词(留空=不唤醒)
    "pc_wait_sec": 6.0,              # PC朗读后等车机执行+应答的秒数
    # ★ 方言 TTS(2026-12-01): edge-tts 神经语音, 独立 venv 在 D 盘, 不装系统 Python。
    "tts_engine": "edge",            # edge=神经语音(可方言) / sapi=Windows自带(仅普通话)
    "tts_voice": "zh-CN-liaoning-XiaobeiNeural",   # 指令方言嗓音(见 VOICE_CHOICES)
    "tts_wake_voice": "zh-CN-XiaoxiaoNeural",      # 唤醒词固定普通话嗓音, 保证能唤醒
    "tts_rate": "+0%",               # 语速
    "tts_volume": "+0%",             # 音量
    # 临时工作目录(拉取的 bmlog 归档/注入 JS 落这里)。建议放 D 盘固定路径, 避免堆 C 盘 Temp。
    # 留空则用系统 Temp。每次会话在其下建 voicebench_<时间戳> 子目录, 关窗自动删。
    "cache_dir": r"D:\压测缓存\voicebench",
    # 实时 logctl 流(2026-09-01): True=车机端 grep 实时过滤(秒级); False=只用 bmlog 归档(有滚动延迟)
    "use_live": True,
}

# 车机端自动注入语音的框架 JS(sendVoiceText 为车机 UiDevice 自动化接口,
# 让车机收到这条"语音文本"走和真人说话完全一样的 ASR→NLU→车控链路)
JS_TEMPLATE = (
    'var UiDevice = require("yunos/test/uiautomator/UiDevice");\n'
    'function onVoiceComplete() {\n'
    '  process.exit(0);\n'
    '}\n'
    'UiDevice.sendVoiceText("%s", onVoiceComplete, {wait:%d});\n'
)


def js_escape(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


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
            # 2026-09-04: 强制朗读输出到「耳机」, 不跟随 Windows 默认播放设备
            self.out_name = "跟随系统默认"
            try:
                aos = voice.GetAudioOutputs()
                hit = None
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
        except Exception as e:
            self.err = str(e)

    def say(self, text):
        if not self.ok:
            return -1, getattr(self, "err", "TTS unavailable")
        try:
            self.engine.Speak(str(text), 0)
            return 0, ""
        except Exception as e:
            return -1, str(e)


# ★ 方言嗓音清单(2026-12-01 edge-tts 官方实测): (显示名, 嗓音ID)
#   普通话=标准; 辽宁/陕西=真方音; 粤语/台湾=独立语种真方言; 北京话无独立嗓音用普通话+儿化。
VOICE_CHOICES = [
    ("辽宁话·晓北(女)", "zh-CN-liaoning-XiaobeiNeural"),
    ("陕西话·晓妮(女)", "zh-CN-shaanxi-XiaoniNeural"),
    ("粤语·晓佳(女)", "zh-HK-HiuGaaiNeural"),
    ("粤语·云龙(男)", "zh-HK-WanLungNeural"),
    ("台湾腔·晓臻(女)", "zh-TW-HsiaoChenNeural"),
    ("台湾腔·云哲(男)", "zh-TW-YunJheNeural"),
    ("普通话·晓晓(女)", "zh-CN-XiaoxiaoNeural"),
    ("普通话·云扬(男)", "zh-CN-YunyangNeural"),
    ("普通话·云希(男)", "zh-CN-YunxiNeural"),
]
WAKE_VOICE_ID = "zh-CN-XiaoxiaoNeural"   # 唤醒词永远用标准普通话女声, 避免方言唤醒失败


class EdgeSpeaker:
    """edge-tts 神经语音朗读(可方言)。接口与 PcSpeaker 一致: ok/voice_name/out_name/say。
    主程序用系统 python 跑, 本类通过 subprocess 调 D 盘 .tts_env 里的 python 执行 tts_helper.py,
    合成+同步播放在子进程完成, 绝不污染系统 Python / C 盘。"""
    def __init__(self, cfg=None, app=None):
        self.ok = False
        self.engine = None
        self.cfg = cfg or {}
        self.app = app
        base = APP_DIR
        self.venv_py = os.path.join(base, ".tts_env", "Scripts", "python.exe")
        self.helper = os.path.join(base, "tts_helper.py")
        if getattr(sys, "frozen", False):
            self.helper_cmd = [sys.executable]
        elif os.path.exists(self.venv_py) and os.path.exists(self.helper):
            self.helper_cmd = [self.venv_py, self.helper]
        elif os.path.exists(self.helper):
            self.helper_cmd = [sys.executable, self.helper]
        else:
            self.helper_cmd = []
        self.err = "未初始化"
        self.voice_name = "edge-tts"
        self.out_name = "系统默认设备"
        if not self.helper_cmd:
            self.err = "未找到语音合成脚本: " + self.helper
            return
        vid = str(self.cfg.get("tts_voice", "") or "")
        label = vid
        for name, identifier in VOICE_CHOICES:
            if identifier == vid:
                label = name
                break
        self.voice_name = "edge-tts / " + label
        self.ok = True

    @staticmethod
    def available_voices():
        return VOICE_CHOICES

    def say(self, text, voice=None):
        if not self.ok:
            return -1, getattr(self, "err", "TTS unavailable")
        vid = voice or str(self.cfg.get("tts_voice", "") or "zh-CN-liaoning-XiaobeiNeural")
        cache_dir = str(self.cfg.get("cache_dir", "") or "").strip()
        if not cache_dir:
            cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts_cache")
        try:
            cmd = self.helper_cmd + ["say", str(text), vid, cache_dir]
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = 0  # 隐藏子进程黑框
            p = subprocess.run(cmd, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", startupinfo=si, timeout=110)
            if p.returncode != 0:
                return -1, (p.stderr or p.stdout or "合成/播放失败").strip()[:160]
            return 0, ""
        except subprocess.TimeoutExpired:
            return -1, "语音播放超时(110s), 已终止, 可能是音频设备异常"
        except Exception as e:
            return -1, str(e)


def make_speaker(cfg=None, app=None):
    """按配置返回朗读器: edge(神经方言) 或 sapi(Windows自带普通话)。"""
    cfg = cfg or {}
    eng = str(cfg.get("tts_engine", "edge") or "edge").lower()
    if eng == "sapi":
        return PcSpeaker()
    return EdgeSpeaker(cfg=cfg, app=app)



REFUSE_WORDS = ["不支持", "无法", "不能", "没听懂", "抱歉", "sorry", "没找到", "不可以", "没有办法", "暂不支持",
                # 车机"答不上来/没执行"的话术(识别只到唤醒词时常见) -> 应 FAIL 而非 PASS
                "超纲", "略有挑战", "超出我的知识", "超出知识库", "知识库", "这个略有挑战",
                # "搞不定/你来吧"类推脱话术 -> 实际没执行
                "搞不定", "你来吧", "做不到", "弄不了", "帮不了", "无能为力"]

# 车控失败硬特征(日志里出现即 FAIL, 优先级最高)
RE_FAIL_HARD = re.compile(r'Action://Error|skyeye dm failed|result_code["\s:=-]+-\d', re.IGNORECASE)
# ★ 2026-11-06 实车: 文本注入没有音频, 语音栈必然打 LOCAL_ASR_TIMEOUT / Action://Error/NoVoice;
#   这是"没听到人声"的产物, 不是指令失败 —— 实测同时大灯已被切成 AUTO(指令成功)。
#   判定硬失败前先剔掉这些行, 否则每条无回读映射的指令都会被误判 [车控报错]。
RE_ASR_NOISE = re.compile(r'LOCAL_ASR_TIMEOUT|NoVoice|ASR_TIMEOUT', re.IGNORECASE)

# 持续上报的传感器/遥测噪声信号: 空闲也刷屏, 不能作为车控证据
TELEMETRY_DENY = {
    # 旧车 ctrl.* 遥测噪声
    "ctrl.sys.elec_motor_speed", "ctrl.sys.real_time_vibra_filter",
    "ctrl.bms.elec_sys_voltage", "ctrl.bms.powertrain_current", "ctrl.bms.powertrain_voltage",
    "ctrl.ac.inside_temperature", "ctrl.ac.outside_temperature",
    "ctrl.ac.outside_humidity", "ctrl.ac.pm25", "ctrl.ac.air_quality",
    "ctrl.custom.536872145", "ctrl.custom.536872063", "ctrl.custom.536872064",
    "ctrl.custom.536872147", "ctrl.custom.536872177", "ctrl.custom.536872243", "ctrl.custom.536872247",
    # 新车 SA8797P VSS 持续上报噪声(非车控动作, 不能作为执行证据)
    "Vehicle.Powertrain.ElectricMotor.Speed",
    "Vehicle.Powertrain.TractionBattery.CurrentCurrent",
    "Vehicle.Powertrain.TractionBattery.CurrentVoltage",
    "Vehicle.ADAS.ESC.LongitudinalAcceleration",
    "Vehicle.Chassis.Axle.SteeringWheel.Angle",
    "Vehicle.InstrumentCluster.TractionBattery.DisplayedStateOfCharge",
    "Vehicle.Chassis.Steering.RearWheelAngle",   # 后轮转角传感器(持续 -0.133→-0.1325 漂移)
    "tbox.current_gps_info",
}
# 噪声子树屏蔽(看似在执行器域下, 实为传感器): 前缀/后缀命中即排除为车控证据
TELEMETRY_DENY_PREFIX = (
    "Vehicle.Chassis.Suspension",   # 悬架高度变化传感器(持续 -33→-34 漂移)
    "Vehicle.Chassis.Axle",         # 方向盘/车轮转角传感器
)
TELEMETRY_DENY_SUFFIX = (
    ".IsOccupied",                  # 座椅/乘员占位传感器(非执行器)
)

# vapisend2 回读硬闭环映射(新车 SA8797P VSS, 已实测): (指令正则, VSS信号, 期望值集合)
# 大人可在同目录 car_signal_map.json 里追加: [{"match":"正则","signal":"Vehicle.xxx","expect":["值"]}]
# 注: 主判定靠 logcat 里 VSS 信号 on notify(见 _is_actuator_signal); 此表为可选二级硬闭环(需车机注入模式才跑)。
BUILTIN_VAPI_MAP = [
    (r"打开AC|打开空调|空调开|开启空调", "Vehicle.Cabin.HVAC.IsAirConditioningActive", {"true"}),
    (r"关闭AC|关闭空调|空调关|关空调|空调关掉", "Vehicle.Cabin.HVAC.IsAirConditioningActive", {"false"}),
]


# 车控执行器信号前缀白名单: 只有这些前缀的信号变化才算"车控动作证据"。
# 陌生的 custom.* / sys.* 遥测(车速/电压/振动/温度)持续跳变, 一律不算。
ACTUATOR_PREFIXES = (
    # 旧车 ctrl.* 执行器
    "ctrl.drive_mode", "ctrl.window", "ctrl.powerwindow", "ctrl.seat", "ctrl.hvac",
    "ctrl.climate", "ctrl.esp", "ctrl.brake",
    "ctrl.ac.compressor", "ctrl.ac.ac_switch", "ctrl.ac.wind", "ctrl.ac.air_out",
    "ctrl.ac.power", "ctrl.ac.left_temp", "ctrl.ac.right_temp", "ctrl.ac.temp",
    "ctrl.mirror", "ctrl.door", "ctrl.sunroof", "ctrl.ambient", "ctrl.lamp",
    "ctrl.steer", "ctrl.wiper", "ctrl.chassis", "ctrl.bms.power_recycle",
    "ctrl.sys.auto_hold", "ctrl.driving",
    # 新车 SA8797P VSS 执行器(指令→信号变化即执行证据)
    "Vehicle.Cabin.Door",                 # 车窗
    "Vehicle.Body.Mirrors",               # 后视镜折叠
    "Vehicle.Cabin.HVAC",                 # 空调(含 Station.* 动作信号)
    "Vehicle.Cabin.Seat",                 # 座椅加热/通风/按摩
    "Vehicle.Body.Roof.Sunroof", "Vehicle.Body.Sunroof", "Vehicle.Cabin.Roof.Sunroof",  # 天窗
    "Vehicle.Body.Lights", "Vehicle.Cabin.Lights",   # 灯/氛围灯
    "Vehicle.Body.Windshield.Wiping",     # 雨刮
    "Vehicle.Body.Lock", "Vehicle.LockSystem",       # 锁
    "Vehicle.Powertrain.Transmission", "Vehicle.Powertrain.Drivetrain",  # 驾驶模式
    "Vehicle.Chassis.Mode", "Vehicle.Chassis.Steering.Mode",            # 驾驶/转向模式(不再整域放开, 避免制动/悬架传感器漏入)
)

def _is_actuator_signal(sig):
    """是否车控执行器信号(值得作为车控动作证据)。
    精确否认表(TELEMETRY_DENY) + 噪声子树前缀/后缀(TELEMETRY_DENY_PREFIX/SUFFIX) 优先排除;
    命中白名单前缀(ACTUATOR_PREFIXES)且不被否认才算执行器信号。"""
    if sig in TELEMETRY_DENY:
        return False
    if any(sig.startswith(p) for p in TELEMETRY_DENY_PREFIX):
        return False
    if any(sig.endswith(s) for s in TELEMETRY_DENY_SUFFIX):
        return False
    return sig.startswith(ACTUATOR_PREFIXES)


def load_vapi_map():
    """car_signal_map.json(实车验证过) + 内置兜底。返回 [(regex, signal, set(expect))]。
    ★ 2026-11-06: JSON 必须排在前面 —— 内置表只有"打开空调/关闭空调"两条粗规则,
      排在前面会把"打开空调自动模式"抢走(判到 IsAirConditioningActive 而不是 AUTO 模式),
      同理"空调切换到经济模式"会被驾驶模式抢走。顺序 = 优先级, 先中先判。"""
    m = []
    extra = os.path.join(APP_DIR, "car_signal_map.json")
    if os.path.exists(extra):
        try:
            for item in json.load(open(extra, encoding="utf-8")):
                m.append((re.compile(item["match"]), item["signal"], set(str(x) for x in item.get("expect", []))))
        except Exception:
            pass
    m.extend((re.compile(p), s, set(e)) for p, s, e in BUILTIN_VAPI_MAP)
    return m


# 车机明确"搞不定"的回复用词 -> 直接判 FAIL(真实能力缺口, 不是抖动)
REPLY_REFUSE = ("抱歉", "不支持", "暂不支持", "无法", "没有找到", "没找到",
                "请先", "未能", "失败", "暂未开放", "暂不可用")


def load_reply_rules():
    """reply_expect.json: 非车控指令的"回复里应该出现什么词"。
    返回 [(regex, [关键词...])]。没有规则的指令 = 只能记录回复原文, 仍记"无法判定"。"""
    p = os.path.join(APP_DIR, "reply_expect.json")
    rules = []
    if os.path.exists(p):
        try:
            for item in json.load(open(p, encoding="utf-8")):
                must = item.get("must_any") or item.get("must") or []
                rules.append((re.compile(item["match"]), [str(x) for x in must]))
        except Exception:
            pass
    return rules


def vapi_value_ok(vval, expect, base=None):
    """vapisend2 回读值是否符合期望。
    expect 为空 -> 只要读到就算过; '!0' -> 非0/非空 即过(开类);
    支持通配: 'FACE*'(前缀) / '*FOOT*'(包含) / '*DEFROST'(后缀); 其余精确匹配。
    相对指令("温度低一点"/"风量大一点") 用 '>prev' / '<prev' / '!=prev',
    需要注入前的基线 base(拿不到基线时由 vapi_wait 判为 unreadable, 不判 FAIL)。
    数值型(温度/档位)带 0.3 容差, 避免 "20" vs "20.0" 这种格式差被判失败。"""
    expect = set(expect or [])
    if not expect:
        return True
    v = str(vval).strip()
    for e in expect:
        e = str(e).strip()
        if e in (">prev", "<prev", "!=prev"):
            if base is None:
                continue
            try:
                b, cur = float(base), float(v)
            except (ValueError, TypeError):
                continue
            if e == ">prev" and cur > b + 1e-6:
                return True
            if e == "<prev" and cur < b - 1e-6:
                return True
            if e == "!=prev" and abs(cur - b) > 1e-6:
                return True
            continue
        if e == "!0":
            if v not in ("0", "", "off", "OFF", "-1", "false", "False"):
                return True
            continue
        if e.startswith("*") and e.endswith("*") and len(e) > 2:
            if e[1:-1] in v:
                return True
            continue
        if e.endswith("*"):
            if v.startswith(e[:-1]):
                return True
            continue
        if e.startswith("*"):
            if v.endswith(e[1:]):
                return True
            continue
        if v == e:
            return True
        # 数值容差比对(温度 20 vs 20.0 / 档位 5 vs 5.0)
        try:
            if abs(float(v) - float(e)) <= 0.3:
                return True
        except (ValueError, TypeError):
            pass
    return False

# 判定: 车控信号(ctrl. 旧车 / Vehicle. 新车 VSS / tbox. 旧遥测; 排除持续传感器噪声)
# 新车 SA8797P 的 vapi_client on notify 全是 VSS 名(实测 Vehicle.Powertrain.ElectricMotor.Speed 等)
RE_SIG_NOTIFY = re.compile(r'on notify:\s*((?:ctrl|Vehicle|tbox)\.[A-Za-z0-9_.]+),\s*value:\s*\{\s*"sigVal"\s*:\s*"?([^",}]*)"?')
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
]

# ★ 2026-11-06 实车(S31M1/8797)实测: banma.washwipersc.WashWiper 在【每一个】时间窗都出现
#   (雨量光感在轮询), 属于常驻心跳, 不是"这条指令被执行了"。它曾把"导航回家"洗成 PASS。
SOA_NOISE_KWS = ("washwiper", "wipersc", "rainlight", "vrls", "diagnos", "telemetry", "sensor")


def _soa_is_noise(svc):
    s = (svc or "").lower()
    return any(k in s for k in SOA_NOISE_KWS)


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
    r"vapi_client:\s*on notify:\s*(?:ctrl|Vehicle|tbox)\.[A-Za-z0-9_.]+|"
    r"sendSomeipRequest|Action://Error|skyeye dm failed|result_code",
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



class LiveCatcher:
    """实时 logctl 流(2026-09-01): 常驻 `adb shell logctl | grep -iE <锚点>`,
    在【车机端】过滤、只把命中行吐回 PC, 秒级出日志。
    logctl 是实时流, grep 拦在源头, 不等 bmlog 归档/不 pull/不解压,
    所以能像大人的诊断工具那样“快速打印”。只读不碰车(kill 本地 adb 即断流)。"""
    # 车机端 grep 表达式(2026-11-06 按 S31M1/SA8797P 实测重写)。
    # 旧版是给 P12M2/YunOS 的 logctl 用的锚点(play tts/showTTS/XiaoYun/OrchAsr4BMSp/onWakeup),
    # 在本车【一条都不出现】; 本车 logcat 里真实可用的是 vapi_client on notify。
    # ★ 过滤必须放在【车机端】: 本车 logcat 每秒几十行麦克风帧(Feed length/VAD_OUTPUT/ASR_OUTPUT)
    #   + 每次语音请求几 MB 的 car_info JSON, 全量回传会把 USB 打满、把缓冲灌满噪声, 真信号被挤掉。
    GREP = (r'vapi_client: on notify: (ctrl|Vehicle|tbox)\.[A-Za-z0-9_.]+|'
            r'sendSomeipRequest|magiccubed|LlmSpeech')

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
        if self.eng._serial:
            cmd += ["-s", self.eng._serial]
        if host:
            cmd += ["-host"]
        # 本车(S31M1/8797, Android 16): 有 logcat, 无 logctl / 无 /private/bmlog。
        # 车机端就 grep, 只把需要的锚点行吐回 PC(秒级、低带宽)。
        dev_grep = str(cfg.get("device_grep") or self.GREP)
        cmd += ["shell", "logcat -v time | grep -aE '%s'" % dev_grep]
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
            # 过滤掉 adb 命令自身在日志里的回显(旧车 YDBD_ydb / 本车 AND_SGD_EBPF+adb-shell)。
            # 回显行里带着我们自己的 grep 关键字, 不过滤就会把"命令文本"当"车机日志"命中。
            if 'YDBD_ydb' in s and 'logctl' in s and 'grep' in s:
                continue
            if 'AND_SGD_EBPF' in s and ('adb-shell' in s or 'handleExec' in s):
                continue
            if 'adb-shell] chain:(' in s:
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
        """起流: 先普通 shell(诊断工具同款); probe_sec 内进程能持续读到输出(grep 回显行
        也算)就说明流是通的——不靠必须有命中(空闲车本来就静默)。不通再试 -host。"""
        self._stopping = False
        for host in (False, True):
            self._host = host
            self.proc = self._spawn(host=host)
            if self.proc is None:
                continue
            self.thr = threading.Thread(target=self._reader, daemon=True)
            self.thr.start()
            # 等进程吐出第一行(grep 命令自身回显 / 任何实时行), 证明管道活着
            deadline = time.time() + probe_sec
            alive = False
            while time.time() < deadline:
                if self.proc is None or self._stopping:
                    break
                if self.proc.poll() is not None:
                    break  # 进程已退(流不通)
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
        """WiFi 模式下确保已连热点; 返回 (ok, msg)"""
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

    # ---------- 链路健康检查(热点中途断开防护, 2026-09-05) ----------
    def _link_alive(self):
        """轻量探测: 当前锁定的设备是否仍在线。只查 adb devices, 不发数据。"""
        try:
            devs, _ = self.devices()
        except Exception:
            return False
        return bool(self._serial) and self._serial in devs

    def _reconnect_hotspot(self, retries=3, gap=3.0):
        """设备掉线后自动重连(最多 retries 次, 间隔 gap 秒)。返回是否恢复在线。"""
        for i in range(1, retries + 1):
            if self.stop_flag.is_set():
                return False
            self.app.log_line("[链路] 第 %d/%d 次重连 ..." % (i, retries))
            try:
                ok, msg = self.auto_connect()
            except Exception as e:
                ok, msg = False, str(e)
            if ok and self._link_alive():
                self.app.log_line("[链路] 重连成功: %s" % msg)
                return True
            if i < retries:
                time.sleep(gap)
        return False

    # ---------- 语音自动注入(node 框架 JS) ----------
    def check_node(self):
        """确认车机有 node 框架 JS 能力。普通 adb shell 即可(EP33L 实测)。"""
        rc, out = self.run_cmd(["shell", "node", "--version"], timeout=15)
        o = out.strip().splitlines()
        ver = next((x for x in o if x.strip().startswith("v")), "").strip()
        if rc == 0 and ver:
            return 0, ver
        return -1, "node 不可用: " + out.strip()[:150]

    def _select_node_device(self):
        """在所有已连接设备里找出有 node 的那台真车(EP33L), 自动锁定。
        不依赖界面填的 IP/端口, 旁边挂多少台设备都不影响。返回 (serial, ver)。"""
        devs, _ = self.devices()
        order = []
        if self._serial in devs:
            order.append(self._serial)
        order += [d for d in devs if d != self._serial]
        for d in order:
            self._serial = d
            rc, out = self.run_cmd(["shell", "node", "--version"], timeout=12)
            ver = next((x.strip() for x in out.splitlines() if x.strip().startswith("v")), "")
            if rc == 0 and ver:
                return d, ver
        self._serial = None
        return None, "node 不可用(所有已连接设备都没找到 node)，请确认车机已连且是 EP33L 新车"

    def inject_voice(self, cmd, tag):
        """把一条语音文本注入车机自动执行。返回 (rc, 输出)。
        JS 落在 /data/local/tmp(tmpfs), 跑完立即 rm, 不改车机任何文件。"""
        wait_ms = int(self.cfg.get("inject_wait_ms", 8000))
        js = JS_TEMPLATE % (js_escape(cmd), wait_ms)
        local_js = os.path.join(self.app.workdir, "vb_%s.js" % tag)
        with open(local_js, "w", encoding="utf-8") as f:
            f.write(js)
        remote_js = "%s/vb_%s.js" % (DEV_TMP, tag)
        try:
            rc, po = self.run_cmd(["push", local_js, remote_js], timeout=30)
            if rc != 0:
                return -1, "push 失败: " + po.strip()[:150]
            exec_timeout = wait_ms / 1000.0 + 12
            rc, eo = self.run_cmd(
                ["shell", "node", "--use-framework-jso", "--harmony",
                 "--output-console", remote_js], timeout=exec_timeout)
            # 车机侧 wl_display 等噪声不算错, 只看 sendVoiceText 是否真正调起
            return rc, eo.strip()
        finally:
            try:
                os.remove(local_js)
            except OSError:
                pass
            self.run_cmd(["shell", "rm", "-f", remote_js], timeout=10)

    def check_text_inject(self):
        """本车(S31M1/8797)是否支持 adb 文本注入。
        2026-11-06 实车实测: com.ebanma.voiceassistant 暴露 SENDTEXTQUERY 广播接收器,
        发一条广播即可让车机走【完整语音链路】(NLU→车控), 无需喊话、无需唤醒词、无需 node。"""
        rc, out = self.run_cmd(
            ["shell", "dumpsys package com.ebanma.voiceassistant | grep -c SENDTEXTQUERY"], timeout=20)
        try:
            n = int((out or "0").strip().splitlines()[-1])
        except Exception:
            n = 0
        return n > 0, "SENDTEXTQUERY 命中 %d 处" % n

    def inject_text(self, cmd, tag=""):
        """adb 广播文本注入: 把指令当"语音文本"交给车机语音助手执行。
        返回 (rc, 输出); rc=0 且输出含 Broadcast completed 才算送达。只发指令, 不改车机文件。"""
        text = str(cmd).replace("'", "'\\''")
        rc, out = self.run_cmd(
            ["shell", "am broadcast -a com.ebanma.voiceassistant.SENDTEXTQUERY --es text '%s'" % text],
            timeout=25)
        if rc == 0 and "Broadcast completed" in out:
            return 0, out.strip()[-200:]
        return -1, (out or "").strip()[-200:]

    # ---------- 屏幕文字(OCR): 本车唯一能拿到"答了什么/听到了什么"的通道 ----------
    # ★ 2026-11-06 实车结论(S31M1/8797): 清空 logcat 全部 buffer → 文本注入 → 抓 3 万行,
    #   带中文的只有 270 行且全是人脸模块; 语音的 ASR/TTS 文本【完全不进任何日志】。
    #   ADB root 也一样(见 skill: 语音栈是 com.ebanma.voiceassistant + BMW APINext SDK, 云端识别)。
    #   唯一可靠证据 = 车机屏幕上那张语音卡片: 顶部是"听到的话", 正文是"答的话"。
    #   因此这里用 screencap + Windows OCR 把屏幕文字读回来, 喂给判定层。
    OCR_PS1 = os.path.join(APP_DIR, "_ocr.ps1")
    # 语音卡片固定文案, 判定前剔除
    OCR_CHROME = ("我在听", "你可以说", "你可以这样", "由千问大模型", "由大模型生成",
                  "正在调度", "正在思考", "正在为你", "松开结束", "暂未开放")
    # 建议chip(不是回复内容), 按开头词剔除
    OCR_CHIP = ("查看", "打开", "播放", "我要", "我想", "切换", "导航到", "再来", "换个")

    def ocr_available(self):
        return os.path.exists(self.OCR_PS1)

    def screen_grab(self):
        """截当前主屏到本地临时 PNG。返回本地路径, 失败返回 ""。不需要 root。"""
        remote = DEV_TMP + "/_vb_shot.png"
        local = os.path.join(tempfile.gettempdir(), "_vb_shot.png")
        try:
            if os.path.exists(local):
                os.remove(local)
        except OSError:
            pass
        rc, _out = self.run_cmd(["shell", "screencap -p " + remote], timeout=25)
        if rc != 0:
            return ""
        rc2, _o2 = self.run_cmd(["pull", remote, local], timeout=60)
        if rc2 == 0 and os.path.exists(local) and os.path.getsize(local) > 20000:
            return local
        return ""

    def ocr_shot(self, png, region=None):
        """对截图做中文 OCR。返回 [(y, x, text)] 按 y 排序。失败返回 []。"""
        if not (png and self.ocr_available()):
            return []
        x, y, w, h = region or self.cfg.get("ocr_region") or (0, 0, 1050, 1600)
        outp = os.path.join(tempfile.gettempdir(), "_vb_ocr.txt")
        try:
            if os.path.exists(outp):
                os.remove(outp)
        except OSError:
            pass
        ps = ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
              "-File", self.OCR_PS1, "-Path", png,
              "-X", str(int(x)), "-Y", str(int(y)), "-W", str(int(w)), "-H", str(int(h)),
              "-Scale", str(self.cfg.get("ocr_scale", 2)), "-OutFile", outp]
        try:
            subprocess.run(ps, capture_output=True, timeout=90, creationflags=no_window_flag())
        except Exception:
            return []
        if not os.path.exists(outp):
            return []
        rows = []
        try:
            with open(outp, encoding="utf-8", errors="replace") as f:
                for ln in f:
                    p = ln.rstrip("\n").split("\t")
                    if len(p) >= 3 and p[0].lstrip("-").isdigit():
                        rows.append((int(p[0]), int(p[1]), p[2].strip()))
                    elif len(p) >= 3 and p[0] == "ERR":
                        self.app.log_line("  [OCR错误] " + p[2][:120])
        except Exception:
            return []
        rows.sort(key=lambda r: (r[0], r[1]))
        return rows

    def screen_reply(self, rows, cmd=""):
        """从 OCR 行里提出"车机回复文本"。
        规则: 剔固定文案/建议chip/问句本身, 保留较长的句子(回复正文都是长句, chip 都是短句)。"""
        picked = []
        for _y, _x, t in rows:
            t = t.strip()
            if not t or len(t) < 6:
                continue
            if any(c in t for c in self.OCR_CHROME):
                continue
            t2 = re.sub(r"^(主驾|副驾|左后|右后|后排|前排|全车|左侧|右侧)", "", t).strip()
            if cmd and (cmd in t2 or t2 in cmd or cmd in t or t in cmd):
                continue
            if any(t2.startswith(c) for c in self.OCR_CHIP):
                continue
            if len(t2) < 8:
                continue
            if t2 not in picked:
                picked.append(t2)
        return "；".join(picked)

    def screen_query(self, rows, cmd=""):
        """从 OCR 行里提出"车机听到的话"(用于真喊话模式下核对 ASR)。"""
        for _y, _x, t in rows:
            t = t.strip()
            if not t or len(t) < 3:
                continue
            t2 = re.sub(r"^(主驾|副驾|左后|右后|后排|前排|全车)", "", t).strip()
            if cmd and (cmd in t2 or t2 in cmd):
                return t2
        return ""

    def reply_verdict(self, cmd, reply, rules=None):
        """按"回复原文"判定非车控指令。返回 (status, 说明)。
        只有 3 种结论, 不允许"猜"：
          PASS —— 回复里出现该类指令的期望词(说明它真答上了)
          FAIL —— 回复里出现"抱歉/不支持/没找到"这类明确做不到(真实缺陷)
          UNVERIFIED —— 抓到回复但没有期望规则, 或没抓到回复(原文照抄给人看)"""
        reply = (reply or "").strip()
        if not reply:
            return "UNVERIFIED", "[无回复文本]"
        for w in REPLY_REFUSE:
            if w in reply:
                return "FAIL", "[回复拒绝/不支持:" + w + "] " + reply[:100]
        for rx, must in (rules or []):
            if rx.search(cmd):
                hit = [k for k in must if k in reply]
                if hit:
                    return "PASS", "[回复命中 %s] %s" % ("/".join(hit), reply[:100])
                return "UNVERIFIED", "[回复未含期望(%s)] %s" % ("/".join(must), reply[:100])
        return "UNVERIFIED", "[已抓到回复, 无期望规则] " + reply[:100]

    # ---------- vapisend 回读(只读硬闭环) ----------
    # ★ 2026-11-06 实车实测: vapisend2 打印的是一个【JSON 对象】, 里面的 PARAM 又是一段
    #   【JSON 字符串】(再套一层转义)。旧代码用正则去啃这层转义(`\\"sigVal\\":\\"..."`),
    #   转义反斜杠数量一错, 字符类就多吃一个 `\`, 于是 "RECIRCULATION" 只抓到 "R"、
    #   "25" 只抓到 "2" —— 温度/循环类指令被整批误判 FAIL(实车值是好的, 是解析错了)。
    #   这里改成真解析: 先 json 解外层, 再解 PARAM, 拿 sigName/sigVal; 正则只作兜底。
    RE_VAPI_PAIR = re.compile(r'sigName\\?"\s*:\s*\\?"([^"\\]+)\\?"[^}]*?sigVal\\?"\s*:\s*\\?"?([^"\\}\]]*)')
    RE_VAPI_VAL = re.compile(r'sigVal\\?"\s*:\s*\\?"?([^"\\}\]]*)')
    # 实车输出格式: "RESULT" : 0  —— 带空格!
    RE_VAPI_RESULT = re.compile(r'"RESULT"\s*:\s*(-?\d+)')
    RE_VAPI_RET = re.compile(r'\\?"ret\\?"\s*:\s*\\?"([A-Za-z_]+)')

    @staticmethod
    def _vapi_payload(out):
        """把 vapisend2 的输出解成 dict(sigName/sigVal/ret/RESULT)。解不出返回 None。"""
        if not out:
            return None
        i = out.find('"CMD"')
        start = out.rfind("{", 0, i) if i > 0 else out.find("{")
        if start < 0:
            return None
        try:
            obj = json.JSONDecoder().raw_decode(out[start:])[0]
        except Exception:
            return None
        if not isinstance(obj, dict):
            return None
        param = obj.get("PARAM")
        inner = {}
        if isinstance(param, str) and param.strip().startswith("{"):
            try:
                inner = json.loads(param)
            except Exception:
                inner = {}
        elif isinstance(param, dict):
            inner = param
        if not isinstance(inner, dict):
            inner = {}
        return {
            "RESULT": obj.get("RESULT"),
            "ret": inner.get("ret"),
            "sigName": inner.get("sigName"),
            "sigVal": inner.get("sigVal"),
            "errcode": inner.get("errcode"),
        }

    def vapi_get(self, signal, timeout_ms=3000):
        """vapisend2 -get 只读信号值。返回 (0=ok, sigVal字符串); 失败 (-1, 说明)。只读, 不碰车。"""
        rc, out = self.run_cmd(["shell", "vapisend2", "-get", signal, str(timeout_ms)], timeout=15)
        if rc != 0:
            return -1, (out or "").strip()[-120:]
        p = self._vapi_payload(out)
        if p is not None:
            try:
                if p.get("RESULT") is not None and int(p["RESULT"]) != 0:
                    return -1, "车机返回 RESULT=%s" % p["RESULT"]
            except (TypeError, ValueError):
                pass
            ret = (p.get("ret") or "").strip()
            if ret and ret.upper() != "OK":
                return -1, "车机无此信号回传(ret=%s/%s)" % (ret, p.get("errcode") or "-")
            val = p.get("sigVal")
            if isinstance(val, (dict, list)):
                val = json.dumps(val, ensure_ascii=False)
            val = ("" if val is None else str(val)).strip()
            if val and val.lower() not in ("invalid", "none", "null", "nan"):
                return 0, val
            return -1, "信号值无效(%s)" % (val or "空")
        # --- 兜底: 输出不是标准 JSON(老车/异常打印)时退回正则 ---
        mres = self.RE_VAPI_RESULT.search(out)
        if not mres or int(mres.group(1)) != 0:
            return -1, out.strip()[-120:]
        mret = self.RE_VAPI_RET.search(out)
        if mret and mret.group(1).upper() != "OK":
            return -1, "车机无此信号回传(ret=%s)" % mret.group(1)
        m = self.RE_VAPI_PAIR.search(out)
        val = m.group(2).strip() if (m and m.group(1) == signal) else ""
        if not val:
            m2 = self.RE_VAPI_VAL.search(out)
            val = m2.group(1).strip() if m2 else ""
        if not val or val.lower() in ("invalid", "none", "null"):
            return -1, "信号值无效(%s)" % (val or "空")
        return 0, val

    def vapi_wait(self, signal, expect, timeout=6.0, gap=0.6, base=None):
        """轮询回读直到达标/超时(朗读模式下执行器到位慢, 固定等待会读到旧值)。
        返回 (state, 值/说明): state = "ok"(达标) / "mismatch"(读到了但不对) / "unreadable"(读不到)。"""
        REL = (">prev", "<prev", "!=prev")
        if any(str(e).strip() in REL for e in (expect or [])) and base is None:
            return "unreadable", "基线未读到, 无法判相对变化"
        end = time.time() + max(1.0, float(timeout))
        last, readable = "未读到", False
        while True:
            vrc, vval = self.vapi_get(signal)
            if vrc == 0:
                readable, last = True, vval
                if vapi_value_ok(vval, expect, base):
                    return "ok", vval
            else:
                last = vval
            if time.time() >= end or self.stop_flag.is_set():
                return ("mismatch" if readable else "unreadable"), last
            self._interruptible_sleep(gap)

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
        expect 为空但正则带分组时, 用分组值作期望 —— 这样"风量调到5挡"/"副驾温度调到20度"
        这类带具体数值的指令能精确判(否则空期望等于读到就过, 会把失败洗成通过)。"""
        for rx, sig, expect in vmap:
            m = rx.search(cmd)
            if not m:
                continue
            exp = set(expect)
            if not exp:
                for g in m.groups():
                    if g:
                        exp = {str(g).strip()}
                        break
            return rx, sig, exp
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
                self.app.log_line("[判定] 已接实时 logcat 流(车机端 grep 过滤, 秒级出 VSS 信号)")
                return True
            self.app.log_line("[判定] 实时 logcat 流启动失败, 回退 bmlog 归档")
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

    def collect_window_live(self, t_fire, has_vapi_hit=False, spent=0.0):
        """从实时流取本条窗口的行。
        本车(S31M1/8797)实测: logcat 里【没有 TTS/ASR 文本】(用屏幕原话反查过, 0 命中),
        只有 vapi_client on notify 信号。所以提前收敛条件改成"信号出现/硬失败",
        否则等 TTS 会白等满 10 秒/条 —— 214 条就是半小时的纯等待。"""
        win = []
        if not self.live:
            return win
        start_epoch = t_fire.timestamp() - 1.0
        base = float(self.cfg.get("readback_sec", 6.0))
        max_wait = max(5.0, base + 2.0)
        if has_vapi_hit:
            max_wait = min(max_wait, base + 1.0)   # 有回读兜底, 不必等满
        max_wait = max(2.5, max_wait - max(0.0, float(spent)))  # 截图已经等掉的时间不再重复等
        deadline = time.time() + max_wait
        tts_seen = None
        sig_seen = None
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
                # 应答 TTS(其它车型可能有; 本车没有)
                if "play tts:" in ln and "wakeup" not in ln:
                    tts_seen = time.time()
                # 车控信号跳变 = 已执行, 再等一小段收全同一动作的连续跳变
                m = RE_SIG_NOTIFY.search(ln)
                if m and _is_actuator_signal(m.group(1)):
                    sig_seen = time.time()
            if tts_seen is not None and time.time() - tts_seen >= 1.0:
                self._live_grace(start_epoch, win, 0.6)
                break
            if sig_seen is not None and time.time() - sig_seen >= 1.2:
                self._live_grace(start_epoch, win, 0.4)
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
        # 唤醒词不算"指令识别成功"——ASR 只抓到唤醒词说明指令本身没被识别
        WAKE = ("你好智己", "你好斑马", "你好小艺", "你好小鹏", "你好哪吒", "你好理想", "你好比亚迪", "你好理想同学")
        texts = []
        for ln in lines:
            for pat in [r'"(?:asr_text|asrText|text|result|recognition|voice_text)"\s*:\s*"((?:[^"\\]|\\.)*)"',
                        r"(?:asr|ASR|识别)[^\"']{0,20}[\"']([^\"']{2,40})[\"']"]:
                for t in re.findall(pat, ln):
                    t = t.replace('\\"', '"').strip()
                    if t in WAKE:
                        continue
                    if len(re.findall(r"[一-鿿]", t)) >= 4 and len(t) <= 40:
                        texts.append(t)
        return texts

    def judge(self, cmd, lines, baseline=None, verify_carctrl=True):
        """按时间窗日志判定。返回 (status, detail, tts_text)。
        车控证据 = SOME/IP 下发, 或非遥测噪声的 ctrl 信号变化/出现。传感器噪声一律不算。"""
        baseline = baseline or {}
        text = "\n".join(lines)
        tts = self._tts_texts(lines)
        asr = self._asr_texts(lines)
        is_car = bool(re.search(r"座椅|空调|温度|风量|循环|AC|出风|吹|加热|通风|按摩|方向盘|"
                                r"模式|车窗|后视镜|零重力|便利进出|后排出风|"
                                r"灯|雨刮|天窗|遮阳帘|氛围", cmd))
        soa_send_all = RE_SOA_SEND.findall(text)
        soa_evt_all = RE_SOA_EVT.findall(text)
        # 先剔掉常驻心跳服务, 再谈证据
        soa_send = [s for s in soa_send_all if not _soa_is_noise(s)]
        soa_evt = [s for s in soa_evt_all if not _soa_is_noise(s)]
        rel_kws = []
        for pat, kws in SVC_RELEVANCE:
            if re.search(pat, cmd):
                rel_kws.extend(kws)
        # 发送侧(sendSomeipRequest)默认算车控动作; 事件侧需与指令语义相关才算(排除无关心跳)
        evt_kept = [svc for svc in soa_evt if any(k in svc for k in rel_kws)] if rel_kws else []
        someip = sorted(set(soa_send) | set(evt_kept))
        if not is_car:
            # 非车控指令(导航/媒体/应用): 连发送侧也必须语义相关, 否则别的模块碰巧发一次
            # SOME/IP 就能把它洗成 PASS。无关 -> 无证据 -> 最终记【无法判定】而不是假绿灯。
            someip = [s for s in someip if rel_kws and any(k in s for k in rel_kws)]
        all_soa = sorted(set(soa_send_all + soa_evt_all))  # 详情里展示, 便于大人看全貌
        # 车控信号: 过滤遥测噪声; 只保留相对基线变化或新出现的执行器信号
        sig_changed = []
        for ln in lines:
            m = RE_SIG_NOTIFY.search(ln)
            if not m:
                continue
            sig, val = m.group(1), m.group(2)
            if not _is_actuator_signal(sig):
                continue
            if sig in baseline:
                if baseline[sig] != val:
                    sig_changed.append("%s:%s→%s" % (sig, baseline[sig], val))
            else:
                sig_changed.append("%s=%s" % (sig, val))
        sig_changed = sorted(set(sig_changed))
        tts_refuse = any(any(w in t for w in REFUSE_WORDS) for t in tts)
        # 去掉"没收到人声"的注入副产物, 再找真正的车控硬失败
        hard_text = "\n".join(ln for ln in lines if not RE_ASR_NOISE.search(ln))
        hard_fail = bool(RE_FAIL_HARD.search(hard_text))
        tts_text = " / ".join(tts[-2:])

        is_query = bool(re.search(r"胎压|油耗|续航|里程|保养|油量|电量|剩余|多少|几度|几档|"
                                  r"查询|是什么|怎么|如何", cmd)) and not is_car
        detail_parts = []
        if tts:
            detail_parts.append("应答: " + tts_text)
        if asr:
            detail_parts.append("识别: " + " / ".join(asr[-2:]))
        if someip:
            detail_parts.append("车控SOA✓: " + ", ".join(someip[:3]))
        elif all_soa:
            detail_parts.append("SOA(无关/心跳): " + ", ".join(all_soa[:2]))
        if sig_changed:
            detail_parts.append("信号: " + "; ".join(sig_changed[:4]))
        detail = " | ".join(detail_parts) if detail_parts else "未抓到 ASR/TTS/车控日志"

        # 1) 硬失败特征优先(且无任何车控证据)
        if hard_fail and not (someip or sig_changed):
            return "FAIL", "[车控报错] " + detail, tts_text
        # 2) TTS 明确拒绝
        if tts_refuse:
            return "FAIL", "[语音拒绝] " + detail, tts_text
        # 3) 车控类 + 要求车控证据
        if is_car and verify_carctrl:
            if someip or sig_changed:
                return "PASS", detail, tts_text
            if tts:
                return "FAIL", "[有应答但未见车控下发/信号] " + detail, tts_text
            return "NO_RESP", detail, tts_text
        # 4) 信息查询类(胎压/油耗/里程/保养...): 看车机是否"播报了答案"(TTS), 不看车控信号噪声
        if is_query:
            if tts:
                return "PASS", detail, tts_text
            if asr:
                return "NO_RESP", "[识别到指令但未见播报] " + detail, tts_text
            return "NO_RESP", detail, tts_text
        # 5) 媒体/应用类(或不要求车控证据): 有应答/识别/下发即过
        if tts or asr or someip or sig_changed:
            return "PASS", detail, tts_text
        return "NO_RESP", detail, tts_text

    def _win_has_evidence(self, win):
        """本条窗口里是否至少抓到一条"语音真被处理"的痕迹(TTS/ASR/SOA/执行器信号)。
        用于判断重试: 完全没有痕迹 = 可能注入/识别抖动, 值得重跑;
        有任何痕迹 = 车机确实处理了, 再跑一遍只是浪费时间(并可能把真缺陷洗成偶发)。"""
        if not win:
            return False
        for ln in win:
            if self._tts_texts([ln]) or self._asr_texts([ln]):
                return True
            if RE_SOA_SEND.search(ln) or RE_FAIL_HARD.search(ln):
                return True
            m = RE_SIG_NOTIFY.search(ln)
            if m and _is_actuator_signal(m.group(1)):
                return True
        return False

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
        mode = str(self.cfg.get("inject_mode", "auto")).lower()
        devs, _ = self.devices()
        if devs:
            self.app.log_line("[设备] " + ", ".join(devs))
            # ★ 2026-11-06: 不走 auto_connect 时(USB 直连/已手动连好) _serial 一直是 None,
            #   _link_alive() 立刻返回 False -> 第 1 条就误报"设备已断开"并空跑一轮重连。
            if not self._serial or self._serial not in devs:
                self._lock_serial()
        else:
            self.app.log_line("[设备] 未发现 adb 设备")
        use_inject = True
        use_text = False
        nd = nv = None
        speaker = None
        if mode == "speak":
            # 热点直连·电脑朗读: 声音走空气传给车机麦克风, 不依赖车机 node/adb 注入
            use_inject = False
        elif mode == "text":
            use_inject = False
            use_text = True
        elif not devs:
            self.app.log_line("[中止] 车机注入需要先连上热点/USB(当前无 adb 设备)。")
            self.app.log_line("       若只想压测, 请把下发方式选成「电脑朗读」。")
            self.app.finish_run(list(prior_results or []), stopped=True)
            return
        else:
            # auto: 优先【adb 文本注入】(本车实测可用, 最稳最快) → 其次 node 注入 → 最后 PC 朗读
            tok, tmsg = self.check_text_inject()
            if tok:
                use_inject = False
                use_text = True
            else:
                nd, nv = self._select_node_device()
                if nd:
                    use_inject = True
                elif mode == "inject":
                    self.app.log_line("[中止] 强制车机注入模式, 但 " + str(nv))
                    self.app.log_line("       这台没有 node(老车)。改用「电脑朗读」即可压测。")
                    self.app.finish_run(list(prior_results or []), stopped=True)
                    return
                else:  # auto: 没 node -> 回退电脑朗读
                    use_inject = False
        if use_text:
            if start_offset == 0:
                self.app.log_line("[方式] adb 文本注入 — 指令以文本直接送进车机语音助手(无需喊话/唤醒词)")
                self.app.log_line("       (实车实测: SENDTEXTQUERY 广播 → NLU → 车控, 约 2~3s 出信号)")
        elif use_inject:
            if start_offset == 0:
                self.app.log_line("[方式] 车机 node 注入 (node %s, 已锁定 %s) — 车机自己念自己执行" % (nv, nd))
            else:
                self.app.log_line("[继续] node 注入就绪 (node %s, 车机 %s)，从第 %d/%d 条接着压"
                                  % (nv, nd, start_offset + 1, len(items)))
        else:
            speaker = make_speaker(self.cfg, self.app)
            if not speaker.ok:
                self.app.log_line("[中止] PC 朗读不可用: " + str(getattr(speaker, "err", "")))
                self.app.finish_run(list(prior_results or []), stopped=True)
                return
            self._speaker = speaker
            wake = str(self.cfg.get("pc_wake_word", "")).strip()
            if start_offset == 0:
                tip = "PC 朗读 (语音 %s → 输出: %s) — 电脑念指令、车机麦克风听" % (
                    speaker.voice_name, getattr(speaker, "out_name", "系统默认设备"))
                if wake:
                    tip += "；每条先用普通话念唤醒词【%s】" % wake
                self.app.log_line("[方式] " + tip)
                if str(self.cfg.get("tts_engine", "edge")).lower() != "sapi":
                    self.app.log_line("[提示] 方言嗓音仅影响指令; 唤醒词固定普通话; 首次合成需联网, 音频缓存到 D 盘可复用")
                self.app.log_line("[提示] 请把电脑放在车机麦克风附近、车内保持安静")

        results = list(prior_results or [])
        interval = float(self.cfg.get("interval_sec", 1.5))
        total = len(items)
        ok_n = 0
        # ---- 车控判定接线(2026-08-31): 日志证据 + vapisend 只读回读 ----
        verify_on = bool(self.cfg.get("verify_carctrl", True))
        # ★ 2026-11-06: 回读是纯只读操作(vapisend2 -get, 不发 set), 与"车机注入"无关。
        #   旧代码 `and use_inject` 让默认的「PC朗读」模式完全没有硬证据 —— 本车无 node,
        #   注入永远不可用 ⇒ 等于把唯一的硬闭环白关了。现改为三模式一律可回读。
        vapi_on = bool(self.cfg.get("vapi_verify", True))
        live_ok = False
        vmap = load_vapi_map() if vapi_on else []
        # 屏幕 OCR: 非车控指令(导航/媒体/天气)本来无任何硬证据, 现在靠"看车机屏幕答了什么"判定
        ocr_on = bool(self.cfg.get("ocr_verify", True)) and self.ocr_available()
        reply_rules = load_reply_rules() if ocr_on else []
        if ocr_on:
            self.app.log_line("[OCR] 屏幕文字判定已启用(非车控指令用), 区域 %s" %
                              (str(self.cfg.get("ocr_region") or [0, 0, 1050, 1600])))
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
                mode_note = "PC朗读模式(不可回读 vapi)" if not use_inject else ""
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
            # --- 链路健康检查: 热点中途断开时自动重连, 避免整批假 NO_RESP ---
            if (use_inject or use_text or (verify_on and (live_ok or log_ok))) and not self._link_alive():
                self.app.log_line("⚠️ [链路] 设备已断开(第 %d/%d 条), 尝试自动重连..." % (idx, total))
                if not self._reconnect_hotspot():
                    remain = total - idx + 1
                    self.app.log_line("[中止] 重连失败, 剩余 %d 条标记 LINK_DOWN(链路断开, 未测试, 不算车机失败)" % remain)
                    for j in range(idx, total + 1):
                        results.append([items[j - 1][0], items[j - 1][1], "LINK_DOWN",
                                        "[链路断开] 热点/设备掉线, 未测试", ""])
                        self.app.tick()
                    break
                # 重连成功: 重建实时日志流与信号基线(旧流随连接一起断了)
                if verify_on and live_ok:
                    self.stop_log_capture()
                    live_ok = self.start_log_capture()
                    if live_ok:
                        try:
                            sig_base = self.live_baseline()
                        except Exception:
                            sig_base = {}
                        self.app.log_line("[链路] 日志链路已重建, 继续压测")
                    else:
                        self.app.log_line("[链路][警告] 日志链路重建失败, 后续回退为【注入即PASS/仅确认念出】")
            tag = str(seq).replace("-", "_")
            self.app.show_prompt(idx, total, cmd)

            def _attempt(_tag):
                """单次注入/朗读 + 取时间窗日志 + 判定(+vapi回读)。返回 (status, detail, tts, win)。"""
                fired = False
                fire_detail = ""
                t_fire = datetime.now()
                # 映射 + 基线回读放在注入【之前】: "温度低一点/风量大一点"这类相对指令
                # 必须拿注入前的值当基线, 注入后再读就只能看到"变了多少", 方向判不了。
                hit = self.vapi_map_for(cmd, vmap) if vapi_on else None
                vsig = hit[1] if hit else None
                vbase = None
                if hit and any(str(e).strip() in (">prev", "<prev", "!=prev") for e in hit[2]):
                    brc, bval = self.vapi_get(vsig)
                    vbase = bval if brc == 0 else None
                if use_inject:
                    self.app.log_line("── [%d/%d] #%s  %s  (车机注入)" % (idx, total, seq, cmd))
                    irc, iout = self.inject_voice(cmd, _tag)
                    fired = (irc == 0) or self._voice_fired(iout)
                    if not fired:
                        if not self._link_alive():
                            return "LINK_DOWN", "[链路断开] 设备掉线, 注入未送达", "", []
                        return "ERR", "注入失败: " + iout[:120], "", []
                    fire_detail = "已注入"
                elif use_text:
                    self.app.log_line("── [%d/%d] #%s  %s  (文本注入)" % (idx, total, seq, cmd))
                    trc, tout = self.inject_text(cmd, _tag)
                    if trc != 0:
                        if not self._link_alive():
                            return "LINK_DOWN", "[链路断开] 设备掉线, 文本注入未送达", "", []
                        return "ERR", "文本注入失败: " + tout[:120], "", []
                    fired = True
                    fire_detail = "已注入"
                else:
                    self.app.log_line("── [%d/%d] #%s  %s  (PC朗读)" % (idx, total, seq, cmd))
                    wake = str(self.cfg.get("pc_wake_word", "")).strip()
                    err = ""
                    try:
                        if wake:
                            # 唤醒词用标准普通话嗓音, 指令才用选定方言嗓音
                            if hasattr(speaker, "say"):
                                try:
                                    _rc, _e = speaker.say(wake, WAKE_VOICE_ID)
                                except TypeError:
                                    _rc, _e = speaker.say(wake)
                            else:
                                _rc, _e = speaker.say(wake)
                            if _rc != 0:
                                err = _e
                            self._interruptible_sleep(0.8)
                        if not err:
                            _rc, _e = speaker.say(cmd)
                            if _rc != 0:
                                err = _e
                    except Exception as _ex:
                        err = str(_ex)
                    if err:
                        return "ERR", "朗读失败: " + str(err)[:120], "", []
                    fired = True
                    wait_s = float(self.cfg.get("pc_wait_sec", 6.0))
                    fire_detail = "已朗读,等车机执行%.0fs" % wait_s
                    if not (verify_on and live_ok):
                        self._interruptible_sleep(wait_s)

                # --- 非车控指令: 趁语音卡片还挂在屏幕上, 先截一张(OCR 放到后面离线做) ---
                shot = ""
                ocr_spent = 0.0
                if ocr_on and not hit:
                    ocr_spent = float(self.cfg.get("ocr_wait_sec", 2.6))
                    self._interruptible_sleep(ocr_spent)
                    shot = self.screen_grab()

                # --- 收集本条时间窗日志并判定(实时流优先, 回退归档) ---
                win = []
                if verify_on and live_ok:
                    try:
                        win = self.collect_window_live(t_fire, has_vapi_hit=bool(hit),
                                                       spent=ocr_spent)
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
                    # ★ 2026-11-06: "无法验证"绝不能被记成 PASS —— 那会让整轮结果变成漂亮的假数据。
                    #   本车(S31M1/8797)没有 bmlog 归档, 实时 logcat 流一起不来, 这里就是唯一出口。
                    return "ERR", "[无法判定] 日志链路不可用(实时流+bmlog都失败): " + fire_detail, "", win
                status, detail, tts = self.judge(cmd, win, sig_base, verify_on)
                # 空窗 + 设备离线 => 链路问题, 不是车机无响应
                if status == "NO_RESP" and not win and not self._link_alive():
                    status, detail = "LINK_DOWN", "[链路断开] 设备掉线, 本条无日志(非车机无响应)"
                # --- 命中 vapi 映射: 只读回读信号做硬闭环(三模式通用) ---
                if hit:
                    _rx, vsig, expect = hit
                    st, vval = self.vapi_wait(vsig, expect, timeout=float(
                        self.cfg.get("readback_sec", 6.0)), base=vbase)
                    if st == "ok":
                        status = "PASS"
                        # 回读已证明执行成功, 把日志侧"疑似失败"的前缀抹掉, 免得 PASS 里夹着"报错"
                        detail = detail.replace("[车控报错] ", "").replace("[有应答但未见车控下发/信号] ", "")
                        extra = ("(基线%s→%s)" % (vbase, vval)) if vbase is not None else ""
                        detail = "[回读OK] %s=%s%s ✓ | " % (vsig, vval, extra) + detail
                    elif st == "mismatch":
                        exp_show = "/".join(sorted(expect)) or "读到即可"
                        status = "FAIL"
                        detail = "[回读不符] %s=%s,期望%s ✗ | " % (vsig, vval, exp_show) + detail
                    else:
                        # 信号读不到 ≠ 车机没执行: 不能据此判 FAIL, 只标注并保留日志判定
                        detail = "[回读不可用] %s(%s) | " % (vsig, vval) + detail
                elif not hit and ocr_on and shot:
                    # ★ 2026-11-06: 本车 logcat 里【没有任何 ASR/TTS 文本】(清空 buffer 后抓 3 万行验证过),
                    #   非车控指令(导航/媒体/天气)只能看车机屏幕上那张语音卡片答了什么。
                    try:
                        rows = self.ocr_shot(shot)
                    except Exception as _e:
                        rows = []
                        self.app.log_line("  [OCR异常] %s" % _e)
                    reply = self.screen_reply(rows, cmd)
                    heard = self.screen_query(rows, cmd)
                    if rows:
                        self.app.log_line("  [屏幕] 听到=%s | 答=%s" %
                                          (heard or "?", (reply or "?")[:100]))
                    st2, dt2 = self.reply_verdict(cmd, reply, reply_rules)
                    if st2 == "FAIL":
                        # 车机明确回"做不到" —— 真实缺陷, 即使日志侧看起来正常也要报出来
                        status, detail = "FAIL", "[屏幕OCR] " + dt2 + " | " + detail
                    elif st2 == "PASS" and status in ("NO_RESP", "UNVERIFIED"):
                        status, detail = "PASS", "[屏幕OCR] " + dt2 + " | " + detail
                    elif status in ("NO_RESP", "UNVERIFIED"):
                        status = "UNVERIFIED"
                        detail = "[无法判定] " + dt2 + " | " + detail
                    else:
                        detail = "[屏幕] " + dt2 + " | " + detail
                elif status == "NO_RESP" and not hit:
                    # 没有 OCR 通道时(未启用/截图失败): 既不能记 PASS(假绿灯), 也不能记 FAIL(假缺陷)
                    status = "UNVERIFIED"
                    detail = "[无法判定] 非车控指令, 且未取到屏幕文字(OCR未启用或截图失败) | " + detail
                return status, detail, tts, win

            status, detail, tts, win = _attempt(tag)

            # --- 偶发抖动自动重试(最多1次, 2026-09-05): 只重试"非拒绝"的抖动型失败 ---
            # 拒绝型(车机明确回了搞不定/超纲等)直接记 FAIL, 不重试——那是真实能力缺口;
            # 抖动型(识别只有唤醒词 或 日志窗空白)重跑 1 次, 两次都挂才记 FAIL。
            if (status in ("FAIL", "NO_RESP") and not self.stop_flag.is_set()
                    and "[语音拒绝]" not in detail and "[回读不符]" not in detail
                    and "[屏幕OCR]" not in detail
                    and not self._win_has_evidence(win) and not win):
                self.app.log_line("  [重试] 时间窗内一条日志都没有(疑似未唤醒/未送达), 自动重跑 1 次 ...")
                self._interruptible_sleep(1.0)
                st2, dt2, tts2, _win2 = _attempt(tag + "_retry")
                if st2 == "PASS":
                    status, detail, tts = st2, "[重试后通过] " + dt2, tts2
                elif st2 in ("FAIL", "NO_RESP"):
                    status, detail, tts = st2, "[重试后仍失败] " + dt2, tts2
                else:  # ERR / LINK_DOWN: 链路或注入问题, 原样记录
                    status, detail, tts = st2, dt2, tts2

            if status == "PASS":
                ok_n += 1
            self.app.log_line("  -> %s | %s" % (status, detail))
            results.append([seq, cmd, status, detail, tts])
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
            link_down_n = sum(1 for r in results if len(r) >= 3 and r[2] == "LINK_DOWN")
            if link_down_n:
                self.app.log_line("[完成] 成功注入 %d/%d 条(另有 %d 条因链路断开未测试)" % (ok_n, len(results), link_down_n))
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

    @staticmethod
    def _voice_fired(node_out):
        o = node_out or ""
        return ("sendVoiceText" in o) or ("wl_display" in o) or ("sendVoice" in o)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("语音指令压测台 · 8797(S31M1/EP33L) 文本注入+回读硬闭环   🐺 哮天犬")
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
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        pad = {"padx": 6, "pady": 4}
        top = ttk.LabelFrame(self, text="连接"); top.pack(fill="x", padx=8, pady=(8, 4))
        ttk.Label(top, text="车机 IP:").grid(row=0, column=0, **pad)
        self.wifi_ip = tk.StringVar(value=self.cfg.get("wifi_ip", "192.168.100.1"))
        ttk.Entry(top, textvariable=self.wifi_ip, width=16).grid(row=0, column=1, **pad)
        ttk.Label(top, text="端口:").grid(row=0, column=2, **pad)
        self.wifi_port = tk.IntVar(value=int(self.cfg.get("wifi_port", 9555)))
        ttk.Entry(top, textvariable=self.wifi_port, width=7).grid(row=0, column=3, **pad)
        self.auto_conn = tk.BooleanVar(value=bool(self.cfg.get("auto_connect", True)))
        ttk.Checkbutton(top, text="开始时自动连热点", variable=self.auto_conn).grid(row=0, column=4, **pad)
        ttk.Button(top, text="连接", command=self._do_connect).grid(row=0, column=5, **pad)
        ttk.Button(top, text="刷新设备", command=self._do_devices).grid(row=0, column=6, **pad)
        self.conn_status = ttk.Label(top, text="状态: 未检测", foreground="#888")
        self.conn_status.grid(row=0, column=7, columnspan=3, sticky="w", **pad)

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
        # 下发方式: 自动 / 车机注入 / PC朗读
        self.inject_mode = tk.StringVar(value=str(self.cfg.get("inject_mode", "auto")))
        mf = ttk.Frame(pf); mf.grid(row=1, column=0, columnspan=6, sticky="w", padx=4, pady=(2, 2))
        ttk.Label(mf, text="下发方式:").pack(side="left")
        for txt, val in [("自动(推荐)", "auto"), ("adb文本注入(本车)", "text"),
                         ("车机node注入(老新车)", "inject"), ("电脑朗读(喊话)", "speak")]:
            ttk.Radiobutton(mf, text=txt, variable=self.inject_mode, value=val).pack(side="left", padx=4)
        # PC 朗读参数
        sf = ttk.Frame(pf); sf.grid(row=2, column=0, columnspan=9, sticky="w", padx=4, pady=(0, 4))
        ttk.Label(sf, text="PC朗读:").pack(side="left")
        self.pc_wake = tk.StringVar(value=str(self.cfg.get("pc_wake_word", "你好斑马")))
        ttk.Label(sf, text="唤醒词").pack(side="left", padx=(6, 2))
        ttk.Entry(sf, textvariable=self.pc_wake, width=10).pack(side="left")
        self.pc_wait = tk.DoubleVar(value=float(self.cfg.get("pc_wait_sec", 6.0)))
        ttk.Label(sf, text="念后等(s)").pack(side="left", padx=(6, 2))
        ttk.Entry(sf, textvariable=self.pc_wait, width=5).pack(side="left")

        # ★ 方言 TTS 引擎/嗓音(2026-12-01)
        sf2 = ttk.Frame(pf); sf2.grid(row=3, column=0, columnspan=9, sticky="w", padx=4, pady=(0, 4))
        ttk.Label(sf2, text="发音引擎:").pack(side="left")
        self.tts_engine = tk.StringVar(value=str(self.cfg.get("tts_engine", "edge") or "edge"))
        ttk.OptionMenu(sf2, self.tts_engine, self.tts_engine.get(),
                       "edge", "sapi").pack(side="left", padx=(2, 8))
        ttk.Label(sf2, text="方言嗓音:").pack(side="left")
        voice_names = [nm for nm, _vid in VOICE_CHOICES]
        cur_vid = str(self.cfg.get("tts_voice", "") or "")
        cur_name = next((nm for nm, vid in VOICE_CHOICES if vid == cur_vid), voice_names[0])
        self.tts_voice_name = tk.StringVar(value=cur_name)
        ttk.OptionMenu(sf2, self.tts_voice_name, cur_name, *voice_names).pack(side="left", padx=(2, 4))
        ttk.Button(sf2, text="试听", command=self._tts_try).pack(side="left", padx=(4, 2))
        ttk.Button(sf2, text="预合成全部音频", command=self._tts_pregen).pack(side="left", padx=2)
        ttk.Button(sf2, text="打开音频缓存", command=self._tts_open_cache).pack(side="left", padx=2)

        ctl = ttk.Frame(right); ctl.pack(fill="x", pady=4)
        self.sel_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(ctl, text="只跑选中", variable=self.sel_only).pack(side="left")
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
        self.tree.tag_configure("LINK_DOWN", background="#eceff1")  # 灰: 链路断开(热点掉线), 非车机失败
        self.tree.tag_configure("UNVERIFIED", background="#f3f4f6")  # 灰: 本车无文本证据, 无法自动判定

        rb = ttk.Frame(right); rb.pack(fill="x")
        ttk.Button(rb, text="导出CSV", command=self._export_csv).pack(side="right")
        ttk.Button(rb, text="清空结果", command=self._clear_results).pack(side="right", padx=4)
        self.summary_lbl = ttk.Label(rb, text="", font=("微软雅黑", 9, "bold")); self.summary_lbl.pack(side="left")

        lf2 = ttk.LabelFrame(right, text="实时日志"); lf2.pack(fill="both", expand=True, pady=(4, 0))
        self.logbox = scrolledtext.ScrolledText(lf2, height=9, font=("Consolas", 9),
                                                bg="#1e1e1e", fg="#d4d4d4", insertbackground="#fff")
        self.logbox.pack(fill="both", expand=True); self.logbox.configure(state="disabled")

    def _tts_try(self):
        """试听当前选中的方言嗓音。"""
        self._collect_cfg()
        vid = str(self.cfg.get("tts_voice", "") or "")
        self.log_line("[试听] 正在合成并播放 %s ..." % vid)
        self._async(lambda: make_speaker(self.cfg, self).say("你好，打开空调，把温度调到二十五度", vid),
                    lambda r: self.log_line("[试听] %s" % ("播放完成" if r[0] == 0 else "失败: " + str(r[1]))))

    def _tts_pregen(self):
        """批量预合成全部指令音频到 D 盘缓存(需联网一次), 现场无网也能压测。"""
        self._collect_cfg()
        base = APP_DIR
        venv_py = os.path.join(base, ".tts_env", "Scripts", "python.exe")
        helper = os.path.join(base, "tts_helper.py")
        if getattr(sys, "frozen", False):
            helper_cmd = [sys.executable]
        elif os.path.exists(venv_py) and os.path.exists(helper):
            helper_cmd = [venv_py, helper]
        elif os.path.exists(helper):
            helper_cmd = [sys.executable, helper]
        else:
            helper_cmd = []
        if not helper_cmd:
            messagebox.showerror("缺少语音环境", "未找到语音合成脚本:\n" + helper)
            return
        cache_dir = str(self.cfg.get("cache_dir", "") or "").strip() or os.path.join(base, "tts_cache")
        vid = str(self.cfg.get("tts_voice", "") or "")
        wake = str(self.cfg.get("pc_wake_word", "") or "").strip()
        cmd = helper_cmd + ["--pregen", COMMANDS_PATH, vid, cache_dir, wake, WAKE_VOICE_ID]
        self.log_line("[预合成] 开始: 嗓音 %s, 共 %d 条(首次需联网, 请稍候) ..." % (vid, len(self.cmd_list.get(0, "end"))))
        def work():
            try:
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = 0
                p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     text=True, encoding="utf-8", errors="replace", startupinfo=si)
                for line in p.stdout:
                    line = line.rstrip()
                    if line:
                        self.ui_queue.put(("log", (line,)))
                p.wait()
                return 0, "完成"
            except Exception as e:
                return -1, str(e)
        self._async(work, lambda r: self.log_line("[预合成] " + ("全部就绪" if r[0] == 0 else "失败: " + str(r[1]))))

    def _tts_open_cache(self):
        base = os.path.dirname(os.path.abspath(__file__))
        cache_dir = str(self.cfg.get("cache_dir", "") or "").strip() or os.path.join(base, "tts_cache")
        d = os.path.join(cache_dir, "tts_cache")
        if os.path.exists(d):
            os.startfile(d)
        else:
            messagebox.showinfo("音频缓存", "还没有缓存。点「预合成全部音频」生成。")

    def _collect_cfg(self):
        def num(var, default):
            try:
                return var.get()
            except Exception:
                return default
        self.cfg.update({
            # ★ 2026-11-06: 原来这里硬写 "wifi", 每次开跑都先去连 config 里那个不存在的
            #   10.43.163.118:5555(白等 20s), 再回退到 USB 设备。改为保留配置里的连接方式。
            "conn_mode": str(self.cfg.get("conn_mode", "usb")),
            "wifi_ip": self.wifi_ip.get().strip() or "192.168.100.1",
            "wifi_port": int(num(self.wifi_port, 9555)),
            "auto_connect": bool(self.auto_conn.get()),
            "readback_sec": float(num(self.readback_sec, 6.0)),
            "interval_sec": float(num(self.interval_sec, 1.5)),
            "verify_carctrl": bool(self.verify_car.get()),
            "vapi_verify": bool(self.vapi_verify.get()),
            "inject_mode": str(self.inject_mode.get()),
            "pc_wake_word": self.pc_wake.get().strip(),
            "pc_wait_sec": float(num(self.pc_wait, 6.0)),
            "tts_engine": str(getattr(self, "tts_engine", tk.StringVar(value="edge")).get() or "edge"),
            "tts_voice": next((vid for nm, vid in VOICE_CHOICES
                               if nm == getattr(self, "tts_voice_name", tk.StringVar()).get()),
                              str(self.cfg.get("tts_voice", "zh-CN-liaoning-XiaobeiNeural"))),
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
        self._collect_cfg()
        self.log_line("[连接] 正在连接 %s:%d ..." % (self.wifi_ip.get().strip(), int(self.wifi_port.get())))
        self._async(lambda: self.engine.auto_connect(),
                    lambda r: (self.log_line(r[1]), self._do_devices()))

    def _do_devices(self):
        def show(r):
            devs, out = r
            if devs:
                self.conn_status.configure(text="状态: 已连接 → %s" % ", ".join(devs), foreground="#0a7d28")
            else:
                self.conn_status.configure(text="状态: 无可用设备(请连车机热点)", foreground="#c00")
            self.log_line("[devices] " + " | ".join(devs) if devs else "[devices] 无设备")
        self._async(lambda: self.engine.devices(), show)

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
        self.engine.stop_flag.set(); self.log_line("[请求] 正在停止 ...")

    # 线程->界面
    def tick(self):
        self.ui_queue.put(("tick", None))
    def finish_run(self, results, stopped=False):
        self.ui_queue.put(("finish", (results, stopped)))
    def log_line(self, s):
        self.ui_queue.put(("log", s))
    def show_prompt(self, idx, total, cmd):
        self.ui_queue.put(("prompt", (idx, total, cmd)))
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
                        self.progress.step(1)
                        v = int(self.progress["value"])
                        self.prog_lbl.configure(text="%d/%d" % (v, int(self.progress["maximum"])))
                    elif kind == "prompt":
                        if payload is None:
                            self.prompt_lbl.configure(text="", bg="#0d47a1", height=2)
                        else:
                            idx, total, cmd = payload
                            self.prompt_lbl.configure(
                                text="🐾 自动执行  [%d/%d]   %s" % (idx, total, cmd), bg="#1b7f3b", height=2)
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
        cnt = {"PASS": 0, "FAIL": 0, "NO_RESP": 0, "ERR": 0, "LINK_DOWN": 0, "UNVERIFIED": 0}
        for seq, cmd, status, detail, tts in results:
            self.tree.insert("", "end", values=(seq, cmd, status, detail), tags=(status,))
            cnt[status] = cnt.get(status, 0) + 1
        total = len(results); ok = cnt.get("PASS", 0)
        link_down = cnt.get("LINK_DOWN", 0)
        unver = cnt.get("UNVERIFIED", 0)
        eff = total - link_down - unver  # 成功率只算"能判定"的条目
        rate = (ok / eff * 100) if eff else 0
        self.summary_lbl.configure(
            text="共 %d  成功 %d  失败 %d  无应答 %d  无法判定 %d  错误 %d  链路断开 %d   成功率 %.1f%%(可判定项)"
                 % (total, ok, cnt.get("FAIL", 0), cnt.get("NO_RESP", 0), unver,
                    cnt.get("ERR", 0), link_down, rate),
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

    def _write_csv(self, results):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(RESULTS_DIR, "压测结果_%s.csv" % ts)
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["序号", "指令", "结果", "判定详情", "TTS应答"])
            for r in results:
                w.writerow(r)
        return path

    def _export_csv(self):
        if not self._last_results:
            messagebox.showinfo("提示", "暂无结果可导出"); return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")], initialfile="压测结果.csv")
        if not path:
            return
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["序号", "指令", "结果", "判定详情", "TTS应答"])
            for r in self._last_results:
                w.writerow(r)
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
    if len(sys.argv) > 1 and sys.argv[1] in {"say", "--pregen"}:
        from tts_helper import main as tts_helper_main
        tts_helper_main()
    else:
        App().mainloop()
