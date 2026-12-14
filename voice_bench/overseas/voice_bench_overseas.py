# -*- coding: utf-8 -*-
"""
语音指令压测台 · 海外版 (IM OS · EN)  🌍 哮天犬 for 大人

与国内版差异(2026-09-04):
  - 唤醒词: Hello IM
  - 指令语言: 英文(自动从 海外用例.xlsx 加载)
  - PC 朗读: SAPI 英文 voice (ZiraPro / George / Hazel / Anna 等), 耳机输出
  - adb 连接: 默认走 -host 模式 (adb -P 6037, 复用用户独占的 6037 实例); 也支持 USB / TCP
  - 车机: EP33L · Linux IVI 5.4.134 · YunOS 3.3.0 (overseas 分支 P12L_..._overseas_Rel_*)
    QNX 副系统走 qshell (只读) 双向桥, 车机注入走 vapi 全套 (vapisend / vapiserver / vapihal_bridge)
  - 日志路径 /private/bmlog/ 与国内相同, 实时 logctl 抓锚点(语音 + 车控信号)同款

红线: 不改车机任何文件 / 配置 / 状态。adb -host 仅复用用户已有的 6037 server, 不在车上写文件。
例外(用户 2026-09-04 明确授权): 车机 node 注入模式可 `adb push` 临时 JS 到 /data/local/tmp(tmpfs) 再 rm —— 跑完即清、不落持久存储、不改任何车机业务文件。其余模式(电脑朗读/人工抽检)仍严格只读, 不 push 任何文件, 只做「只读」监听与「只读」信号回读(vapisend -get)。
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
import shlex
import shutil
from collections import deque
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

APP_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(APP_DIR, "config_overseas.json")
COMMANDS_PATH = os.path.join(APP_DIR, "commands_overseas.json")
RESULTS_DIR = os.path.join(APP_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)
# 默认用例 xlsx (若 commands_overseas.json 不存在, 启动时自动从这张表加载)
DEFAULT_XLSX = os.path.join(os.path.dirname(APP_DIR), "海外用例.xlsx")

# 车机侧
DEV_TMP = "/data/local/tmp"           # 可写 tmpfs 中转站(红线安全区)
BMLOG_ROOT = "/private/bmlog"         # bmlog 归档根目录(只读拉取)

SEED_COMMANDS = [
    "play", "pause", "resume", "next", "previous",
    "turn on climate control", "turn off climate control",
    "set temperature to twenty degrees", "set fan speed to five",
    "set drive mode to eco",
]

DEFAULT_CONFIG = {
    "adb_path": "adb -P 6037",         # 海外车:复用用户独占的 adb -host 6037 实例(USB 调试)
    "conn_mode": "host",               # host = 走 -host 模式(adb -P 6037); wifi = TCP; usb = 默认 5037
    "wifi_ip": "192.168.100.1",
    "wifi_port": 9555,
    "auto_connect": True,
    # 2026-10-11: 无车机设备时是否允许开跑。默认 False = 中止(防止日志链路不可用时产出整轮假 PASS)。
    # 仅当确实要空跑(只验证 PC 朗读、不看车机结果)时才置 true。
    "allow_no_device": False,
    "inject_wait_ms": 8000,
    "readback_sec": 7.0,
    "interval_sec": 1.5,
    # 2026-10-11: 循环轮数纳入配置(原先只在界面上, 关掉软件就回到 1)
    "loop_rounds": 1,
    "bmlog_poll_ms": 2500,
    # 2026-11-07: 纯上色层开关(只改颜色不动任何控件位置), false = 回到原色
    "ui_paint": True,
    "verify_carctrl": True,
    "vapi_verify": True,
    "inject_mode": "inject",
    "pc_wake_word": "Hello IM",        # 海外版唤醒词(2026-09-04 确认)
    "pc_wait_sec": 6.0,
    # 2026-12-10: 唤醒词念完 -> 开始念指令 之间的静音间隔(s)。
    # 原硬编码 0.8s: 神经语音 say() 在缓冲未排空时就返回(见 neural_speaker._play_samples),
    # 唤醒词尾音与指令被车机 ASR 连成一句, "Hello IM" 被泰语模型听成 โทรหา(打电话),
    # 污染识别文本。加大到 2.0s 让 VAD 可靠断句; 真车复跑确认。
    "pc_wake_gap_sec": 2.0,
    # 缓存根目录。2026-10-27 便携化: 不再写死 D 盘(装到无 D 盘的电脑会失效)。
    # 空=自动: 优先 config_overseas.json 里的值(本机沿用原来的 D 盘独立缓存目录),
    # 不可写则退到 程序目录/cache/, 最后退系统 Temp。海外独立目录, 避免覆盖国内。
    "cache_dir": "",
    "use_live": True,
    "use_host": True,                  # 海外版默认开(host 模式优先)
    "tts_lang": "en",                  # TTS 语言:en=英文 voice;cn=中文
    # 2026-10-28: 在线神经语言(微软 edge-tts)。true=20 语种按精确地区合成, 发音最准;
    # 置 false 则回落本机 Windows SAPI 音色(只有 7 种, 法语/粤语等会念成英文腔 → 假 FAIL)。
    # 需要联网; 断网时自动回落 SAPI, 不会中断压测。
    "use_neural_tts": True,
    # 2026-10-30: PC 朗读走哪个输出端(子串匹配, 如 "扬声器"/"耳机")。
    # "" = 跟随 Windows 默认播放设备(推荐)。外接音箱插上后若声音仍从电脑自带喇叭出,
    # 在这里(或界面「输出」下拉)显式写你音箱对应的端点名 —— 旧代码写死「耳机」正是
    # 这个故障的根因。
    "audio_output": "",
    "timeout_ms": 8000,
    "wait_tail_sec": 3.0,
    "capture_before_sec": 1.0,
    # ---- 可选: 中英自动翻译(点界面按钮才联网; 不配置/不点=纯人工上传中文) ----
    # ""=关闭; "free"=免费公共接口(无需Key, 默认); "openai"=OpenAI兼容(含DeepSeek/Qwen/内网网关); "deepl"=DeepL
    "translate_api": "free",
    "translate_base_url": "https://api.openai.com/v1",
    "translate_api_key": "",
    "translate_model": "gpt-4o-mini",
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


# ---------- 2026-10-29 执行范围(取代旧的「☑ 只跑选中」复选框) ----------
# 单选互斥, 界面上直接显示条数; 借鉴 pytest --lf(只跑上次失败) 与 Playwright 按结果状态过滤。
# "选中"从此只管编辑/删除, 不再兼任"跑哪些"。
SCOPE_ALL = "全部"
SCOPE_SEL = "当前选中"
SCOPE_FAIL = "上次失败"
SCOPE_NEW = "未跑过"
SCOPE_ORDER = (SCOPE_ALL, SCOPE_SEL, SCOPE_FAIL, SCOPE_NEW)


def get_audio_output_pref():
    """config_overseas.json 的 audio_output: PC 朗读走哪个输出端(子串匹配)。

    留空 = 跟随 Windows 默认播放设备。
    2026-10-30 加。背景: 神经语言路径和 SAPI 路径【各自写死】了「耳机」端点,
    外接扬声器插上后照样往耳机端点送 -> 声音从电脑自带喇叭出来。现在两条路径
    统一读这一个配置, 界面上下拉选择即可。
    """
    try:
        return str((load_json(CONFIG_PATH, {}) or {}).get("audio_output", "") or "").strip()
    except Exception:
        return ""


class PcSpeaker:
    """PC 端朗读(方案A): 用 Windows SAPI 把指令念出声, 车机麦克风听到。
    在压测子线程里 new(不跨线程共享); SAPI Speak 同步阻塞, 念完才返回。零采购、不碰车机。

    lang="en" 海外英文 voice (ZiraPro / George / Hazel / Anna);
    lang="cn" 国内中文 voice (Huihui / Xiaoxiao 等);
    lang="auto" 优先英文回退中文。
    """
    VOICE_HINTS = {
        "en": ("Microsoft Zira", "ZiraPro", "Microsoft Hazel", "Microsoft George",
               "Microsoft Linda", "Microsoft Aria", "Microsoft Jenny",
               "English", "United States", "United Kingdom", "Australia", "Female", "Male"),
        "cn": ("Chinese", "中文", "Huihui", "Yaoyao", "Kangkang", "Xiaoxiao", "Yunxi", "Hanhan"),
    }

    def __init__(self, lang="en"):
        self.ok = False
        self.engine = None
        self.err = "\u672a\u521d\u59cb\u5316"
        self.lang = lang
        # 2026-10-28: 是否用在线神经语言(config: use_neural_tts, 默认开)
        try:
            self.use_neural = bool((load_json(CONFIG_PATH, {}) or {})
                                   .get("use_neural_tts", True))
        except Exception:
            self.use_neural = True
        try:
            import pythoncom
            import win32com.client as wc
            pythoncom.CoInitialize()
            voice = wc.Dispatch("SAPI.SpVoice")
            # 2026-10-12: voice 匹配串优先取当前语言包(英文包=原英文列表, 匹配语义不变);
            # 语言包缺失/无 hints 时走原逻辑(类内置 VOICE_HINTS, 兼容 en/cn/auto)。
            pack_hints = None
            try:
                if ACTIVE_LANG_PACK is not None:
                    pack_hints = getattr(ACTIVE_LANG_PACK, "VOICE_HINTS", None)
            except Exception:
                pack_hints = None
            picked = None
            if pack_hints:
                picked = self._pick_voice(voice.GetVoices(), pack_hints)
            else:
                # 无语言包 hints 时走内置规则(类内置 VOICE_HINTS, 兼容 en/cn/auto)
                groups = []
                if lang in ("en", "auto"):
                    groups.append(self.VOICE_HINTS["en"])
                if lang in ("cn", "auto"):
                    groups.append(self.VOICE_HINTS["cn"])
                for g in groups:
                    picked = self._pick_voice(voice.GetVoices(), g)
                    if picked is not None:
                        break
            if picked is not None:
                voice.Voice = picked
                self.voice_name = picked.GetDescription()
            else:
                self.voice_name = voice.Voice.GetDescription()
            voice.Rate = 0
            voice.Volume = 100
            # 2026-10-30 改: 【不再写死「耳机」】。
            #   旧行为永远强制耳机端点 => 外接扬声器插上也不响, 声音从电脑自带喇叭出。
            #   现在: config.audio_output 指定了才强制; 留空 = 跟随 Windows 默认播放设备。
            # 2026-11-06 补: SAPI【自己的默认输出】与 Windows 当前默认可能不一致
            #   (实测: SAPI 默认=扬声器(自带喇叭), WASAPI/神经语言默认=耳机(外接音箱)),
            #   后果: 神经语言一旦回落 SAPI, 指令声音就跑到自带喇叭(实测踩过)。
            #   => 空配置时也【显式】把 SAPI 绑到 neural_speaker 当前生效端点(=Windows 默认)。
            self.out_name = "跟随系统默认"
            hit = None
            _pref = get_audio_output_pref()
            try:
                aos = voice.GetAudioOutputs()
            except Exception as _e0:
                aos = None
                self.out_name = "跟随系统默认(枚举失败: %s)" % str(_e0)[:50]
            if _pref and aos is not None:
                for i in range(aos.Count):
                    t = aos.Item(i)
                    if _pref.lower() in t.GetDescription().lower():
                        hit = t
                        break
                if hit is None:
                    self.out_name = "跟随系统默认(未匹配: %s)" % _pref[:40]
            elif aos is not None:
                try:
                    import neural_speaker as _ns
                    _cur = (_ns.current_device_name() or "").strip()
                    if _cur and _cur.lower() != "系统默认":
                        for i in range(aos.Count):
                            t = aos.Item(i)
                            if _cur.lower() in t.GetDescription().lower():
                                hit = t
                                break
                    if hit is not None:
                        self.out_name = "%s (跟随系统默认)" % hit.GetDescription()
                except Exception as _e1:
                    self.out_name = "跟随系统默认(对齐失败: %s)" % str(_e1)[:50]
            if hit is not None:
                try:
                    voice.AudioOutput = hit
                    self.out_name = hit.GetDescription()
                except Exception as e:
                    self.out_name = "跟随系统默认(切换失败: %s)" % str(e)[:50]
                    hit = None
            self.engine = voice
            self.ok = True
            # 2026-10-13: 记下"是否强制指定了输出设备"。
            # 实测坑: 耳机端点会【出现在设备列表里但打不开】(Realtek 前面板耳机,
            # 换驱动/重启后可能如此), 此时强制 AudioOutput=耳机 会让 Speak 直接报
            # COM 错误(-2147352567) —— 整轮朗读全哑, 英文压测同样中招。
            # 所以 say() 里做"失败一次就回落默认输出并重试"的自愈。
            self._forced_out = None
            if hit is not None:
                try:
                    self._forced_out = hit.GetDescription()
                except Exception:
                    self._forced_out = "耳机"
            # 2026-10-13(多语言): 唤醒词可能要另一种语言的 voice。
            # 实测(用户): 车机界面切阿语后, 只有英文 "Hello IM" 能唤醒, 阿语唤醒无效
            # ⇒ 唤醒词必须用【英语 voice】念, 指令再用【该语言的 voice】念, 两者分开。
            # 语言包用 WAKE_VOICE_LANG 声明唤醒词用哪种语言(缺省=同语言, 即单 voice 旧行为)。
            self._wake_engine = None
            self.wake_voice_name = ""
            try:
                wlang = (getattr(ACTIVE_LANG_PACK, "WAKE_VOICE_LANG", "") or "").strip() \
                    if ACTIVE_LANG_PACK is not None else ""
                cur = getattr(ACTIVE_LANG_PACK, "CODE", "") if ACTIVE_LANG_PACK is not None else ""
                if wlang and wlang != cur:
                    hints = None
                    wp = load_lang_pack(wlang)
                    if wp is not None:
                        hints = getattr(wp, "VOICE_HINTS", None)
                    if not hints:
                        hints = self.VOICE_HINTS.get(wlang.split("-")[0].lower()) or self.VOICE_HINTS["en"]
                    v2 = wc.Dispatch("SAPI.SpVoice")
                    v2.Rate = voice.Rate
                    v2.Volume = voice.Volume
                    try:
                        if hit is not None:
                            v2.AudioOutput = hit
                    except Exception:
                        pass
                    pv = self._pick_voice(v2.GetVoices(), hints)
                    if pv is not None:
                        v2.Voice = pv
                        self.wake_voice_name = pv.GetDescription()
                    if self.wake_voice_name:
                        self._wake_engine = v2
            except Exception:
                self._wake_engine = None
        except Exception as e:
            self.err = str(e)

    def _pick_voice(self, voices, hints):
        """按【关键词优先级】挑 voice —— hints 里靠前的关键词优先。

        2026-10-14 改: 原来是"按 SAPI 列表顺序扫, 命中任一关键词就选", 当同语言
        多个 voice 同时存在时(西语 Helena/Sabina 都装了), 会永远选到列表里靠前的
        那个, 与优先级无关 —— 实测 es-MX 被选成 Helena(西班牙 voice) 就是这个原因。
        改成外层走关键词、内层扫 voice 后: hints=("Sabina","Mexico",...,"Helena")
        就会先命中 Sabina; 只有 Sabina 没装时才降级到 Helena(回落能力保留)。"""
        try:
            n = voices.Count
        except Exception:
            return None
        for h in (hints or []):
            for i in range(n):
                try:
                    d = voices.Item(i).GetDescription()
                except Exception:
                    continue
                if h in d:
                    return voices.Item(i)
        return None

    # ---- 在线神经语言(2026-10-28 新增) ----
    # 背景: 本机 Windows 只有 7 种 SAPI 音色(en-US/ar/de/es-ES/es-MX/zh-CN),
    # 车机支持 20 种 —— 法语/粤语/意/荷/葡/俄/瑞典/丹麦/挪威/泰/希伯来 全都没有,
    # 硬念会念成英文腔: 实测法语 "Éteins la climatisation" 被车机听成
    # "It times lock, limaization." ⇒ 假 FAIL。
    # 方案: 微软神经语言按【精确地区】合成 + WASAPI 原生 48kHz 常驻流播放
    # (SAPI 播 wav 会实时重采样 -> 播放断续, 车机 ASR 只抓到碎片词)。
    def _neural_init(self):
        """惰性加载 neural_speaker。失败返回 None(自动回落 SAPI)。"""
        if getattr(self, "_neural_done", False):
            return getattr(self, "_neural", None)
        self._neural_done = True
        self._neural = None
        try:
            import neural_speaker
            lp = ACTIVE_LANG_PACK
            lang = getattr(lp, "CODE", "") if lp is not None else ""
            explicit = (getattr(lp, "NEURAL_VOICE", "") or "").strip() if lp is not None else ""
            self._neural = neural_speaker
            # 2026-10-30: 神经语言播放走 WASAPI 常驻流, 端点由 config.audio_output 决定
            # (留空=跟随系统默认)。界面改了要立刻生效, 所以每次初始化都同步一次。
            _pref = get_audio_output_pref()
            self.out_name = neural_speaker.current_device_name()
            if _pref:
                _ok, self.out_name = neural_speaker.set_output_device(_pref)
                if not _ok:
                    self.log_warn = "输出端「%s」不存在, 已跟随系统默认" % _pref
            self._neural_cmd_voice = explicit or neural_speaker.resolve_voice(lang, False)
            self._neural_wake_voice = neural_speaker.resolve_voice(lang, True)
            self.neural_voice_name = self._neural_cmd_voice
        except Exception as e:
            self._neural = None
            self._neural_err = str(e)[:100]
        return self._neural

    def say(self, text, for_wake=False):
        """念一句。for_wake=True 时用【唤醒词专用 voice】(语言包 WAKE_VOICE_LANG 声明,
        缺省与指令同 voice = 旧行为)。

        2026-10-13: 强制耳机输出失败时自动回落【系统默认输出】并重试一次
        (耳机端点可能"列表里有但打不开" → Speak 直接 COM 报错, 整轮全哑)。
        2026-10-28: 优先走在线神经语言; 合成失败(如断网)自动回落原 SAPI 路径。"""
        # ① 在线神经语言(20 语种全覆盖, 发音最准)
        if getattr(self, "use_neural", True):
            ns = self._neural_init()
            if ns is not None:
                # ---- 2026-10-29 熔断/自恢复 ----
                # 旧写的致命处: 合成失败就 self._neural = None, 而 _neural_init 的惰性
                #   标记 _neural_done 已经是 True -> 之后【永久】返回 None, 再也不试。
                #   speaker 每轮跑测只 new 一次(_speaker 要撑完 192 条),
                #   于是"断过一次网 = 这轮剩下的指令全走本地", 而状态灯是另一条独立
                #   线程在探活, 网络一恢复它就变绿 —— 界面显示在线、实际仍在念本地,
                #   用户完全无从判断。
                # 新做法: 句柄保留, 用 ns.available() 判断此刻值不值得一试。
                #   · 熔断窗口内 -> 直接走本地, 零等待(避免每条都死等网络超时)
                #   · 窗口一过   -> 自动再试一次(半开); 成功就立刻切回神经语言
                if ns.available():
                    try:
                        vv = self._neural_wake_voice if for_wake else self._neural_cmd_voice
                        ns.speak(vv, str(text))
                        self.last_engine = "neural"
                        # 从故障里刚恢复 -> 明确告诉用户"已经回到神经语言了"
                        if getattr(self, "_neural_fallback", None):
                            self._neural_recover()
                        return 0, ""
                    except Exception as e:
                        # 断网/超时 -> ns 内部已记账熔断; 本次走 SAPI, 句柄保留待恢复
                        self._neural_fallback = str(e)[:120]
                        self.last_engine = "sapi"
                        self._neural_failed_once = True
                        lg = getattr(self, "_logger", None)
                        cb = getattr(self, "_on_neural_fail", None)
                        # 只有【第一次】失败才刷屏告警; 连续熔断期不必每条都啰嗦
                        fresh = not getattr(self, "_neural_warned", False)
                        if cb is not None:
                            try:
                                cb(self._neural_fallback, fresh)
                            except Exception:
                                pass
                        if lg is not None and fresh:
                            self._neural_warned = True
                            try:
                                lg("[朗读] ⚠️ 在线神经语言合成失败（多为断网/超时）: %s"
                                   % self._neural_fallback)
                                lg("[朗读] ⚠️ 已回落到本地 SAPI「%s」——若非目标语种, 发音会不准, "
                                   "结果可能大面积 FAIL, 请先恢复网络再跑"
                                   % getattr(self, "voice_name", "?"))
                            except Exception:
                                pass
                else:
                    # 仍在冷却窗口里: 不再发起网络合成(每条都等超时会把整轮拖垮)。
                    # 但【本地已有缓存】的句子照常原音播出 —— 这是弱网/离线场景的关键价值:
                    #   192 条跑过一轮后大部分都落了缓存, 之后临时断网也能用正确的外语发音念完,
                    #   不会退化成本地英文腔导致整轮"假 FAIL"(实测法语会被听成英文词)。
                    self.last_engine = "sapi"
                    try:
                        vv = self._neural_wake_voice if for_wake else self._neural_cmd_voice
                        if getattr(ns, "has_cache", None) and ns.has_cache(vv, str(text)):
                            ns.speak(vv, str(text))
                            self.last_engine = "neural(cached)"
                            return 0, ""
                    except Exception:
                        pass   # 缓存也播不了 -> 继续下面的本地 SAPI

        # ② 回落: 原 SAPI 路径
        if not self.ok:
            self.last_engine = "unavailable"
            return -1, getattr(self, "err", "TTS unavailable")
        eng = self._wake_engine if (for_wake and self._wake_engine is not None) else self.engine
        try:
            eng.Speak(str(text), 0)
            self.last_engine = "sapi"
            return 0, ""
        except Exception as e:
            first = str(e)
            if getattr(self, "_forced_out", None):
                # 回落: 取消指定输出设备(=系统默认), 并记住别再强制
                for e2 in (eng, self.engine, self._wake_engine):
                    if e2 is None:
                        continue
                    try:
                        e2.AudioOutput = None
                    except Exception:
                        pass
                self._forced_out = None
                self.out_name = "跟随系统默认(耳机不可用, 已自动回落)"
                try:
                    eng.Speak(str(text), 0)
                    return 0, ""
                except Exception as e3:
                    return -1, "%s / 回落默认输出仍失败: %s" % (first[:80], str(e3)[:80])
            return -1, first

    # ---------------------------------------------------- 神经语言: 故障/恢复播报
    def _neural_recover(self):
        """神经语言刚刚从故障里恢复 —— 清账 + 报一次。

        为什么要显式报: 断网期间界面一直是红灯/回落状态, 如果不说一句,
        用户不知道网络恢复后到底有没有真的切回来(这正是本次要修的体感问题)。
        """
        prev = getattr(self, "_neural_fallback", "") or ""
        self._neural_fallback = None
        self._neural_warned = False
        self.last_engine = "neural"
        lg = getattr(self, "_logger", None)
        cb = getattr(self, "_on_neural_recover", None)
        if cb is not None:
            try:
                cb()
            except Exception:
                pass
        if lg is not None:
            try:
                lg("[朗读] ✅ 网络已恢复, 已切回在线神经语言「%s」"
                   % getattr(self, "_neural_cmd_voice", "?"))
                if prev:
                    lg("[朗读]    (中断原因: %s)" % prev[:80])
            except Exception:
                pass

    def neural_reset(self):
        """外部(GUI 重新检测 / 状态灯探活成功)通知网络已好 —— 立刻解除熔断。

        next say() 就会再走神经语言, 不必等冷却窗口自然过期。
        """
        try:
            import neural_speaker
            was_down = neural_speaker.reset_cooldown()
            if was_down:
                self._neural_fallback = None
                self._neural_warned = False
            return was_down
        except Exception:
            return False

    def neural_state(self):
        """给界面看的当前朗读通道状态字典。"""
        try:
            import neural_speaker
            h = neural_speaker.health()
        except Exception:
            h = {}
        return {
            "use": bool(getattr(self, "use_neural", False)),
            "last": getattr(self, "last_engine", None),   # 上一句实际走的通道
            "avail": h.get("available", False),
            "fails": h.get("fails", 0),
            "cool": h.get("cool_left", 0.0),
            "reason": h.get("reason", ""),
            "cached": h.get("cached", 0),
            "voice": getattr(self, "_neural_cmd_voice", "") or "",
        }

    def recover(self):
        """朗读对象自愈(2026-10-23)。

        背景: 音频端点被系统重置/切走(驱动重启、蓝牙耳机断连、默认输出被改)后,
        SAPI 的 Speak 有时仍返回成功但完全不出声 —— say() 无法感知这种"静默失败"。
        这里重建 SpVoice、重选 voice、重新绑定输出, 多数情况下可恢复出声。
        返回值 (ok, msg); 任何异常都不抛出。
        """
        try:
            import pythoncom
            import win32com.client as wc
            try:
                pythoncom.CoInitialize()
            except Exception:
                pass
            v = wc.Dispatch("SAPI.SpVoice")
            # 沿用原 voice 描述; 找不到就走系统默认 voice
            name = getattr(self, "voice_name", "") or ""
            try:
                vs = v.GetVoices()
                for i in range(vs.Count):
                    if vs.Item(i).GetDescription() == name:
                        v.Voice = vs.Item(i)
                        break
            except Exception:
                pass
            v.Rate = 0
            v.Volume = 100
            # 重新绑定输出: 优先沿用原强制端点; 端点已消失则跟随系统默认
            hit = None
            try:
                outs = v.GetAudioOutputs()
                want = getattr(self, "_forced_out", None)
                if want:
                    for i in range(outs.Count):
                        if outs.Item(i).GetDescription() == want:
                            hit = outs.Item(i)
                            break
                if hit is not None:
                    v.AudioOutput = hit
                    self.out_name = hit.GetDescription()
                else:
                    self._forced_out = None
                    self.out_name = "跟随系统默认"
            except Exception:
                self._forced_out = None
                self.out_name = "跟随系统默认"
            self.engine = v
            self.ok = True
            # 唤醒词专用 voice(若存在)一并重建
            if getattr(self, "_wake_engine", None) is not None:
                try:
                    v2 = wc.Dispatch("SAPI.SpVoice")
                    v2.Rate = 0
                    v2.Volume = 100
                    wn = getattr(self, "wake_voice_name", "") or ""
                    vs2 = v2.GetVoices()
                    for i in range(vs2.Count):
                        if vs2.Item(i).GetDescription() == wn:
                            v2.Voice = vs2.Item(i)
                            break
                    if hit is not None:
                        v2.AudioOutput = hit
                    self._wake_engine = v2
                except Exception:
                    self._wake_engine = None
            return True, "已重建朗读对象(输出: %s)" % self.out_name
        except Exception as e:
            return False, str(e)[:120]



# 文本归一化: 弯引号 → 直引号(车机回复全是 U+2019 弯引号, 词表是直引号, 不归一就漏匹配)
def _norm_quote(s):
    return (s.replace("\u2019", "'").replace("\u2018", "'")
             .replace("\u201c", '"').replace("\u201d", '"'))


# 2026-10-12 新增: 英文数字词 -> 阿拉伯数字。
# 海外指令表用的是 "Set driver's fan speed to level three"(英文写法), 而档位解析
# 只认 \d -> 落在 expect=None -> 硬判定"未达期望(空)" -> 假 FAIL(实测 #56: 车 2->3
# 明明到档, 却判 FAIL)。这里统一把数字词转成数字后再解析。
_NUM_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
}
_NUM_WORD_RE = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b",
    re.IGNORECASE)


def _word_to_num(s):
    """把句子里的英文数字词换成阿拉伯数字(仅用于档位/数量解析)。"""
    if not s:
        return s
    return _NUM_WORD_RE.sub(lambda m: str(_NUM_WORDS[m.group(0).lower()]), s)


def _clean_tts_text(s):
    """归一化 TTS 提取结果 —— 同一句话在车机不同日志行里有多种前缀形态,
    不归一就去重失效(实测 92% 的行带重复副本 + 垃圾前缀)。

    实测形态(同一句 "How can I assist you today?"):
      · "How can I assist you today?"                 (UIPresenterImpl 行, 干净)
      · ") Tts文本:How can I assist you today?"        (DmViewIM 行)
      · "): How can I assist you today?"              (另一种 DmViewIM 行)
      · "(+4更早) How..."                             (脚本自身加的残留标注, 顺带清掉)
    """
    if not s:
        return s
    s = s.strip()
    s = re.sub(r"^\(\+\d+更早\)\s*", "", s)          # 脚本自加的残留标注
    s = re.sub(r"^\)\s*Tts文本\s*[:：]\s*", "", s)   # ") Tts文本:XXX"
    s = re.sub(r"^\)\s*[:：]?\s*", "", s)            # "): XXX" / ") XXX"
    s = re.sub(r"^\{?\s*name\s*=\s*Text\s*,\s*content\s*=\s*\{[^=]*=\s*", "", s)  # 结构体残片
    s = re.sub(r"\}+$", "", s)
    return s.strip()

# 拒绝类【短语】(归一化后子串匹配, 大小写不敏感)
REFUSE_PHRASES = [
    # 中文
    "不支持", "无法", "不能", "没听懂", "抱歉", "没找到", "不可以", "没有办法", "暂不支持",
    # 英文: 能力/不支持
    "not supported", "doesn't support", "does not support", "supported by voice",
    # 英文: 没听懂/没听清
    "i don't understand", "i do not understand", "didn't understand", "did not understand",
    "didn't catch", "did not catch", "didn't hear", "did not hear",
    "not sure i understood", "not sure i understand",
    "can you try rephrasing", "rephrasing it",
    "could you repeat", "can you say that again", "please try again",
    # 英文: 做不到/还在开发
    "still working on", "i can't do that", "i cannot do that",
    "can't help with", "cannot help with", "unable to process", "unable to handle",
    "not available",
    # 语音明确做不了/需手动 (DAB 实测: “This feature can't be performed by voice... do it manually”)
    "can't be performed by voice", "cannot be performed by voice",
    "feature can't be", "feature cannot be", "do it manually",
    # 车门类实测 (2026-09-29 FX1): "Voice control cannot close/lock/open/unlock the door(s)"
    "voice control can't", "voice control cannot",
]
# 拒绝类【短词】(词边界匹配, 避免正常答复里出现该词即误杀)
REFUSE_WORDS = ["sorry", "pardon"]

def _tts_is_refuse(t):
    s = _norm_quote(t).lower()
    if any(p in s for p in REFUSE_PHRASES):
        return True
    return any(re.search(r"\b%s\b" % w, s) for w in REFUSE_WORDS)

# 结束语 / 系统语: 不算指令回复, 判定时剔除
GOODBYE_RE = re.compile(
    r"\bgoodbye\b|let me know if you need|have a (nice|good)|see you (later|soon)",
    re.IGNORECASE)

# 唤醒应答 / 系统提示语: 每次唤醒都回, 不算指令执行结果(onWakeup 时序识别的兜底名单)
WAKE_ACK_RE = re.compile(
    r"how can i (assist|help)|how may i (assist|help)|hello,? how|"
    r"what can i do for you|how can i be of (assistance|service)|"
    r"i'?m listening|how can i help you", re.IGNORECASE)

# ASR 识别成功(海外车 ConversationalEngine 行): RECOGNIZED: Text=Open the window
RE_RECOGNIZED = re.compile(r'RECOGNIZED:\s*Text\s*=\s*(.+)')

# "听懂了但前提条件不满足" → 动作实际未执行, 判 FAIL
CONDITION_FAIL = [
    "no media source", "no media available",
    "connect to bluetooth first", "please connect", "connect your phone",
    "sign in", "log in", "no device connected", "no phone connected",
    "no usb device", "insert a usb", "network is unavailable", "network unavailable",
    "no internet", "no online", "cannot connect", "can't connect",
    # 2026-09-27 补: 海外车"应用未在运行/未安装"的口语变体(没接到就当没执行)
    "currently running", "currently installed", "isn't running",
    # 2026-10-12 补: 同一语义的其它说法（放到"条件不满足"而不是"语音拒绝"，
    # 因为 app 没装/没有下一个音源属于【前置条件】问题，不是车机能力拒绝；
    # 若误放进 REFUSE_PHRASES 会把环境问题标成"真缺陷"，污染提报表）。
    "is not installed", "isn't installed", "no next source", "there is no next",
]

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
}

# vapisend 回读硬闭环映射(高置信度, 已实测): (指令正则, VAPI信号, 期望值集合)
# 大人可在同目录 car_signal_map.json 里追加: [{"match":"正则","signal":"ctrl.xxx","expect":["值"]}]
BUILTIN_VAPI_MAP = [
    (r"舒适模式|comfort mode|drive mode to comfort", "ctrl.drive_mode", {"3"}),
    (r"节能模式|经济模式|\beco\b|economy mode|economic mode|drive mode to economy",
     "ctrl.drive_mode", {"1", "2"}),
    (r"运动模式|sport mode|drive mode to sport", "ctrl.drive_mode", {"4"}),
    (r"雪地模式|snow mode|ice mode|icy mode|drive mode to (snow|ice)", "ctrl.drive_mode", {"10"}),
    (r"个性化模式|individual mode|personalized mode|personal mode|custom mode|"
     r"drive mode to (individual|personal|custom)", "ctrl.drive_mode", {"7"}),
]


# 车控执行器信号前缀白名单: 只有这些前缀的 ctrl 信号变化才算"车控动作证据"。
# 陌生的 ctrl.custom.5xxxxxxx / ctrl.sys.* 遥测(车速/电压/振动/温度)持续跳变, 一律不算。
ACTUATOR_PREFIXES = (
    "ctrl.drive_mode", "ctrl.window", "ctrl.powerwindow", "ctrl.seat", "ctrl.hvac",
    "ctrl.climate", "ctrl.esp", "ctrl.brake",
    "ctrl.ac.compressor", "ctrl.ac.ac_switch", "ctrl.ac.wind", "ctrl.ac.air_out",
    "ctrl.ac.power", "ctrl.ac.left_temp", "ctrl.ac.right_temp", "ctrl.ac.temp",
    # EP33L 海外版实际信号名: ctrl.ac.driver_temperature / ctrl.ac.passenger_temperature
    # 之前白名单漏了这两条, 导致 judge 看不到温度跳变, 走媒体类逻辑错判 PASS
    # (覆盖 ctrl.ac.driver_temp / ctrl.ac.passenger_temp 短前缀即可匹配更长的 ._temperature)
    "ctrl.ac.driver_temp", "ctrl.ac.passenger_temp",
    # 2026-10-21 实车确认: 后排空调域(rear_left_temp 温度 / rear_power_status 开关 /
    # rear_blower_level 风量 / rear_air_mode 出风)均为真实执行器信号, 非遥测噪声
    "ctrl.ac.rear",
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
    """内置映射 + 可选 car_signal_map.json(大人扩展用)。返回 [(regex, signal, set(expect))]。"""
    m = [(re.compile(p), s, set(e)) for p, s, e in BUILTIN_VAPI_MAP]
    extra = os.path.join(APP_DIR, "car_signal_map.json")
    if os.path.exists(extra):
        try:
            for item in json.load(open(extra, encoding="utf-8")):
                m.append((re.compile(item["match"]), item["signal"], set(str(x) for x in item.get("expect", []))))
        except Exception:
            pass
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

# 车窗硬闭环(2026-09-25 新增): 这台 EP33L 车窗信号在 YunOS `logctl` 实时流里,
# 格式 = `on notify: ctrl.window.<分区>, value:{"sigVal":"<0~100 开窗百分比>"}`
# (0=全关/玻璃升到顶, 100=全开/降到底)。定制 adb 需 -host; 车机 YDBD_ydb 会把 adb 命令
# 原样回显进日志, 必须用 `grep -v YDBD_ydb` 排除假信号行。
RE_WIN_NOTIFY = re.compile(r'on notify:\s*(ctrl\.window\.[a-z_]+),\s*value:\s*\{\s*"sigVal"\s*:\s*"?([^",}]*)"?')
WIN_SIGNALS = {
    "driver": "ctrl.window.driver_ctrl",       # 左前(驾驶)
    "passenger": "ctrl.window.passenger_ctrl",  # 右前
    # ⚠️ 后窗信号名【带下划线】(rear_left / rear_right), 与车机注册表
    # /usr/vehichefunctionconfig/res/vf/vapi-signal/ctrl.carbody.json 一致。
    # 写成 rearleft_ctrl / rearright_ctrl 会返回 "signal not support"、日志也抓不到跳变。
    "rearleft": "ctrl.window.rear_left_ctrl",   # 左后
    "rearright": "ctrl.window.rear_right_ctrl",  # 右后
}

# ---------- 空调 / 座椅 硬闭环(2026-09-25 新增) ----------
# 信号名取自车机注册表 /usr/vehichefunctionconfig/res/vf/vapi-signal/ctrl.ac.json / ctrl.seat.json
# 读回(vapisend -get, GET 语义):
#   开关类 0=off / 1=on;  风量 front_blower_level 0~11, 15=Auto;
#   温度 = 摄氏度;  出风模式 driver_air_mode:
#     0FACE 1FACE_FOOT 2FOOT 3FOOT_DEFROST 4DEFROST 5FACE_FOOT_DEFROST 6FACE_DEFROST 7AUTO
#   内循环 loop_mode(GET): 2=AutoRecirculation 0=Recirculation 1=Fresh
#   座椅加热/通风 0=off 1=low 2=mid 3=high
# 注意【写】语义与读不同(fun-config/common/aircondition.json):
#   开关类 -set 关机写 2、开机写 1(不是0!);  座椅加热 -set 1/2/3/4=low/mid/high/off。
HVAC_SIGNALS = {
    "ac_power":         "ctrl.ac.power_status",
    "ac_auto":          "ctrl.ac.auto_mode",
    "ac_compressor":    "ctrl.ac.compressor_switch",
    "ac_eco":           "ctrl.ac.eco_switch",
    "ac_dual":          "ctrl.ac.dual_ctrl_status",
    "ac_blower":        "ctrl.ac.front_blower_level",
    "ac_temp_driver":   "ctrl.ac.driver_temperature",
    "ac_temp_passenger": "ctrl.ac.passenger_temperature",
    # 2026-10-21 实车确认: 后排温度独立信号 ctrl.ac.rear_left_temp
    # (注册表 /usr/vehichefunctionconfig/res/vf/vapi-signal/ctrl.ac.json,
    #  property AC_REAR_LEFT_TEMP; 只有左后温度, 无右后; vapisend -get 实测可读)
    "ac_temp_rear":     "ctrl.ac.rear_left_temp",
    "ac_air_mode":      "ctrl.ac.driver_air_mode",
    "ac_defrost":       "ctrl.ac.front_defrost",
    "ac_rear_defrost":  "ctrl.ac.rear_defrost",
    "ac_loop":          "ctrl.ac.loop_mode",
}
SEAT_SIGNALS = {
    "seat_heat_driver":     "ctrl.seat.driver_heating",
    "seat_heat_passenger":  "ctrl.seat.passenger_heating",
    "seat_vent_driver":     "ctrl.seat.driver_ventilation",
    "seat_vent_passenger":  "ctrl.seat.passenger_ventilation",
    # 2026-10-29 补(车机注册表 ctrl.seat.json + vapisend -get 实测可读):
    # 后排只有【加热】, 注册表里没有 rear ventilation —— 故后排通风指令不做硬闭环。
    # 注: 右后信号名是 right_seat_heating(不是 right_rear_heating), 写错会 not support。
    "seat_heat_rear_left":  "ctrl.seat.left_rear_heating",
    "seat_heat_rear_right": "ctrl.seat.right_seat_heating",
}
# 开关类信号: 开机写1 / 关机写2 (vapisend -set 实测确认)
CAR_CTRL_ON, CAR_CTRL_OFF = "1", "2"

# 空调温度档位边界(2026-09-26 面板+代码常量+实测三方确认):
#   面板 = LO | 16 | 16.5 | … | 27.5 | 28 | HI
#   LO/HI 的哨兵值 = 15.5 / 32.5;  数字档范围 = 16.0 ~ 28.0;  步长 0.5
AC_TEMP_LO, AC_TEMP_HI = 15.5, 32.5        # 可达上下限(LO / HI 的哨兵值)
AC_TEMP_LO_FLOOR, AC_TEMP_HI_CEIL = 16.0, 28.0   # 最低/最高"数字档"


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


def _fstr(x):
    """数值展示: None -> '?', 整数 -> 无小数, 否则 1 位小数(如温度 17.5)。"""
    if x is None:
        return "?"
    try:
        return ("%.1f" % x) if abs(float(x) - round(float(x))) > 0.01 else ("%.0f" % x)
    except Exception:
        return str(x)


def _parse_vapi_pairs(out):
    """解析 vapisend 输出为 [(signal, value)]。
    输出是转义 JSON(PARAM 内为 \\" 形式); 先把 \\" 还原成普通 " 再按出现顺序配对。
    (旧的单条多段正则在多字符数值上会截断, 如 "17.5" 只取到 "1", 故改用此法。)"""
    clean = (out or "").replace('\\"', '"')
    names = re.findall(r'"sigName"\s*:\s*"([^"]+)"', clean)
    vals = re.findall(r'"sigVal"\s*:\s*"([^"]*)"', clean)
    return list(zip(names, vals))


def _exp_str(exp):
    """期望值展示: 数字 -> 原样; 规则元组 -> =n / ≥n / ≤n / +n / -n / 有变化。"""
    if exp is None:
        return ""
    if isinstance(exp, (int, float)):
        return _fstr(exp)
    op = exp[0]
    n = exp[1] if len(exp) > 1 else None
    # 2026-09-28 修(重要): 原来用字典字面量一次性求值所有分支, 其中 "range" 分支无条件
    # 执行 n[0]/n[1]; 当规则不是 range 且 n 为数字时 -> TypeError('int' object is not
    # subscriptable)。该函数只在"未达期望"时被调用 -> 未达期望的行全部崩成 硬判定=ERR,
    # 且软PASS→FAIL 翻转被跳过 -> 结果虚高为 PASS(实测 #1/#6/#113/#115/#118/#121)。
    # 改成惰性判断, 只构造命中分支的字符串。
    if op == "eq":      return "=%s" % _fstr(n)
    if op == "ge":      return "≥%s" % _fstr(n)
    if op == "le":      return "≤%s" % _fstr(n)
    if op == "chg":     return "有变化"
    if op == "d+":      return "+%s" % _fstr(n)
    if op == "d-":      return "-%s" % _fstr(n)
    if op == "dabs":    return "%+g度" % n
    if op == "dstep-":  return "降≥%g" % (n if n is not None else 0.5)
    if op == "dstep+":  return "升≥%g" % (n if n is not None else 0.5)
    if op == "sup":     return "升≥1档"
    if op == "sdn":     return "降≥1档"
    if op == "lvlstep": return "到%s档(阶梯)" % _fstr(n)
    if op == "range":
        try:
            return "%s~%s之间" % (_fstr(n[0]), _fstr(n[1]))
        except Exception:
            return str(exp)
    return str(exp)


# ==================== 问题提报(全自动) ====================
# 压测结束后自动把判定为 FAIL 的用例整理成"可提报的缺陷表单"。
REPORT_SHEET = "问题提报"
REPORT_TEMPLATE = "海外用例_中英对照模板.xlsx"
REPORT_HEADERS = ["序号", "问题描述（现象）", "问题分类", "版本/现场信息（待填）", "操作步骤",
                  "预期结果", "实际结果", "用例序号&指令", "中文", "信号证据",
                  "车机应答（TTS）", "判定详情（原始）"]
REPORT_VER_BLOCK = "M核:\nA核:\nSOC:\n故障时间:\n前置条件:\nVIN:"
REPORT_TS_FMT = "%Y-%m-%d %H:%M:%S"        # 结果里记录"指令发出时刻"的格式
# 预警: 含这些词的应答说明"已在极限值", 这类未变化属预期内(不算缺陷)
# 2026-10-11 补 lowest/highest: 原式只认 "already the (lowest|highest)",
# 但车机实际会说 "already at the lowest" —— 漏掉导致下限类误判 FAIL(实测风量下限)。
_BOUNDARY_RE = re.compile(r"already at the (minimum|maximum|lowest|highest)|already in\b|"
                          r"already the (lowest|highest)|"
                          r"already (?:at|set to) (?:the )?(?:min|max)\b",
                          re.IGNORECASE)


def _fmt_fault_time(t_fire, conv=None):
    """故障时间文案: 「说出指令的时刻」~「车机响应时刻」。

    t_fire: 压测记录的时刻(即语音说出那一刻), 形如 "2026-09-25 18:10:50"。
    conv:   车机响应耗时(秒; 来自硬闭环收敛时间)。有则补上响应时刻。
    读不到时刻时返回 "", 保持原样(留空待填)。"""
    s = (t_fire or "").strip()
    if not s:
        return ""
    try:
        t0 = datetime.strptime(s, REPORT_TS_FMT)
    except Exception:
        return s
    if conv not in (None, ""):
        try:
            sec = float(conv)
            if sec >= 0:
                return "%s ~ %s（车机约 %.1fs 后响应）" % (
                    s, (t0 + timedelta(seconds=sec)).strftime(REPORT_TS_FMT), sec)
        except Exception:
            pass
    return s


def _ver_block(t_fire="", conv=None, fw=None):
    """版本/现场信息块。
    2026-10-12 起(用户要求恢复自动抓取):
      - SOC: 每次自动填(getprop ro.yunos.build.version.release, 与「通用-系统」页开无关);
      - M核/A核: 仅当车机停在「通用-系统」页时经 HMI dump 填得到, 否则留空人工补;
      - 前置条件: 按 2026-09-26 要求保持人工填;
      - 故障时间: 始终自动填。
    fw: pull_car_firmware() 返回值; None/没连车机时版本行为空, 不影响故障时间。"""
    ft = _fmt_fault_time(t_fire, conv)
    fw = fw or {}
    m_core = a_core = ""
    if fw.get("hmi_available"):
        mv = (fw.get("m_core_hmi") or "").strip()
        mver = (fw.get("fw_version") or "").strip()
        if mv or mver:
            m_core = (mv + " " + mver).strip()
        av = (fw.get("a_core_hmi") or "").strip()
        aver = (fw.get("a_core_ver") or "").strip()
        if av or aver:
            a_core = (av + " " + aver).strip()
    soc = (fw.get("soc") or "").strip()
    lines = []
    lines.append("M核：" + m_core)
    lines.append("A核：" + a_core)
    lines.append("SOC:" + soc)
    lines.append("前置条件：")
    lines.append("故障时间：" + ft)
    # 2026-11-05 新增: 实车 VIN 自动填(pull_car_firmware 读 persist.sys.vin; 没连车机时留空)
    lines.append("VIN:" + (fw.get("vin") or "").strip())
    return "\n".join(lines)


def pull_car_firmware(log=None, timeout=15):
    """拉车机版本信息, 集成 Linux 域 + HMI「通用-系统」页两个来源。
    返回 dict, 字段缺失/失败为空串。
    字段:
      - m_core, a_core, soc, soc_branch, yunos_version, linux_kernel, build_id, build_date,
        product_model, mem_total, storage_root, storage_data, vin                  ← 来自 adb getprop/Linux
        (soc = ro.yunos.build.version.release, 即设置页 SOC 行同值; 2026-10-12 修正)
      - hmi_available, im_aios, m_core_hmi, a_core_hmi, a_core_ver, soc_hmi,
        fw_version (M核版本, 实测 S32X500100), storage_used_gb, storage_total_gb ← 来自 HMI dump
    前提: HMI 字段需车机停在「通用-系统」页面才填得到(否则空)。
    单次 ~10-15 秒(含 getprop + uname + meminfo + df + uiautomator dump + pull)。"""
    import subprocess
    out = {
        # Linux 域
        "m_core": "", "a_core": "", "soc": "", "soc_branch": "",
        "yunos_version": "", "linux_kernel": "", "build_id": "",
        "build_date": "", "product_model": "",
        "mem_total": "", "storage_root": "", "storage_data": "",
        "vin": "",
        # HMI「通用-系统」页
        "hmi_available": False,
        "im_aios": "", "m_core_hmi": "", "a_core_hmi": "",
        "soc_hmi": "", "fw_version": "", "a_core_ver": "",
        "storage_used_gb": "", "storage_total_gb": "",
    }
    def logln(s):
        if log: log(s)

    def strip_brackets(v):
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            v = v[1:-1]
        return v

    try:
        # ===== 1) Linux 域: getprop =====
        r = subprocess.run(
            ["adb", "-P", "6037", "shell", "getprop"],
            capture_output=True, text=True, timeout=timeout)
        if r.returncode != 0:
            logln("  [版本] getprop 失败 rc=%s: %s" % (r.returncode, r.stderr.strip()[:120]))
        else:
            props = {}
            for line in r.stdout.splitlines():
                line = line.strip()
                if line.startswith("[") and "]:" in line:
                    k, _, v = line[1:].partition("]:")
                    props[k.strip()] = strip_brackets(v)
            out["product_model"] = props.get("ro.product.model", "")
            a = props.get("ro.yunos.product") or props.get("ro.product.board", "")
            arch = props.get("ro.product.cpu.abilist64") or props.get("ro.yunos.arch", "")
            if a:
                out["a_core"] = "%s (%s)" % (a, arch) if arch else a
            # 2026-10-12 修正: SOC 版本必须取 ro.yunos.build.version.release
            # (即「通用-系统」页 SOC 行显示的值, 如 3.3.0-R-20260928.2321);
            # 原先误取 ro.product.branch(分支名 P12L_..._overseas_Rel_*) 是错的。
            out["soc_branch"] = props.get("ro.product.branch", "")
            out["soc"] = (props.get("ro.yunos.build.version.release")
                          or props.get("ro.yunos.build.fullversion")
                          or props.get("ro.yunos.version", ""))
            out["yunos_version"] = (props.get("ro.yunos.build.fullversion")
                                    or props.get("ro.yunos.version", ""))
            out["build_id"] = props.get("ro.yunos.build.id", "")
            out["build_date"] = props.get("ro.yunos.build.date", "")
            # 2026-11-05 新增: 实车 VIN(系统属性, 与车机设置页/车身无关, 连车即得)
            out["vin"] = (props.get("persist.sys.vin", "")
                          or props.get("ro.yunos.vin", "")).strip()

        # ===== 2) Linux 域: uname -a =====
        r2 = subprocess.run(
            ["adb", "-P", "6037", "shell", "uname", "-a"],
            capture_output=True, text=True, timeout=timeout)
        if r2.returncode == 0:
            out["linux_kernel"] = r2.stdout.strip()

        # ===== 3) Linux 域: /proc/meminfo 总内存 =====
        r3 = subprocess.run(
            ["adb", "-P", "6037", "shell", "head", "-1", "/proc/meminfo"],
            capture_output=True, text=True, timeout=timeout)
        if r3.returncode == 0:
            parts = r3.stdout.strip().split()
            if len(parts) >= 3 and parts[0] == "MemTotal:":
                kb = int(parts[1])
                out["mem_total"] = "%.1f GB (%d KB)" % (kb / 1024 / 1024, kb)

        # ===== 4) Linux 域: df -Ph 分区储存 =====
        for target_path, key in [("/", "storage_root"), ("/mnt/data", "storage_data")]:
            r4 = subprocess.run(
                ["adb", "-P", "6037", "shell", "df", "-Ph", target_path],
                capture_output=True, text=True, timeout=timeout)
            if r4.returncode == 0:
                lines = [ln for ln in r4.stdout.splitlines() if ln.strip()]
                if len(lines) >= 2:
                    parts = lines[1].split()
                    if len(parts) >= 6 and parts[-1] == target_path:
                        out[key] = "%s 总/%s 可用" % (parts[1], parts[3])

        # ===== 5) HMI「通用-系统」页: uiautomator dump =====
        # 强制 cd 到本地工作目录避免 git bash + Windows adb pull 路径错位
        import os, re
        local_dump = "ui_hmi.xml"
        try:
            # 先尝试删除本地旧文件
            if os.path.exists(local_dump):
                try:
                    os.remove(local_dump)
                except Exception:
                    pass
            subprocess.run(
                ["adb", "-P", "6037", "shell", "uiautomator", "dump", "/data/local/tmp/ui_hmi.xml"],
                capture_output=True, timeout=timeout)
            r5 = subprocess.run(
                ["adb", "-P", "6037", "pull", "/data/local/tmp/ui_hmi.xml", local_dump],
                capture_output=True, text=True, timeout=timeout, cwd=APP_DIR)
            if r5.returncode != 0 or not os.path.exists(local_dump):
                logln("  [版本] HMI dump pull 失败(rc=%s, exists=%s)"
                      % (r5.returncode, os.path.exists(local_dump)))
            else:
                # 解析 text 节点
                TEXT = re.compile(r'text="([^"]+)"')
                texts = []
                for line in open(local_dump, encoding="utf-8", errors="replace"):
                    m = TEXT.search(line)
                    if m:
                        t = m.group(1).strip()
                        if t and not t.startswith("mtrl") and "String." not in t:
                            texts.append(t)
                # 检测「通用-系统」页特征: IM AIOS + S32G M核 同时出现
                if "IM AIOS" in texts and "S32G M核" in texts:
                    out["hmi_available"] = True
                    out["im_aios"] = "IM AIOS"
                    try:
                        i_m = texts.index("S32G M核")
                        out["m_core_hmi"] = "S32G"
                        # 紧跟的下一行就是版本号 (S32X410400)
                        out["fw_version"] = texts[i_m + 1] if i_m + 1 < len(texts) else ""
                    except (ValueError, IndexError):
                        pass
                    try:
                        i_a = texts.index("S32G A核")
                        out["a_core_hmi"] = "S32G"
                        # 紧跟的下一行就是版本号(与 M核同构, 实测同为 S32X500100)
                        if i_a + 1 < len(texts):
                            out["a_core_ver"] = texts[i_a + 1]
                    except ValueError:
                        pass
                    try:
                        i_s = texts.index("SOC")
                        if i_s + 1 < len(texts):
                            out["soc_hmi"] = texts[i_s + 1]
                    except ValueError:
                        pass
                    # 储存空间: "已使用11.57GB / 27.84GB"
                    for t in texts:
                        m = re.match(r"已使用([\d.]+)GB\s*/\s*([\d.]+)GB", t)
                        if m:
                            out["storage_used_gb"] = m.group(1)
                            out["storage_total_gb"] = m.group(2)
                            break
                    logln("  [版本] HMI 「通用-系统」页已抓取: IM AIOS=%s / M核=%s / SOC=%s"
                          % (out["im_aios"], out["m_core_hmi"] or "?", out["soc_hmi"] or "?"))
                else:
                    logln("  [版本] HMI 当前不在「通用-系统」页(检测到 %s 条文本), 跳过 HMI 字段"
                          % len(texts))
                # 清理临时文件
                try:
                    os.remove(local_dump)
                except Exception:
                    pass
        except subprocess.TimeoutExpired:
            logln("  [版本] HMI dump 超时")
        except Exception as _e:
            logln("  [版本] HMI dump 异常: %s" % str(_e)[:120])

    except subprocess.TimeoutExpired:
        logln("  [版本] adb 超时(>%ds), 跳过" % timeout)
    except Exception as e:
        logln("  [版本] 拉取异常: %s" % str(e)[:120])
    return out


def _fault_time_of(row):
    """从结果行取"指令发出时刻"(第 11 列; 兼容旧版无时间戳的结果 -> 空)。"""
    try:
        return str(row[10]).strip() if len(row) > 10 else ""
    except Exception:
        return ""



def _tts_short(t, keep=3):
    """TTS 原始串 -> 只留指令回复(去掉唤醒语与 Tts文本/): 重复形态)。"""
    parts = [p.strip() for p in re.split(r"\s*/\s*", t or "") if p.strip()]
    out, seen = [], set()
    for p in parts:
        p = re.sub(r"^\(\+\d+更早\)\s*", "", p)
        p = re.sub(r"^\)?\s*:?\s*(Tts文本:)?\s*", "", p).strip()
        if not p or p.lower() in ("how can i assist you today?",):
            continue
        if p not in seen:
            seen.add(p); out.append(p)
    return " | ".join(out[:keep])


def _parse_hard_fail(detail):
    """从判定详情解析 [硬闭环 FAIL] sig:前→后(未达期望X)。返回 dict 列表。"""
    out = []
    for m in re.finditer(r"([a-zA-Z_]+):([\d.]+|\?)→([\d.]+|\?)(?:\(未达期望([^)]*)\))?", detail or ""):
        out.append({"sig": m.group(1), "before": m.group(2), "after": m.group(3),
                    "exp": (m.group(4) or "").strip()})
    return out


# ==================== 提报表"说人话"层 ====================
# 信号名 -> 人话(提报表里不出现 driver_temperature 这种内部名字)
SIG_CN = {
    "driver_temperature": "主驾温度", "passenger_temperature": "副驾温度",
    "rear_left_temp": "后排左温度",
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
}
_SWITCH_SIGS = {"power_status", "rear_power_status", "auto_mode", "compressor_switch",
                "eco_switch", "dual_ctrl_status", "front_defrost", "rear_defrost"}
_SEAT_LVL = {0: "关闭", 1: "低档", 2: "中档", 3: "高档"}
_AIRMODE_CN = {0: "吹面", 1: "吹面+吹脚", 2: "吹脚", 3: "吹脚+除霜", 4: "除霜",
               5: "吹面+吹脚+除霜", 6: "吹面+除霜", 7: "自动"}
_LOOP_CN = {"2": "自动内循环", "0": "内循环", "1": "外循环"}


def _sig_cn(sig):
    return SIG_CN.get(sig, sig)


def _num_cn(v):
    """数值去掉多余的 .0: 19.0 -> 19, 17.5 -> 17.5"""
    try:
        return "%g" % float(v)
    except Exception:
        return str(v)


def _val_cn(sig, v):
    """信号值 -> 带单位的人话: 17.5 -> 17.5℃  /  1 -> 开启  /  100 -> 100%"""
    s = str(v)
    if "temp" in sig:   # 覆盖 ..._temperature 与 rear_left_temp
        return _num_cn(v) + "℃"
    if "window" in sig or sig.endswith("_ctrl"):
        return _num_cn(v) + "%"
    if "heating" in sig or "ventilation" in sig:
        try:
            return _SEAT_LVL.get(int(float(v)), _num_cn(v))
        except Exception:
            return _num_cn(v)
    if sig in _SWITCH_SIGS:
        return {"0": "关闭", "1": "开启", "2": "关闭"}.get(s, _num_cn(v))
    if "blower" in sig:
        return _num_cn(v) + " 档"
    if "air_mode" in sig:
        try:
            return _AIRMODE_CN.get(int(float(v)), _num_cn(v))
        except Exception:
            return _num_cn(v)
    if sig == "loop_mode":
        return _LOOP_CN.get(s, _num_cn(v))
    return _num_cn(v)


def _scene_cn(sig):
    """按信号给问题描述加场景前缀。"""
    if "temp" in sig:   # 覆盖 ..._temperature 与 rear_left_temp(2026-10-21 实车新增)
        return "【语音-空调温度】"
    if "window" in sig or sig.endswith("_ctrl"):
        return "【语音-车窗】"
    if "heating" in sig or "ventilation" in sig:
        return "【语音-座椅】"
    if sig.startswith("ac") or sig.startswith("hvac") or "blower" in sig or "defrost" in sig:
        return "【语音-空调】"
    return "【语音】"


def _scene_by_cmd(cmd):
    """没拿到信号时(如无应答), 按指令内容猜场景。"""
    c = (cmd or "").lower()
    if re.search(r"window|车窗", c):
        return "【语音-车窗】"
    if re.search(r"seat|heating|ventilat|座椅|通风|加热|按摩", c):
        return "【语音-座椅】"
    if re.search(r"temperature|temp\b|degree|温度|度|℃|ac\b|a/c|air ?condition|climate|"
                 r"fan|blower|风量|风扇|除霜|除雾|吹|冷|热", c):
        return "【语音-空调】"
    if re.search(r"sunroof|天窗|mirror|后视镜|door\b|车门|后备箱|trunk", c):
        return "【语音-车身】"
    return "【语音】"


def _unit_cn(sig):
    """该信号的自然单位(用于『应降低 1℃ / 1 档』这类措辞)。"""
    if "temp" in sig:
        return "℃"
    if "heating" in sig or "ventilation" in sig or "blower" in sig:
        return " 档"
    if "window" in sig or sig.endswith("_ctrl"):
        return "%"
    return ""


def _expect_cn(sig, before, exp_str):
    """把期望展示串(_exp_str 的输出)翻成自然语言的『预期结果』。"""
    name = _sig_cn(sig)
    b = _fnum(before)
    e = (exp_str or "").strip()
    m = re.fullmatch(r"([+-])([\d.]+)度", e)
    if m and b is not None:
        d = float(m.group(2)) * (1 if m.group(1) == "+" else -1)
        return "%s应从 %s 变到 %s℃（%s %s℃）" % (
            name, _val_cn(sig, before), _num_cn(b + d),
            "升高" if d > 0 else "降低", _num_cn(abs(d)))
    m = re.fullmatch(r"=\s*([\d.]+)", e)
    if m:
        return "%s应变为 %s" % (name, _val_cn(sig, m.group(1)))
    m = re.fullmatch(r"[\d.]+", e)
    if m:
        return "%s应变为 %s" % (name, _val_cn(sig, e))
    m = re.fullmatch(r"(≥|≤)\s*([\d.]+)", e)
    if m:
        return "%s应%s %s" % (name, "不小于" if m.group(1) == "≥" else "不大于",
                             _val_cn(sig, m.group(2)))
    m = re.fullmatch(r"([升降])≥([\d.]+)档", e)
    if m:
        return "%s应至少%s %s 档" % (name, "升高" if m.group(1) == "升" else "降低", m.group(2))
    m = re.fullmatch(r"到([\d.]+)档\(阶梯\)", e)
    if m:
        return "%s应调到 %s 档（阶梯式：从关闭起每说一次升一档）" % (name, m.group(1))
    m = re.fullmatch(r"([升降])≥([\d.]+)", e)
    if m:
        return "%s应至少%s %s%s" % (name, "升高" if m.group(1) == "升" else "降低",
                                   m.group(2), _unit_cn(sig))
    m = re.fullmatch(r"([+-])([\d.]+)", e)
    if m:
        return "%s应%s %s%s" % (name, "升高" if m.group(1) == "+" else "降低",
                               m.group(2), _unit_cn(sig))
    if e == "有变化":
        return "%s应发生变化" % name
    return ("%s应满足期望 %s" % (name, e)) if e else ("%s应正确动作" % name)



def _classify_fail(detail, tts):
    """给 FAIL 归因, 便于区分真缺陷与判定口径/误判。

    2026-12-10 修正: "条件不满足"原先一刀切成"疑似误判（上一条应答残留）", 但本文件
    CONDITION_FAIL 词表(约 678-690 行)明确定义它就是"听懂了但前置条件不满足(无媒体源/
    未连蓝牙/未登录/无网络)→ 动作实际未执行", 属环境问题; 误标成"误判/待人工确认"会把
    真实失败淡化。现按硬闭环信号证据细分:
      - 有"硬闭环 PASS"(信号确已到位) + 条件不满足话术 → 真执行了, 话术残留 → 疑似误判
      - 有"硬闭环 FAIL"且信号没动 + 条件不满足话术 → 前置条件未满足致未执行 → 环境问题
      - 纯条件不满足(无硬闭环证据) → 环境问题(前置条件未满足)
    顺序: 语义错路由 > 条件不满足 > 边界 > 硬闭环 > 语音拒绝 > 对话取消 > 车控报错。
    """
    d = detail or ""
    if "语义错路由" in d:
        return "真缺陷（语义错路由）"
    if "条件不满足" in d:
        # 信号确已到位(硬闭环 PASS)才是"话术残留的疑似误判"; 否则是前置条件缺失的环境问题
        if "硬闭环 PASS" in d:
            return "疑似误判（上一条应答残留）"
        return "环境问题（前置条件未满足）"
    if _BOUNDARY_RE.search(tts or ""):
        return "判定口径（已在边界值）"
    if "软PASS但硬闭环未达" in d or "硬闭环 FAIL" in d or "硬闭环未达" in d:
        # 区分两种: 信号动了但没到目标值(未达精确目标) vs 完全没动
        hs = _parse_hard_fail(d)
        if hs and any(h["before"] != h["after"] for h in hs):
            return "真缺陷（未达目标值）"
        return "真缺陷（信号未变化）"
    if "语音拒绝" in d:
        return "真缺陷（语音拒绝）"
    if "对话被取消" in d:
        return "真缺陷（对话取消）"
    if "车控报错" in d:
        return "真缺陷（车控报错）"
    return "待确认"


# 纳入「问题提报」的结果状态: FAIL(判定失败) + NO_RESP(车机无应答/仅唤醒)。
# PASS=正常、ERR=测试链路问题(注入/朗读失败) -> 都不提报。
ISSUE_STATUSES = ("FAIL", "NO_RESP")


def _is_issue_row(row):
    """该结果行是否要进"问题提报"。"""
    return str(row[2] if len(row) > 2 else "").strip().upper() in ISSUE_STATUSES


def _classify_issue(status, detail, tts):
    """给要提报的结果归因。无应答单独成类, 其余走 FAIL 的归因规则。"""
    if str(status).strip().upper() == "NO_RESP":
        if "仅唤醒应答" in (detail or ""):
            return "真缺陷（仅唤醒应答，未回复指令）"
        return "真缺陷（无应答）"
    return _classify_fail(detail, tts)


def build_fail_report_rows(results, fw=None):
    """results(压测结果行) -> 提报表的行列表。收 FAIL + NO_RESP(无应答); PASS/ERR 不收。
    fw: 字典(由 pull_car_firmware 拉取), 传给 _ver_block 自动填入 D 列版本/现场信息。
    None 时只填故障时间, M核/A核/SOC 等留空。
    返回 (rows, keys): keys 与 rows 一一对应, 供 _merge_report_rows 做同类归并
    (key = 问题大类 + 信号或指令 + 调整方向 + 终值)。"""
    rows, keys = [], []
    for r in results:
        if not _is_issue_row(r):
            continue
        status = str(r[2] if len(r) > 2 else "").strip().upper()
        seq = r[0] if len(r) > 0 else ""
        cmd = r[1] if len(r) > 1 else ""
        detail = r[3] if len(r) > 3 else ""
        tts = r[4] if len(r) > 4 else ""
        hard = r[5] if len(r) > 5 else ""
        before = r[6] if len(r) > 6 else ""
        after = r[7] if len(r) > 7 else ""
        zh = (r[9] if len(r) > 9 else "") or cmd
        conv = r[8] if len(r) > 8 else ""
        t_fire = _fault_time_of(r)              # 第11列: 指令发出时刻(说出语音那一刻)
        tts_s = _tts_short(tts)
        kind = _classify_issue(status, detail, tts)
        hs = _parse_hard_fail(detail)

        scn_cmd = _scene_by_cmd(cmd)
        h0 = hs[0] if hs else None
        sig = h0["sig"] if h0 else ""
        name = _sig_cn(sig) if sig else ""
        scn = _scene_cn(sig) if sig else scn_cmd

        if kind.startswith("真缺陷（语义错路由"):
            desc = "%s“%s”被错误路由到无关功能：车机回的是地图类话术，和指令本身无关" % (scn_cmd, zh)
            expect = "车机应执行“%s”对应功能，并给出与指令语义相关的应答" % zh
            actual = "车机应答为无关功能话术：%s" % (tts_s or "(见判定详情)")
        elif kind.startswith("疑似误判"):
            desc = "%s“%s”其实已经执行了，却因应答里混进上一条的残留提示被判失败（疑似误判）" % (scn_cmd, zh)
            expect = "车机执行指令并给出对应应答，不应受上一条残留应答影响"
            actual = "指令实际已执行（硬判定 %s），但应答中混入上一条的残留提示，被判为“条件不满足”" % (
                hard or after or before or "-")
        elif kind.startswith("环境问题"):
            # 2026-12-10 新增: 前置条件缺失(无媒体源/未连蓝牙/未登录)致指令未执行。
            # 与 CONDITION_FAIL 词表定义一致, 不再笼统标"误判/待人工确认"淡化真实失败。
            cond_hint = "前置条件未满足"
            if "蓝牙" in tts or "bluetooth" in (tts or "").lower():
                cond_hint = "未连接蓝牙"
            elif "媒体" in tts or "media" in (tts or "").lower():
                cond_hint = "无可用媒体源"
            elif "登录" in tts or "sign in" in (tts or "").lower():
                cond_hint = "未登录"
            desc = "%s“%s”未执行：车机提示%s（环境问题，需补齐前置条件后复测）" % (scn_cmd, zh, cond_hint)
            expect = "在补齐前置条件（连接蓝牙 / 准备媒体源 / 登录账号）后，车机应执行“%s”" % zh
            actual = "车机应答：「%s」；该条因前置条件缺失未执行，属环境类问题（硬判定 %s）" % (
                tts_s or "(无)", hard or "-")
        elif kind.startswith("判定口径（已在边界"):
            desc = "%s“%s”没有生效：%s已经在极限值 %s，无法继续调整（属预期内的边界行为，非车机缺陷）" % (
                scn, zh, name, _val_cn(sig, h0["after"] if h0 else after))
            expect = "%s；若已在极限值，保持不动即属正常" % (
                _expect_cn(sig, h0["before"], h0["exp"]) if h0 else "按指令调整")
            actual = "%s保持 %s 未变化；车机应答：%s" % (
                name, _val_cn(sig, h0["after"] if h0 else after), tts_s or "(无)")
        elif kind.startswith("真缺陷（仅唤醒应答"):
            desc = "%s“%s”说出后，车机只回了唤醒语，既没回复也没执行该指令" % (scn_cmd, zh)
            expect = "车机应答并执行“%s”（至少回复与指令相关的内容）" % zh
            actual = "车机只回了唤醒应答，未见指令回复；应答：%s" % (tts_s or "(无)")
        elif kind.startswith("真缺陷（无应答"):
            desc = "%s“%s”说出后，车机没有任何应答（既没回复也没执行）" % (scn_cmd, zh)
            expect = "车机应答并执行“%s”（至少给出语音反馈）" % zh
            actual = "全程没有车机应答（TTS 为空）"
        elif kind.startswith("真缺陷（未达目标值"):
            b, a = _fnum(h0["before"]), _fnum(h0["after"])
            tgt = None
            m = re.fullmatch(r"([+-])([\d.]+)度", h0["exp"])
            if m and b is not None:
                tgt = b + float(m.group(2)) * (1 if m.group(1) == "+" else -1)
            if len(hs) > 1:
                miss = [h for h in hs if h["before"] == h["after"]] or hs
                desc = "%s说“%s”后，%s没有到位" % (
                    scn, zh, "、".join(_sig_cn(h["sig"]) for h in miss))
                if len(miss) == 1:
                    desc += "（仍为 %s）" % _val_cn(miss[0]["sig"], miss[0]["after"])
                expect = "；".join(_expect_cn(h["sig"], h["before"], h["exp"]) for h in hs)
                actual = "；".join("%s 实际为 %s" % (_sig_cn(h["sig"]), _val_cn(h["sig"], h["after"]))
                                  for h in hs) + "；车机应答：%s" % (tts_s or "(无)")
            else:
                desc = "%s%s没达到目标值：说“%s”后，从 %s 只变到 %s" % (
                    scn, name, zh, _val_cn(sig, h0["before"]), _val_cn(sig, h0["after"]))
                if tgt is not None:
                    desc += "（目标 %s℃）" % _num_cn(tgt)
                expect = _expect_cn(sig, h0["before"], h0["exp"])
                if tgt is not None and a is not None:
                    actual = "%s实际为 %s，比目标 %s 差 %s；车机应答：%s" % (
                        name, _val_cn(sig, h0["after"]), _num_cn(tgt) + "℃",
                        _num_cn(abs(a - tgt)) + "℃", tts_s or "(无)")
                else:
                    actual = "%s实际为 %s，有变化但没有达到目标；车机应答：%s" % (
                        name, _val_cn(sig, h0["after"]), tts_s or "(无)")
        elif hs:
            desc = "%s%s没有任何变化：说“%s”后，始终为 %s" % (
                scn, name, zh, _val_cn(sig, h0["after"] or h0["before"]))
            expect = _expect_cn(sig, h0["before"], h0["exp"])
            actual = "%s始终保持 %s，未发生任何变化；车机应答：%s" % (
                name, _val_cn(sig, h0["after"]), tts_s or "(无)")
        elif kind.startswith("真缺陷（语音拒绝"):
            desc = "%s“%s”被车机明确拒绝执行：车机话术表明该指令暂不支持 / 能力尚未上线" % (scn_cmd, zh)
            expect = "车机应正确执行“%s”，或清晰说明不支持的原因（而非用含糊话术搪塞）" % zh
            actual = "车机未执行该指令，应答话术为「%s」（疑似指令暂不支持 / 能力未上线）" % (tts_s or "(无)")
        elif kind.startswith("真缺陷（对话取消"):
            desc = "%s“%s”触发车机主动取消对话，未执行也未给出有效应答" % (scn_cmd, zh)
            expect = "车机应答并执行“%s”，或明确告知不支持" % zh
            actual = "车机响应中触发对话取消（疑似指令未匹配 / 等待超时）；应答：「%s」" % (tts_s or "(无)")
        elif kind.startswith("真缺陷（车控报错"):
            desc = "%s“%s”车控指令下发后车端报错，动作实际未执行" % (scn_cmd, zh)
            expect = "车控指令被车机接收并执行，对应执行器信号跳变到期望值"
            actual = "车控下发后车端报错，未真正执行；车机应答：「%s」" % (tts_s or "(无)")
        elif kind.startswith("待确认"):
            # 2026-11-07: 旧写法"信号证据与应答语义对不上"太含糊, 开发看不出发生了什么。
            # 标题式: 先说实际现象(无应答/应答内容), 再标待确认。
            desc = ("%s说“%s”后车机应答「%s」，与信号证据不一致，动作是否执行需人工复核"
                    "（待人工确认）" % (scn_cmd, zh, tts_s or "无应答"))
            expect = "车机应答并执行“%s”，结果与指令语义一致" % zh
            actual = "车机应答内容：「%s」；动作是否实际执行需结合信号证据人工核对" % (tts_s or "(无)")
        else:
            desc = "%s“%s”的执行结果与预期不符" % (scn_cmd, zh)
            expect = "车机应正确执行指令，且应答与指令语义一致"
            actual = "车机未按预期执行；应答：「%s」" % (tts_s or (detail or "")[:120])

        step = ("1. 唤醒车机（Hello IM）\n"
                "2. 说出指令：“%s”（%s）\n"
                "3. 车机执行后读取车控信号（vapisend -get / logctl）" % (cmd, zh))
        if t_fire:
            step += "\n[发生时刻] " + _fmt_fault_time(t_fire, conv)
        if hs:
            ev = "；".join("%s 前 %s → 后 %s" % (_sig_cn(h["sig"]), _val_cn(h["sig"], h["before"]),
                                               _val_cn(h["sig"], h["after"])) for h in hs)
        elif before or after:
            ev = "前 %s；后 %s" % (before or "-", after or "-")
        else:
            ev = "（本条未做车控硬闭环回读）"
        rows.append([len(rows) + 1, desc, kind, _ver_block(t_fire, conv, fw), step, expect, actual,
                     "#%s %s（%s）" % (seq, cmd, status), zh,
                     "硬判定 %s ｜ %s" % (hard or "-", ev),
                     tts_s, detail])
        keys.append((kind.split("（")[0], sig or cmd,
                     (h0["exp"][:1] if h0 and re.match(r"^[+-]", str(h0["exp"])) else ""),
                     str(h0["after"] if h0 else after)))
    return rows, keys


# ==================== 提报"人话"润色层(2026-11-07, B档) ====================
# 分层不变: 规则引擎(build_fail_report_rows)仍是唯一"事实来源";
# LLM 只重写文字(现象/预期/实际三列)+ 写本轮综述, 数值/证据/版本列永不触碰。
# 兜底链(任何一环失败都回退, 提报永远能生成):
#   未配 Key / config 关闭 -> 直接跳过用原文;
#   断网 / 超时 / JSON 解析失败 / 条数不符 -> 整体回退(自动重试一次);
#   单条数值保全校验不过 -> 仅该条回退原文, 其余照用。

_POLISH_SYS = (
    "你是资深车载语音测试工程师，负责把自动生成的缺陷提报改写成专业、像人写的中文报告。"
    "对每条输入，只重写“现象”这一列（预期/实际由系统生成，你不要管）。"
    "“现象”是这条缺陷的【标题】，不是叙述段：一行以内（不超过 40 字），"
    "必须让开发一眼看懂——什么功能域、做了什么操作、出了什么问题。"
    "推荐格式：【功能域】说“指令”后，<具体异常结论>（标签内部不加空格，如【语音-空调】）。"
    "好的例子：【语音-空调】说“开启空调”后空调信号仍为关闭；"
    "【语音-车窗】说“打开车窗”后车机无应答且车窗未动作。"
    "坏例子（禁止）：执行后信号证据与应答语义对不上，执行结果待人工二次确认。"
    "禁止叙述流水账，禁止用“待人工二次确认”“对不上”这类含糊话当主要信息；"
    "若问题分类为待确认，先把实际现象写进标题，末尾加“（待人工确认）”。"
    "硬性约束：1) 不得新增输入中没有的事实，结论方向必须与“问题分类”一致；"
    "2) 标题中引用的数字/信号状态必须与输入一致，不得改数。"
    "另外为整轮写一段“综述”：3~5 句，概括共测多少条、提报多少条、问题集中在哪些功能域、"
    "建议优先处理哪些。综述必须严格按输入的“问题分类”归纳：区分“真缺陷”（车机未正确执行，需开发修复）、"
    "“环境问题”（前置条件如未连蓝牙/无媒体源导致未执行，需补齐条件后复测）、“疑似误判”（信号已到位仅话术残留），"
    "不得把所有问题笼统归为“应答残留误判”，不得建议“优先排查 TTS 响应逻辑”。"
    "输出严格 JSON：{\"summary\": \"...\", \"titles\": [\"标题1\", \"标题2\", ...]}，"
    "titles 条数与顺序必须与输入一一对应，不要输出任何其他内容。"
)


def _merge_report_rows(rows, keys):
    """同类问题归并: key=(问题大类, 信号或指令, 方向, 终值)。每组留首行为代表,
    现象注明“同类问题共 N 条”并列出用例序号(最多列 5 个, 其余用“等”)。序号重排。"""
    groups, order = {}, []
    for r, k in zip(rows, keys):
        if k in groups:
            groups[k].append(r)
        else:
            groups[k] = [r]
            order.append(k)
    out = []
    for k in order:
        g = groups[k]
        rep = list(g[0])
        if len(g) > 1:
            seqs = [str(x[7]).split(" ")[0].lstrip("#") for x in g]
            shown = "、".join("#" + s for s in seqs[:5]) + ("等" if len(seqs) > 5 else "")
            rep[1] = "%s（同类问题共 %d 条：用例 %s）" % (rep[1], len(g), shown)
            rep[7] = "；".join(x[7] for x in g)
        out.append(rep)
    for i, r in enumerate(out, 1):
        r[0] = i
    return out


def _nums_of(s):
    return re.findall(r"\d+(?:\.\d+)?", s or "")


def _polish_trio_ok(old_d, old_e, old_a, new_d, new_e, new_a):
    """单条数值保全校验: 原三列里的数字必须全部出现在润色后的文字里; 且非空、含中文、长度合理。"""
    joined = " ".join((new_d, new_e, new_a))
    if not _has_cjk(joined) or len(joined) < 20:
        return False
    missing = [n for n in set(_nums_of(" ".join((old_d, old_e, old_a)))) if n not in joined]
    return not missing


def _polish_title_ok(old_desc, new_title):
    """标题润色校验(2026-11-07 只润色"现象"列): 含中文、长度合理、标题里的数字必须来自原文。
    预期/实际两列不再交给模型, 数值保全由"这两列保持规则原文"天然保证。"""
    t = (new_title or "").strip()
    if not _has_cjk(t) or len(t) < 8 or len(t) > 70:
        return False
    old_nums = set(_nums_of(old_desc))
    return all(n in old_nums for n in _nums_of(t))


def _tidy_polish_text(t):
    """模型排版洁癖清理: 【语音 - 空调】->【语音-空调】, 中文间的多余空格去掉。"""
    t = re.sub(r"【\s*([^】]*?)\s*】", lambda m: "【" + m.group(1).replace(" ", "") + "】", str(t))
    t = re.sub(r"(?<=[\u4e00-\u9fff【】“”，。：；、])\s+(?=[\u4e00-\u9fff【】“”，。：；、])", "", t)
    return t.strip()


def _llm_polish_chunk(items, base, key, model, want_summary=False, timeout=60, round_note=""):
    """润色一小批(≤N 条)。成功返回 (summary或None, [trio|None,...]); 失败返回 (None, None)。"""
    user = ("待润色提报共 %d 条（JSON 数组，字段：现象/问题分类/信号证据/车机应答TTS）。%s\n%s"
            % (len(items),
               ("请同时为整轮写一段综述(summary，3~5 句)。注意：" + round_note + " 综述必须基于整轮信息，"
                "不要只描述你看到的这一批。") if want_summary else "本轮综述由其他批次负责，summary 填空字符串。",
               json.dumps(items, ensure_ascii=False)))
    data = _http_post_json(base.rstrip("/") + "/chat/completions", {
        "model": model, "temperature": 0.3,
        "messages": [{"role": "system", "content": _POLISH_SYS},
                     {"role": "user", "content": user}],
    }, {"Authorization": "Bearer " + key}, timeout)
    content = data["choices"][0]["message"]["content"]
    obj = json.loads(re.search(r"\{.*\}", content, re.S).group(0))
    titles = obj.get("titles")
    summary = str(obj.get("summary") or "").strip()
    if not isinstance(titles, list) or len(titles) != len(items):
        raise ValueError("JSON 条数不符")
    if want_summary and not summary:
        raise ValueError("缺综述")
    return summary, [str(t).strip() if t else None for t in titles]


def _llm_polish_report(rows, n_total, n_fail, n_nr, cfg, log=None):
    """LLM 润色 + 综述(复用翻译配置的 openai 兼容接口)。
    2026-11-07 改分块并发: 全部打包一次调用时, 20 条实测撑爆 60s 超时整批回退;
    改为每批 5 条(config report_polish_batch 可调)、最多 4 批并发, 单批超时只回退该批。
    返回 (summary, trios): summary 为 None 时调用方用规则综述; trios 与 rows 一一对应,
    每项 [现象,预期,实际] 或 None(None=该条保留原文)。"""
    def _log(s):
        if log:
            try:
                log(s)
            except Exception:
                pass

    base = (cfg.get("translate_base_url") or "").strip()
    key = (cfg.get("translate_api_key") or "").strip()
    model = (cfg.get("translate_model") or "").strip()
    if not (base and key and model):
        return None, None
    try:
        chunk_size = max(1, int(cfg.get("report_polish_batch") or 2))
    except Exception:
        chunk_size = 2
    # 2026-11-07 实测: dashscope 晚高峰单条就要 50s、5 条 74s, 60s 超时必炸。
    # 默认放宽到 150s, config report_polish_timeout 可调。
    try:
        polish_timeout = max(30, int(cfg.get("report_polish_timeout") or 150))
    except Exception:
        polish_timeout = 150
    # 并发路数: 服务端单次延迟 50s 上下, 提速靠多路并发, config report_polish_workers 可调。
    try:
        polish_workers = max(2, int(cfg.get("report_polish_workers") or 8))
    except Exception:
        polish_workers = 8

    items = [{"现象": r[1], "问题分类": r[2],
              "信号证据": r[9], "车机应答TTS": r[10]} for r in rows]
    chunks = [(si, items[si:si + chunk_size]) for si in range(0, len(items), chunk_size)]
    _log("[提报] 标题润色: %d 条分 %d 批(每批≤%d 条)并发调用模型 %s…" % (
        len(rows), len(chunks), chunk_size, model))

    trios = [None] * len(rows)
    summary = None
    from concurrent.futures import ThreadPoolExecutor

    def _run_chunk(job):
        si, chunk = job
        note = ("整轮共执行 %d 条指令、提报 %d 条（FAIL %d / 无应答 %d），你看到的只是第 %d/%d 批。"
                % (n_total, len(rows), n_fail, n_nr, si // chunk_size + 1, len(chunks)))
        for attempt in (1, 2):
            try:
                s, ts = _llm_polish_chunk(chunk, base, key, model, want_summary=(si == 0),
                                          timeout=polish_timeout, round_note=note)
                if s and summary is None:      # 综述取第一份成功的
                    return si, _tidy_polish_text(s), ts
                return si, None, ts
            except Exception as e:
                if attempt == 2:
                    _log("[提报] 第 %d/%d 批(第 %d-%d 条)两次尝试均失败(%s)，该批回退原文" % (
                        si // chunk_size + 1, len(chunks), si + 1, si + len(chunk),
                        type(e).__name__))
                time.sleep(1.0)
        return si, None, None

    try:
        with ThreadPoolExecutor(max_workers=min(polish_workers, len(chunks))) as pool:
            for si, s, ts in pool.map(_run_chunk, chunks):
                if s and summary is None:
                    summary = s
                for j, t in enumerate(ts or []):
                    trios[si + j] = _tidy_polish_text(t) if t else None
    except Exception as e:
        _log("[提报] 润色并发调度异常(%s)，整体回退" % type(e).__name__)
        return None, None
    if summary is None:
        _log("[提报] 模型综述未取得，使用规则综述")
    return summary, trios


def _rule_summary(rows, n_total, n_fail, n_nr):
    """兜底综述(纯规则, 离线可用): 条数 + 功能域分布 + 建议优先级。"""
    import collections as _c
    scenes = _c.Counter()
    merged = 0
    for r in rows:
        m = re.search(r"【([^】]+)】", str(r[1]))
        scenes[m.group(1) if m else "其他"] += 1
        if "同类问题共" in str(r[1]):
            merged += 1
    top = "、".join("%s %d 条" % (k, v) for k, v in scenes.most_common(3))
    parts = ["本轮共执行 %d 条指令，提报 %d 条（判定失败 %d、无应答 %d）"
             % (n_total, len(rows), n_fail, n_nr)]
    if top:
        parts.append("问题集中在 %s" % top)
    if merged:
        parts.append("其中 %d 条由同类问题归并而来" % merged)
    # 2026-12-10: 按问题分类给出分布, 不再用"疑似误判仅供复核"淡化真实失败
    kinds = _c.Counter()
    for r in rows:
        k = str(r[2]) if len(r) > 2 else ""
        k = k.split("（")[0] if k else "其他"
        kinds[k] += 1
    if kinds:
        dist = "、".join("%s %d 条" % (k, v) for k, v in kinds.most_common())
        parts.append("问题分类：%s" % dist)
    parts.append("其中“环境问题”为前置条件缺失（未连蓝牙/无媒体源）导致指令未执行，"
                 "需补齐条件后复测；“真缺陷”为车机实际未正确执行，建议优先处理")
    return "；".join(parts) + "。"


def _report_style(ws, has_summary=False):
    """提报表统一样式(不保护, 便于工程师编辑提交)。has_summary=True 时第 1 行是综述行。"""
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    if has_summary:
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(REPORT_HEADERS))
        sc = ws.cell(row=1, column=1)
        sc.font = Font(bold=True, size=10)
        sc.fill = PatternFill("solid", fgColor="FFF2CC")
        sc.alignment = Alignment(vertical="center", wrap_text=True, horizontal="left")
        ws.row_dimensions[1].height = 64
    hrow = 2 if has_summary else 1
    for c in range(1, len(REPORT_HEADERS) + 1):
        cell = ws.cell(row=hrow, column=c)
        cell.font = Font(bold=True, size=11)
        cell.fill = PatternFill("solid", fgColor="FCE4D6")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    for i, w in enumerate([6, 42, 24, 22, 40, 34, 46, 30, 18, 34, 40, 60], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for r in range(hrow + 1, ws.max_row + 1):
        for c in range(1, len(REPORT_HEADERS) + 1):
            cell = ws.cell(row=r, column=c)
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True,
                                       horizontal="center" if c == 1 else "left")
        ws.row_dimensions[r].height = 96
    ws.freeze_panes = "C%d" % (hrow + 1)
    ws.protection.sheet = False


def _fill_report_sheet(ws, rows, summary=""):
    """summary 非空时: 第 1 行为综述(合并单元格), 第 2 行表头, 数据从第 3 行起。"""
    hrow = 1
    if summary:
        ws.cell(row=1, column=1, value="【本轮综述】" + summary)
        hrow = 2
    for j, h in enumerate(REPORT_HEADERS, 1):
        ws.cell(row=hrow, column=j, value=h)
    r = hrow + 1
    if rows:
        for row in rows:
            for j, v in enumerate(row, 1):
                ws.cell(row=r, column=j, value=v)
            r += 1
    else:
        for j, v in enumerate(["-", "本轮压测无 FAIL 项", "", "", "", "", "", "", "", "", "", ""], 1):
            ws.cell(row=r, column=j, value=v)
    _report_style(ws, has_summary=bool(summary))


def write_fail_report(results, log=None):
    """把 FAIL 结果写成"问题提报"表单。
    1) 覆盖模板工作簿(桌面/程序目录的 海外用例_中英对照模板.xlsx)里的同名 sheet;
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
        from openpyxl.utils import get_column_letter
    except Exception as e:
        return "[提报] 跳过：未安装 openpyxl (%s)" % e

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    msgs = []
    # --- 版本/现场信息: 2026-10-12 起恢复自动抓取(用户要求, 取代 2026-09-26 的"只填故障时间") ---
    #     SOC 每次自动填(getprop, 与「通用-系统」页开无关); M核/A核 仅该页开着才拿得到;
    #     没连车机时 pull_car_firmware 内部容错返回空串, 提报表照常生成(版本行留空人工补)。
    fw = pull_car_firmware(log=_log)
    rows, mkeys = build_fail_report_rows(results, fw=fw)
    # --- 归并同类问题(同一信号+同方向+同终值只报一条, 附用例序号) ---
    try:
        rows = _merge_report_rows(rows, mkeys)
    except Exception:
        pass                                    # 归并只是锦上添花, 出错就用未归并原文
    # 分状态计数(FAIL / 无应答), 便于日志一眼看清
    picked = [r for r in results if _is_issue_row(r)]
    n_fail = sum(1 for r in picked if str(r[2] if len(r) > 2 else "").strip().upper() == "FAIL")
    n_nr = len(picked) - n_fail
    cnt_txt = "%d 条(FAIL %d / 无应答 %d)" % (len(rows), n_fail, n_nr)

    # --- 0) 本轮没有可提报项: 不动模板, 保留上一次的提报内容(避免全 PASS 轮次把好数据冲掉) ---
    if not rows:
        return "[提报] 本轮无 FAIL/无应答项，未改动「%s」页（保留上一次的提报内容）" % REPORT_SHEET

    # --- 0.5) 本轮综述 + 可选"人话"润色(2026-11-07 B档) ---
    #      2026-12-10 起默认走【离线规则综述】: 不调用模型, 综述由 _rule_summary 纯规则生成,
    #      现象/分类/证据三列保持规则原文, 杜绝 LLM 把真实失败淡化成"疑似误判"、方向带偏。
    #      如需恢复旧的 LLM 润色: config_overseas.json 显式加 "report_polish": true
    summary = _rule_summary(rows, len(results), n_fail, n_nr)
    trios = None
    try:
        cfg = load_json(CONFIG_PATH, {}) or {}
        if cfg.get("report_polish", False) is not True:
            _log("[提报] 离线规则综述(默认, 不调用模型)；如需 LLM 润色请设 report_polish=true")
        elif not (cfg.get("translate_api_key") or "").strip():
            _log("[提报] 未配置模型 Key，三列保持模板原文(综述为规则生成)")
        else:
            s2, trios = _llm_polish_report(rows, len(results), n_fail, n_nr, cfg, log=_log)
            if s2:
                summary = s2                    # 模型综述; 模型挂了就用上面的规则综述
            if trios:
                kept = 0
                for i, r in enumerate(rows):
                    t = trios[i]
                    if t and _polish_title_ok(r[1], str(t)):
                        r[1] = str(t).strip()   # 只替换"现象"标题列; 预期/实际保持规则原文
                        kept += 1
                _log("[提报] 标题润色 %d/%d 条%s" % (
                    kept, len(rows), ""
                    if kept == len(rows) else "（其余校验未过，保留原文）"))
            # trios 为 None 时(两次尝试都失败) rows 原样保留, 综述用规则版
    except Exception as e:
        trios = None
        _log("[提报] 润色层异常(%s)，已整体回退模板原文" % type(e).__name__)

    # --- 1) 写进模板工作簿(用户要的"在那个表里") ---
    cands = [os.path.join(os.path.expanduser("~"), "Desktop", REPORT_TEMPLATE),
             os.path.join(APP_DIR, REPORT_TEMPLATE)]
    tpl = next((p for p in cands if os.path.isfile(p)), None)
    if tpl:
        try:
            wb = load_workbook(tpl)
            if REPORT_SHEET in wb.sheetnames:
                del wb[REPORT_SHEET]
            ws = wb.create_sheet(REPORT_SHEET)
            _fill_report_sheet(ws, rows, summary=summary)
            wb.save(tpl)
            msgs.append("已更新 %s 的「%s」页" % (os.path.basename(tpl), REPORT_SHEET))
        except Exception as e:
            # 最常见的失败: 工作簿正被 Excel/WPS 打开(存在 ~$xxx.xlsx 锁文件) -> 写不进去
            locked = (isinstance(e, PermissionError) or "Permission denied" in str(e)
                      or "被占用" in str(e))
            if locked:
                msgs.append("模板未更新：%s 正被 Excel/WPS 打开，关闭后重跑即可写回"
                            % os.path.basename(tpl))
            else:
                msgs.append("写模板失败(%s)" % str(e)[:60])
            tpl = None

    # --- 2) 归档一份独立文件 ---
    try:
        wb2 = Workbook()
        ws2 = wb2.active
        ws2.title = REPORT_SHEET
        _fill_report_sheet(ws2, rows, summary=summary)
        arc = os.path.join(RESULTS_DIR, "问题提报_%s.xlsx" % ts)
        wb2.save(arc)
        msgs.append("归档 %s" % arc)
        if not tpl:
            # 模板写不进去时, 额外丢一份到桌面(标准名被占用就加时间戳), 保证有可见产物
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


# ==================== 中英自动翻译(可选, 需联网) ====================
# 只有点界面「补中文」按钮时才走这里; 不点 / 未配置 = 完全离线, 中文由人工填 xlsx 后导入。
# (2026-11-07: 原「自动翻译中文」按钮已拆成「补中文」+「译全部语种」两个, 职责单一)
_TRANSLATE_SYS = ("你是车载语音指令翻译助手。把每条英文语音指令翻译成简洁、自然、口语化的中文"
                  "（供测试人员阅读对照）。严格保持条数一致：一行一条，格式为“序号. 译文”，"
                  "不要输出解释、引号或多余空行。")


def _http_post_json(url, payload, headers, timeout=40):
    """极小 HTTP JSON POST(标准库, 无第三方依赖)。仅翻译功能使用。"""
    import urllib.request
    hdrs = {"Content-Type": "application/json"}
    hdrs.update(headers or {})
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def _http_get_json(url, timeout=15):
    """极小 HTTP JSON GET(标准库)。仅免费翻译接口使用。"""
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "voice-bench-overseas/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


# MyMemory 免费接口的返回里若含这些字样, 说明是限流/报错而非译文
_FREE_BAD = ("MYMEMORY WARNING", "QUERY LENGTH LIMIT", "INVALID", "PLEASE SELECT",
             "TOO MANY REQUESTS", "QUOTA")

# 译文必须含中文: 免费/通用引擎对拼错/缩写/数字串常会原样退回, 把它当译文写进 zh 列就成了"假中文"
_CJK_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
def _has_cjk(s):
    return bool(s and _CJK_RE.search(s))


# 2026-10-29: 只查"含不含中文"挡不住「将ac设置为coldest」这种半中半英 —— 免费引擎碰到
# 缩写/拼错词会原样退回, 只要整句里还有中文就能蒙混过关, 界面上就成了谁也看不懂的假中文。
# 所以再查一遍: 译文里残留的英文单词若不在专名白名单内, 判为不可信(宁可留空, 也不写假中文)。
_KEEP_LATIN = {"DAB", "FM", "AM", "USB", "JOOX", "Spotify", "Amazon", "YouTube",
               "MG", "GPS", "WiFi", "Wi-Fi", "Bluetooth", "BT", "AUX", "SD", "HD",
               "OK", "TTS", "ASR", "AI", "POI", "EV"}
_LATIN_RE = re.compile(r"[A-Za-z][A-Za-z\-']{1,}")
# 多词专名(应用名/功能名)要整段放行, 否则 "关闭 Amazon Music" 会因为残留 Music 被误杀
_KEEP_PHRASES = ("Amazon Music", "Amazon Prime", "YouTube Music", "Apple Music",
                 "Online Video", "Online Music", "USB Video", "Bluetooth Music")
def _latin_leftover(s):
    t = s or ""
    for p in _KEEP_PHRASES:
        t = t.replace(p, "")
    return [w for w in _LATIN_RE.findall(t) if w not in _KEEP_LATIN]


# 通用翻译引擎不懂车机术语, 抓到的典型错译做定向纠正(只改明确的领域词)
_FREE_FIXUP = [
    ("交流冷却", "空调制冷"), ("交流电加热", "空调制热"), ("交流电", "空调"),
    ("空调设备", "空调"), ("空调系统", "空调"),
    ("驾驶员座椅", "主驾座椅"), ("司机座椅", "主驾座椅"),
    ("乘客座椅", "副驾座椅"), ("前排乘客座椅", "副驾座椅"),
    ("风扇速度", "风量"), ("风扇转速", "风量"), ("风扇速率", "风量"),
    ("挡风玻璃", "风挡"), ("前风挡玻璃", "前风挡"),
    ("电动车窗", "车窗"), ("车窗玻璃", "车窗"),
    ("全部窗口", "所有车窗"), ("所有窗口", "所有车窗"),
    ("关闭窗口", "关闭车窗"), ("打开窗口", "打开车窗"), ("窗口", "车窗"),
    ("设置为高", "调到高档"), ("设置为中", "调到中档"), ("设置为低", "调到低档"),
    ("调到最高", "调到最高"), ("打开加热", "打开加热"),
    ("自动交流", "空调自动"), ("交流同步", "空调同步"), ("声级", "音量"),
]


def _fixup_translation(t):
    for a, b in _FREE_FIXUP:
        if a != b:
            t = t.replace(a, b)
    return t


def _translate_free_one(text, timeout=15):
    """MyMemory 免费接口(无需 Key)。成功返回译文, 失败返回 ''。"""
    import html as _html
    from urllib.parse import quote
    url = ("https://api.mymemory.translated.net/get?q=%s&langpair=en|zh-CN"
           % quote(text or "", safe=""))
    data = _http_get_json(url, timeout)
    txt = ((data.get("responseData") or {}).get("translatedText") or "").strip()
    txt = _html.unescape(txt)
    if not txt or any(k in txt.upper() for k in _FREE_BAD):
        return ""
    out = _fixup_translation(txt)
    if not _has_cjk(out) or _latin_leftover(out):
        return ""
    return out


def _translate_free(chunk, log=None):
    """逐条走免费接口。整批全失败 -> None(让上层重试); 部分成功 -> 列表(失败处留空)。"""
    out = []
    for t in chunk:
        got = ""
        for attempt in (1, 2):
            try:
                got = _translate_free_one(t)
            except Exception:
                got = ""
            if got:
                break
            time.sleep(0.4)
        out.append(got)
        time.sleep(0.12)                     # 温柔点, 降低被限流概率
    return out if any(out) else None


def _parse_numbered(text, expect_n):
    """把 “1. 译文” 形式解析成列表; 条数不符返回 None(触发重试)。"""
    got = {}
    for ln in (text or "").splitlines():
        m = re.match(r"\s*(\d+)\s*[.、)]\s*(.+?)\s*$", ln)
        if m:
            got[int(m.group(1))] = m.group(2)
    if len(got) != expect_n:
        return None
    return [got.get(i + 1) for i in range(expect_n)]


def _translate_openai(chunk, base, key, model, timeout=60):
    url = base.rstrip("/") + "/chat/completions"
    user = "待翻译（共 %d 条）：\n%s" % (
        len(chunk), "\n".join("%d. %s" % (i + 1, t) for i, t in enumerate(chunk)))
    data = _http_post_json(url, {
        "model": model, "temperature": 0,
        "messages": [{"role": "system", "content": _TRANSLATE_SYS},
                     {"role": "user", "content": user}],
    }, {"Authorization": "Bearer " + key}, timeout)
    parsed = _parse_numbered(data["choices"][0]["message"]["content"], len(chunk))
    if parsed is None:
        return None
    return [x if (_has_cjk(x) and not _latin_leftover(x)) else "" for x in parsed]


def _translate_deepl(chunk, base, key, timeout=40):
    url = base.rstrip("/") + "/v2/translate"
    data = _http_post_json(url, {"text": list(chunk), "target_lang": "ZH"},
                           {"Authorization": "DeepL-Auth-Key " + key}, timeout)
    out = [t.get("text", "") for t in data.get("translations", [])]
    return [x if _has_cjk(x) else "" for x in out]


def translate_texts(texts, cfg, log=None, batch=15):
    """英文 -> 中文。返回 (译文列表, 错误信息); 失败时列表为 None。
    未配置接口 / 缺 Key 时**不会发起任何网络请求**，直接返回原因。"""
    def _log(s):
        if log:
            try:
                log(s)
            except Exception:
                pass

    api = (cfg.get("translate_api") or "").strip().lower()
    base = (cfg.get("translate_base_url") or "").strip()
    key = (cfg.get("translate_api_key") or "").strip()
    model = (cfg.get("translate_model") or "gpt-4o-mini").strip()
    if not api:
        return None, "已关闭自动翻译（可在「翻译设置」里启用）"
    if not texts:
        return [], ""
    free = api in ("free", "mymemory", "免费")
    if not free:
        if not key:
            return None, "缺少 API Key（点「翻译设置」填写；或把接口类型改成 free 用免费接口）"
        if not base:
            return None, "缺少接口地址 Base URL"

    out, total = [], len(texts)
    step = 50 if free else batch           # 免费接口逐条请求, 分批只为报进度
    for si in range(0, total, step):
        chunk = texts[si:si + step]
        for attempt in (1, 2):                    # 条数对不上/报错 -> 重试一次
            res = None
            try:
                if free:
                    res = _translate_free(chunk, log)
                elif api == "deepl":
                    res = _translate_deepl(chunk, base, key, 40)
                elif api in ("qwen-mt", "dashscope", "qwen"):
                    from fill_lang import _qwen_mt_batch as _qmt
                    res = _qmt(chunk, "zh-CN",
                               {"translate_base_url": base, "translate_api_key": key,
                                "translate_model": model}, log=_log)
                else:
                    res = _translate_openai(chunk, base, key, model, 60)
            except Exception as e:
                _log("[翻译] 第 %d-%d 条出错(%s)%s" % (
                    si + 1, si + len(chunk), type(e).__name__,
                    "，重试…" if attempt == 1 else "，跳过"))
            if res and len(res) == len(chunk):
                out.extend([(x or "").strip() for x in res])
                break
            if attempt == 2:
                out.extend([""] * len(chunk))     # 占位, 避免后面整体错位
        _log("[翻译] 进度 %d/%d" % (min(si + step, total), total))
    return out, ""


RE_SOMEIP = re.compile(r'VsomeipClient::sendSomeipRequest\s*service:\[([^\]]+)\]')
# 车控 SOA 证据: 发送侧 sendSomeipRequest service:[banma.x], 或接收侧 [banma.x.Y][Event] onEvent/handle event
RE_SOA_SEND = re.compile(r'sendSomeipRequest\s*service:\[(banma\.[A-Za-z0-9_.]+)\]')
# 只认"车控主动下发": sendSomeipRequest(IVI 发起) 或 client handle event begin(车控执行事件, 非订阅心跳)
RE_SOA_EVT = re.compile(r'fusion_aracom:.*?\[(banma\.[A-Za-z0-9_.]+)\].*?(?:sendSomeipRequest|client handle event begin)')
# 服务-指令语义相关性: 指令含关键词时, 对应服务事件才算数(排除无关常驻心跳)
SVC_RELEVANCE = [
    (r'座椅|按摩|加热|通风|零重力|便利进出|seat|massage|heat|ventilat', ['seat', 'Seat', 'comfort', 'Comfort']),
    (r'空调|温度|风量|循环|出风|吹|AC|制冷|air ?condition|temperature|fan|climate|defrost|recirc',
     ['aircondition', 'AirCondition', 'hvac', 'HVAC', 'ACSystem', 'climate', 'Climate']),
    (r'模式|mode', ['DrivingMode', 'drivemode', 'DriveMode']),
    (r'车窗|window', ['window', 'Window', 'PowerWindow', 'powerwindow']),
    (r'后视镜|mirror', ['mirror', 'Mirror']),
    (r'氛围灯|灯|ambient|light', ['AmbientLamp', 'ambient', 'Lighting', 'Light']),
]


# 车机回复文字(2026-09-04 改): 海外车 TTS 文字在 `showTTSText` 行。
# 兼容 showTTSText: "x" / showTTSText("x") / showTTSText x 三种写法, 抓冒号/等号/左括号后文字。
RE_TTS_CONTENT = re.compile(
    # 字符类【不排除撇号】: 车机文本里直/弯撇号(driver's)都是正文,
    # 旧写法在直撇号处截断, “The driver's window...” 只抓到 “The driver”
    r"showTTSText\b[^:=(]*[:=(]\s*\"?([^\"\r\n]{2,200})|"
    r"showTTSText\b\s+([^\"\r\n:=(]{2,200})",
    re.IGNORECASE)

# 最后一条指令回复的【成功话术】(时序最后一句命中即认为动作成了;
# 用来抵御时间窗里前序轮次残留的拒绝/条件句连累)
SUCCESS_LAST_RE = re.compile(
    # 2026-10-12 修(重要): 全部加 \b 词边界。
    # 原写法 "currently in" 是纯子串，会命中 "not currently in**stalled**"
    # ⇒ 把"该 app 未安装（啥也没干）"误判成"最后一句是成功话术"，
    #   于是 last_success 放行了 条件不满足 ⇒ 假 PASS(实测 #34 Turn off amazon music)。
    # 同类隐患: "is now on" 会命中 "is now on**line**"、"already on" 命中 "already on**line**"，
    # 加 \b 后这类子串撞车全部消除。
    r"is now (?:open|closed|on|off)\b|is set to (?:minimum|maximum)\b|\bsuccessfully\b|"
    r"already (?:off|on|open|closed)\b|\bcurrently in\b", re.IGNORECASE)
# 语义错路由: 应答出现这些短语而指令不含对应意图 → FAIL
MISROUTE_RULES = [
    ("map function", re.compile(r"\bmap\b|navigation|\bnav\b", re.I)),
]
# 取消类意图: 这些指令本身就是要“取消对话”, “Dialogue cancelled” 算成功
CANCEL_INTENT_RE = re.compile(
    r"\bcancel\b|reject|decline|refuse|don't agree|\bno\b", re.I)
RE_DIALOGUE_CANCELLED = re.compile(r"dialogue (has been )?cancelled", re.I)
# 非问候指令只收到纯问候应答(Hello.) → 说明被误识别, 动作未执行
GREET_ONLY_RE = re.compile(r"^(hello|hi|hey)[.!]?$", re.I)
# 2026-09-27 补: 长句兜底问候(车机听到唤醒词/未听懂时的标准回应)。只匹配整句都是问候、没跟执行成功话术
GREET_GENERIC_RE = re.compile(
    r"^(how can i (assist|help)( you( today)?)?\??|"
    r"i'?m listening\??|"
    r"what can i do( for you)?\??|"
    r"how may i help( you)?\??|"
    r"please (speak|tell) me( what.*)?|"
    r"i'?m here( to help)?\??|"
    r"at your service[?.]?)\s*$",
    re.I
)
GREET_INTENT_RE = re.compile(r"\bhello\b|\bhi\b|\bhey\b|\bgreet", re.I)
# 2026-11-30 外置判卷规则前置改动: 这三个正则原来内联在 judge() 里, 提到模块层
# 以便 rules/judgment_rules.json 可覆盖(替换语义, 见 rules_loader.apply)。
SUCC_IN_TTS_RE = re.compile(
    r"\bok\.?\s*$|now (on|off)|raised|lowered|removed|added|saved|"
    r"already (at|in|on|off)|switched|opened|closed",
    re.I)
CAR_CTRL_CN_RE = re.compile(
    r"座椅|空调|温度|风量|循环|AC|出风|吹|加热|通风|按摩|方向盘|"
    r"模式|车窗|后视镜|零重力|便利进出|后排出风")
CAR_CTRL_EN_RE = re.compile(
    r"seat|air ?condition|ac\b|temperature|fan|wind|mode|"
    r"window|mirror|massage|heat|ventilat|steering|"
    r"climate|defrost|recirc", re.IGNORECASE)
# 日志行头时间戳
RE_TSTAMP = re.compile(r'^(\d\d-\d\d \d\d:\d\d:\d\d\.\d{3})')
# 关心的日志 tag / 内容(其余 GNSS/传感器噪声丢弃)
VOICE_RX = re.compile(
    r"NUI\.|Nui\.|duiplus|ANUISpeech|XiaoYun|CAF-VoiceManager|VoiceWorker|magiccubed|jarvisd\b|\bjarvis\b|"
    r"fusion_aracom|vehicle_function|vapi_client:\s*on notify:\s*ctrl|"
    r"play tts|tts\b|TTS|asr|ASR|nlu|NLU|nlg|NLG|intent|dialog|wakeup|wake_up|Wakeup|"
    r"voice_handleASR|OrchAsr|skyeye dm failed|result_code|Action://Error",
    re.IGNORECASE)



# 实时 logcat 流过滤器(2026-09-04 改: 海外车语音日志在 QNX 域, 走
# `adb -host shell "adb_and shell logcat | grep -iE '...'"`; 国内车那套
# voice_handleASRKeyWord/play tts: 在海外车根本不存在, 改用大人给的 3 锚点):
#   唤醒:onWakeup  识别成功:Engine: RECOGNIZED  车机回复(车机说出来的话):showTTSText
LIVE_FILTER = re.compile(
    # 2026-10-11 加 KeywordService: 车机【识别到唤醒词】的权威事件(唤醒响应基准),
    # 比 onWakeup 更贴"车机侧识别", 且同为车机时钟。
    r"showTTSText|onWakeup|KeywordService|Engine:\s*RECOGNIZED",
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


# ==================== 多语言支持(2026-10-12 新增, 零侵入) ====================
# 设计: 每种语言/地区一个独立模块(langs/<国家_语言>.py), 只放数据与正则源;
# 主脚本启动/切换时把语言包词表 rebind 到下面这些全局常量 —— 各判定函数是
# 【调用时查全局】, 全框架自动生效; 英文包=原常量逐字符拷贝 -> 默认路径行为零变化。
import importlib.util as _ilu
LANGS_DIR = os.path.join(APP_DIR, "langs")
DEFAULT_LANG_CODE = "en-GB"
ACTIVE_LANG_PACK = None        # 当前语言模块对象
ACTIVE_LANG_CODE = DEFAULT_LANG_CODE
EXPLICIT_CMD_MAP = {}          # 语言包显式映射: 指令文本 -> (kind, (targets, expect_map))
                                # 英文包 COMMANDS 为空 -> {} -> 英文指令仍走关键词解析(行为不变)

_langs_loader = None
try:
    _spec = _ilu.spec_from_file_location("bench_langs", os.path.join(LANGS_DIR, "__init__.py"))
    _langs_loader = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_langs_loader)
except Exception:
    _langs_loader = None


def _rx(src):
    """正则源串 -> compiled(编译失败返回 None, 调用方保持原值)。"""
    if not src:
        return None
    try:
        return re.compile(src, re.IGNORECASE)
    except re.error:
        return None


def _expect_to_rule(expect):
    """语言包 expect -> 判定规则: [规则,值] -> ("eq",1.0) 元组; 裸数字 -> float(车窗式绝对阈值)。
    2026-10-29: 支持区间写法 ["range",[low,high]] —— 车窗"留缝/半开"类需要上下界。
    (原来只走 float(val), 列表会 TypeError 退化成 ("range", None), 判定时 n[0] 再次崩成 ERR。)"""
    if isinstance(expect, (list, tuple)) and expect:
        rule = str(expect[0])
        val = expect[1] if len(expect) > 1 else None
        if isinstance(val, (list, tuple)) and len(val) >= 2:
            try:
                return (rule, (float(val[0]), float(val[1])))
            except (TypeError, ValueError):
                return (rule, None)
        try:
            return (rule, float(val))
        except (TypeError, ValueError):
            return (rule, None)
    if isinstance(expect, (int, float)):
        return float(expect)
    return None


def apply_lang_pack(pack):
    """把语言包词表 rebind 到全局。pack=None / 某字段缺失 -> 对应全局保持原值
    (英文默认路径因此零变化)。返回是否成功应用。"""
    global ACTIVE_LANG_PACK, ACTIVE_LANG_CODE, EXPLICIT_CMD_MAP
    global REFUSE_PHRASES, REFUSE_WORDS, CONDITION_FAIL
    global SUCCESS_LAST_RE, _BOUNDARY_RE, GOODBYE_RE, WAKE_ACK_RE
    global MISROUTE_RULES, CANCEL_INTENT_RE, RE_DIALOGUE_CANCELLED
    global GREET_ONLY_RE, GREET_GENERIC_RE, GREET_INTENT_RE
    global _NUM_WORDS, _NUM_WORD_RE
    if pack is None:
        return False

    def _set(name, val):
        if val is not None:
            globals()[name] = val

    def _setrx(name, attr):
        r = _rx(getattr(pack, attr, None))
        if r is not None:
            globals()[name] = r

    _set("REFUSE_PHRASES", getattr(pack, "REFUSE_PHRASES", None))
    _set("REFUSE_WORDS", getattr(pack, "REFUSE_WORDS", None))
    _set("CONDITION_FAIL", getattr(pack, "CONDITION_FAIL", None))
    _setrx("GOODBYE_RE", "GOODBYE")
    _setrx("WAKE_ACK_RE", "WAKE_ACK")
    _setrx("SUCCESS_LAST_RE", "SUCCESS_LAST")
    _setrx("_BOUNDARY_RE", "BOUNDARY")
    _setrx("CANCEL_INTENT_RE", "CANCEL_INTENT")
    _setrx("RE_DIALOGUE_CANCELLED", "DIALOGUE_CANCELLED")
    _setrx("GREET_ONLY_RE", "GREET_ONLY")
    _setrx("GREET_GENERIC_RE", "GREET_GENERIC")
    _setrx("GREET_INTENT_RE", "GREET_INTENT")
    mis = getattr(pack, "MISROUTE", None)
    if mis:
        rules = []
        for item in mis:
            try:
                r = _rx(item[1])
                if r is not None:
                    rules.append((item[0], r))
            except Exception:
                continue
        if rules:
            globals()["MISROUTE_RULES"] = rules
    nw = getattr(pack, "NUM_WORDS", None)
    if nw:
        globals()["_NUM_WORDS"] = dict(nw)
        globals()["_NUM_WORD_RE"] = re.compile(
            r"\b(%s)\b" % "|".join(re.escape(k) for k in sorted(nw, key=len, reverse=True)),
            re.IGNORECASE)
    # 显式指令映射(阿拉伯语等无英文关键词可循的指令走这里; 英文包为空 -> {})
    emap = {}
    for c in (getattr(pack, "COMMANDS", None) or []):
        try:
            text = (c.get("cmd") or "").strip()
            sig = (c.get("sig") or "").strip()
            rule = _expect_to_rule(c.get("expect"))
            if not text or not sig or rule is None:
                continue
            kind = (c.get("kind") or "lang").strip()
            emap[text] = (kind, ([sig], {sig: rule}))
        except Exception:
            continue
    # 2026-11-05: 硬闭环再合并一次「当前语种的 json 指令表」。
    # 原因: 上面 emap 只由语言包 COMMANDS 构建, 而 json 才是用户增删改后的真实表。
    #   新增用例若只进 json(不再手改 .py 语言包), 这条就查不到 emap => 静默掉进软判定,
    #   硬判定列全空(与 2026-10-14 那个坑同源)。json 是超集, 合并后新用例立刻有硬闭环。
    _code = getattr(pack, "CODE", "") or ""
    try:
        _jp = (COMMANDS_PATH if _code == DEFAULT_LANG_CODE
               else os.path.join(APP_DIR, "commands_%s.json" % _code))
        if _code and os.path.isfile(_jp):
            with open(_jp, encoding="utf-8") as _f:
                _rows = json.load(_f)
            for c in (_rows or []):
                if not isinstance(c, dict) or c.get("pending"):
                    continue          # 待译条目不进 emap(没有该语种文本, 不该被念/被匹配)
                text = (c.get("cmd") or c.get("en") or "").strip()
                sig = (c.get("sig") or "").strip()
                rule = _expect_to_rule(c.get("expect"))
                if not text or not sig or rule is None:
                    continue
                emap[text] = ((c.get("kind") or "lang").strip(), ([sig], {sig: rule}))
    except Exception:
        pass
    globals()["EXPLICIT_CMD_MAP"] = emap
    globals()["ACTIVE_LANG_PACK"] = pack
    globals()["ACTIVE_LANG_CODE"] = getattr(pack, "CODE", ACTIVE_LANG_CODE)
    # 2026-11-30: 语言包会重绑词表, 外置判卷规则(rules/judgment_rules.json)
    # 优先级最高, 必须在语言包之后重放一次才能一直生效(含 GUI 运行中切语言)。
    try:
        import rules_loader as _rules_replay
        _rd, _ = _rules_replay.load_rules()
        if _rd is not None:
            _rules_replay.apply(sys.modules[__name__], _rd, [])
    except Exception:
        pass
    return True


def available_langs():
    """可用语言 [(code, 中文名, 车机显示名)]; langs 包缺失时返回英文一项。"""
    if _langs_loader is not None:
        try:
            lst = _langs_loader.available()
            if lst:
                return lst
        except Exception:
            pass
    return [(DEFAULT_LANG_CODE, "英语(英国)", "English")]


def load_lang_pack(code):
    """按 code 加载语言模块; 失败返回 None(调用方保持现状)。"""
    if _langs_loader is None:
        return None
    try:
        return _langs_loader.load(code)
    except Exception:
        return None


def boot_language():
    """启动时按 config.json 的 lang 加载语言包; 失败 -> 保持内置常量(=英文, 行为不变)。"""
    try:
        code = str((load_json(CONFIG_PATH, {}) or {}).get("lang") or DEFAULT_LANG_CODE)
    except Exception:
        code = DEFAULT_LANG_CODE
    pack = load_lang_pack(code) or load_lang_pack(DEFAULT_LANG_CODE)
    if pack is not None:
        apply_lang_pack(pack)
    return pack


boot_language()

# ==================== 外置判卷规则(2026-11-30) ====================
# 判卷标准(拒绝/成功话术、边界通过、硬失败特征、信号映射、温度档位...)支持外置:
#   rules/judgment_rules.json (说明见文件内 _说明 与 rules_loader.py)
# 优先级: 外置规则 > 当前语言包 > 内置默认。所以必须在 boot_language() 之后加载,
# 否则语言包 apply_lang_pack 会把外置值盖掉。
# 加载原则: 宁可不生效, 不能判错 —— 文件缺失/损坏/条目非法一律回落当前生效值。
RULES_NOTE = []                # 加载说明, 启动后回显到 GUI 日志
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)
try:
    import rules_loader as _rules_loader
    _rules_data, _rules_msg = _rules_loader.load_rules()
    if _rules_data is not None:
        _rules_loader.apply(sys.modules[__name__], _rules_data, RULES_NOTE)
        RULES_NOTE.insert(0, "[规则] 已加载外置判卷规则 rules/judgment_rules.json "
                             "(改规则文件后重启生效)")
    else:
        RULES_NOTE.append("[规则] " + _rules_msg)
except Exception as _re_err:   # 加载器本身出问题也不影响引擎
    RULES_NOTE.append("[规则] 外置规则加载异常(%s), 使用当前生效规则" % _re_err)


def cmd_en(c):
    """用例元素 -> 念给车机的指令。优先语言包的 "cmd" 字段(阿拉伯语等),
    否则 "en"(英文指令; 兼容旧纯字符串)。英文列表无 cmd 字段 -> 取值与原来一致。"""
    if isinstance(c, dict):
        cmd = (c.get("cmd") or "").strip()
        return cmd if cmd else c["en"]
    return c


def cmd_zh(c):
    """用例元素 -> 中文翻译(给人阅读)。无则空串。"""
    return (c.get("zh") or "") if isinstance(c, dict) else ""


def norm_cmd(c):
    """把旧纯字符串 / 残缺对象规范成 {en, zh} 对象(供 self.commands 持久化)。
    2026-10-12: 透传语言包字段(cmd=阿语指令 / sig / expect / kind), 不丢;
    语言包指令没有 en 时用 cmd 兜底(别把 dict repr 写进 en)。"""
    if isinstance(c, dict):
        en = (c.get("en") or "").strip()
        if not en:
            en = (c.get("cmd") or "").strip()
        if not en:
            out = {"en": str(c).strip() or "?", "zh": c.get("zh", "") or ""}
        else:
            out = {"en": en, "zh": c.get("zh", "") or ""}
        # 2026-11-05: id 必须透传 —— 否则 GUI 一保存就把跨语种锚点洗掉,
        # 同步机制退回"靠行号对齐"; pending 同理(待译标记不能丢)。
        for k in ("id", "cmd", "sig", "expect", "kind", "pending"):
            v = c.get(k)
            if v not in (None, ""):
                out[k] = v
        return out
    s = (c or "").strip()
    return {"en": s, "zh": ""}


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def no_window_flag():
    return 0x08000000 if os.name == "nt" else 0


def now_hms():
    return datetime.now().strftime("%H:%M:%S")



class LiveCatcher:
    """实时 logcat 流(2026-09-04 改): 常驻 `adb -host shell "adb_and shell logcat | grep -iE <锚点>"`,
    在【QNX 域车机端】过滤、只把命中行吐回 PC。
    海外车语音日志在 QNX 域(logcat), 不在 YunOS 的 logctl, 所以必须用 adb -host 进 host 再
    adb_and 进 QNX。锚点是大人给的: showTTSText(车机回复)/onWakeup(唤醒)/Engine: RECOGNIZED(识别)。
    只读: 只 pull 实时日志, 不 push 任何文件到车机(kill 本地 adb 即断流)。"""
    # 车机端 grep(2026-09-04 大人给的 3 锚点)
    GREP = r'showTTSText|onWakeup|KeywordService|Engine: RECOGNIZED'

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
        # 海外车: adb -P 6037 -host shell "adb_and shell logcat | grep -iE '...'"
        # -host 进 YunOS host, adb_and 进 QNX 域; grep 拦在源头, 秒级出日志。
        remote = 'adb_and shell logcat | grep -iE %r' % self.GREP
        base = shlex.split(cfg["adb_path"]) if isinstance(cfg["adb_path"], str) else [cfg["adb_path"]]
        cmd = base + ["-host", "shell", remote]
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

    def snapshot(self):
        """返回当前缓冲的 (时间戳, 行) 列表快照 —— 2026-10-11 新增。
        用于给唤醒应答取精确时刻(需要时间戳, lines_since 只给文本)。"""
        with self.lock:
            return list(self.buf)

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
        # 2026-10-11: 车机时钟 - PC 时钟 的偏差(秒), 用于把 PC 侧时刻换算到车机时钟轴。
        # 实测两机差约 2~3 秒且会缓慢漂移, 故每轮开跑前校准一次(见 calibrate_clock)。
        self.clock_off = None
        # 2026-10-23: 视觉旁路判定已按用户要求整体移除。
        # 原因: 该功能不依赖任何外部软件(内置 ADB uiautomator dump),
        # 用户即便没开视觉工具也会被判定; 且开关只在启动时读一次,
        # 中途改勾选不生效, 结果里会出现 "[视觉? INCONCLUSIVE]" 噪音。
        # 现固定关闭, 判定只走车控信号 / vapi 映射 / 语音应答。
        self._vv = None

    def calibrate_clock(self, samples=26):
        """测 车机epoch - PC epoch 的偏差(秒), 目标精度 ~30ms。

        2026-10-11 新增。用途: 脚本里同时存在两套时钟 ——
          · PC 时刻: datetime.now() / time.time()(念指令、念唤醒词的时刻)
          · 车机时刻: 日志行首 "MM-DD HH:MM:SS.mmm" 解析出来的时刻(信号跳变、应答)
        两者直接相减会带上 2~3 秒的固定误差(实测 PC 19:20:42 vs 车机 19:20:39)。
        凡"一端 PC 钟、一端车机钟"的时间差(如执行收敛)都必须先换算。

        ⚠️ 不能用 `date +%s` 直接相减: 它只有【整秒】分辨率 ⇒ 偏差有 ±0.5s 量化误差,
           对 3~7s 的收敛量来说误差达 10%+。
        改用 /proc/uptime(10ms 精度): 车机 wall = boot + uptime, boot 是常数。
        密集采样 (wall整数秒, uptime), 找 wall 跨秒点做插值即可解出 boot,
           进而把车机 wall 时刻精确到 ~10ms。(实测 boot 标准差 20ms)
        失败时退回整秒法(精度差但总比不校准强)。
        """
        raw = []

        def _collect(n):
            for _ in range(n):
                try:
                    t0 = time.time()
                    rc, out = self.run_cmd(["shell", "date +%s; cat /proc/uptime"], timeout=15)
                    t1 = time.time()
                except Exception:
                    continue
                if rc != 0:
                    continue
                f = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", out or "")]
                for i in range(len(f) - 1):
                    if f[i] > 1e9 and f[i + 1] < 1e7:
                        raw.append((f[i], f[i + 1], (t0 + t1) / 2.0))
                        break
                time.sleep(0.02)

        try:
            _collect(max(4, samples))
        except Exception as e:
            self.app.log_line("  [时钟] 采样异常: %s" % e)

        def _boots():
            bs = []
            for k in range(1, len(raw)):
                w0, u0, _ = raw[k - 1]
                w1, u1, _ = raw[k]
                if w1 == w0 + 1 and u1 > u0:
                    bs.append(w1 - (u0 + u1) / 2.0)
            return bs

        # 样本里没跨秒(采样太短) -> 补采一轮
        if not _boots():
            try:
                time.sleep(0.4)
                _collect(12)
            except Exception:
                pass

        if not raw:
            self.clock_off = None
            self.app.log_line("[时钟] 校准失败(无样本), 跨钟换算退化为不校准")
            return None

        boots = _boots()
        if boots:
            boots.sort()
            boot = boots[len(boots) // 2]              # 中位数抗离群
            w_last, u_last, pc_mid = raw[-1]
            self.clock_off = (boot + u_last) - pc_mid  # 车机wall精确时刻 - PC时刻
            self.app.log_line("[时钟] 车机-PC 偏差 %+.2fs (uptime法, %d 个跨秒样本)"
                              % (self.clock_off, len(boots)))
            return self.clock_off

        # 退化: 整秒法(±0.5s 量化) —— 取各样本偏差的中位数
        cands = sorted(w - pc_mid for w, _u, pc_mid in raw)
        self.clock_off = cands[len(cands) // 2]
        self.app.log_line("[时钟] 车机-PC 偏差 %+.2fs (整秒法, 精度±0.5s)" % self.clock_off)
        return self.clock_off

    # ---------- adb 基础 ----------
    def run_cmd(self, args, timeout=40):
        # adb_path 支持带空格参数(海外版: "adb -P 6037"), shlex.split 安全切分
        import shlex
        cmd = shlex.split(self.cfg["adb_path"]) if isinstance(self.cfg["adb_path"], str) else [self.cfg["adb_path"]]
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
            return -1, "[找不到 adb] 请在 config_overseas.json 指定 adb_path"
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

    # ---------- vapisend 回读(只读硬闭环) ----------
    # vapisend 输出 PARAM 是转义 JSON: \\"sigName\\":\\"xxx\\",\\"sigVal\\":\\"3\\"
    RE_VAPI_PAIR = re.compile(r'\\\"sigName\\\":\\\"([^\\"]+)\\\"[^}]*?\\\"sigVal\\\":\\\"?([^\\"}\\]]*)')
    RE_VAPI_VAL = re.compile(r'\\\"sigVal\\\":\\\"?([^\\"}\\]]*)')

    def vapi_get(self, signal, timeout_ms=3000):
        """vapisend -get 只读信号值。返回 (0=ok, sigVal字符串); 失败 (-1, 输出片段)。只读, 不碰车。"""
        rc, out = self.run_cmd(["shell", "vapisend", "-get", signal, str(timeout_ms)], timeout=15)
        if rc != 0 or '"RESULT":0' not in out:
            return -1, out.strip()[-120:]
        for name, val in _parse_vapi_pairs(out):
            if name == signal:
                return 0, str(val).strip()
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
        """返回命中的 (regex, signal, expect), 无命中 None。"""
        for rx, sig, expect in vmap:
            if rx.search(cmd):
                return rx, sig, expect
        return None

    # ---------- 实时 logctl 流(2026-09-01, 代替 bmlog 归档慢链路) ----------
    def start_log_capture(self):
        """先试实时 logcat 流(秒级、QNX 域 grep)。成功 True; 失败 False(回退归档)。"""
        if not bool(self.cfg.get("use_live", True)):
            return False
        live = LiveCatcher(self)
        try:
            if live.start():
                self.live = live
                self.app.log_line("[判定] 已接实时 logcat 流(adb -host > adb_and > logcat, 只读 grep 3 锚点)")
                return True
            self.app.log_line("[判定] 实时 logcat 流起不来, 回退 bmlog 归档")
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

    def collect_window_live(self, t_fire, t_wake_end=None, t_wake_start=None):
        """从实时流取本条窗口的行。实时到不等归档。
        坑(2026-09-23 实测): 车机每说一句话, 日志里同时刷 3 行带 showTTSText
        (UIPresenterImpl 1 行 + DmViewIM 2 行), 按行计数会把一句当三句、唤醒语一出来就误关窗。
        新策略——按【去重后的应答文本】+ onWakeup 时序判定:
        ①抓到真实指令回复(onWakeup 之后、非结束语)后 1s 收窗;
        ②已见到 RECOGNIZED: Text=(车听懂了)就继续等回复, 直到超时, 绝不提前关;
        ③没识别、只有唤醒应答且 3s 无下文 → 无指令回复, 提前收;
        ④硬失败特征立即收; 否则到 readback 超时。
        返回 (win, cmd_resp_at, wake_ack_at):
          cmd_resp_at = 【车机首次说指令回复 OK.】的本地 time.time();
          wake_ack_at = 【车机唤醒应答(我来了/How can I assist you)】的本地 time.time()
                        —— 2026-10-11 新增, 供 CSV「唤醒响应(s)」列用。
                        计时起点是唤醒词念完(t_wake_end), 即用户感知的车机唤醒响应耗时。"""
        win = []
        if not self.live:
            return win, None, None, None
        # 2026-10-11 修(根因): 收集窗口起点必须落在【本条自己的唤醒词开始】之后。
        # 原来是 t_fire - 1.0s, 而 t_fire 在"念唤醒词之前", 于是【上一条用例的残留应答】
        # (Goodbye / 上轮的 OK. / 上轮的唤醒语)会落进本条窗口 —— 而 judge() 是拿
        # 窗口内全部 TTS 做软判的, 于是软判结论被上一条污染。
        # 实测 #11 Set fan speed to maximise: 窗口首条是上一条的 "Goodbye...", 软判非 PASS,
        # 导致"软PASS→降FAIL"分支不成立, 最终输出【结果 PASS + 硬判定 FAIL】的自相矛盾。
        # 修法: 以 t_wake_start(开始念唤醒词)为收集起点, 本条之前的残留一律不进窗口。
        # 无唤醒词(手动/注入)模式退回 t_fire - 1.0s 原行为。
        # 留 0.3s 容差: onWakeup 行可能在唤醒词刚开口时就打出, 起点卡太紧会漏掉它。
        _collect_from = (t_wake_start - 0.3) if t_wake_start else (t_fire.timestamp() - 1.0)
        start_epoch = _collect_from
        # 唤醒应答的搜索同样以【开始念唤醒词】为起点(车机在朗读过程中就应答, 不能用念完)。
        wake_search_from = t_wake_start if t_wake_start else (
            t_wake_end if t_wake_end else start_epoch)
        max_wait = max(6.0, float(self.cfg.get("readback_sec", 6.0)) + 4.0)
        deadline = time.time() + max_wait
        cmd_resp_at = None
        wake_ack_at = None
        wake_base_at = None
        first_tts_at = None
        recognized_at = None
        while time.time() < deadline:
            if self.stop_flag.is_set():
                break
            got_new = False
            for ln in self.live.lines_since(start_epoch):
                if ln in win:
                    continue
                got_new = True
                win.append(ln)
                now = time.time()
                if RE_FAIL_HARD.search(ln):
                    self._live_grace(start_epoch, win, 1.0)
                    return win, cmd_resp_at, wake_ack_at, wake_base_at
                if RE_RECOGNIZED.search(ln):
                    recognized_at = now
                if self._tts_texts([ln]) and first_tts_at is None:
                    first_tts_at = now
            if got_new:
                # 按 onWakeup 时序重算: onWakeup 之后的应答里, 非结束语的第一条 = 指令回复
                _wake, resp = self._split_tts(win)
                resp_real = [t for t in resp if not GOODBYE_RE.search(t)]
                if resp_real and cmd_resp_at is None:
                    cmd_resp_at = time.time()
                # 2026-10-11 新增: 第一条唤醒应答出现的那一刻(用日志行自带时间戳,
                # 比轮询 time.time() 更准)。_wake 里的文本就是"我来了"这类唤醒回执。
                if _wake and wake_ack_at is None:
                    wake_ack_at = self._ts_of_first_tts(win, wake_search_from)
                if wake_base_at is None:
                    # 基准= 本条 onWakeup 行的车机时刻(与终点同属车机时钟, 无跨机偏差)
                    wake_base_at = self._ts_of_wakeup_line(win, wake_search_from)
            now = time.time()
            # ① 已抓到真实指令回复: 再等 1s 收 SOA/信号后提前收
            if cmd_resp_at is not None and now - cmd_resp_at >= 1.0:
                self._live_grace(start_epoch, win, 0.6)
                break
            # ② 车已识别(RECOGNIZED)但回复还没来: 继续等, 不提前关(deadline 兜底)
            if recognized_at is not None:
                time.sleep(0.25)
                continue
            # ③ 没识别、只有唤醒应答且 3s 无下文: 无指令回复, 提前收(避免干等)
            if first_tts_at is not None and now - first_tts_at >= 3.0:
                self._live_grace(start_epoch, win, 0.4)
                break
            time.sleep(0.25)
        return win, cmd_resp_at, wake_ack_at, wake_base_at

    def _ts_of_first_tts(self, lines, since_epoch=None):
        """返回窗口内第一条 TTS 应答行的时刻(**epoch float, 车机时钟**)。

        2026-10-11 修(重要): 必须用【日志行自带的时间戳】而不是缓冲的 ingest 时刻。
        根因: LiveLog.buf 里存的是 `time.time()` —— 也就是【adb 管道把这一行读到的时刻】。
        adb + grep 有批量缓冲, 往往几十行一起涌出, ingest 时刻会成批对齐,
        导致 72 条压测的唤醒响应只有 5 个不同取值(全是 1.8/1.9/2.5/2.6 这种"整"数)——
        真实唤醒响应不可能这样。日志行首的 `MM-DD HH:MM:SS.mmm` 是车机侧真实时刻(毫秒精度)。
        换算: MM-DD HH:MM:SS.mmm + 本年 => epoch。

        取值优先级:
        ① onWakeup 之后的第一条 TTS 行(最准: 这就是"我来了");
        ② 窗口内第一条 TTS 行(没有 onWakeup 行时, 第一条本身就是唤醒语);
        ③ 退回 ingest 时刻(日志行没时间戳时, 至少有个量级)。
        ⚠️ 必须用 since_epoch 过滤: 缓冲保留 1800s, 不加过滤会取到上一条用例的唤醒应答。
        """
        pending = False
        fallback = None
        ingest_fallback = None
        win_set = set(lines or [])
        for t, s in self.live.snapshot():
            if since_epoch is not None and t < since_epoch:
                continue
            if win_set and s not in win_set:
                continue
            if not self._tts_texts([s]):
                continue
            if 'Source=onWakeup' in s:
                pending = True
                continue
            line_ts = self._line_ts(s)
            if line_ts is not None:
                line_ts = line_ts.timestamp()   # 统一成 epoch float, 与 ingest 时刻同类型可相减
            if pending:
                return line_ts if line_ts is not None else t
            if fallback is None:
                fallback = line_ts if line_ts is not None else t
            if ingest_fallback is None:
                ingest_fallback = t
        return fallback if fallback is not None else ingest_fallback

    def _ts_of_wakeup_line(self, lines, since_epoch=None):
        """返回本条【车机识别到唤醒词】的时刻(epoch 秒, 车机时钟) —— 唤醒响应基准。

        2026-10-11 二次改口径(用户拍板): 基准用 **KeywordService: RecognizedKeyword**,
        它才是"车机侧识别到唤醒词"的权威事件, 语义 = 用户喊完唤醒词的那一刻。
        实测(EP33L)该事件 → 车机开始应答 = 稳定 **0.224s**(两次唤醒完全一致);
        而 `Source=onWakeup` 到应答只差 ~21ms —— 那是【车机内部检测→播放】,
        量出来恒 0.0(实测 72/72 条全 0.0 就是这个原因), 不是用户要的"响应时间"。

        取值优先级(全部车机时钟, 无跨机偏差):
          ① KeywordService 行 → 车机响应基准(用户选定口径)
          ② Source=onWakeup 行 → 退化(若车机无 KeywordService)
          ③ 找不到 → None, 调用方退回 t_fire
        """
        win_set = set(lines or [])
        best_keyword = None
        best_wake = None
        for t, s in self.live.snapshot():
            if since_epoch is not None and t < since_epoch:
                continue
            if win_set and s not in win_set:
                continue
            if 'KeywordService' in s and 'RecognizedKeyword' in s:
                lt = self._line_ts(s)
                v = lt.timestamp() if lt is not None else t
                if best_keyword is None or v < best_keyword:
                    best_keyword = v
            elif 'Source=onWakeup' in s and best_wake is None:
                lt = self._line_ts(s)
                best_wake = lt.timestamp() if lt is not None else t
        return best_keyword if best_keyword is not None else best_wake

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
            for tup in RE_TTS_CONTENT.findall(ln):
                c = next((x for x in tup if x), "")
                if not c:
                    continue
                c2 = re.sub(r"</?emo[^>]*>", "", c)
                c2 = _norm_quote(c2.replace('\\"', '"').replace("\\n", " ")).strip()
                # 2026-10-12 新增: 先归一化去掉 ") Tts文本:" / "):" 等前缀形态,
                # 否则同一句话的 3 种日志形态不是同一个字符串, 下面的去重失效
                # (实测 92% 的行因此带重复副本, 还会被 _split_tts 误算成"指令回复")。
                c2 = _clean_tts_text(c2)
                # 车机回复文字(中英文都收, 海外是英文应答)
                if c2 and 2 <= len(c2) <= 200:
                    out.append(c2)
        # 同一句话在 UIPresenterImpl + DmViewIM 里最多刷 3 行, 有序去重
        return list(dict.fromkeys(out))

    @staticmethod
    def _asr_texts(lines):
        """提取 ASR 识别文本。海外车主锚点: ConversationalEngine: RECOGNIZED: Text=xxx(英文);
        另保留国内车常见 JSON/中文字段的宽松匹配。"""
        texts = []
        for ln in lines:
            m = RE_RECOGNIZED.search(ln)
            if m:
                t = _norm_quote(m.group(1)).strip()
                if 2 <= len(t) <= 100:
                    texts.append(t)
            for pat in [r'"(?:asr_text|asrText|text|result|recognition|voice_text)"\s*:\s*"((?:[^"\\]|\\.)*)"',
                        r"(?:asr|ASR|识别)[^\"']{0,20}[\"']([^\"']{2,40})[\"']"]:
                for t in re.findall(pat, ln):
                    t = t.replace('\\"', '"').strip()
                    if len(re.findall(r"[一-鿿]", t)) >= 4 and len(t) <= 40:
                        texts.append(t)
        return list(dict.fromkeys(texts))

    @staticmethod
    def _split_tts(lines):
        """按时序把 TTS 分成 (唤醒应答, 指令回复)。
        车机每次唤醒先打一行 System.out: Source=onWakeup, 之后出现的第一条应答就是唤醒语
        (不依赖文本名单, 换成什么问候说法都认); 其后的应答才算指令回复。
        窗口里没抓到 onWakeup 行时, 回退 WAKE_ACK_RE 文本名单。

        2026-10-12 修: 同一句唤醒应答在日志里会刷多行副本(3 种前缀形态),
        原实现按行只把"onWakeup 后第一条"当唤醒语, 其余副本落进"指令回复"
        —— 于是叫醒语被当成指令回复, 是软判误报的来源之一(实测 #11/#56 类)。
        改为: onWakeup 之后的首个文本 = 唤醒语, **其同文本的所有副本一并归唤醒语**;
        其余按出现顺序去重后作为指令回复。
        """
        texts = Engine._tts_texts(lines)
        if not any('Source=onWakeup' in ln for ln in lines):
            wake = [t for t in texts if WAKE_ACK_RE.search(t)]
            resp = [t for t in texts if not WAKE_ACK_RE.search(t)]
            return wake, resp
        wake, resp = [], []
        pending = False
        for ln in lines:
            if 'Source=onWakeup' in ln:
                pending = True
                continue
            for t in Engine._tts_texts([ln]):
                if pending:
                    wake.append(t)
                    pending = False
                elif t in wake:
                    continue          # 唤醒语的重复副本, 不算指令回复
                else:
                    resp.append(t)
        # 有序去重(副本已在上面按文本归并, 这里兜底)
        return list(dict.fromkeys(wake)), list(dict.fromkeys(resp))

    # ---------- 车窗硬闭环捕获(2026-09-25 新增, 走 YunOS logctl 实时流) ----------
    # 这台 EP33L 车窗真值信号在 YunOS logctl 里(不在 QNX logcat), 格式:
    #   on notify: ctrl.window.<分区>, value:{"sigVal":"<0~100 开窗百分比>"}
    # 0=全关/玻璃升到顶, 100=全开/降到底。定制 adb 需 -host; 车机 YDBD_ydb 会把 adb 命令
    # 原样回显进日志, 必须用 grep -v YDBD_ydb 排除假信号行。
    def _is_window_cmd(self, cmd):
        """是否车窗类指令(中英文均可)。"""
        if not cmd:
            return False
        # 2026-10-12 修: "Turn on rear window defrost mode"(后窗除霜) 里含 window,
        # 原来被当成车窗指令 -> 送到 ctrl.window.rear_left_ctrl 且期望为空 -> 假 FAIL。
        # 实车已确认除霜有专用信号(ctrl.ac.rear_defrost, 写1读1/写2读0)。
        # 除霜/除雾一律不算车窗, 交给空调分支处理。
        if re.search(r"defrost|除霜|除雾", cmd, re.IGNORECASE):
            return False
        return bool(re.search(r"window|车窗|升窗|降窗|开窗|关窗", cmd, re.IGNORECASE))

    @staticmethod
    def _win_part_targets(p):
        """单个子句 -> 车窗信号列表(支持一句多窗, 如 "driver's and rear left's windows")。"""
        if not p:
            return []
        if "all" in p or "every" in p or "全部" in p or "所有" in p:
            return list(WIN_SIGNALS.values())
        ts = []
        if "rear" in p or "后" in p:
            if "left" in p or "左" in p:
                ts.append(WIN_SIGNALS["rearleft"])
            elif "right" in p or "右" in p:
                ts.append(WIN_SIGNALS["rearright"])
            else:
                ts += [WIN_SIGNALS["rearleft"], WIN_SIGNALS["rearright"]]
            return ts
        if "front" in p or "前" in p:
            if "left" in p or "左" in p or "driver" in p:
                ts.append(WIN_SIGNALS["driver"])
            elif "right" in p or "右" in p or "passenger" in p:
                ts.append(WIN_SIGNALS["passenger"])
            else:
                ts += [WIN_SIGNALS["driver"], WIN_SIGNALS["passenger"]]
            return ts
        if "driver" in p or "主驾" in p or "左" in p:
            ts.append(WIN_SIGNALS["driver"])
        elif "passenger" in p or "副驾" in p:
            ts.append(WIN_SIGNALS["passenger"])
        return ts

    def _window_plan(self, cmd):
        """返回 (targets信号名列表, expect_map信号->期望终值)。方向不可判时 expect_map=None。"""
        c = (cmd or "").lower()
        is_close = bool(re.search(r"\bclose\b|\bup\b|\braise\b|\bshut\b|\broll up\b|关窗|升窗|关", c))
        is_open = bool(re.search(r"\bopen\b|\bdown\b|\blower\b|\bdrop\b|开窗|降窗|开", c))
        # 2026-09-27 加: crack / 留缝 / 通风 — 优先级高于 close/open(close window to a crack 的 "close" 不再判全关)
        is_crack = bool(re.search(
            r"\bcrack\b|\bjust a\b|to a crack|slightly|a bit|just enough|leave.{0,3}crack|"
            r"留下一?条缝|留个缝|留缝|通个风|通风|微开|稍微开|留个口|留道缝",
            c))
        # 2026-09-27 加: 中间档位(middle/half/halfway=50%; quarter=25%; 3/4=75%)
        is_three_q = bool(re.search(r"\bthree[- ]quarters?\b|\b3/4\b|四分之三", c))
        is_middle  = bool(re.search(r"\bmiddle\b|\bhalfway\b|\bhalf\b(?!\s*-\s*open)|to 50\b|中间|一半|半开|半关|降到一半", c))
        is_quarter = bool(re.search(r"\bquarter\b|\bone[- ]quarter\b|\b1/4\b|四分之一", c))
        mset = re.search(r"window.*?(?:to\s+)?(\d{1,3})\s*%", c) or re.search(r"set.*?(\d{1,3})\s*%", c)
        # 按 and/和 等拆子句, 逐句取窗(支持 "driver's and rear left's windows" 这类多窗指令)
        targets = []
        for part in re.split(r"\band\b|,|，|、|和|跟|与", c):
            targets.extend(self._win_part_targets(part))
        uniq = []
        for t in targets:
            if t not in uniq:
                uniq.append(t)
        targets = uniq or [WIN_SIGNALS["driver"]]  # 无命中默认左前(与监测一致)
        if mset:                                # "set window to X%" 精确百分比
            n = int(mset.group(1))
            expect_map = {t: float(n) for t in targets}
        elif is_crack:                          # "crack / 留缝":3~30% 都算通风
            expect_map = {t: ("range", (3.0, 30.0)) for t in targets}
        elif is_three_q:                        # "3/4 / three quarters":65~85%
            expect_map = {t: ("range", (65.0, 85.0)) for t in targets}
        elif is_middle:                         # "middle / halfway / half":40~60%
            expect_map = {t: ("range", (40.0, 60.0)) for t in targets}
        elif is_quarter:                        # "quarter / 1/4":15~35%
            expect_map = {t: ("range", (15.0, 35.0)) for t in targets}
        elif is_close:
            expect_map = {t: 0.0 for t in targets}
        elif is_open:
            expect_map = {t: 100.0 for t in targets}
        else:
            expect_map = None
        return targets, expect_map

    # ---------- 空调 / 座椅 指令解析 ----------
    def _is_hvac_cmd(self, cmd):
        """是否空调类指令(中英文)。"""
        if not cmd:
            return False
        return bool(re.search(
            r"air ?condition|aircondition|climate|\bac\b|a/c|temperature|\btemp\b|fan|blower|"
            r"defrost|air ?flow|air ?volume|outlet|heating|cooling|cool down|blow|windscreen|windshield|"
            r"coldest|hottest|"
            r"空调|温度|风量|风速|风扇|除霜|除雾|风向|制冷|制热|暖风|出风|吹|风挡|前挡|面部|"
            # 只说"降 N 度"不带 temperature/ac 字样的也要算空调指令
            r"\d+\s*(?:deg(?:rees?)?\b|度|℃)",
            cmd, re.IGNORECASE))

    def _is_seat_cmd(self, cmd):
        """是否座椅类指令(中英文)。"""
        if not cmd:
            return False
        return bool(re.search(r"\bseat\b|\bseats\b|座椅", cmd, re.IGNORECASE))

    _WIN_KW = ("windscreen", "windshield", "defrost", "风挡", "前挡", "挡风")
    _FOOT_KW = ("foot", "feet", "leg", "脚", "腿")
    _FACE_KW = ("face", "head", "面部", "头")
    _UP_KW = ("increase", "raise", "higher", "highest", "up ", "hottest", "maximum", "maximize", "maximise",
              "hot", "warm", "heat",
              "升高", "调高", "升温", "制热", "最热", "最高")
    _DN_KW = ("decrease", "lower", "lowest", "reduce", "cool", "coldest", "minimum", "minimize", "minimise",
              "cold", "down ",
              "降低", "调低", "降温", "最冷", "最低")

    def _hvac_plan(self, cmd):
        """空调指令 -> (targets, expect_map)。expect 为 _sig_reached 规则元组; 方向不可判则 None。"""
        c = (cmd or "").lower()
        # 2026-10-12: 数字词已转阿拉伯数字的副本, 仅用于【档位/数量】解析。
        # 海外指令表用 "level three"/"level four" 这种英文写法, 只认 \d 会漏 -> 假 FAIL。
        cn = _word_to_num(c)

        def has(*ws):
            return any(w in c for w in ws)

        off = bool(re.search(r"\boff\b|\bclose\b|\bstop\b|\bend\b|\bshut\b|\bcancel\b|turn off|switch off", c)) \
            or has("关闭", "关掉", "结束", "停止")
        on = bool(re.search(r"\bon\b|\bopen\b|\bstart\b|\benable\b|turn on|switch on", c)) \
            or has("打开", "开启")
        md = re.search(r"(\d{1,2}(?:\.\d)?)\s*(?:deg\w*|度|℃|\bc\b)", cn)

        # 自动空调
        if has("auto ac", "自动空调"):
            s = HVAC_SIGNALS["ac_auto"]
            return [s], {s: ("eq", 0 if off else 1)}
        # 除霜/除雾
        if has("defrost", "除霜", "除雾"):
            s = HVAC_SIGNALS["ac_rear_defrost"] if has("rear", "后除") else HVAC_SIGNALS["ac_defrost"]
            return [s], {s: ("eq", 0 if off else 1)}
        # 风向 (必须先于温度: "windscreen" 含 "wind")
        # 注意: 只有 "air flow direction" 才是风向; 光说 "air flow" 是【风量】(见下方风量分支)。
        # 之前把 "air flow" 放在这里, 导致 "Decrease air flow"(减小风量) 被当成风向 -> 方向判不出 -> 硬闭环失效。
        if has("air flow direction", "airflow direction", "air direction",
               "blow", "outlet", "风向", "吹"):
            s = HVAC_SIGNALS["ac_air_mode"]
            wk, fk, fc = has(*self._WIN_KW), has(*self._FOOT_KW), has(*self._FACE_KW)
            if wk and fk:
                return [s], {s: ("eq", 3)}          # FOOT_DEFROST
            if wk and fc:
                return [s], {s: ("eq", 6)}          # FACE_DEFROST
            if fc and fk:
                return [s], {s: ("eq", 1)}          # FACE_FOOT
            if fk:
                return [s], {s: ("eq", 2)}          # FOOT
            if fc:
                return [s], {s: ("eq", 0)}          # FACE
            return [s], None
        # 温度同步(双区同步): 判 ctrl.ac.dual_ctrl_status, 不再落到主/副驾温度。
        # 2026-09-28 修: "Synchronize driver and passenger temperature" / "Turn on/off
        # temperature sync" 原来因含 "temperature" 被当【温度调节】, 用温度信号判 -> 前后同值
        # 恒"未达期望"(实测 #14/#25/#26/#27)。改为判同步开关信号。
        # 2026-10-11 修: "Turn off AC sync" 不含 "temperature" -> 同步分支不成立,
        # 掉进下面的兜底「空调总开关」分支, 拿 ctrl.ac.power_status 判, 而AC 本就开着
        # (power_status=1) => 恒 FAIL(实测 #57, 车机其实已把dual_ctrl_status 置 0, 是对的)。
        #放宽第二个条件: 带 ac / zone / 分区 的省略式说法也算温度同步。
        if has("sync", "synchroniz", "synchronis", "同步", "dual", "unify") \
                and has("temperature", "temp", "温度", "ac", "zone", "分区"):
            s = HVAC_SIGNALS["ac_dual"]
            return [s], {s: ("eq", 0 if off else 1)}
        # 温度 (置于"制冷"之前: "cooling by 2 degrees" 属温度调节)
        if has("temperature", "temp", "温度", "degree", "deg ", "度", "℃",
               "coldest", "hottest", "最冷", "最热") or (md and (has(*self._UP_KW) or has(*self._DN_KW))):
            # 2026-10-21 实车确认: 后排温度有独立信号 ctrl.ac.rear_left_temp(见 HVAC_SIGNALS)。
            # 之前 "... rear air conditioning" 类指令不含 passenger/副驾 -> 掉到主驾温度,
            # 车机只调后排时主驾信号不动 -> 假 FAIL(实测 #377: 基线 32.5=HI 恒不变,
            # 18:00~18:07 四轮重跑全假 FAIL)。
            if has("rear", "后排"):
                s = HVAC_SIGNALS["ac_temp_rear"]
            else:
                s = HVAC_SIGNALS["ac_temp_passenger"] if has("passenger", "副驾") else HVAC_SIGNALS["ac_temp_driver"]
            is_up, is_dn = has(*self._UP_KW), has(*self._DN_KW)
            if md:
                n = float(md.group(1))
                rel = has(" by ", "by ", "调低", "降低", "升高", "调高", "降温", "升温")
                if rel and is_dn and not is_up:
                    return [s], {s: ("dabs", -n)}     # 明确"降 N 度" -> 精确到 基线-N(越界则夹端点)
                if rel and is_up and not is_dn:
                    return [s], {s: ("dabs", n)}      # 明确"升 N 度" -> 精确到 基线+N(越界则夹端点)
                if 10.0 <= n <= 35.0:
                    return [s], {s: ("eq", n)}
            # 2026-10-11 修: "Turn the temperature to maximum" 原来落到None(无期望)。
            # 根因: 该分支要求 is_up and has("maximum") —— 但"turn"不在 _UP_KW 里,
            # 该句既没有 hottest/highest/maximize 也没有温度数量, 于是穿透到末尾
            # return [s], None -> 硬判定无期望 -> 结果列"未达期望"括号为空(实测 #5)。
            # "turn ... to maximum/minimum" 就是"调到最高/最低", 应与 hottest/coldest 同义。
            # 实车确认: 温度真实可写范围 15.5(LO) ~ 32.5(HI), 写 33 被夹到 32.5、
            # 写 14/15 被拒(读回旧值) —— 与 ge31.0 / le16.0 的期望一致。
            if has("hottest", "highest", "最热", "最高", "maximize", "maximise") \
                    or has("maximum", "to the highest", "turn the temperature to maximum") \
                    or re.search(r"\bmax\b", c):
                # 2026-10-12 补: "Set ...temperature to max"(不带 imum) 原来落到 None。
                # 数字档最高 28.0, HI 的哨兵值 32.5 -> ge 31.0 只有 HI 能满足(必须到顶)
                return [s], {s: ("ge", 31.0)}
            if has("coldest", "lowest", "最冷", "最低", "minimize", "minimise") \
                    or has("minimum", "to the lowest", "turn the temperature to minimum") \
                    or re.search(r"\bmin\b", c):
                # 面板最低是 LO(信号 15.5)、最低数字档 16.0 (2026-09-26 实测确认)。
                # 原来写 le 18.0 太松 —— 车机只给 17.5 也会判 PASS, 会掩盖语音层下限缺陷。
                # 改为必须到最低数字档 16.0(含 LO 的 15.5 也能满足); 若要强制到 LO 改成 15.6。
                return [s], {s: ("le", 16.0)}
            if is_dn and not is_up:
                return [s], {s: ("dstep-", 0.5)}   # 泛指降温: 至少降一个自然步长(0.5℃)
            if is_up and not is_dn:
                return [s], {s: ("dstep+", 0.5)}   # 泛指升温: 至少升一个自然步长(0.5℃)
            return [s], None
        # 制冷 -> 压缩机开
        if has("cooling", "制冷"):
            s = HVAC_SIGNALS["ac_compressor"]
            # 2026-10-12 修: 原来恒返回 eq1 -> "Turn off AC cooling mode"(关制冷) 也要求
            # 压缩机=1 -> 必然假 FAIL。实车实测 #321: 前=1→后=0, 车机已正确关掉压缩机
            # (ctrl.ac.compressor_switch 写1=开/写2=关, GET 读 0/1), 却判 FAIL。
            return [s], {s: ("eq", 0 if off else 1)}
        # 风量/风扇 ("air volume"/"air flow" 也算风量)
        if has("fan", "blower", "air volume", "air flow", "airflow", "风扇", "风量", "风速"):
            s = HVAC_SIGNALS["ac_blower"]
            # 2026-09-28 修: 显式档位 "set to level 3" -> 绝对值期望; 原来落到 expect=None
            # -> 硬判定恒 FAIL(实测 #19, 车其实已执行 2->3)。
            _lm = re.search(r"\blevel\s*(\d{1,2})\b|(\d{1,2})\s*个?档", cn)
            if _lm:
                return [s], {s: ("eq", float(_lm.group(1) or _lm.group(2)))}
            # 2026-10-11 修: 补【英式拼写 maximise/minimise】。
            # 指令表里写的是 "Set fan speed to maximise"(英式 s), 而词表只有美式
            # "maximize" -> 不匹配 -> 落到末尾 return [s], None(无期望)。
            # 实测 #11: 车机已把风量 2->11(确实到最大档), 却因无期望被判成
            # 「未达期望(空)」+ 硬闭环 FAIL -> 出现"结果 PASS + 硬判定 FAIL"的矛盾。
            # 海外版指令是英式, 词表必须同时收两种拼写(或用 maximis|minimis 前缀)。
            if has("maximum", "maximize", "maximise", "max ", "最大", "最高"):
                # 实车确认风量真实范围 0~11(写 12 会被夹成 15=Auto), 最大档 11。
                # ge 7 太松(中档就满足), 收紧到 ge 10 才代表真到顶。
                return [s], {s: ("ge", 10)}
            if has("minimum", "minimize", "minimise", "lowest", "min ", "最小", "最低"):
                # 实车确认最小档 1(写 0 被夹到 1)。
                return [s], {s: ("le", 1)}
            if has("slow", "lower", "decrease", "reduce", "down", "降低", "调低", "减小"):
                return [s], {s: ("d-", 1)}
            if has("raise", "increase", "higher", "up", "调高", "升高", "提高"):
                return [s], {s: ("d+", 1)}
            return [s], None
        # 空调总开关(兜底)
        if re.search(r"air ?condition|aircondition|climate|\bac\b|a/c|空调", c):
            s = HVAC_SIGNALS["ac_power"]
            return [s], {s: ("eq", 0 if off else 1)}
        return [], None

    def _seat_plan(self, cmd):
        """座椅指令 -> (targets, expect_map)。GET 语义: 0=off 1=low 2=mid 3=high。
        车机实测逻辑(用户口述+实测): 座椅加热/通风是【阶梯式】——
        从 off 说"调到最高档"只会到 1 档; 1 档时"调低"降不下去(保持 1)。
        故档位类指令用 lvlstep / sup / sdn 规则, 按基线自适应判定, 不做固定绝对值比较。"""
        c = (cmd or "").lower()

        def has(*ws):
            return any(w in c for w in ws)

        # 2026-10-29 分区判定: 后排必须先于副驾 —— "右后座椅加热"里也有"右"字,
        # 先判 pax 会把"右后"误认成副驾, 拿 ctrl.seat.passenger_heating 去验后排 = 必错。
        rear_l = bool(re.search(r"left rear|rear left|左后|后排左|后左", c))
        rear_r = bool(re.search(r"right rear|rear right|右后|后排右|后右", c))
        rear_any = rear_l or rear_r or bool(re.search(r"\brear\b|second row|后排|后座", c))
        pax = has("passenger", "副驾", "右前", "助手席") or (has("右") and not rear_any)
        # 2026-09-28 修: 座椅【按摩】/【位置移动】类无独立可读车控信号 -> 不做硬闭环(仅凭应答),
        # 避免落到加热信号上误判(实测 #113 前移 / #118 按摩 / #120 Reset / #121 同步位置)。
        if has("massage", "按摩") or has(
                "position", "forward", "backward", "recline", "slide", "move", "reset",
                "位置", "前后", "靠背", "移动"):
            return [], None
        # 2026-09-28 修: "seat cooling/cool" = 座椅【通风】(不是加热)。原来只认 ventilat/通风,
        # "Turn on seat cooling" 会落到 driver_heating -> 必然误判(实测 #115)。
        is_vent = has("ventilat", "通风", "cool", "cooling", "制冷", "吹风")
        # 2026-10-29 补: 后排座椅。车机注册表 ctrl.seat.json 实测信号
        # (已 vapisend -get 确认可读): 左后 ctrl.seat.left_rear_heating /
        # 右后 ctrl.seat.right_seat_heating —— 【后排只有加热, 没有通风信号】。
        # 修前 "left rear seat heating" 不含 passenger -> 落到 ctrl.seat.driver_heating,
        # 既验不到后排动作, 主驾一动还会误判 PASS。
        if rear_any and is_vent:
            # 无信号可用 -> 与按摩/位置同策略: 退出硬闭环, 只凭车机应答软判定
            return [], None
        if rear_any:
            targets = []
            if rear_l or not rear_r:
                targets.append(SEAT_SIGNALS["seat_heat_rear_left"])
            if rear_r or not rear_l:
                targets.append(SEAT_SIGNALS["seat_heat_rear_right"])
        else:
            if is_vent:
                targets = [SEAT_SIGNALS["seat_vent_passenger"] if pax
                           else SEAT_SIGNALS["seat_vent_driver"]]
            else:
                targets = [SEAT_SIGNALS["seat_heat_passenger"] if pax
                           else SEAT_SIGNALS["seat_heat_driver"]]
        off = bool(re.search(r"\boff\b|turn off|switch off|stop|\bno\b", c)) or has("关闭", "关掉", "停止")

        def _mk(rule):
            return targets, {t: rule for t in targets}

        if off:
            return _mk(("eq", 0))
        if re.search(r"\bhigh\b|最高|高档|3\s*档|三档", c):
            return _mk(("lvlstep", 3))
        if re.search(r"\bmid\b|middle|medium|中档|2\s*档|二档", c):
            return _mk(("lvlstep", 2))
        if re.search(r"\blow\b|最低|低档|1\s*档|一档", c):
            return _mk(("lvlstep", 1))
        if re.search(r"\bdown\b|decrease|lower|reduce|调低|降低|减小|弱", c):
            return _mk(("sdn", 1))
        if re.search(r"\bup\b|increase|raise|调高|升高|增大|强", c):
            return _mk(("sup", 1))
        return _mk(("ge", 1))

    def _carctrl_plan(self, cmd):
        """车控指令总调度: 返回 (kind, (targets, expect_map)); 非车控 -> (None, (None, None))。
        顺序: 语言包显式映射(阿拉伯语等) -> 车窗 -> 座椅 -> 空调(座椅先于空调,
        避免 "seat heating" 被当空调)。
        2026-10-12: 英文包 EXPLICIT_CMD_MAP 为空 -> 英文指令行为与原来完全一致。"""
        hit = EXPLICIT_CMD_MAP.get(cmd)
        if hit:
            return hit
        if self._is_window_cmd(cmd):
            return "window", self._window_plan(cmd)
        if self._is_seat_cmd(cmd):
            return "seat", self._seat_plan(cmd)
        if self._is_hvac_cmd(cmd):
            return "hvac", self._hvac_plan(cmd)
        return None, (None, None)

    # ---------- 主动下发(会改车机状态, 仅显式调用) ----------
    def vapi_set(self, signal, value, timeout_ms=3000):
        """vapisend -set 写信号。开关类语义: 开机写1、关机写2(不是0)。
        返回 (0, "OK") 或 (-1, 输出片段)。仅只读压测默认不走此通道。"""
        rc, out = self.run_cmd(
            ["shell", "vapisend", "-set", signal, str(value), str(timeout_ms)], timeout=15)
        if rc == 0 and '"RESULT":0' in out:
            return 0, "OK"
        return -1, out.strip()[-160:]

    def _window_sigvals(self, targets):
        """基线/终值读取: 优先 vapisend -get 主动查询当前值(可靠, 不依赖事件型日志缓冲);
        查不到的信号(如 rear 窗不支持)再用 logctl -d 缓冲兜底。返回 {signal: float}。
        取不到的信号不出现在结果里(调用方展示为 '?')。"""
        res = {}
        # 1) 主动查询: 一条 adb 命令里循环 vapisend -get 各目标信号(只读; 实测四窗约0.4s)
        try:
            remote = "for s in %s; do vapisend -get $s 1500; done" % " ".join(targets)
            rc, out = self.run_cmd(["shell", remote], timeout=20)
            for name, val in _parse_vapi_pairs(out):
                if name in targets:
                    v = _fnum(val)
                    if v is not None:
                        res[name] = v
        except Exception:
            pass
        # 2) 兜底: 主动查不到的信号从 logctl -d 缓冲补(排除 YDBD_ydb 回显)
        missing = [t for t in targets if t not in res]
        if missing:
            try:
                remote2 = 'logctl -d 2>/dev/null | grep "on notify: ctrl." | grep -v YDBD_ydb'
                rc2, out2 = self.run_cmd(["-host", "shell", remote2], timeout=25)
                for ln in out2.splitlines():
                    m = RE_SIG_NOTIFY.search(ln)
                    if m and m.group(1) in missing:
                        v = _fnum(m.group(2))
                        if v is not None:
                            res[m.group(1)] = v
            except Exception:
                pass
        return res

    def _shell_stream(self, remote, timeout):
        """实时流读取(替代 run_cmd: 超时时仍能取回已缓冲的部分输出)。
        复用 cfg.adb_path + -host。返回 (rc, text)。
        关键修复: 后台线程读 stdout, 主线程 join(timeout) 超时即强制 kill 子进程,
        避免 adb/logctl 不输出新行时 readline() 永久阻塞导致压测卡死、无结果。"""
        import subprocess, threading
        try:
            base = shlex.split(self.cfg["adb_path"]) if isinstance(self.cfg["adb_path"], str) else [self.cfg["adb_path"]]
        except Exception:
            base = ["adb", "-P", "6037"]
        cmd = base + ["-host", "shell", remote]
        try:
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 creationflags=no_window_flag())
        except Exception as e:
            return -1, "[车窗硬闭环] 启动 adb 失败: %s" % e
        buf = []
        stop = threading.Event()

        def reader():
            try:
                for raw in iter(p.stdout.readline, b""):
                    if stop.is_set():
                        break
                    buf.append(raw.decode("utf-8", "replace"))
            except Exception:
                pass

        th = threading.Thread(target=reader, daemon=True)
        th.start()
        th.join(timeout=timeout)          # 到时即停, 不依赖子进程是否输出
        stop.set()
        if th.is_alive():                 # 仍在阻塞 -> 强制杀
            try:
                p.kill()
            except Exception:
                pass
            th.join(timeout=2.0)
        # 兜底: 确保子进程退出, 回收句柄
        try:
            p.kill()
        except Exception:
            pass
        return 0, "".join(buf)

    def capture_window_hard(self, targets, expect_map, t_fire, baseline):
        """发车控指令(车窗/空调/座椅)后抓真实跳变, 返回 (per_list, hard_pass, converge_sec)。
        per_list 元素: (signal, before_val, after_val, expect_val, reached_bool)
        hard_pass: 所有目标达到期望且方向可知; converge_sec: 最晚跳变距 t_fire 秒数(解析不到则 None)。
        实时流抓不到的信号(如空调信号不打 on notify)由主动查询 vapisend -get 补终值。"""
        dur = max(6.0, float(self.cfg.get("readback_sec", 12.0)) + 4.0)
        remote = 'logctl 2>/dev/null | grep "on notify: ctrl." | grep -v YDBD_ydb'
        rc, out = self._shell_stream(remote, dur + 2)
        seqs = {t: [] for t in targets}
        last_ts = None
        for ln in out.splitlines():
            m = RE_SIG_NOTIFY.search(ln)
            if not m or m.group(1) not in targets:
                continue
            v = _fnum(m.group(2))
            if v is None:
                continue
            seqs[m.group(1)].append(v)
            ts = self._line_ts(ln)
            if ts is not None:
                last_ts = ts
        # 流里没看到的信号(事件型信号静止时无新行): 主动查询补最终值, 提高终值可靠性
        missed = [t for t in targets if not seqs[t]]
        final_active = self._window_sigvals(missed) if missed else {}
        after = {t: (seqs[t][-1] if seqs[t] else final_active.get(t, baseline.get(t))) for t in targets}
        per = []
        for t in targets:
            exp = expect_map.get(t) if expect_map else None
            b = baseline.get(t)
            a = after[t]
            reached = self._sig_reached(exp, b, a)
            per.append((t, b, a, exp, reached))
        hard_pass = (expect_map is not None) and all(p[4] for p in per)
        converge = None
        if last_ts is not None:
            # 2026-10-11 修(重要): 原实现 `last_ts - t_fire` 混用了两套时钟 ——
            #   last_ts = 日志行首车机时刻; t_fire = PC 本地 datetime.now()。
            # 两机差 2~3 秒 ⇒ 收敛被**系统性低估**约 2.6s(实测坐实)。
            # 修法: 把 PC 时刻 t_fire 换算到车机时钟轴后再相减。
            _t_fire_car = t_fire
            if self.clock_off is not None:
                _t_fire_car = t_fire + timedelta(seconds=self.clock_off)
            converge = (last_ts - _t_fire_car).total_seconds()
            if converge < 0:
                converge = None
        return per, hard_pass, converge

    @staticmethod
    def _sig_reached(exp, before, val):
        """信号是否达到期望。exp 支持两类:
        - 数字(车窗): 0/100 视为全关/全开阈值, 其余按 ±5 容差精确匹配;
        - 规则元组(空调/座椅): ("eq",n) 等于 / ("ge",n) 不小于 / ("le",n) 不大于 /
          ("chg",None) 相对基线有变化 / ("d+",n) 相对基线上升 / ("d-",n) 相对基线下降 /
          ("sup",n)/("sdn",n) 座椅阶梯式升/降档(受 1~3 档限制) /
          ("lvlstep",n) 座椅目标档位(阶梯式: 从 off 起只升一档, 已在档位附近则需到位)。
        before/val 为 None -> False(无数据, 调用方展示为 '?')。"""
        if exp is None or val is None:
            return False
        if isinstance(exp, (int, float)):
            if exp <= 0.5:
                return val <= 3.0
            if exp >= 99.5:
                return val >= 97.0
            return abs(val - exp) <= 5.0
        op = exp[0]
        n = exp[1] if len(exp) > 1 else None
        if op == "eq":
            # 收紧到 0.3: 温度/档位都是 0.5 或 1 的整步长, 差半步即不达标
            # (原来 0.6 会把 "19→17.5" 这种差 0.5 的情况放过)
            return abs(val - n) <= 0.3
        if op == "dabs":
            # 明确"调 N 度"(目前仅用于空调温度) -> 期望是【确定值】= 基线 + delta。
            # 用户口径: "降两度" 就是精确到 基线-2, 只降 1.5 度不算达标。
            # 特例: 若【目标档根本不存在】(可达集合 = LO 15.5 | 16.0~28.0 | HI 32.5),
            #       车机正确行为是夹到端点 -> 按"到端点即正确"判, 不拿不可能的目标扣分。
            if before is None:
                return False
            target = before + n
            reachable = (abs(target - AC_TEMP_LO) <= 0.26
                         or abs(target - AC_TEMP_HI) <= 0.26
                         or AC_TEMP_LO_FLOOR - 0.26 <= target <= AC_TEMP_HI_CEIL + 0.26)
            if reachable:
                return abs(val - target) <= 0.3
            if target < AC_TEMP_LO_FLOOR:
                return val <= AC_TEMP_LO_FLOOR + 0.3   # 低于最低档 -> 夹到最低端(16 或 LO)
            return val >= AC_TEMP_HI_CEIL - 0.3        # 高于最高档 -> 夹到最高端(28 或 HI)
        if op == "ge":
            return val >= n
        if op == "le":
            return val <= n
        if op == "chg":
            return before is not None and abs(val - before) > 0.4
        if op == "d+":
            return before is not None and (val - before) >= max(0.5, (n or 1) * 0.6)
        if op == "d-":
            return before is not None and (before - val) >= max(0.5, (n or 1) * 0.6)
        if op == "dstep-":    # 泛指"调低/降温"(未给具体数字): 至少降一个自然步长
            return before is not None and (before - val) >= (n or 0.5) - 0.05
        if op == "dstep+":    # 泛指"调高/升温"(未给具体数字): 至少升一个自然步长
            return before is not None and (val - before) >= (n or 0.5) - 0.05
        if op == "sup":       # 座椅阶梯: 相对基线至少升 1 档(上限 3)
            b = before if before is not None else 0.0
            return val >= min(3.0, b + (n or 1)) - 0.4
        if op == "sdn":       # 座椅阶梯: 相对基线至少降 1 档(下限 1; 已关则保持关)
            if before is None:
                return False
            if before <= 0.5:
                return val <= 0.5
            return 0.6 <= val <= max(1.0, before - (n or 1)) + 0.4
        if op == "lvlstep":   # 座椅档位目标: 阶梯式, 从 off 起只升一档; 已在该档则需保持
            if before is None:
                return abs(val - n) <= 0.6
            if n > before + 1:
                return val >= before + 1 - 0.4
            if n < before - 1:
                return 0.6 <= val <= max(1.0, before - 1) + 0.4
            return abs(val - n) <= 0.6
        if op == "range":   # 区间(车窗 crack / 通风): low ≤ val ≤ high 即可
            return n[0] <= val <= n[1]
        return False

    _win_reached = _sig_reached  # 兼容旧名

    def judge(self, cmd, lines, baseline=None, verify_carctrl=True):
        """按时间窗日志判定。返回 (status, detail, tts_text)。
        车控证据 = SOME/IP 下发, 或非遥测噪声的 ctrl 信号变化/出现。传感器噪声一律不算。
        verify_carctrl: 车控类命令是否要求"车控下发/信号"证据才 PASS(由 GUI 勾选控制)。"""
        baseline = baseline or {}
        text = "\n".join(lines)
        tts = self._tts_texts(lines)
        # 唤醒应答与指令回复按 onWakeup【时序】分离(文本名单只兜底):
        # 判定只看唤醒之后的真实指令回复, 否则每条都会被唤醒应答误判为 PASS。
        wake_ack, cmd_resp = self._split_tts(lines)
        # 结束语/系统语(Goodbye 等)不算指令回复
        cmd_resp = [t for t in cmd_resp if not GOODBYE_RE.search(t)]
        asr = self._asr_texts(lines)
        soa_send = RE_SOA_SEND.findall(text)
        soa_evt = RE_SOA_EVT.findall(text)
        # 发送侧(sendSomeipRequest)一律算车控动作; 事件侧需与指令语义相关才算(排除无关心跳)
        rel_kws = []
        for pat, kws in SVC_RELEVANCE:
            if re.search(pat, cmd):
                rel_kws.extend(kws)
        evt_kept = [svc for svc in soa_evt if any(k in svc for k in rel_kws)] if rel_kws else []
        someip = sorted(set(soa_send) | set(evt_kept))
        all_soa = sorted(set(soa_send + soa_evt))  # 详情里展示, 便于大人看全貌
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
        # 拒绝只针对【指令回复】(唤醒应答不含拒绝语义); 弯引号已归一, 短语子串/短词边界匹配
        tts_refuse = any(_tts_is_refuse(t) for t in cmd_resp)
        # “听懂了但前提条件不满足”(无媒体源/未连蓝牙/未登录/无网络) → 动作实际未执行
        cond_fail = any(any(p in _norm_quote(t).lower() for p in CONDITION_FAIL) for t in cmd_resp)
        # 时间窗污染启发: 最后一条应答是明确成功话术 → 相信最后一句, 早句残留不连累
        last_resp = cmd_resp[-1] if cmd_resp else ""
        last_success = bool(last_resp) and bool(SUCCESS_LAST_RE.search(last_resp))
        # 语义错路由: 应答谈 map 而指令与导航无关 (如 “AC cooling” 被执行成地图功能)
        resp_lower = _norm_quote(" ".join(cmd_resp)).lower()
        misroute = any((p in resp_lower) and (not req.search(cmd)) for p, req in MISROUTE_RULES)
        all_tts_lower = _norm_quote(" ".join(tts)).lower()
        # “对话取消” 只在指令本身无取消意图时才算失败 (cancel/reject/decline 指令 → 成功)。
        # 扫全部应答: 唤醒后无常规应答时, 取消句会被时序分类成唤醒语, 只看 cmd_resp 会漏。
        cancelled = bool(RE_DIALOGUE_CANCELLED.search(all_tts_lower)) and \
            not bool(CANCEL_INTENT_RE.search(cmd))
        # 非问候指令只收到纯问候应答(Hello.) → 被误识别, 动作未执行 (同理扫全部应答)
        # 2026-09-27 补: 长句兜底问候(How can I assist you today? 等)也纳入
        # 2026-09-27 再补: 任何一条 tts 含成功词(OK./now on/off/raised 等)→ 不算 greet_only
        # 否则 "OK. + 兜底问候" 这种"已经执行 + 顺带问候"的混合响应会被误判
        # 2026-11-30: 成功词正则提到模块层 SUCC_IN_TTS_RE(可被外置规则覆盖)
        _has_success_in_tts = any(SUCC_IN_TTS_RE.search(t) for t in tts)
        greet_only = (not bool(GREET_INTENT_RE.search(cmd))) and \
            (not _has_success_in_tts) and \
            (any(GREET_ONLY_RE.match(t) for t in tts) or
             any(GREET_GENERIC_RE.match(t) for t in tts))
        hard_fail = bool(RE_FAIL_HARD.search(text))
        # 详情展示全部应答; 超 2 条时标明残留条数, 避免脏行被悄悄藏住
        if len(tts) > 2:
            tts_text = "(+%d更早) " % (len(tts) - 2) + " / ".join(tts)
        else:
            tts_text = " / ".join(tts[-2:])

        # 2026-11-30: 车控类关键词正则提到模块层 CAR_CTRL_CN_RE/CAR_CTRL_EN_RE(可被外置规则覆盖)
        is_car = bool(CAR_CTRL_CN_RE.search(cmd)) or \
                 bool(CAR_CTRL_EN_RE.search(cmd))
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
        # 2) TTS 明确拒绝(只针对指令回复); 但最后一句是成功 → 前句属污染残留, 不判
        if tts_refuse and not last_success:
            return "FAIL", "[语音拒绝] " + detail, tts_text
        # 2.5) 听懂了但前提条件不满足(无媒体源/未连蓝牙/未登录等), 动作未执行
        if cond_fail and not last_success:
            return "FAIL", "[条件不满足] " + detail, tts_text
        # 2.6) 语义错路由(空调指令执行成地图功能等)
        if misroute:
            return "FAIL", "[语义错路由] " + detail, tts_text
        # 2.7) 非取消意图却 “Dialogue cancelled” (如 help 被误识别后对话取消)
        if cancelled:
            return "FAIL", "[对话被取消] " + detail, tts_text
        # 3) 车控类: 勾选 verify_carctrl 时要求车控证据; 未勾选则按媒体类逻辑
        if is_car and verify_carctrl:
            if someip or sig_changed:
                return "PASS", detail, tts_text
            if cmd_resp:
                return "FAIL", "[有应答但未见车控下发/信号] " + detail, tts_text
            if wake_ack:
                return "NO_RESP", "[仅唤醒应答,未见指令回复] " + detail, tts_text
            return "NO_RESP", detail, tts_text
        # 4) 媒体/应用类: 有【指令回复】/识别/下发即过; 只有唤醒应答算没执行
        if cmd_resp or asr or someip or sig_changed:
            return "PASS", detail, tts_text
        # 4.5) 2026-09-27 补: 车控类信号已确认跳变 → 一定 PASS; 但媒体类仍可能 greet_only (纯问候响应)
        # 否则像 "Roll down the window to the middle" 这种: 信号 0%→51% 已确认, 仅因兜底问候就被假阴性 FAIL
        if greet_only:
            return "FAIL", "[误识别为问候] " + detail, tts_text
        if wake_ack:
            return "NO_RESP", "[仅唤醒应答,未见指令回复] " + detail, tts_text
        return "NO_RESP", detail, tts_text

    # ---------- 主流程(自动注入, 不拉日志) ----------
    def run_batch(self, items, start_offset=0, prior_results=None):
        self.running = True
        self.stop_flag.clear()
        self._manual = False
        if start_offset == 0 and self.cfg.get("auto_connect", True):
            self.app.log_line("[连接] 自动连接热点 ...")
            ok, msg = self.auto_connect()
            self.app.log_line("[连接] " + msg)
            if not ok:
                self.app.log_line("[中止] 未能连接车机。请确认已连车机热点。")
                self.app.finish_run(list(prior_results or []), stopped=True)
                return
        mode = str(self.cfg.get("inject_mode", "inject")).lower()
        devs, _ = self.devices()
        if devs:
            self.app.log_line("[设备] " + ", ".join(devs))
        else:
            self.app.log_line("[设备] 未发现 adb 设备")
        # 2026-10-11 新增: 统一前置连接门 —— 任何下发方式都先要车机在线, 无设备即中止。
        # 原因: 原先只有「车机注入」路径检查设备; 「电脑朗读/真人手动」不看 devs 直接开跑,
        # 车机没连时日志链路必然不可用, 于是每条都会被判 PASS -> 产出整轮"全绿"的假数据。
        # 宁可不跑, 也不出假数据。(确实要空跑仅测 PC 朗读时: 配置 allow_no_device=true)
        if not devs and not bool(self.cfg.get("allow_no_device", False)):
            self.app.log_line("[中止] 未检测到车机设备(adb devices 为空), 本轮不启动。")
            self.app.log_line("       请先连好车机热点/USB, 点「检测连接」确认状态后再开跑。")
            self.app.log_line("       老车(P12M2)无 node 时请把下发方式改为「电脑朗读(声学触发)」——但仍需先连上车机。")
            self.app.finish_run(list(prior_results or []), stopped=True)
            return
        # 2026-10-11: 开跑前校准 车机↔PC 时钟偏差(执行收敛/跨钟换算要用)
        if devs:
            try:
                self.calibrate_clock()
            except Exception as _ce:
                self.app.log_line("  [时钟] 校准失败: %s" % _ce)
        use_inject = True
        nd = nv = None
        # 红线边界(用户 2026-09-04 明确授权): 车机 node 注入 = adb push 临时 JS 到 /data/local/tmp(tmpfs) 再 rm。
        # 这是已批准的例外 —— 跑完即清、不落持久存储、不改车机任何业务文件。其余模式仍严格只读。
        # 若想完全零写入, 用「电脑朗读(声学触发)」或「人工抽检(真人念·只读)」, 脚本只监听不 push。
        # (2026-10-11: 只读信号回读 vapisend -get 不写任何东西, 三种模式都可用, 不破坏零写入。)
        self.app.log_line("[授权] 车机 node 注入(已授权): 临时 push JS 到 /data/local/tmp 跑完即 rm; "
                          "纯零写入请选『电脑朗读(声学触发)』或『人工抽检(真人念·只读)』, 脚本只监听。")
        speaker = None
        self._manual = (mode == "manual")
        if mode == "manual":
            # 红线友好: 不 push 任何文件、不 PC 朗读; 真人对车机说出每条指令,
            # 车机自己走语音链路, 脚本只读监听并抓取 showTTSText 车机回复做判定。
            use_inject = False
        elif mode == "speak":
            # 电脑朗读(声学触发): PC 出声, 声音走空气传给车机麦克风; 不向车机 push 任何文件, 仅经 ADB 只读监听车机 showTTSText 回复
            use_inject = False
        elif not devs:
            self.app.log_line("[中止] 车机注入需要先连上热点/USB(当前无 adb 设备)。")
            self.app.log_line("       若用老车(P12M2)只想压测, 请把下发方式选成「电脑朗读(声学触发)」。")
            self.app.finish_run(list(prior_results or []), stopped=True)
            return
        else:
            nd, nv = self._select_node_device()
            if nd:
                use_inject = True
            elif mode == "inject":
                self.app.log_line("[中止] 强制车机注入模式, 但 " + str(nv))
                self.app.log_line("       这台没有 node(老车)。改用「电脑朗读(声学触发)」即可压测。")
                self.app.finish_run(list(prior_results or []), stopped=True)
                return
            else:  # 旧配置残留 auto / 未知值: 没 node -> 回退电脑朗读
                use_inject = False
        if use_inject:
            if start_offset == 0:
                self.app.log_line("[方式] 车机 node 注入 (node %s, 已锁定 %s) — 车机自己念自己执行" % (nv, nd))
            else:
                self.app.log_line("[继续] node 注入就绪 (node %s, 车机 %s)，从第 %d/%d 条接着压"
                                  % (nv, nd, start_offset + 1, len(items)))
        else:
            if self._manual:
                # 红线友好: 不初始化 PC 朗读, 真人念, 脚本只读监听
                self.app.log_line("[方式] 人工抽检（真人念 · 只读监听）: 每条请对车机说出指令, "
                                  "脚本只监听, 不 push 任何文件/不 PC 朗读。")
            else:
                speaker = PcSpeaker(lang=self.cfg.get("tts_lang", "en"))
                if not speaker.ok:
                    self.app.log_line("[中止] PC 朗读不可用: " + str(getattr(speaker, "err", "")))
                    self.app.finish_run(list(prior_results or []), stopped=True)
                    return
                self._speaker = speaker
                # 让 PcSpeaker 在神经语言失败(如断网)时能往界面打告警 + 立刻亮红灯;
                # 网络恢复时能自己报"已切回神经语言" —— 跑测在子线程, 一律只丢标记,
                # 由主线程心跳 _neural_tick 取走(跨线程碰 Tk 在 Windows 上不生效)。
                try:
                    speaker._logger = self.app.log_line
                    app_ref = self.app
                    speaker._on_neural_fail = lambda r, fresh=True: setattr(
                        app_ref, "_neural_red_pending", (r, fresh))
                    speaker._on_neural_recover = lambda: setattr(
                        app_ref, "_neural_recover_pending", True)
                except Exception:
                    pass
                # 开跑先松一次熔断: 上一轮若断过网会留下最长 120s 的冷却,
                # 轮间隔往往更久(够网络恢复), 别让新的一轮开头几条白白念本地。
                try:
                    speaker.neural_reset()
                except Exception:
                    pass
                wake = str(self.cfg.get("pc_wake_word", "")).strip()
                # 2026-10-13(多语言): 把"唤醒词 voice / 指令 voice"打出来, 便于核对发音。
                # 例: 阿语模式 → 唤醒=Microsoft Zira(英语) / 指令=Microsoft Naayf(阿语)
                # 2026-10-29: 启用在线神经语言时, voice_name 是 SAPI 本地音色(无意义),
                #   必须改打神经音色, 否则界面永远显示"Huihui", 无法判断实际用的哪个。
                wv = getattr(speaker, "wake_voice_name", "") or ""
                nv = nwv = ""
                if getattr(speaker, "use_neural", False):
                    try:
                        import neural_speaker
                        nv = neural_speaker.resolve_voice(self.cfg.get("tts_lang", ""), False) or ""
                        nwv = neural_speaker.resolve_voice(self.cfg.get("tts_lang", ""), True) or ""
                    except Exception:
                        nv = nwv = ""
                if nv:
                    self.app.log_line("[朗读] 在线神经语言: 指令音色=%s ｜ 输出: %s" % (
                        nv, getattr(speaker, "out_name", "?")))
                    self.app.log_line("[朗读] 唤醒词「%s」音色: %s" % (wake or "(空)", nwv or "?"))
                else:
                    self.app.log_line("[朗读] 本地 SAPI: 指令 voice: %s ｜ 输出: %s" % (
                        getattr(speaker, "voice_name", "?"), getattr(speaker, "out_name", "?")))
                    self.app.log_line("[朗读] 唤醒词「%s」 voice: %s%s" % (
                        wake or "(空)", wv or getattr(speaker, "voice_name", "?"),
                        "" if wv else "  (未单独指定, 与指令同 voice)"))
                if start_offset == 0:
                    tip = "PC 朗读 (语音 %s → 输出: %s) — 电脑念指令、车机麦克风听" % (
                        speaker.voice_name, getattr(speaker, "out_name", "系统默认设备"))
                    if wake:
                        tip += "；每条先念唤醒词【%s】" % wake
                    self.app.log_line("[方式] " + tip)
                    self.app.log_line("[提示] 请把电脑放在车机麦克风附近、车内保持安静")

        results = list(prior_results or [])
        interval = float(self.cfg.get("interval_sec", 1.5))
        total = len(items)
        ok_n = 0
        # ---- 车控判定接线: 日志证据 + vapisend 只读回读 ----
        # verify_on/vapi_on 由 GUI 勾选框控制(写入 cfg 的 verify_carctrl / vapi_verify)。
        # vapi_on 仅 inject 模式生效(manual 模式 use_inject=False 自然关闭)。
        verify_on = bool(self.cfg.get("verify_carctrl", True))
        # 2026-10-11: 回读改为【只读】通道, 不再限定 inject 模式。
        # vapisend -get 是纯读操作(注释原文:"只读, 不碰车"), 不违反任何零写入红线;
        # 原先把「电脑朗读/人工抽检」一并关掉属过度保守 —— 白白丢掉一条硬证据。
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
                mode_note = "PC朗读模式(不可回读 vapi)" if not use_inject else ""
                self.app.log_line("[判定] 已接 bmlog 归档日志链路(非实时, 有滚动延迟) " + mode_note)
            else:
                self.app.log_line("[判定][警告] 日志链路不可用 —— 本轮无法判定, 所有条目将记为 ERR (不再误判为 PASS)")
        if start_offset > 0:
            for r in results:
                if len(r) >= 3 and r[2] == "PASS":
                    ok_n += 1
            for _ in range(start_offset):
                self.app.tick()
        # 2026-10-11: 条目为 (序号, 轮次, 指令); 兼容旧的二元组 (seq, cmd)。
        # 序号 = 指令在列表里的第几条; 轮次单独成列(CSV 末列), 免得"1-25"被误读成"第1到25条"。
        _rounds_total = max([it[1] for it in items if len(it) >= 3] or [1])
        for idx, _it in enumerate(items, 1):
            seq, cmd = _it[0], _it[-1]
            rnd = _it[1] if len(_it) >= 3 else 1
            cmd_zh_s = cmd_zh(cmd)
            cmd = cmd_en(cmd)
            if idx <= start_offset:
                continue
            if self.stop_flag.is_set():
                self.app.log_line("[停止] 用户中止")
                break
            tag = "%d_%s" % (rnd, str(seq).replace("-", "_"))
            self.app.show_prompt(idx, total, cmd)
            fired = False
            fire_detail = ""
            # 车控硬闭环(车窗/空调/座椅)临时变量(默认 None; 非车控指令保持 None -> CSV 留空)
            hard_targets = hard_expect = hard_base = hard_per = hard_conv = hard_pass = None
            hard_kind = ""
            t_fire = datetime.now()
            # 2026-10-11: 唤醒词念完的时刻(PC朗读+有唤醒词时才有)。用来算用户要的
            #「唤醒响应」= 车机应答(我来了/How can I assist you)的耗时。
            t_wake_end = None
            t_wake_start = None
            # --- 车控硬闭环: 发车前抓基线(车窗/座椅/空调, 且车控判定开启) ---
            if verify_on:
                try:
                    hard_kind, (hard_targets, hard_expect) = self._carctrl_plan(cmd)
                    if not hard_targets:
                        hard_targets = None
                    else:
                        hard_base = self._window_sigvals(hard_targets)
                        self.app.log_line("  [硬闭环] %s基线: %s" % (
                            hard_kind, ", ".join("%s=%s" % (t.split(".")[-1], hard_base.get(t, "?"))
                                                 for t in hard_targets)))
                except Exception as _he:
                    self.app.log_line("  [硬闭环] 基线读取异常: %s" % _he)
                    hard_targets = None
            # hit 提前算(原来在 judge 之后); 视觉旁路已移除(2026-10-23)
            hit = self.vapi_map_for(cmd, vmap) if vapi_on else None
            if use_inject:
                self.app.log_line("── [%d/%d] #%s  %s  (车机注入)" % (idx, total, seq, cmd))
                irc, iout = self.inject_voice(cmd, tag)
                fired = (irc == 0) or self._voice_fired(iout)
                if not fired:
                    status, detail, tts = "ERR", "注入失败: " + iout[:120], ""
                else:
                    fire_detail = "已注入"
            else:
                if self._manual:
                    # 红线友好: 真人对车机说出指令, 脚本只读监听车机 showTTSText 回复
                    self.app.log_line("── [%d/%d] #%s  %s  (请对车机说出这句)" % (idx, total, seq, cmd))
                    fired = True
                    fire_detail = "请在车机前说出以上指令, 等车机回复"
                    wait_s = float(self.cfg.get("pc_wait_sec", 6.0))
                    if not (verify_on and live_ok):
                        self._interruptible_sleep(wait_s)
                else:
                    self.app.log_line("── [%d/%d] #%s  %s  (PC朗读)" % (idx, total, seq, cmd))
                    wake = str(self.cfg.get("pc_wake_word", "")).strip()
                    err = ""
                    try:
                        if wake:
                            # 2026-10-11: SAPI Speak 同步阻塞, 返回即唤醒词念完。
                            # 关键: 车机麦克风一直开着, 唤醒词【还没念完】车机就已经应答了,
                            # 所以真正要量的"唤醒响应"= 从【开始念唤醒词】到【车机说出我来了】。
                            # t_wake_start 用作兜底基准, t_wake_end 保留用于诊断。
                            # 2026-10-13(多语言): for_wake=True → 用唤醒词专用 voice
                            # (实测: 阿语界面下只有英文 "Hello IM" 能唤醒, 阿语 voice 念唤醒词唤不醒)
                            t_wake_start = time.time()
                            _rc, _e = speaker.say(wake, for_wake=True)
                            if _rc != 0:
                                err = _e
                            t_wake_end = time.time()
                            # 2026-12-10: 唤醒词尾音与指令连读 -> 被 ASR 误并一句(โทรหา)。
                            # 间隔改为可配置, 默认 2.0s, 让 VAD 断句。
                            _gap = float(self.cfg.get("pc_wake_gap_sec", 2.0))
                            self._interruptible_sleep(_gap)
                        if not err:
                            _rc, _e = speaker.say(cmd)
                            if _rc != 0:
                                err = _e
                            # 2026-10-29: 把"这一句实际走了哪条通道"丢回主线程,
                            # 界面就能显示真正在用的朗读引擎, 而不是只看探活灯。
                            try:
                                setattr(self.app, "_neural_used_pending",
                                        getattr(speaker, "last_engine", "") or "")
                            except Exception:
                                pass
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
                resp_at = None  # 车机首次说出指令回复(OK.)的本地 time.time()
                wake_ack_at = None  # 2026-10-11: 车机唤醒应答("我来了")的本地时刻
                wake_base_at = None  # 2026-10-11: onWakeup 行车机时刻(唤醒响应基准)
                if verify_on and live_ok:
                    try:
                        win, resp_at, wake_ack_at, wake_base_at = self.collect_window_live(
                            t_fire, t_wake_end, t_wake_start)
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
                    # 2026-10-11 改: 日志链路不可用 -> 判【ERR】, 不再判 PASS。
                    # 原因: 原先把"无法验证"记成 PASS, 会在车机没连/日志不通时
                    # 产出整轮假通过(72/72 全绿), 直接污染结果表与提报表。
                    # 无法验证就是无法验证 —— 只能记 ERR, 让这一轮一眼看得出无效。
                    status, detail, tts = "ERR", fire_detail + "(未验证: 日志链路不可用, 无法判定)", ""
                else:
                    # 硬证据要求只在【bmlog 归档链路】生效(SOA/ctrl 信号在那个域);
                    # 实时 logcat 流只有对话, 车控类改按应答判定(拒绝/条件失败仍 FAIL)
                    require_hard = verify_on and log_ok and not live_ok
                    status, detail, tts = self.judge(cmd, win, sig_base, require_hard)
                    # --- 命中 vapi 映射: 只读回读信号做硬闭环 ---
                    # (hit 已提前算, 见上面"视觉旁路分流"处; 这里直接复用)
                    if hit:
                        _rx, vsig, expect = hit
                        # 2026-10-11: 由「固定等一下再读一次」改为「轮询读回, 达标或超时即止」。
                        # 原因: 电脑朗读/人工抽检的触发时刻不确定, 执行器到位更慢,
                        # 固定 2s 常读到旧值 -> 假 FAIL。轮询既避免误判, 已到位时还能立刻返回。
                        vrc, vval = -1, ""
                        _deadline = time.time() + (2.5 if use_inject else 3.5)
                        while True:
                            self._interruptible_sleep(0.6)
                            vrc, vval = self.vapi_get(vsig)
                            if vrc == 0 and vapi_value_ok(vval, expect):
                                break
                            if time.time() >= _deadline:
                                break
                        if vrc == 0:
                            if vapi_value_ok(vval, expect):
                                status = "PASS"
                                detail = "[回读OK] %s=%s ✓ | " % (vsig, vval) + detail
                            else:
                                exp_show = "/".join(sorted(expect)) or "读到即可"
                                status = "FAIL"
                                detail = "[回读不符] %s=%s,期望%s ✗ | " % (vsig, vval, exp_show) + detail
                        else:
                            detail = "[回读失败] %s | " % vsig + detail
                    # --- 车窗硬闭环: 独立走 YunOS logctl 实时流抓真实跳变(不依赖上面日志链路) ---
                    if hard_targets is not None and hard_base is not None:
                        try:
                            hard_per, hard_ok, hard_conv = self.capture_window_hard(
                                hard_targets, hard_expect, t_fire, hard_base)
                            hard_pass = "PASS" if hard_ok else "FAIL"
                            parts = []
                            for sig, b, a, exp, reached in hard_per:
                                parts.append("%s:%s→%s%s" % (
                                    sig.split(".")[-1], _fstr(b), _fstr(a),
                                    "" if reached else ("(未达期望%s)" % _exp_str(exp))))
                            hard_note = "[硬闭环 %s] %s" % (hard_pass, "; ".join(parts))
                            if hard_conv is not None:
                                hard_note += " | 收敛%.1fs" % hard_conv
                            detail = hard_note + " | " + detail
                            # 2026-10-11 补(重要): 硬闭环 FAIL 但结果仍显示 PASS —— 状态不自洽修复。
                            # 根因: judge() 用【时间窗内全部 TTS】判软结论, 窗口起点是 t_fire-1s,
                            # 会把【上一条用例的残留应答】(如 Goodbye / 上轮的 OK.)算进来。
                            # 实测 #11 Set fan speed to maximise: 窗口内首条是上一条的
                            # "Goodbye. Let me know if you need any help later.", 导致软判非 PASS,
                            # 于是下面 `status == "PASS"` 的降级分支不成立, FAIL 硬判定被"漏"过去,
                            # 最终出现【结果 PASS + 硬判定 FAIL + 详情写未达期望】的自相矛盾。
                            # ⚠️ 根因已在【窗口起点】修掉(见 collect_window_live 的 _collect_from):
                            # 上一条残留不再进窗口, 软判不再被污染, 下面"软PASS→降FAIL"即可正常生效。
                            # 下面这个分支只作为兜底, 不再重复判边界(边界已在下方统一处理)。
                            _soft_refused = (status == "FAIL") or any(
                                k in detail for k in ("语音拒绝", "条件不满足", "对话被取消",
                                                    "车控报错", "未识别"))
                            if (not hard_ok) and hard_expect is not None and not _soft_refused \
                                    and status != "PASS":
                                # 兜底: 硬闭环明确未达而软判没给 FAIL(历史残留场景) -> 以硬闭环为准
                                status = "FAIL"
                                detail = "[硬闭环未达, 覆盖软判残留] " + detail
                            # 软硬双证: 软 PASS 但硬未达 -> 降 FAIL(这正是硬验证的意义)
                            # 2026-10-11 补: 车机明确回答"已在最小/最大档"时, 信号不变是
                            # 【预期行为】不是缺陷 —— 已在下限再调低, 不可能变化。
                            # 实测 #10 Decrease fan speed(基线1=下限, 答already at the minimum)
                            # 被误判 FAIL。这类必须排除, 否则提报表里全是假缺陷。
                            if (not hard_ok) and status == "PASS" and hard_expect is not None:
                                _at_bound = _BOUNDARY_RE.search(tts or "")
                                if _at_bound:
                                    detail = ("[已在边界值, 预期不变化] " + detail)
                                else:
                                    status = "FAIL"
                                    detail = "[软PASS但硬闭环未达] " + detail
                            # 2026-09-27 补: 硬 PASS 软 FAIL -> 升级为 PASS
                            # 场景: greet_only/兜底问候被误判, 但硬闭环已确认信号跳变到期望区间
                            # 例如 #464 Roll down window to the middle: tts="How can i assist..." (问候兜底)
                            # 但 ctrl.window.driver_ctrl 0%→51% (在 40~60% 中间档区间) → 升级 PASS
                            elif hard_ok and status == "FAIL" and hard_expect is not None:
                                # 仅当 FAIL 来源是"误识别为问候"或"有应答未见车控"等被动判定,
                                # 且硬闭环明确 PASS 才升级; 语音拒绝 / 条件不满足 等主动 FAIL 不升级
                                if "误识别为问候" in detail or "有应答但未见车控" in detail or "对话被取消" in detail:
                                    status = "PASS"
                                    detail = "[硬闭环 PASS, 软判 FAIL→升级] " + detail
                        except Exception as _hc:
                            self.app.log_line("  [硬闭环] 抓取出错: %s" % _hc)
                            hard_pass = "ERR"
                if status == "PASS":
                    ok_n += 1
            self.app.log_line("  -> %s | %s" % (status, detail))
            # 2026-10-23: 朗读哑火自愈 —— 电脑扬声器被静音/切走/驱动重置时,
            # SAPI 的 Speak 仍可能返回成功(不报错), 脚本只能从"车机什么都没听见"反推:
            # 连续 2 条拿不到任何识别/应答 → 高度可疑, 重建朗读对象并给出醒目提示。
            if (not use_inject) and (not self._manual) and getattr(self, "_speaker", None) is not None:
                if not (tts or "").strip():
                    self._silent_streak = getattr(self, "_silent_streak", 0) + 1
                else:
                    self._silent_streak = 0
                    self._silent_noticed = False
                if self._silent_streak >= 2 and not getattr(self, "_silent_noticed", False):
                    self._silent_noticed = True
                    self.app.log_line("[!] 连续 %d 条未收到车机识别/应答 —— 疑似电脑朗读没有真正出声"
                                      "(扬声器被静音/输出被切换/音频设备被系统重置)。" % self._silent_streak)
                    self.app.log_line("[!] 请检查: 电脑音量与静音键、输出设备是否仍是当前扬声器、有无插拔耳机。")
                    try:
                        _ok, _msg = self._speaker.recover()
                        self.app.log_line("[朗读] 自愈%s: %s" % ("成功" if _ok else "失败", _msg))
                    except Exception as _re:
                        self.app.log_line("[朗读] 自愈异常: %s" % str(_re)[:100])
            # 车窗硬闭环列(非车窗指令/未触发 -> 空)
            hard_col = hard_pass if hard_targets is not None else ""
            hard_before = ""
            hard_after = ""
            if hard_per:
                hard_before = "; ".join("%s=%s" % (t.split(".")[-1], _fstr(b)) for t, b, a, e, r in hard_per)
                hard_after = "; ".join("%s=%s" % (t.split(".")[-1], _fstr(a)) for t, b, a, e, r in hard_per)
            hard_conv_col = ("%.1f" % hard_conv) if (hard_conv is not None and hard_targets is not None) else ""
            # 2026-10-11 定稿口径(用户拍板): CSV 第12列「唤醒响应(s)」
            #   = 【车机识别到唤醒词(KeywordService RecognizedKeyword)】->【车机开始说应答】。
            # 语义 = 用户喊完唤醒词 → 车机应答, 纯车机侧、无跨机时钟偏差。
            # 实测(EP33L)约 0.224s, 稳定可复现(两次唤醒完全一致)。
            # 反面教训: 曾用 Source=onWakeup 当基准, 它到应答只差 ~21ms, 量出来恒 0.0
            #   (72/72 条全 0.0) —— 那是"车机内部检测→播放", 不是用户要的响应时间。
            # 该列与第9列「执行收敛(s)」(硬件信号跳变)是两个不同维度, 不可互相替代。
            resp_lat_col = ""
            if wake_ack_at is not None:
                # 两端同属【车机时钟】(均取日志行自带时间戳), 无需跨机校准。
                # 基准 = KeywordService 行(退化 onWakeup 行) 的车机时刻。
                _base = wake_base_at
                if _base is None:
                    _base = t_wake_start if t_wake_start else t_fire.timestamp()
                resp_lat_col = "%.1f" % max(0.0, wake_ack_at - _base)
            # 第11列: 指令发出时刻(说出语音那一刻), 供"问题提报"自动填故障时间
            # 末列「轮次」: 单轮时留空(表格干净), 多轮时写明是第几轮
            # 2026-10-23: 视觉旁路 T1 判定已整体移除, detail 不再追加视觉证据。
            results.append([seq, cmd, status, detail, tts, hard_col, hard_before, hard_after,
                            hard_conv_col, cmd_zh_s, t_fire.strftime(REPORT_TS_FMT), resp_lat_col,
                            (str(rnd) if _rounds_total > 1 else "")])
            # 2026-10-11 新增: 立刻把这一条推给 UI -> 结果表逐条实时追加(不等跑完)
            try:
                self.app.push_row(results[-1], idx, total)
            except Exception as _pr:
                self.app.log_line("  [实时刷新] 推送失败: %s" % _pr)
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
        # 2026-10-23: 视觉验证明细 CSV 已随视觉功能一并移除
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
        # 2026-11-05: 启动时先隐藏窗口, 等 _build_ui + 列表填充完成后再一次性显示。
        # 原因: 窗口一创建就被系统映射, 而界面是同步逐个控件搭出来的, Windows 会把
        # "先空白/发黑 -> 控件一块块补上"的过程画出来, 看起来像界面在一条一条亮起。
        self.withdraw()
        self.title("语音指令压测台 · 海外版 🌍 Hello IM   🐺 哮天犬")
        self.geometry("1200x820")
        self.minsize(1040, 720)
        # 先铺默认值再叠加已存配置: 这样新增的配置项(如翻译相关)对老 config 也生效
        _saved = load_json(CONFIG_PATH, {})
        self.cfg = dict(DEFAULT_CONFIG)
        if isinstance(_saved, dict):
            self.cfg.update(_saved)
        # 2026-10-12 多语言: 当前语言代码(模块加载时 boot_language() 已按 config.lang
        # 应用对应词表; 默认 en-GB = 英文, 与历史行为一致)
        self.lang_code = str(self.cfg.get("lang") or DEFAULT_LANG_CODE)
        self._en_commands = None      # 英文指令表常驻内存(切到阿语再切回来时原样还原)
        self._disk_ids_snapshot = None  # 2026-11-05: 上次与本 GUI 一致的磁盘 id 集合(见 _persist_commands)
        if self.lang_code == DEFAULT_LANG_CODE:
            cmds = load_json(COMMANDS_PATH, None)
            if isinstance(cmds, list) and cmds:
                self.commands = [norm_cmd(x) for x in cmds]
            else:
                # 首次启动优先使用外部 xlsx；发布包没有外部数据文件时，
                # 从随程序分发的 en-GB 语言包恢复完整英文指令表。
                default_pack = load_lang_pack(DEFAULT_LANG_CODE)
                bundled_commands = (
                    getattr(default_pack, "COMMANDS", None) or []
                    if default_pack is not None
                    else []
                )
                initial_commands = (
                    self._bootstrap_from_xlsx()
                    or bundled_commands
                    or list(SEED_COMMANDS)
                )
                self.commands = [norm_cmd(x) for x in initial_commands]
                save_json(COMMANDS_PATH, self.commands)
            self._snapshot_disk_ids()
            self._en_commands = self.commands
        else:
            # 非英文语言: 指令表走每语言独立文件(commands_<code>.json), 种子来自语言包;
            # 英文 commands_overseas.json 永不被覆盖。
            self.commands = self._load_lang_commands(self.lang_code)
        self.engine = Engine(self)
        self.ui_queue = queue.Queue()
        # 2026-10-14 修: 上面 _load_lang_commands 可能已产生日志(语言包更新->自动重建指令表),
        # 那时 ui_queue 还不存在 -> 原来直接 put 会 AttributeError 让整个启动崩掉。
        # 现在早期日志先暂存, 队列建好后补发。
        for _pl in (getattr(self, "_pending_logs", None) or []):
            self.ui_queue.put(("log", _pl))
        self._pending_logs = []
        # 2026-11-30: 外置判卷规则(rules/judgment_rules.json)加载情况回显
        for _rn in RULES_NOTE:
            self.ui_queue.put(("log", _rn))
        self._last_results = []
        # 断点续跑: _paused_items=整轮条目, _paused_offset=已完成条数, _paused_results=累计结果
        self._paused_items = None
        self._paused_offset = 0
        self._paused_results = []
        # ---------- 2026-10-29 执行范围(取代旧的「☑ 只跑选中」) ----------
        # 旧设计的毛病: 列表"选中"被当成两种含义(不勾时=编辑/删除对象, 勾了=执行范围),
        # 语义双关; 且「开始/放弃断点」两个按钮的含义会随有无断点互换, 每次点都要先判状态。
        # 新设计三件套(借鉴 pytest --lf / Sonic 套件 / Playwright 按结果过滤):
        #   ① 执行范围下拉(单选互斥, 直接显示条数) ② 上次失败集 ③ 未跑过集
        self._failed_idx = set()     # 上一轮跑出 FAIL/NO_RESP/ERR 的指令下标(commands 索引)
        self._ran_idx = set()        # 累计跑过的指令下标(点「清空结果」才清零)
        self._view_idx = []          # 列表第 i 行 -> commands 索引(有搜索筛选时两才不等)
        self.cmd_filter = ""         # 列表搜索关键字(小写)
        # 2026-10-13: 「仅朗读」通道的线程/停止信号(见 _start_readonly)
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
        self._paint_colors()
        self._refresh_cmd_list()
        self.after(150, self._poll_queue)
        # 2026-10-11: 启动后台自动检测一次连接, 避免状态标签一直停在「未检测」
        # (该标签只反映"当前 adb 有没有车机", 与能否开跑无关; 开跑有独立的前置连接门)
        self.after(400, self._do_devices)
        # 2026-10-29: 神经语言状态灯 —— 主线程心跳 + 开机先探一次 + 之后每 60s 复检
        self.after(300, self._neural_tick, 400)
        self.after(700, lambda: self._do_neural_probe(True))
        self.after(1500, self._neural_probe_loop, 60000)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        # 界面已建完, 一次性显示(接上面的 withdraw), 用户看到的是完整画面
        self.deiconify()

    # ==================== 2026-11-07 纯上色层 ====================
    # 原则(用户明确要求): 只改"颜色", 不创建/删除/移动/缩放任何控件,
    # 不改字体、不改 padding、不改文案 —— 界面几何与上色前完全一致。
    # 色板: 低饱和冷灰蓝底 + 藏青标题 + 单一品牌蓝强调; 语义色(绿=通过/红=失败)
    # 沿用原值不动。想整体关掉: config_overseas.json 里 "ui_paint": false。
    def _paint_colors(self):
        if not self.cfg.get("ui_paint", True):
            return
        BG, BORDER = "#f2f5fa", "#c9d4e4"    # 窗口底色 / 控件边框(冷灰蓝)
        HEAD, ACC = "#1e3a5f", "#2563eb"     # 面板标题(藏青) / 强调蓝
        SEL = "#dbeafe"                       # 选中底色(浅蓝)
        try:
            self.configure(bg=BG)
            self.option_add("*Listbox.background", "#ffffff")
            self.option_add("*Listbox.selectBackground", SEL)
            self.option_add("*Listbox.selectForeground", HEAD)
        except Exception:
            pass
        try:
            st = ttk.Style(self)
            st.configure(".", background=BG, bordercolor=BORDER)
            st.configure("TFrame", background=BG)
            st.configure("TPanedwindow", background=BG)
            st.configure("TLabelframe", background=BG, bordercolor=BORDER)
            st.configure("TLabelframe.Label", background=BG, foreground=HEAD)
            st.configure("TLabel", background=BG)
            st.configure("TCheckbutton", background=BG, focuscolor=ACC)
            st.map("TCheckbutton", background=[("active", BG)])
            st.configure("TRadiobutton", background=BG, focuscolor=ACC)
            st.map("TRadiobutton", background=[("active", BG)])
            # 按钮加浅色底和悬停反馈(vista 原生按钮可能忽略, 忽略则保持原样, 无副作用)
            st.configure("TButton", background="#ffffff", foreground="#1f3a5f",
                         bordercolor="#c4d0e0", lightcolor="#ffffff", darkcolor="#e2e8f2")
            st.map("TButton",
                   background=[("pressed", "#dfe9fb"), ("active", "#eaf1ff"),
                               ("disabled", "#f1f4f9")],
                   bordercolor=[("active", ACC)])
            # 进度条统一品牌蓝
            st.configure("TProgressbar", background=ACC, troughcolor="#e3e9f2",
                         bordercolor="#e3e9f2", lightcolor=ACC, darkcolor=ACC)
            # 结果表: 表头藏青字 + 浅蓝选中
            st.configure("Treeview", background="#ffffff", fieldbackground="#ffffff")
            st.map("Treeview", background=[("selected", SEL)], foreground=[("selected", HEAD)])
            st.configure("Treeview.Heading", background="#e6ecf5", foreground=HEAD)
            st.map("Treeview.Heading", background=[("active", "#dbe4f2")])
            # 滚动条融入底色
            st.configure("TScrollbar", background="#dde4ef", troughcolor=BG,
                         bordercolor=BG, arrowcolor="#6b7a90")
            st.map("TScrollbar", background=[("active", "#c8d3e4")])
        except Exception:
            pass

    def _build_ui(self):
        pad = {"padx": 6, "pady": 4}
        top = ttk.LabelFrame(self, text="连接"); top.pack(fill="x", padx=8, pady=(8, 4))
        # 海外车走 USB / `adb -P 6037`, 无需 IP/端口, 改为单连接键
        ttk.Label(top, text="ADB:").grid(row=0, column=0, sticky="e", **pad)
        adb_disp = ttk.Label(top, text=self.cfg.get("adb_path", "adb -P 6037"),
                             foreground="#0066cc", font=("Consolas", 10, "bold"))
        adb_disp.grid(row=0, column=1, sticky="w", **pad)
        ttk.Button(top, text="🔌 检测连接", command=self._do_devices, width=14).grid(
            row=0, column=2, sticky="w", **pad)
        self.conn_status = ttk.Label(top, text="状态: 检测中…", foreground="#888")
        self.conn_status.grid(row=0, column=3, columnspan=4, sticky="w", **pad)
        # 2026-10-13「仅朗读」软开关(用户需求): 车机不在线时也能把压测台当朗读器用 ——
        # 只用 PC 语音念指令, 不连车机/不判定/不出结果, 与压测流程完全隔离。
        self.readonly_mode = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="仅朗读(不判定)", variable=self.readonly_mode).grid(
            row=0, column=7, sticky="e", **pad)
        top.grid_columnconfigure(1, weight=2)
        top.grid_columnconfigure(3, weight=3)

        # 跟读大字提示条
        self.prompt_lbl = tk.Label(self, text="", font=("微软雅黑", 26, "bold"),
                                   bg="#0d47a1", fg="#ffffff", height=2)
        self.prompt_lbl.pack(fill="x", padx=8, pady=(2, 4))

        body = ttk.Panedwindow(self, orient="horizontal"); body.pack(fill="both", expand=True, padx=8, pady=4)
        left = ttk.Frame(body); body.add(left, weight=3)
        bar = ttk.Frame(left); bar.pack(fill="x", pady=(0, 2))
        ttk.Label(bar, text="指令列表", font=("微软雅黑", 10, "bold")).pack(side="left")
        self.count_lbl = ttk.Label(bar, text="", foreground="#666"); self.count_lbl.pack(side="left", padx=8)
        # 2026-10-29: 列表搜索(165 条靠眼睛翻不动)。输入即筛, 留空=显示全部。
        # 只影响"显示哪些行", 不改 commands 本身; 行号<->指令下标靠 self._view_idx 映射。
        self.search_var = tk.StringVar()
        _se = ttk.Entry(bar, textvariable=self.search_var, width=14)
        _se.pack(side="right")
        ttk.Label(bar, text="搜索:").pack(side="right")
        _se.bind("<KeyRelease>", lambda _e: self._on_search_change())
        _se.bind("<Escape>", lambda _e: (self.search_var.set(""), self._on_search_change()))
        # 按钮排成 2x2 网格(而不是一行 4 个): 左侧面板窄时一行放不下会被 pack 压窄/点不到
        # 2 列各占一半, 最小只需 2 个按钮宽, 任何窗口尺寸都放得下
        btns = ttk.Frame(left); btns.pack(fill="x", pady=(0, 4))
        btns.columnconfigure(0, weight=1); btns.columnconfigure(1, weight=1)
        # 2026-11-07: 拆成两个按钮 —— 旧「自动翻译中文」实际同时干两件事(补中文 + 翻全部语种),
        # 名字只说了中文, 用户点心看不懂弹窗(实测事故源)。现在职责单一:
        #   补中文     : 只补缺中文(全库共享一份, 写 20 个文件), 不碰外语
        #   译全部语种 : 只补各语种 pending(= fill_lang --all); 外语表里变「译当前语种」
        # 「删除选中」跨两列单独一行, 避开一行放不下被压窄的老问题。
        self.var_zh_btn = tk.StringVar(value="补中文")
        self.var_all_btn = tk.StringVar(value="译全部语种")
        ttk.Button(btns, text="导入xlsx", command=self._import_xlsx).grid(
            row=0, column=0, sticky="ew", padx=1, pady=1)
        self.btn_zh = ttk.Button(btns, textvariable=self.var_zh_btn,
                                 command=self._translate_zh_only)
        self.btn_zh.grid(row=0, column=1, sticky="ew", padx=1, pady=1)
        ttk.Button(btns, text="翻译设置", command=self._translate_settings).grid(
            row=1, column=0, sticky="ew", padx=1, pady=1)
        self.btn_all = ttk.Button(btns, textvariable=self.var_all_btn,
                                  command=self._translate_all_langs)
        self.btn_all.grid(row=1, column=1, sticky="ew", padx=1, pady=1)
        ttk.Button(btns, text="删除选中", command=self._del_cmd).grid(
            row=2, column=0, columnspan=2, sticky="ew", padx=1, pady=1)
        self._update_translate_btn()
        lf = ttk.Frame(left); lf.pack(fill="both", expand=True)
        self.cmd_list = tk.Listbox(lf, selectmode="extended", font=("微软雅黑", 10))
        sb = ttk.Scrollbar(lf, orient="vertical", command=self.cmd_list.yview)
        self.cmd_list.configure(yscrollcommand=sb.set)
        self.cmd_list.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        self.cmd_list.bind("<Double-Button-1>", self._edit_cmd)
        # 2026-10-11: 列表是多选模式且 72 条铺满、没有空白区, 鼠标无法回到"一条都不选"。
        # 这里补上键盘与右键两条出口 —— 不新增任何控件, 对布局零影响。
        self.cmd_list.bind("<Escape>", lambda _e: self._clear_selection())
        self.cmd_list.bind("<Control-a>", lambda _e: self._select_all())
        self._build_cmd_menu()
        # 2026-10-11「意图优先」: 勾了「只跑选中」时, 一改列表选择就说明用户想跑别的,
        # 此时自动作废断点(按钮自动变回「开始压测」), 不用弹窗打扰。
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
        self.loop_rounds = tk.IntVar(value=max(1, int(self.cfg.get("loop_rounds", 1) or 1)))
        for i, (lbl, var, w) in enumerate([("跟读等待(s)", self.readback_sec, 6),
                                           ("指令间隔(s)", self.interval_sec, 6),
                                           ("循环轮数", self.loop_rounds, 5)]):
            ttk.Label(pf, text=lbl).grid(row=0, column=i*2, padx=4, pady=4, sticky="e")
            ttk.Entry(pf, textvariable=var, width=w).grid(row=0, column=i*2+1, padx=2, pady=4)
        cf = ttk.Frame(pf); cf.grid(row=0, column=6, columnspan=3, rowspan=2, padx=6, sticky="w")
        # 车控判定勾选项(写入 cfg 的 verify_carctrl / vapi_verify)
        self.verify_car = tk.BooleanVar(value=bool(self.cfg.get("verify_carctrl", True)))
        self.vapi_verify = tk.BooleanVar(value=bool(self.cfg.get("vapi_verify", True)))
        ttk.Checkbutton(cf, text="车控类要求看到车控下发/信号", variable=self.verify_car).pack(side="top", anchor="w")
        ttk.Checkbutton(cf, text="vapisend回读硬闭环(命中映射时读回信号校验)", variable=self.vapi_verify).pack(side="top", anchor="w")
        # 2026-10-23: 视觉旁路验证开关已移除（功能整体下线，判定只走车控信号/vapi/语音）。
        self.inject_mode = tk.StringVar(value=str(self.cfg.get("inject_mode", "inject")))
        mf = ttk.Frame(pf); mf.grid(row=1, column=0, columnspan=6, sticky="w", padx=4, pady=(2, 2))
        ttk.Label(mf, text="下发方式:").pack(side="left")
        for txt, val in [("车机node注入(新车)", "inject"),
                         ("电脑朗读(声学触发)", "speak"),
                         ("人工抽检", "manual")]:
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

        # 2026-10-12: 语言切换 —— 每种语言一个独立模块(langs/<国家_语言>.py),
        # 切语言 = 换模块(词表 rebind) + 换指令表 + 唤醒词跟随; 英文路径零变化。
        # 2026-10-18: 语言控件从独立行(row=3)并入 PC朗读行末尾(sf)，
        # 省出一行 → 下方实时日志区上移，可多显示 3~4 行。
        ttk.Label(sf, text="语言:").pack(side="left", padx=(16, 2))
        self.lang_combo = ttk.Combobox(sf, state="readonly", width=20)
        self._lang_items = []
        _disp = []
        for _code, _zh, _nm in available_langs():
            _label = _zh + (("  %s" % _nm) if _nm else "")
            self._lang_items.append((_code, _label))
            _disp.append(_label)
        self.lang_combo.configure(values=_disp)
        self.lang_combo.pack(side="left", padx=4)
        for _i, (_code, _label) in enumerate(self._lang_items):
            if _code == self.lang_code:
                self.lang_combo.current(_i)
                break
        self.lang_combo.bind("<<ComboboxSelected>>", self._on_lang_selected)

        # ---- 神经语言状态键(2026-10-29 用户需求: 做成语音下拉后面的一个小按键) ----
        # 键内一个圆点: 绿=在线 / 红=不可用(已回落本地 SAPI) / 灰=检测中或已关闭。
        # 点键 = 立刻重测一次; 悬停 = 气泡显示详情(延迟/音色/失败原因), 不占版面。
        self.btn_neural = tk.Button(
            sf, text="● 神经语言", width=10, relief="groove", bd=1, takefocus=0,
            font=("微软雅黑", 9), fg="#888888", bg="#fbfbfb",
            activebackground="#f0f0f0", activeforeground="#888888",
            command=lambda: self._do_neural_probe(False))
        self.btn_neural.pack(side="left", padx=(2, 0))
        self._neural_tip = None
        self._neural_tip_text = "在线神经语言状态"
        self.btn_neural.bind("<Enter>", self._neural_tip_show)
        self.btn_neural.bind("<Leave>", lambda e: self._neural_tip_hide())

        # ---- 2026-10-30: PC 朗读输出端下拉 ----
        # 背景: 神经语言路径和 SAPI 路径原先【各自写死】「耳机」端点 —— 外接扬声器
        # 插上后, Windows 里它落在「扬声器(2- Realtek)」端点, 代码却一直往耳机端点送,
        # 声音只能从电脑自带喇叭出来。这里让用户直接选端点, 并当场试听验一次。
        ttk.Label(sf, text="输出:").pack(side="left", padx=(8, 2))
        self.audio_out_var = tk.StringVar(value="")
        self.audio_out_combo = ttk.Combobox(sf, state="readonly", width=18,
                                            textvariable=self.audio_out_var)
        self.audio_out_combo.pack(side="left", padx=2)
        self._audio_out_items = [("", "跟随系统默认")]
        try:
            import neural_speaker as _ns
            for _i, _n, _sr in _ns.list_outputs():
                self._audio_out_items.append((_n, _n))
        except Exception:
            pass
        self.audio_out_combo.configure(values=[x[1] for x in self._audio_out_items])
        _cur = str(self.cfg.get("audio_output", "") or "").strip()
        _idx = 0
        for _k, (_v, _l) in enumerate(self._audio_out_items):
            if _v and _v == _cur:
                _idx = _k
                break
        self.audio_out_combo.current(_idx)
        self.audio_out_combo.bind("<<ComboboxSelected>>", self._on_audio_out_selected)
        ttk.Button(sf, text="试听", width=6,
                  command=self._do_test_tone).pack(side="left", padx=(2, 0))

        # ---- 2026-10-29 执行范围行(取代旧「☑ 只跑选中」) ----
        sf2 = ttk.Frame(right); sf2.pack(fill="x", pady=(2, 0))
        ttk.Label(sf2, text="执行范围:").pack(side="left")
        self.scope_var = tk.StringVar(value=SCOPE_ALL)
        self.scope_combo = ttk.Combobox(sf2, state="readonly", width=14, textvariable=self.scope_var)
        self.scope_combo.pack(side="left", padx=4)
        self.scope_combo.bind("<<ComboboxSelected>>", lambda _e: self._on_scope_change())
        self.scope_info = ttk.Label(sf2, text="", foreground="#666"); self.scope_info.pack(side="left", padx=2)
        self.eta_lbl = ttk.Label(sf2, text="", foreground="#0a7d28"); self.eta_lbl.pack(side="right")
        # 保留 sel_only 变量(旧逻辑里被多处读取), 但不再绑定任何控件 —— 执行范围由下拉决定
        self.sel_only = tk.BooleanVar(value=False)

        # ---- 断点提示条(只在有断点时出现; 主按钮文字固定, 不再变脸) ----
        self.resume_bar = ttk.Frame(right)
        self.resume_lbl = ttk.Label(self.resume_bar, text="", foreground="#8a5a00")
        self.resume_lbl.pack(side="left")
        self.btn_resume = ttk.Button(self.resume_bar, text="继续压测", command=self._resume,
                                     width=10, state="disabled")
        self.btn_resume.pack(side="left", padx=(10, 2))
        # 沿用旧属性名 btn_restart, 这样历史代码里的 enable/disable 不用逐个改
        self.btn_restart = ttk.Button(self.resume_bar, text="重头跑", command=self._restart,
                                      width=8, state="disabled")
        self.btn_restart.pack(side="left", padx=2)

        ctl = ttk.Frame(right); ctl.pack(fill="x", pady=4)
        # 2026-10-29: 按钮语义固定 —— 「开始压测」任何时刻都是"按当前执行范围从头跑",
        # 不再根据有无断点改名叫「继续压测」; 要续跑请点上方提示条里的「继续压测」。
        self.btn_run = ttk.Button(ctl, text="▶ 开始压测", command=self._start); self.btn_run.pack(side="left", padx=(0, 6))
        self.btn_stop = ttk.Button(ctl, text="■ 停止", command=self._stop, state="disabled"); self.btn_stop.pack(side="left")
        self.progress = ttk.Progressbar(ctl, mode="determinate"); self.progress.pack(side="left", fill="x", expand=True, padx=8)
        self.prog_lbl = ttk.Label(ctl, text="0/0"); self.prog_lbl.pack(side="left")

        # 2026-11-07: 打包顺序有讲究 —— 底部区(日志+翻译进度、结果按钮)先 pack(side="bottom",
        # expand=False, 保持固定高度), 结果表最后 pack(top, expand=True) 吃剩余空间。
        # Tk 按 pack 顺序分配: 窗口偏矮时让位的是结果表(可滚动), 日志和翻译进度绝不被挤出窗口
        # (原来日志排在最后且 expand, 窗口偏矮时整块消失)。
        lf2 = ttk.LabelFrame(right, text="实时日志"); lf2.pack(side="bottom", fill="both", expand=False, pady=(4, 0))
        # 2026-11-07: 日志框底部一条「翻译进度」栏(用户要求: 翻译到哪个语种要一眼可见)。
        # 后台线程通过 ui_queue 发 ("trprog",(已完成语种数, 语种总数, 文案)) 更新, 不直接碰 Tk。
        # 2026-11-07 下午: 不翻译时整栏隐藏 —— 初始不 pack, 收到进行中的事件才显示,
        # 完成后停 2 秒让人看清结果再自动收起(用户要求"没有的时候就隐藏掉")。
        trf = ttk.Frame(lf2)
        self.trf = trf
        # 文字放左(信息优先, 窄窗口先压进度条而不是把文字截断), 进度条吃剩余宽度
        self.tr_lbl = ttk.Label(trf, text="翻译进度：空闲", font=("微软雅黑", 8))
        self.tr_lbl.pack(side="left", padx=(0, 8))
        self.tr_bar = ttk.Progressbar(trf, mode="determinate", maximum=1, value=0)
        self.tr_bar.pack(side="left", fill="x", expand=True)
        # 2026-10-18: height 9→12（语言控件并入 PC朗读行后省出一行，多显示 3 行日志）
        # 2026-11-07: 12→9, 腾出的高度给上面那条进度栏
        self.logbox = scrolledtext.ScrolledText(lf2, height=9, font=("Consolas", 9),
                                                bg="#1e1e1e", fg="#d4d4d4", insertbackground="#fff")
        self.logbox.pack(side="top", fill="both", expand=True); self.logbox.configure(state="disabled")
        # 2026-11-07: 日志行数随窗口高度自适应 —— 窗口矮时不留 9 行把结果表挤没,
        # 窗口高时多显示日志。保底给结果表 ~150px, 日志 3~12 行。
        self._right_panel = right
        self._log_lines = 9
        right.bind("<Configure>", self._fit_log_height, add="+")

        rb = ttk.Frame(right); rb.pack(side="bottom", fill="x")
        ttk.Button(rb, text="导出CSV", command=self._export_csv).pack(side="right")
        self._btn_report = ttk.Button(rb, text="生成问题提报", command=self._gen_fail_report)
        self._btn_report.pack(side="right", padx=4)
        ttk.Button(rb, text="清空结果", command=self._clear_results).pack(side="right", padx=4)
        self.summary_lbl = ttk.Label(rb, text="", font=("微软雅黑", 9, "bold")); self.summary_lbl.pack(side="left")

        tf = ttk.LabelFrame(right, text="结果"); tf.pack(side="top", fill="both", expand=True, pady=4)
        cols = ("seq", "cmd", "status", "detail")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=8)
        for c, w, t in [("seq", 60, "序号"), ("cmd", 200, "指令"), ("status", 70, "结果"), ("detail", 480, "判定详情")]:
            self.tree.heading(c, text=t); self.tree.column(c, width=w, anchor="w")
        tsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tsb.set); self.tree.pack(side="left", fill="both", expand=True); tsb.pack(side="right", fill="y")
        self.tree.tag_configure("PASS", background="#e6ffed"); self.tree.tag_configure("FAIL", background="#ffecec")
        self.tree.tag_configure("NO_RESP", background="#fff7e6"); self.tree.tag_configure("ERR", background="#ffecec")
        # 2026-10-29: 双击结果行 -> 左侧指令列表定位到那一条(结果反查指令)
        self.tree.bind("<Double-Button-1>", self._locate_from_result)

    def _fit_log_height(self, event=None):
        """2026-11-07: 右侧面板高度变化时自适应日志行数。
        固定占用(执行参数/执行范围/按钮行/结果按钮 + 内边距)约 267px, 结果表保底 ~200px,
        余下给日志(3~9 行, 封顶 9 行免得日志抢结果表)。窗口拉矮时先缩日志,
        绝不把结果表或进度栏挤没。"""
        if event is not None and getattr(event, "widget", None) is not getattr(self, "_right_panel", None):
            return
        try:
            h = self._right_panel.winfo_height()
            lines = int((h - 520) / 18)
            lines = max(3, min(9, lines))
            if lines != getattr(self, "_log_lines", None):
                self._log_lines = lines
                self.logbox.configure(height=lines)
        except Exception:
            pass

    def _tr_show(self):
        """2026-11-07: 显示翻译进度栏(不翻译时整栏隐藏, 只在收到进行中事件时出现)。"""
        try:
            self._tr_token = getattr(self, "_tr_token", 0) + 1  # 有新任务, 取消还没执行的延迟隐藏
            if not self.trf.winfo_manager():
                self.trf.pack(side="bottom", fill="x", padx=4, pady=(0, 4), before=self.logbox)
        except Exception:
            pass

    def _tr_hide_if(self, tok):
        """翻译完成停 2 秒后收起进度栏; 期间若又开了新翻译任务(token 变了)则不收。"""
        if tok == getattr(self, "_tr_token", None):
            try:
                self.trf.pack_forget()
            except Exception:
                pass

    def _collect_cfg(self):
        def num(var, default):
            try:
                return var.get()
            except Exception:
                return default
        self.cfg.update({
            # 海外车走 USB, IP/端口/auto-connect 已从 GUI 移除(只保留配置兼容)
            "conn_mode": "usb",
            "readback_sec": float(num(self.readback_sec, 6.0)),
            "interval_sec": float(num(self.interval_sec, 1.5)),
            # 2026-10-11: 轮数也收进配置, 下次打开仍是上次的值(至少 1)
            "loop_rounds": max(1, int(num(self.loop_rounds, 1) or 1)),
            "pc_wake_word": self.pc_wake.get().strip(),
            "pc_wait_sec": float(num(self.pc_wait, 6.0)),
            # 唤醒->指令静音间隔(界面暂无控件, 走配置文件/默认值)
            "pc_wake_gap_sec": float(self.cfg.get("pc_wake_gap_sec", 2.0)),
            "inject_mode": str(self.inject_mode.get()),
            "verify_carctrl": bool(self.verify_car.get()),
            "vapi_verify": bool(self.vapi_verify.get()),
            # 2026-10-23: 视觉相关配置项已移除
            # 2026-10-12: 当前语言(下次启动按它加载对应语言模块)
            "lang": self.lang_code,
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

    def _do_devices(self):
        """刷新连接状态标签。

        2026-10-11: 明确语义 —— 该标签只反映【此刻 adb 能不能看到车机】,
        是诊断显示, 不是开跑的前置条件(开跑在 run_batch 里有独立的连接门)。
        启动时会自动跑一次, 不再停在「未检测」让人误会。
        """
        try:
            self.conn_status.configure(text="状态: 检测中…", foreground="#888")
        except Exception:
            pass

        def show(r):
            devs, out = r
            if devs:
                self.conn_status.configure(
                    text="状态: 已连接 → %s（可开跑）" % ", ".join(devs), foreground="#0a7d28")
            else:
                self.conn_status.configure(
                    text="状态: 未检测到车机（现在开跑会被拦截）", foreground="#c00")
            self.log_line("[devices] " + (" | ".join(devs) if devs else "无设备"))
        self._async(lambda: self.engine.devices(), show)

    # ------------------------------------------------------------ 神经语言状态灯

    def _neural_lamp_set(self, color, text, fg="#333"):
        """置状态键。color: 绿#16c60c 在线 / 红#e00000 离线 / 灰#9a9a9a 检测中·已关闭。
        text 只进悬停气泡, 不占版面。"""
        try:
            fg = {"#16c60c": "#0a8a28", "#e00000": "#cc0000"}.get(color, "#888888")
            self.btn_neural.configure(fg=fg, activeforeground=fg)
            self._neural_tip_text = text
        except Exception:
            pass

    def _neural_tip_show(self, _ev=None):
        """悬停气泡: 显示详情(延迟/音色/失败原因), 鼠标移开即消失。"""
        self._neural_tip_hide()
        try:
            tw = tk.Toplevel(self)
            tw.wm_overrideredirect(True)
            tw.wm_geometry("+%d+%d" % (self.btn_neural.winfo_rootx() - 60,
                                       self.btn_neural.winfo_rooty() + 26))
            tk.Label(tw, text=getattr(self, "_neural_tip_text", "") or "在线神经语言状态",
                     justify="left", bg="#ffffe8", relief="solid", borderwidth=1,
                     font=("微软雅黑", 9), wraplength=400, padx=6, pady=4).pack()
            self._neural_tip = tw
        except Exception:
            pass

    def _neural_tip_hide(self):
        t = getattr(self, "_neural_tip", None)
        if t is not None:
            try:
                t.destroy()
            except Exception:
                pass
            self._neural_tip = None

    def _neural_target_voice(self):
        """当前语言应该用的指令音色(探活就探它, 最贴近实跑)"""
        try:
            import neural_speaker
            lp = ACTIVE_LANG_PACK
            code = getattr(lp, "CODE", "") if lp is not None else ""
            if not code:
                code = getattr(self, "lang_code", "") or ""
            return (getattr(lp, "NEURAL_VOICE", "") or "").strip() \
                or neural_speaker.resolve_voice(code, False)
        except Exception:
            return None

    # ---------------------------------------------------------- 朗读输出端(2026-10-30)
    def _audio_out_value(self):
        """下拉当前对应的端点名('' = 跟随系统默认)。"""
        try:
            i = self.audio_out_combo.current()
            if 0 <= i < len(self._audio_out_items):
                return self._audio_out_items[i][0]
        except Exception:
            pass
        return str(self.cfg.get("audio_output", "") or "").strip()

    def _on_audio_out_selected(self, _e=None):
        """切换 PC 朗读输出端点 —— 立刻对已建的 speaker 生效并落盘。"""
        v = self._audio_out_value()
        self.cfg["audio_output"] = v
        try:
            save_json(CONFIG_PATH, self.cfg)
        except Exception:
            pass
        try:
            import neural_speaker
            if v:
                ok, name = neural_speaker.set_output_device(v)
            else:
                ok, name = neural_speaker.set_output_device(None)
            self.log_line("[朗读] 输出端点 → %s%s"
                          % (name, "" if ok else " (指定未命中, 已跟随系统默认)"))
        except Exception as e:
            self.log_line("[朗读] 切换输出端点失败: %s" % str(e)[:80])

    def _do_test_tone(self):
        """往选中的端点播一声提示音 —— 开跑前用耳朵确认外接扬声器真的响。

        为什么必须做: 端点选错时压测照样"跑完"且看起来正常, 只是车机啥也没听见,
        整轮结果全是假 FAIL。一声试听就能在开跑前排掉这个坑。
        """
        v = self._audio_out_value()
        if not v:
            self.log_line("[朗读] 试听: 当前跟随系统默认 → %s" % (self._sys_out_name() or "?"))
        threading.Thread(target=self._test_tone_worker, args=(v,), daemon=True).start()

    def _sys_out_name(self):
        try:
            import neural_speaker
            return neural_speaker.default_output_name()
        except Exception:
            return ""

    def _test_tone_worker(self, v):
        try:
            import neural_speaker
            ok, name, info = neural_speaker.play_test_tone(v or None)
        except Exception as e:
            ok, name, info = False, v or "系统默认", str(e)[:100]
        line = "[朗读] 试听%s | 端点=%s | %s" % ("成功" if ok else "失败", name, info)
        try:
            self.after(0, lambda: self.log_line(line))
        except Exception:
            pass

    def _do_neural_probe(self, quiet=True):
        """后台探活一次, 结果驱动状态灯。quiet=True 时不写日志(定时轮询用)。"""
        if getattr(self, "_neural_probing", False):
            return
        self._neural_probing = True
        self._neural_t0 = time.time()
        self._neural_result = None
        self._neural_lamp_set("#9a9a9a", "检测中…", "#888")
        voice = self._neural_target_voice()

        def worker():
            try:
                import neural_speaker
                r = neural_speaker.probe(timeout=7.0, voice=voice)
            except Exception as e:
                r = {"ok": False, "reason": "模块不可用: %s" % str(e)[:70],
                     "latency_ms": 0, "voice": voice or "?", "cached": 0}
            # 只写普通属性, 绝不在这里碰 Tk —— 跨线程调 after()/configure() 在
            # Windows 上不生效(实测: 结果永远回不来, 灯一直灰), 交给 _neural_tick 取。
            self._neural_result = (r, quiet)

        threading.Thread(target=worker, daemon=True).start()

    def _neural_tick(self, ms=400):
        """主线程心跳: 取回探活结果 / 跑测中的即时红灯。Tk 操作只在这里做。"""
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        try:
            pend = getattr(self, "_neural_result", None)
            if pend is not None:
                self._neural_result = None
                self._neural_probe_done(pend[0], pend[1])
            red = getattr(self, "_neural_red_pending", None)
            if red is not None:
                self._neural_red_pending = None
                self._neural_force_red(red)
            # 2026-10-29: 神经语言自愈 / 实际通道上报 —— 去重后只在变化时刷界面
            if getattr(self, "_neural_recover_pending", False):
                self._neural_recover_pending = False
                self._neural_red_shown = False
                self._neural_lamp_set(
                    "#16c60c",
                    "✅ 网络已恢复, 已切回在线神经语言\n" + self._neural_path_text(),
                    "#0a7d28")
            used = getattr(self, "_neural_used_pending", None)
            if used is not None:
                self._neural_used_pending = None
                if used != getattr(self, "_neural_last_used", None):
                    self._neural_mark_used(used)
            # 兜底: 探活线程卡死(超 20s)也要给个交代, 不能一直灰着
            if getattr(self, "_neural_probing", False) \
                    and time.time() - getattr(self, "_neural_t0", 0) > 20:
                self._neural_probing = False
                self._neural_probe_done(
                    {"ok": False, "reason": "探活卡住(>20s 无响应)",
                     "latency_ms": 20000, "voice": "?", "cached": 0}, True)
        except Exception:
            pass
        self.after(ms, self._neural_tick, ms)

    def _neural_probe_done(self, r, quiet=True):
        self._neural_probing = False
        if not bool(self.cfg.get("use_neural_tts", True)):
            self._neural_lamp_set(
                "#9a9a9a",
                "已关闭(配置 use_neural_tts=false) → 走本地 SAPI", "#666")
            return
        if r.get("ok"):
            # 2026-10-29: 探活成功 = 网络回来了, 必须【立刻解除熔断】, 否则会出现
            #   "灯是绿的、实际还在念本地" 的假在线(本次要修的核心体感问题)。
            # 旧写法只管刷灯, 跑测里的 speaker 还卡在 15~120s 的冷却里。
            self._speaker_neural_reset(quiet)
            try:
                import neural_speaker
                h = neural_speaker.health()
            except Exception:
                h = {}
            self._neural_lamp_set(
                "#16c60c",
                "在线 · %dms · 音色 %s\n%s"
                % (r.get("latency_ms", 0), r.get("voice", "?"),
                   self._neural_path_text(h)),
                "#0a7d28")
        else:
            cached = r.get("cached", 0)
            extra = ("；本地缓存 %d 条仍可朗读" % cached) if cached else ""
            self._neural_lamp_set(
                "#e00000",
                "离线 · %s%s → 已回落本地 SAPI, 非英语语种会念错\n"
                "(网络恢复后会每 60s 自动重试; 想立刻切回请点此按钮)"
                % (r.get("reason", "未知"), extra), "#c00")
        if not quiet:
            self.log_line("[神经语言] " + ("在线 %dms, 音色 %s" % (
                r.get("latency_ms", 0), r.get("voice", "?"))
                if r.get("ok") else "离线: %s" % r.get("reason", "?")))

    # ---- 2026-10-29: 网络恢复->切回神经语言 的三处接线 ----
    def _speaker_neural_reset(self, quiet=True):
        """通知在跑/已建的 speaker: 熔断解除, 下一条走神经语言。"""
        sp = getattr(self, "_speaker", None)
        if sp is None:
            return False
        try:
            was = sp.neural_reset()
            if was and not quiet:
                self.log_line("[神经语言] 已解除回落锁定, 下一条指令起恢复在线神经语言")
            return was
        except Exception:
            return False

    def _neural_path_text(self, h=None):
        """气泡里的"当前实际朗读通道"一行 —— 灯色之外给用户一个可核对的事实。"""
        sp = getattr(self, "_speaker", None)
        st = sp.neural_state() if sp is not None else {}
        last = st.get("last") or "-"
        word = {"neural": "在线神经语言", "sapi": "本地 SAPI",
                "neural(cached)": "在线神经语言(本地缓存)",
                "unavailable": "不可用"}.get(last, last)
        line = "实际朗读: %s" % word
        if not st.get("avail", True):
            line += "（回落中 · %.0fs 后自动重试）" % (st.get("cool") or 0)
        return line

    def _neural_mark_used(self, engine):
        """跑测线程每念完一句, 把实际通道丢给主线程刷新灯/气泡。"""
        self._neural_last_used = engine
        if str(engine).startswith("neural"):
            self._neural_red_shown = False
            self._neural_lamp_set("#16c60c", "在线 · 神经语言朗读中\n" + self._neural_path_text(),
                                  "#0a7d28")

    def _neural_force_red(self, reason):
        """跑测途中合成失败 → 立刻亮红灯(不等下一次轮询)。

        reason 可能是 tuple (原因, fresh): fresh=False 表示熔断期内重复失败, 不刷屏。
        """
        fresh = True
        if isinstance(reason, (tuple, list)) and reason:
            reason, fresh = (list(reason) + [True])[:2]
        if not fresh and getattr(self, "_neural_red_shown", False):
            return
        self._neural_red_shown = True
        self._neural_lamp_set(
            "#e00000",
            "刚刚合成失败, 已回落本地 SAPI · %s\n(网络恢复后会自动切回)"
            % str(reason)[:60], "#c00")

    def _neural_probe_loop(self, ms=60000):
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        try:
            self._do_neural_probe(True)
        except Exception:
            pass
        self.after(ms, self._neural_probe_loop, ms)

    def _refresh_cmd_list(self):
        # 2026-10-29: 支持搜索筛选。行号仍是"指令在总表里的第几条"(不变),
        # 但列表第 i 行对应的 commands 下标记在 self._view_idx 里, 供选中/编辑/删除映射。
        kw = (getattr(self, "cmd_filter", "") or "").strip().lower()
        self.cmd_list.delete(0, "end")
        self._view_idx = []
        for i, c in enumerate(self.commands):
            en = cmd_en(c); zh = cmd_zh(c)
            if kw and kw not in ("%s %s" % (en, zh)).lower():
                continue
            self._view_idx.append(i)
            # 2026-11-05: 待译条目(英文新增、本语种还没翻)在列表里明确标出来,
            # 否则它 cmd 为空, 跑测时会被静默跳过, 人不知道少了一条。
            tag = "【待译】" if (isinstance(c, dict) and c.get("pending")) else ""
            line = "%3d. %s%s" % (i + 1, tag, en)
            if zh:
                line += "   ｜ " + zh
            self.cmd_list.insert("end", line)
        total = len(self.commands); shown = len(self._view_idx)
        try:
            self.count_lbl.configure(
                text=("共 %d 条" % total) if shown == total else ("筛出 %d / 共 %d 条" % (shown, total)))
        except Exception:
            pass
        self._refresh_scope_info()

    # ---------- 2026-10-29: 列表行 <-> 指令下标 ----------
    def _sel_cmd_indices(self):
        """当前列表选中行 -> commands 下标列表(升序)。筛选后行号会错位, 必须走映射。"""
        view = getattr(self, "_view_idx", None) or []
        out = []
        for r in self.cmd_list.curselection():
            r = int(r)
            if not view:
                out.append(r)
            elif 0 <= r < len(view):
                out.append(view[r])
        return sorted(set(out))

    def _view_pos(self, cmd_idx):
        """commands 下标 -> 列表行号; 被筛掉时返回 None。"""
        view = getattr(self, "_view_idx", None) or []
        if not view:
            return cmd_idx if 0 <= cmd_idx < self.cmd_list.size() else None
        try:
            return view.index(cmd_idx)
        except ValueError:
            return None

    def _locate_cmd(self, cmd_idx, err_tpl=None):
        """在列表里选中并滚动到某条指令。被搜索条件筛掉时先自动清掉搜索再定位,
        否则会出现"提示已添加, 但列表里看不见"的错觉。"""
        pos = self._view_pos(cmd_idx)
        if pos is None:
            self.cmd_filter = ""
            try:
                self.search_var.set("")
            except Exception:
                pass
            self._refresh_cmd_list()
            pos = self._view_pos(cmd_idx)
        if pos is None:
            if err_tpl:
                self.log_line("[提示] " + (err_tpl % (cmd_idx + 1)))
            return
        try:
            self.cmd_list.selection_clear(0, "end")
            self.cmd_list.selection_set(pos)
            self.cmd_list.activate(pos)
            self.cmd_list.see(pos)
        except Exception as e:
            if err_tpl:
                self.log_line("[提示] " + (err_tpl % (cmd_idx + 1)) + ": %s" % e)

    def _on_search_change(self):
        kw = (self.search_var.get() or "").strip()
        if kw == (getattr(self, "cmd_filter", "") or ""):
            return
        self.cmd_filter = kw.lower()
        self._refresh_cmd_list()
        if kw:
            self.log_line("[搜索] “%s” -> 命中 %d 条（Esc 或清空恢复全部）" % (kw, len(self._view_idx)))

    # ---------- 2026-10-29: 执行范围 ----------
    def _scope_counts(self):
        """各范围当前各有多少条, 用于下拉文字与右侧提示。"""
        total = len(self.commands)
        n_sel = len(self._sel_cmd_indices())
        n_fail = len([i for i in self._failed_idx if 0 <= i < total])
        n_new = len([i for i in range(total) if i not in self._ran_idx])
        return {SCOPE_ALL: total, SCOPE_SEL: n_sel, SCOPE_FAIL: n_fail, SCOPE_NEW: n_new}

    def _scope_items(self):
        """按当前执行范围算出 (序号, 指令) 列表。"""
        scope = str(self.scope_var.get() or SCOPE_ALL).split(" (")[0].strip()
        total = len(self.commands)
        if scope == SCOPE_SEL:
            idxs = self._sel_cmd_indices()
        elif scope == SCOPE_FAIL:
            idxs = sorted(i for i in self._failed_idx if 0 <= i < total)
        elif scope == SCOPE_NEW:
            idxs = [i for i in range(total) if i not in self._ran_idx]
        else:
            idxs = list(range(total))
        return [(i + 1, self.commands[i]) for i in idxs if 0 <= i < total]

    def _refresh_scope_info(self):
        """刷新下拉选项文字(带条数)、右侧统计与预计耗时。"""
        try:
            counts = self._scope_counts()
            vals = ["%s (%d)" % (s, counts.get(s, 0)) for s in SCOPE_ORDER]
            cur = str(self.scope_var.get() or SCOPE_ALL).split(" (")[0].strip()
            self.scope_combo.configure(values=vals)
            self.scope_combo.set("%s (%d)" % (cur, counts.get(cur, 0)))
            self.scope_info.configure(
                text="全部 %d ｜ 选中 %d ｜ 上次失败 %d ｜ 未跑 %d"
                     % (counts[SCOPE_ALL], counts[SCOPE_SEL], counts[SCOPE_FAIL], counts[SCOPE_NEW]))
            self._refresh_eta()
        except Exception:
            pass

    def _refresh_eta(self):
        """预计耗时: 条数 x 轮数 x 单条耗时。只作量级提示, 不承诺精确。"""
        try:
            n = len(self._scope_items()); rounds = max(1, int(self.loop_rounds.get() or 1))
            readback = float(self.readback_sec.get() or 0.0)
            interval = float(self.interval_sec.get() or 0.0)
            # 单条 = 唤醒+合成+播放的固定开销(约 4s) + 跟读等待 + 指令间隔
            per = 4.0 + readback + interval
            secs = n * rounds * per
            if secs <= 0:
                self.eta_lbl.configure(text="")
            elif secs < 60:
                self.eta_lbl.configure(text="预计 %d 秒" % int(secs))
            elif secs < 3600:
                self.eta_lbl.configure(text="预计 %d 分钟" % max(1, int(secs / 60)))
            else:
                self.eta_lbl.configure(text="预计 %d 小时 %d 分" % (secs // 3600, (secs % 3600) // 60))
        except Exception:
            pass

    def _on_scope_change(self):
        """切换执行范围 = 改了"跑哪些", 旧断点失效(与旧「只跑选中」一致)。"""
        if self.engine.running:
            return
        self._drop_resume_if_any("执行范围已切换")
        self._refresh_scope_info()
        # 2026-11-07: 用户反馈"切范围后看不出生效"。范围只决定【下一轮跑哪些】;
        # 左侧指令列表恒为全表、右侧结果表恒为上一轮结果, 均不随范围变化。
        # 切换时打一行日志 + 刷新统计行, 让"生效"有可见凭据。
        try:
            cur = str(self.scope_var.get() or SCOPE_ALL).split(" (")[0].strip()
            n = len(self._scope_items())
            self.log_line("[执行范围] 已切换为「%s (%d 条)」 —— 下一轮开跑按此范围执行; "
                          "左侧列表=全表、右侧结果表=上一轮结果, 均不随范围变化" % (cur, n))
        except Exception:
            pass

    def _snapshot_disk_ids(self):
        """记录当前语种磁盘文件的 id 集合快照。用于区分「外部新增」和「本会话自己的删除」。"""
        try:
            rows = load_json(self._cmdfile(), None)
            if isinstance(rows, list):
                self._disk_ids_snapshot = {str(r.get('id')) for r in rows
                                           if isinstance(r, dict) and r.get('id')}
        except Exception:
            pass

    def _persist_commands(self, force=False):
        # 2026-10-12: 英文存历史 commands_overseas.json; 其他语言存 commands_<code>.json,
        # 两套指令表互不覆盖。
        # 2026-11-05: 加「磁盘已被外部改动」保护。原来是无条件覆盖 —— GUI 开着的时候
        # 用命令行脚本 / 另一个实例改过文件, 这边的旧内存就会把别处新增的用例静默吃掉,
        # 而且 id 是按「磁盘最大 id+1」分配的, 一旦磁盘被回退, 新用例会复用别人用过的 id
        # (同 id 两句话 = sig/expect 错配, 是最危险的一类损坏)。
        # 2026-11-05 二修(实测): 原版把「本会话自己刚删的条目」也当成外部改动 ->
        # 每次删除都弹窗、点"是"就撤销删除, 删除永远不生效。现用快照区分:
        # 磁盘有、内存没有、且加载时快照里也没有的, 才是真外部改动。
        path = self._cmdfile()
        if not force:
            try:
                disk = load_json(path, None)
                if isinstance(disk, list):
                    mine = {str(c.get('id')) for c in self.commands
                            if isinstance(c, dict) and c.get('id')}
                    theirs = {str(r.get('id')) for r in disk
                              if isinstance(r, dict) and r.get('id')}
                    lost = theirs - mine
                    if getattr(self, '_disk_ids_snapshot', None) is not None:
                        lost -= self._disk_ids_snapshot
                    lost = sorted(lost)
                    if lost:
                        if messagebox.askyesno(
                                "磁盘已被外部修改",
                                "磁盘上的指令表里有 %d 条不在你当前列表里：\n%s\n\n"
                                "继续保存会用当前列表覆盖，这几条会被删掉，\n"
                                "还可能让新用例复用它们的 id（同 id 两句话 = 判据错配）。\n\n"
                                "是 —— 重新载入磁盘版本（放弃本次未保存的改动）\n"
                                "否 —— 仍然用当前列表覆盖"
                                % (len(lost), '、'.join(lost[:6]) + (' …' if len(lost) > 6 else ''))):
                            self.commands = self._load_lang_commands(self.lang_code)
                            self._refresh_cmd_list()
                            self.log_line("[保护] 磁盘有 %d 条外部改动(%s)，已重新载入，未覆盖"
                                          % (len(lost), '、'.join(lost[:4])))
                            return
                        self.log_line("[警告] 强行覆盖：磁盘上 %s 这几条被当前列表覆盖"
                                      % ('、'.join(lost[:4])))
            except Exception as e:
                self.log_line("[警告] 保存前无法比对磁盘(%s)，按原逻辑覆盖" % e)
        save_json(path, self.commands); self._refresh_cmd_list()
        self._snapshot_disk_ids()
        # 指令列表变了, 旧断点作废
        if self._paused_items is not None and not self.engine.running:
            self._reset_resume(silent=True)

    # ---------- 2026-10-12 新增: 多语言切换 ----------
    def _cmdfile(self):
        """当前语言的指令表文件(英文=历史文件; 其他=每语言独立文件)。"""
        if self.lang_code == DEFAULT_LANG_CODE:
            return COMMANDS_PATH
        return os.path.join(APP_DIR, "commands_%s.json" % self.lang_code)

    def _load_lang_commands(self, code):
        """加载某语言指令表, 并更新磁盘 id 快照(供 _persist_commands 区分外部改动/本会话删除)。
        实际加载逻辑见 _load_lang_commands_impl。"""
        cmds = self._load_lang_commands_impl(code)
        # 2026-11-05 修: 英文缓存必须随磁盘刷新。原来 _en_commands 只在启动时固化一次,
        # 同步新增(写了磁盘)之后切走再切回英文, 界面回退到旧缓存 -> 新加的"消失";
        # 且此时任何一次保存都会把磁盘上的新条目覆盖掉。
        if code == DEFAULT_LANG_CODE and cmds:
            self._en_commands = cmds
        try:
            if code == DEFAULT_LANG_CODE:
                path = COMMANDS_PATH
            else:
                path = os.path.join(APP_DIR, "commands_%s.json" % code)
            rows = load_json(path, None)
            if isinstance(rows, list):
                self._disk_ids_snapshot = {str(r.get('id')) for r in rows
                                           if isinstance(r, dict) and r.get('id')}
        except Exception:
            pass
        return cmds

    def _load_lang_commands_impl(self, code):
        """加载某语言指令表: 优先 commands_<code>.json(用户增删改过的),
        没有则用语言包 COMMANDS 做种子并落盘。英文走调用方历史逻辑。

        2026-10-14 修(实测坑): commands_<code>.json 是"一次性种子", 生成后会【屏蔽】
        语言包 COMMANDS 的后续修改 —— 改完语言包跑测仍用旧指令, 且旧指令在
        EXPLICIT_CMD_MAP(按语言包建的)里查不到 -> 静默掉进软判定, 硬判定列全空。
        修法: 发现"语言包里有、JSON 里没有"的指令 -> 说明语言包更新过,
        自动按语言包重建(旧文件先备份), 并在日志里说明。"""
        if code == DEFAULT_LANG_CODE:
            cmds = load_json(COMMANDS_PATH, None)
            if isinstance(cmds, list) and cmds:
                return [norm_cmd(x) for x in cmds]
            return [norm_cmd(x) for x in (self._bootstrap_from_xlsx() or list(SEED_COMMANDS))]
        path = os.path.join(APP_DIR, "commands_%s.json" % code)
        pack = load_lang_pack(code)
        seed = [norm_cmd(c) for c in (getattr(pack, "COMMANDS", None) or [])] if pack else []
        cmds = load_json(path, None)
        if isinstance(cmds, list) and cmds:
            # 2026-10-29 修(实测坑): 只在 JSON 条数【少于】语言包时才按语言包重建。
            # 旧逻辑是「语言包里有、JSON 里没有 -> 重建」, 本意是语言包更新后能自动带过来,
            # 但它会把用户【扩充后】的指令表反向打回语言包的规模 —— 实测: 各语言指令表已从 74 条
            # 扩到 192 条(以英文基准覆盖), 一切语言就被砍回 74 条, 扩展成果凭空消失。
            # 现在以"条数"为准: JSON 更全 -> 信任 JSON; JSON 更少(说明语言包扩了) -> 才重建。
            if len(cmds) < len(seed):
                bak = "%s.bak_%s" % (path, time.strftime("%Y%m%d_%H%M%S"))
                try:
                    shutil.copy(path, bak)
                except Exception:
                    pass
                save_json(path, seed)
                self.log_line("[语言] 语言包指令表条数更多(%d > %d), 已按语言包重建; 旧表备份 %s"
                              % (len(seed), len(cmds), os.path.basename(bak)))
                return seed
            return [norm_cmd(x) for x in cmds]
        if seed:
            save_json(path, seed)
        return seed

    def _on_lang_selected(self, _e=None):
        code = None
        try:
            idx = self.lang_combo.current()
            if 0 <= idx < len(self._lang_items):
                code = self._lang_items[idx][0]
        except Exception:
            code = None
        if not code or code == self.lang_code:
            return
        self._switch_lang(code)

    def _switch_lang(self, code):
        """切换语言: 换语言包(词表 rebind) + 换指令表 + 唤醒词跟随语言包。
        英文指令表常驻内存/独立文件, 来回切换不丢; 引擎核心零改动。"""
        pack = load_lang_pack(code)
        if pack is None:
            self.log_line("[语言] 找不到语言模块 %s, 未切换" % code)
            return
        # 1) 英文指令表先存住(只有从英文切出时才需要)
        if self.lang_code == DEFAULT_LANG_CODE and self._en_commands is None:
            self._en_commands = self.commands
        # 2) 应用词表(全局 rebind, 各判定函数调用时生效)
        apply_lang_pack(pack)
        # 3) 换指令表
        if code == DEFAULT_LANG_CODE:
            # 2026-11-05 修: 切回英文一律重读磁盘(磁盘是唯一权威), 不再用启动时的旧缓存;
            # 否则同步/脚本新增的条目在切回来之后"消失", 下次保存还会被旧缓存覆盖回去。
            self.commands = self._load_lang_commands(code) or self._en_commands or self.commands
        else:
            self.commands = self._load_lang_commands(code)
        self.lang_code = code
        # 4) 唤醒词跟随语言包(用户之后还可手动改)
        wake = (getattr(pack, "WAKE_WORD", "") or "").strip()
        if wake:
            self.pc_wake.set(wake)
        # 5) 存配置 + 刷新
        self.cfg["lang"] = code
        self.cfg["tts_lang"] = code      # 兼容旧字段(PcSpeaker 以语言包 hints 为准)
        save_json(CONFIG_PATH, self.cfg)
        # 下拉框显示同步(否则界面还停在旧语言)
        try:
            for _i, (_c, _l) in enumerate(self._lang_items):
                if _c == code:
                    self.lang_combo.current(_i)
                    break
        except Exception:
            pass
        # 2026-10-29: 换了语言=换了一整张指令表, 旧的失败集/已跑集下标全部失效, 必须清空
        self._failed_idx = set(); self._ran_idx = set()
        self.cmd_filter = ""
        try:
            self.search_var.set("")
        except Exception:
            pass
        self._refresh_cmd_list()
        # 指令列表变了, 旧断点作废
        if self._paused_items is not None and not self.engine.running:
            self._reset_resume(silent=True)
        self.log_line("[语言] 已切换到 %s(%s): 指令 %d 条; 唤醒词=%s" % (
            getattr(pack, "NAME_ZH", code), code, len(self.commands),
            self.pc_wake.get() or "(空)"))
        self._update_translate_btn()
        # 2026-11-05: 切语种时直接报「本语种与基准差哪几条」。
        # 不然在英文表删了一条、其他语种还留着一条, 界面上看不出区别, 只会觉得"没同步"。
        try:
            base = load_json(COMMANDS_PATH, None) or []
            b_ids = [str(r.get('id')) for r in base if isinstance(r, dict) and r.get('id')]
            m_ids = [str(c.get('id')) for c in self.commands
                     if isinstance(c, dict) and c.get('id')]
            only_b = [i for i in b_ids if i not in set(m_ids)]
            only_m = [i for i in m_ids if i not in set(b_ids)]
            if only_b or only_m:
                self.log_line(
                    "[未同步] 本语种与英文基准不一致：基准多 %d 条%s；本语种多 %d 条%s"
                    "（需要时在英文表右键「同步选中到全部语种」补齐，或 add_case.py --del-id 删除）"
                    % (len(only_b), ('（%s）' % '、'.join(only_b[:5])) if only_b else '',
                       len(only_m), ('（%s）' % '、'.join(only_m[:5])) if only_m else ''))
        except Exception:
            pass
        # 非英文时提醒: PC 没装对应语言 voice 的话 speak 模式念不准
        # 2026-10-29: 启用在线神经语言(use_neural_tts)后, 朗读不走 SAPI voice,
        #   此告警属误报(它只会看到 SAPI 默认音色, 如中文 Huihui)。
        #   改为: 神经可用 → 报实际神经音色; 神经不可用 → 才回到"请装语言包"的旧提示。
        if code != DEFAULT_LANG_CODE:
            try:
                sp = PcSpeaker(lang=code)
                nv = wv = ""
                if getattr(sp, "use_neural", False):
                    try:
                        import neural_speaker
                        nv = neural_speaker.resolve_voice(code, False) or ""
                        wv = neural_speaker.resolve_voice(code, True) or ""
                    except Exception:
                        nv = ""
                if nv:
                    self.log_line("[语言] 在线神经语言已启用: %s 指令音色=%s, 唤醒音色=%s "
                                  "(无需装 Windows 语言包)" % (code, nv, wv or "?"))
                else:
                    vn = getattr(sp, "voice_name", "") or ""
                    if sp.ok and not any(k in vn for k in (getattr(pack, "VOICE_HINTS", None) or ())):
                        self.log_line("[语言] ⚠️ PC 当前朗读 voice 是「%s」, 不是 %s voice —— "
                                      "speak(电脑朗读)模式念不准; 请装 Windows 对应语言包, "
                                      "或改用「人工抽检」模式" % (vn or "?", code))
            except Exception:
                pass
        # 语言换了 → 目标音色也换了, 重探一次让状态灯反映新语种能不能用
        try:
            self.after(60, lambda: self._do_neural_probe(True))
        except Exception:
            pass

    # ---------- 2026-10-11 新增: 列表选择的"出口" ----------
    # 背景: cmd_list 是 selectmode="extended" 且铺满无空白区, 单击任意条目都会选中它,
    # 单击已选中的条目只是"只选它", 无法取消 ⇒ 鼠标永远回不到"一条都不选"。
    def _clear_selection(self):
        """清空指令列表的选中(相当于回到"一条都没选")。"""
        try:
            self.cmd_list.selection_clear(0, "end")
            self.log_line("[选择] 已清空选中（当前 0 条）")
        except Exception as e:
            self.log_line("[选择] 清空失败: %s" % e)
        # ⚠️ 程序化改选择【不会】触发 <<ListboxSelect>>(实测: 鼠标点击才触发),
        # 所以这里必须手动补一次, 否则按 Esc 清空后断点不会作废。
        self._on_sel_change()

    def _select_all(self):
        """全选指令列表。"""
        try:
            self.cmd_list.selection_set(0, "end")
            self.log_line("[选择] 已全选 %d 条" % self.cmd_list.size())
        except Exception as e:
            self.log_line("[选择] 全选失败: %s" % e)
        self._on_sel_change()          # 同上: 程序化改选择不会触发虚拟事件

    def _build_cmd_menu(self):
        """指令列表的右键菜单(清空选择/全选/编辑/删除)。

        2026-11-05: 「同步选中到全部语种」只属于英文(基准)表 —— 其他语种没有"同步源头"
        这回事, 菜单保持原样, 不塞用不上的项。所以建两个菜单, 弹窗时按当前语种挑。
        """
        def _common(menu):
            menu.add_command(label="清空选择  (Esc)", command=self._clear_selection)
            menu.add_command(label="全选  (Ctrl+A)", command=self._select_all)
            menu.add_separator()
            menu.add_command(label="编辑选中指令", command=self._edit_cmd)
            menu.add_command(label="删除选中", command=self._del_cmd)

        menu = tk.Menu(self, tearoff=0)
        _common(menu)
        self.cmd_menu = menu                      # 其他语种用这个(与改造前一致)

        menu_en = tk.Menu(self, tearoff=0)
        _common(menu_en)
        menu_en.add_command(label="同步选中到全部语种", command=self._sync_selected_to_all)
        self.cmd_menu_en = menu_en                # 只有英文表用它

        self.cmd_list.bind("<Button-3>", self._popup_cmd_menu)

    def _popup_cmd_menu(self, event):
        m = (self.cmd_menu_en if self.lang_code == DEFAULT_LANG_CODE else self.cmd_menu)
        try:
            m.tk_popup(event.x_root, event.y_root)
        finally:
            try:
                m.grab_release()
            except Exception:
                pass

    # ---------- 2026-10-11「意图优先」: 意图一变就作废断点 ----------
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
        """列表选择变化。

        2026-10-29: 「选中」不再兼任"跑哪些"(那是执行范围下拉的事),
        所以动选择【不会】弄丢断点 —— 只是刷新一下"当前选中(N)"的条数显示。
        """
        if self.engine.running:
            return
        self._refresh_scope_info()

    def _on_intent_change(self, why):
        """(保留旧入口)执行范围切换等"跑哪些"的变化 -> 作废断点。"""
        if self.engine.running:
            return
        self._drop_resume_if_any(why)

    def _add_cmd(self):
        txt = self.new_cmd.get().strip()
        if not txt:
            self.log_line("[提示] 请先在左下「新指令」框输入内容再点加入")
            return
        dup = None
        for _i, _c in enumerate(self.commands):
            if cmd_en(_c) == txt:
                dup = _i
                break
        if dup is not None:
            # 2026-10-14(用户要求): 原来只说"指令已存在", 375 条里根本翻不到。
            # 现在带上「第几条」+ 中文注释, 并【自动在左侧列表里选中并滚动到那一条】。
            zh = cmd_zh(self.commands[dup])
            self.log_line("[提示] 指令已存在: %s  ->  已在第 %d 条%s (左侧已定位)"
                          % (txt, dup + 1, ("  ｜ " + zh) if zh else ""))
            self._locate_cmd(dup, "定位到第 %d 条失败")
            self.new_cmd.set("")
            return
        # 2026-11-05(用户要求): 加一条先弹窗问要不要同步全语种, 不再自动铺 20 个文件。
        #   同步   = 其他 19 个语种追加【待译】, 结构保持对齐
        #   不同步 = 只写当前语种, 属合法的"单语种用例"(自检记一笔[未同步], 不算错)
        if self.lang_code == DEFAULT_LANG_CODE:
            if messagebox.askyesno(
                    "新增指令",
                    "要把这条指令同步到全部语种吗？\n\n"
                    "是 —— 其他 19 个语种追加为【待译】，结构保持对齐\n"
                    "否 —— 只加入英文表，其他语种不动\n\n"
                    "（以后想同步：选中它 -> 右键 ->「同步选中到全部语种」）"):
                if self._sync_new_case(txt):
                    self.new_cmd.set("")
                    _n = len(self.commands)
                    self.log_line("[已添加] %s  ->  第 %d 条 (共 %d 条 ｜ 已同步全部语种)"
                                  % (txt, _n, _n))
                    self._locate_cmd(_n - 1, None)
                    return
                # 同步被拒(某文件结构对不上, add_case 拒写) -> 落到下面只写本地, 不丢输入
            else:
                self.log_line("[提示] %s 只加入英文表（未同步）；check_consistency 会记 1 笔"
                              "「未同步」，属预期，不算错" % txt)
        self.commands.append({"id": self._next_local_id(), "en": txt, "zh": ""})
        self._persist_commands(); self.new_cmd.set("")
        _n = len(self.commands)
        self.log_line("[已添加] %s  ->  第 %d 条 (共 %d 条)" % (txt, _n, _n))
        self._locate_cmd(_n - 1, None)          # 新加的也滚到可见处, 方便核对

    # ---------- 2026-11-05: 新增用例 -> 全语种结构同步 ----------
    def _next_local_id(self):
        """全库下一个 id。必须扫全部语种文件取最大 —— 只看当前表的话,
        两个文件各加一条"不同步"的临时用例就会撞同一个 id。"""
        mx = 0
        for c in self.commands:
            i = str((c or {}).get('id') or '') if isinstance(c, dict) else ''
            if len(i) > 1 and i[0] == 'c' and i[1:].isdigit():
                mx = max(mx, int(i[1:]))
        try:
            import glob as _g
            for p in _g.glob(os.path.join(APP_DIR, 'commands_*.json')):
                if '.bak' in p:
                    continue
                with open(p, encoding='utf-8') as _f:
                    for r in json.load(_f):
                        i = str((r or {}).get('id') or '') if isinstance(r, dict) else ''
                        if len(i) > 1 and i[0] == 'c' and i[1:].isdigit():
                            mx = max(mx, int(i[1:]))
        except Exception:
            pass                                  # 读不到别的文件就退回当前表的最大值
        return 'c%03d' % (mx + 1)

    def _sync_new_case(self, txt, zh=""):
        """英文表新增一条 -> 追加到全部 20 个语种文件(同一位置、同一 id)。
        非英文语种写 pending(待译), 不会被朗读; 英文语种直接可用。
        统一走 add_case.py, 不在这里手写 json（手改单文件 = 错位源头）。"""
        try:
            from add_case import add_case as _ac
        except Exception as e:
            self.log_line("[同步] 载入 add_case.py 失败，退回只写当前语种: %s" % e)
            return False
        try:
            cid = _ac(txt, zh, dry=False)
        except SystemExit as e:
            self.log_line("[同步] 未写入: %s" % (getattr(e, "code", None) or e))
            return False
        except Exception as e:
            self.log_line("[同步] 写入失败，未改动任何文件: %s" % e)
            return False
        # 文件已被外部改动 -> 重新载入, 让界面与磁盘一致
        self.commands = self._load_lang_commands(self.lang_code)
        self._persist_commands()
        self.log_line("[同步] id=%s 已追加到 20 个语种；非英文语种标记为【待译】" % cid)
        return True

    def _sync_selected_to_all(self):
        """把选中用例补同步到其他语种（按 id：已有的跳过，缺的末尾追加，非英文写待译）。
        适合「刚加的时候点了不同步，后来又想要全语种」的回补。以英文(基准)表为源。"""
        if self.lang_code != DEFAULT_LANG_CODE:
            messagebox.showinfo("提示", "同步以英文表为基准 —— 请先把语言切回英文(英国)再操作")
            return
        idxs = self._sel_cmd_indices()
        if not idxs:
            messagebox.showinfo("提示", "先在左侧选中要同步的指令（可 Ctrl/Shift 多选）")
            return
        try:
            from add_case import sync_rows
        except Exception as e:
            messagebox.showerror("同步失败", "载入 add_case.py 失败: %s" % e)
            return
        sel = [self.commands[i] for i in idxs]
        n_new = sync_rows(sel)
        self.commands = self._load_lang_commands(self.lang_code)
        self._persist_commands()
        self._refresh_cmd_list()
        self.log_line("[同步] 选中的 %d 条已补同步：新追加 %d 行；"
                      "非英文语种为【待译】，跑正式批次前先补译文(fill_lang.py)" % (len(sel), n_new))

    def _remap_after_delete(self, removed):
        """删掉几条后, 已记录的下标(失败集/已跑集)要跟着左移, 否则会指到别的指令上。"""
        removed = set(removed)
        def remap(s):
            out = set()
            for i in sorted(s):
                if i in removed:
                    continue
                out.add(i - sum(1 for r in removed if r < i))
            return out
        self._failed_idx = remap(getattr(self, "_failed_idx", set()))
        self._ran_idx = remap(getattr(self, "_ran_idx", set()))

    def _del_cmd(self):
        idxs = self._sel_cmd_indices()
        if not idxs:
            messagebox.showinfo("提示", "先在左侧选中要删除的指令(可 Ctrl/Shift 多选)"); return
        ids = []
        for i in idxs:
            c = self.commands[i]
            ids.append(str(c.get('id')) if isinstance(c, dict) and c.get('id') else None)
        # 2026-11-05 二改: 删除弹窗推广到【所有语种】。原来只在英文(基准)表弹窗, 实测用户
        # 会切错表(英语英国/英语美国长得几乎一样), 在其他语种删除时静默造成结构差。
        # 现在只要选中的 id 在别的语种文件里也存在, 就问一次要不要一起删;
        # 纯单语种用例(id 别处没有)不弹窗, 直接删。
        sync = False
        hit_elsewhere = self._ids_in_other_files(ids)
        if hit_elsewhere:
            sync = messagebox.askyesno(
                "删除指令",
                "选中的 %d 条里有 %d 条在其他语种也存在（%s…）。\n\n"
                "要从全部语种一起删除吗？\n\n"
                "是 —— 所有语种一起删（含已译好的译文）\n"
                "否 —— 只删当前语种，其他保留（自检会记 [未同步]）"
                % (len(idxs), len(hit_elsewhere), '、'.join(sorted(hit_elsewhere)[:4])))
        # 2026-11-05 三改: 同步删除改为【先删磁盘、后刷新界面】。原顺序是先 persist 当前表
        # 再 delete_rows, 中间一旦 persist 触发保护弹窗 / delete_rows 失败, 就停在
        # "基准已删、其他语种没删"的中间态(实测发生过)。
        if sync:
            try:
                from add_case import delete_rows
                res = delete_rows([x for x in ids if x])
            except Exception as e:
                messagebox.showerror("同步删除失败", "已取消, 没有改动任何文件: %s" % e)
                return
            self.commands = self._load_lang_commands(self.lang_code)
            self._failed_idx = set(); self._ran_idx = set()
            self._refresh_cmd_list()
            self.log_line("[删除] 已从 %d 个语种共删除 %d 条（含当前表）"
                          % (len(res), sum(res.values())))
            return
        for i in reversed(idxs):
            del self.commands[i]
        self._remap_after_delete(idxs)
        self._persist_commands()
        self.log_line("[删除] 已从当前语种删除 %d 条（其他语种未动）" % len(idxs))

    def _ids_in_other_files(self, ids):
        """这些 id 有哪些存在于【其他】语种文件里。用于删除前的同步提示。"""
        want = {str(i) for i in ids if i}
        if not want:
            return set()
        mine = os.path.normpath(self._cmdfile()).lower()
        hit = set()
        import glob as _glob
        for p in _glob.glob(os.path.join(APP_DIR, "commands_*.json")):
            if ".bak" in p or os.path.normpath(p).lower() == mine:
                continue
            try:
                rows = load_json(p, None)
            except Exception:
                continue
            if not isinstance(rows, list):
                continue
            for r in rows:
                if isinstance(r, dict) and str(r.get("id")) in want:
                    hit.add(str(r.get("id")))
        return hit

    def _edit_cmd(self, event=None):
        idxs = self._sel_cmd_indices()
        if len(idxs) != 1:
            return
        i = idxs[0]; win = tk.Toplevel(self); win.title("编辑指令 #%d" % (i + 1)); win.transient(self)
        ttk.Label(win, text="指令内容:").pack(padx=10, pady=(10, 2), anchor="w")
        var = tk.StringVar(value=cmd_en(self.commands[i]))
        e = ttk.Entry(win, textvariable=var, width=42); e.pack(padx=10, pady=4); e.focus_set()
        def save():
            v = var.get().strip()
            if v:
                old = self.commands[i]
                # 2026-11-05: 原来整条重建 {"en","zh"}, 会把 id/sig/expect/kind 全洗掉
                # (改个错别字 = 该条硬闭环静默失效)。改为在原条上只改文本。
                row = dict(old) if isinstance(old, dict) else {"zh": cmd_zh(old)}
                row["en"] = v
                if not row.get("zh"):
                    row["zh"] = cmd_zh(old)
                self.commands[i] = row
                self._persist_commands()
            win.destroy()
        ttk.Button(win, text="保存", command=save).pack(pady=8)
        win.bind("<Return>", lambda _: save())

    # ---------- xlsx 读取与中英文拆分(无第三方依赖) ----------
    @staticmethod
    def _xlsx_rows(path):
        """读 xlsx(直接解 zip+xml, 不依赖 openpyxl) -> [{列号: 文本}, ...], 按行给出。
        保留列号, 以便按表头精确定位"英文列/中文列"。"""
        from xml.etree import ElementTree as ET
        import zipfile as _zf
        M = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
        z = _zf.ZipFile(path)
        shared = []
        if 'xl/sharedStrings.xml' in z.namelist():
            root = ET.fromstring(z.read('xl/sharedStrings.xml'))
            for si in root.iter(M + 'si'):
                shared.append(''.join(t.text or '' for t in si.iter(M + 't')))

        def colidx(s):
            n = 0
            for ch in s:
                n = n * 26 + (ord(ch) - 64)
            return n

        rows = []
        # 只取第一个工作表: 固定模板的数据在 Sheet1, 其余(如"填写说明")不该当指令导入
        sheets = sorted([n for n in z.namelist() if re.match(r'xl/worksheets/sheet\d+\.xml', n)],
                        key=lambda n: int(re.search(r'(\d+)\.xml$', n).group(1)))
        for sh in sheets[:1]:
            root = ET.fromstring(z.read(sh))
            byrow = {}
            for c in root.iter(M + 'c'):
                mm = re.match(r'([A-Z]+)(\d+)', c.get('r') or '')
                if not mm:
                    continue
                t = c.get('t'); v = c.find(M + 'v'); isel = c.find(M + 'is'); val = ''
                if t == 's' and v is not None:
                    val = shared[int(v.text)]
                elif isel is not None:
                    val = ''.join(x.text or '' for x in isel.iter(M + 't'))
                elif v is not None:
                    val = v.text or ''
                byrow.setdefault(int(mm.group(2)), {})[colidx(mm.group(1))] = (val or '').strip()
            for r in sorted(byrow):
                if any(byrow[r].values()):
                    rows.append(byrow[r])
        return rows

    # 表头关键词: 用于在"固定模板"里精确认列(避免"备注"等中文列被当成翻译)
    _EN_HDR = re.compile(r'英文|英语|指令|话术|english|command|utterance|phrase|\(英\)|（英）', re.I)
    _ZH_HDR = re.compile(r'中文|汉语|翻译|译文|chinese|translation|meaning|\(中\)|（中）', re.I)

    @classmethod
    def _xlsx_cols(cls, rows):
        """扫描前几行找表头 -> (英文列, 中文列); 两者都认出才采用, 否则 (None,None) 走启发式。
        (要求同时认出, 避免把某条包含"指令"字样的数据行误当表头。)"""
        for row in rows[:4]:
            en_col = zh_col = None
            for col, v in sorted(row.items()):
                v = (v or "").strip()
                if not v:
                    continue
                if cls._ZH_HDR.search(v):
                    if zh_col is None:
                        zh_col = col
                elif cls._EN_HDR.search(v):
                    if en_col is None:
                        en_col = col
            if en_col and zh_col:
                return en_col, zh_col
        return None, None

    @staticmethod
    def _split_en_zh(cells, en_col=None, zh_col=None):
        """一行 -> (英文列表, 中文列表)。
        指定了 en_col/zh_col(=表头认出)时按列取, 最精确;
        否则走启发式: 含汉字->中文列、含字母->英文列, 同格中英混排按第一个汉字切开。
        同一格内可用 换行(ALT+回车) / | / ｜ / 制表符 分隔多条, 中英按下标配对。"""
        if not isinstance(cells, dict):
            cells = dict(enumerate(cells, 1))

        def segs(v):
            return [s.strip() for s in re.split(r'[|\t｜\n\r]', (v or "")) if s.strip()]

        if en_col or zh_col:                       # 固定模板: 按表头指定的列取
            ens, zhs = [], []
            for s in segs(cells.get(en_col, "")):
                m = re.search(r'[\u4e00-\u9fff]', s)
                if m:                              # 该格中英混排 -> 前半英文 / 后半中文
                    left, right = s[:m.start()].strip(), s[m.start():].strip()
                    if left and re.search(r'[A-Za-z]', left):
                        ens.append(left); zhs.append(right)
                    elif right or s:
                        zhs.append(right or s)     # 纯中文: 不算英文指令
                    continue
                if re.search(r'[A-Za-z]', s):      # 纯英文才收(含汉字的说明文一律不要)
                    ens.append(s); zhs.append("")
            if zh_col:                             # 中文列优先, 按下标覆盖/补齐
                zc = segs(cells.get(zh_col, ""))
                for i in range(len(ens)):
                    if i < len(zc) and zc[i]:
                        zhs[i] = zc[i]
            return ens, zhs

        ens, zhs = [], []                          # 启发式: 按内容判中英
        for col in sorted(cells):
            for seg in segs(cells.get(col, "")):
                m = re.search(r'[\u4e00-\u9fff]', seg)
                if m:
                    left = seg[:m.start()].strip()
                    right = seg[m.start():].strip()
                    if left and re.search(r'[A-Za-z]', left):   # 混排: 前英后中
                        ens.append(left)
                        if right:
                            zhs.append(right)
                    else:
                        zhs.append(right or seg)                # 纯中文
                elif re.search(r'[A-Za-z]', seg):
                    ens.append(seg)                             # 纯英文
        return ens, zhs

    def _bootstrap_from_xlsx(self):
        """海外版首次启动: 从 海外用例.xlsx 自动加载指令(支持中英分列/同格混排/单列纯英文)。
        单元格内 ALT+回车 多行按 \\n 拆开。失败(不存在/格式不对)返回空列表, 由 SEED_COMMANDS 兜底。"""
        # 候选路径: 默认(D盘) / 桌面 / 程序目录 (原写法只认 D:\海外用例.xlsx, 而模板常在桌面)
        cands = [DEFAULT_XLSX]
        try:
            cands.append(os.path.join(os.path.expanduser("~"), "Desktop", "海外用例.xlsx"))
        except Exception:
            pass
        cands.append(os.path.join(APP_DIR, "海外用例.xlsx"))
        path = next((p for p in cands if os.path.isfile(p)), None)
        if not path:
            return []
        try:
            rows = self._xlsx_rows(path)
            en_col, zh_col = self._xlsx_cols(rows)   # 认表头; 认不出则走启发式
            out = []
            for cells in rows:
                ens, zhs = self._split_en_zh(cells, en_col, zh_col)
                for i, en in enumerate(ens):
                    en = en.strip()
                    if len(en) < 3 or en.lower() in ('command', 'instruction'):
                        continue
                    zh = zhs[i] if i < len(zhs) else (zhs[0] if len(zhs) == 1 else "")
                    if all(cmd_en(x) != en for x in out):
                        out.append({"en": en, "zh": zh})
            return out
        except Exception:
            return []

    # ---------- 中英自动翻译(可选: 点按钮才联网) ----------
    def _translate_settings(self):
        """填写/修改翻译接口配置，存到 config_overseas.json。"""
        win = tk.Toplevel(self); win.title("翻译设置"); win.transient(self); win.grab_set()
        rows = [("接口类型（free / openai / deepl / 留空=关闭）", "translate_api"),
                ("接口地址 Base URL（free 不用填）", "translate_base_url"),
                ("API Key（free 不用填）", "translate_api_key"),
                ("模型（openai 用）", "translate_model")]
        vars_ = {}
        for i, (label, k) in enumerate(rows):
            ttk.Label(win, text=label).grid(row=i, column=0, sticky="e", padx=6, pady=4)
            v = tk.StringVar(value=str(self.cfg.get(k, "") or ""))
            vars_[k] = v
            ttk.Entry(win, textvariable=v, width=56).grid(row=i, column=1, sticky="w", padx=6, pady=4)
        ttk.Label(win, justify="left", wraplength=470, foreground="#555",
                  text="· 只有点翻译按钮时才会联网；不点 = 完全离线，\n"
                       "  英文表翻中文(写全 20 个文件)，其他语种表翻本语种，\n"
                       "  中文由你在 xlsx 里人工写好再导入（老流程不受影响）。\n"
                       "· free（默认，推荐）：免费公共接口，**不需要 Key**，直接可用；\n"
                       "  短指令翻译质量不错，缺点是逐条请求较慢、每日有免费额度。\n"
                       "· qwen-mt（推荐，准确率最高）：阿里云百炼专用翻译模型；\n"
                       "  地址 https://dashscope.aliyuncs.com/compatible-mode/v1\n"
                       "  模型 qwen-mt-turbo（要 Key，和 OpenClaw 的阿里云 Key 同一个）。\n"
                       "  自带术语干预(对接术语表)+回译自检，坏译文自动报警。\n"
                       "  Key 失效换新：只需在这里换 Key，代码零改动。\n"
                       "· openai 兼容：填 https://api.openai.com/v1 + 模型 gpt-4o-mini；\n"
                       "  公司内网网关/DeepSeek/Qwen 等填各自地址与模型即可（需 Key，快且稳）。\n"
                       "· deepl：类型填 deepl，地址 https://api-free.deepl.com（需 Key）。").grid(
            row=len(rows), column=0, columnspan=2, sticky="w", padx=6, pady=(8, 2))

        def save():
            for k, v in vars_.items():
                self.cfg[k] = v.get().strip()
            save_json(CONFIG_PATH, self.cfg)
            self.log_line("[翻译] 设置已保存：接口=%s 模型=%s" % (
                self.cfg.get("translate_api") or "(关闭)", self.cfg.get("translate_model") or "-"))
            win.destroy()
        ttk.Button(win, text="保存", command=save).grid(row=len(rows) + 1, column=1,
                                                       sticky="e", padx=6, pady=10)

    def _update_translate_btn(self):
        """按当前表切换两个翻译按钮的文案/可用状态:
        - 英文基准表 / 简中表: 「补中文」+「译全部语种」都可用
        - 其他语种表: 中文全库只有一份, 没有"这个语种的中文"可补 -> 补中文置灰;
          「译全部语种」变「译当前语种」, 只写当前文件(见 _auto_translate_lang)。"""
        if not hasattr(self, "var_all_btn"):
            return
        base_tbl = self.lang_code in (DEFAULT_LANG_CODE, "zh-CN")
        self.var_zh_btn.set("补中文")
        self.var_all_btn.set("译全部语种" if base_tbl else "译当前语种")
        try:
            self.btn_zh.state(["!disabled"] if base_tbl else ["disabled"])
        except Exception:
            pass

    def _translate_cfg_ready(self):
        """两个翻译按钮共用的配置检查。返回可用 cfg; 不可用返回 None(已弹提示)。"""
        cfg = dict(self.cfg)
        _api = (cfg.get("translate_api") or "").strip().lower()
        _need_key = _api not in ("free", "mymemory", "免费")
        if (not _api) or (_need_key and not (cfg.get("translate_api_key") or "").strip()):
            messagebox.showinfo("翻译",
                                "当前翻译接口未启用或缺少配置，先看下「翻译设置」。\n\n"
                                "只想免费用的话：接口类型填 free（无需 Key）。\n"
                                "（不用也完全没问题：中文可以在 xlsx 里人工写好再导入，老流程不变）")
            self._translate_settings()
            return None
        return cfg

    def _translate_zh_only(self):
        """只补中文: 把缺中文的条目(英文基准)翻成中文, set_zh_bulk 写全 20 个文件。
        不碰任何外语语种 —— 那是「译全部语种」的活。
        中文是全库共享的同一份, 所以只允许在英文基准表/简中表操作。"""
        if self.lang_code not in (DEFAULT_LANG_CODE, "zh-CN"):
            messagebox.showinfo("补中文", "中文全库只有一份，请在英文基准表或简中表里补。")
            return
        todo = [i for i, c in enumerate(self.commands) if not (cmd_zh(c) or "").strip()]
        if not todo:
            messagebox.showinfo("补中文", "中文都已就绪，没有缺的。")
            return
        cfg = self._translate_cfg_ready()
        if not cfg:
            return
        if not messagebox.askyesno(
                "补中文",
                "将**联网**翻译 %d 条缺中文的指令（写全 20 个语种文件，中文全库共享）：\n\n"
                "接口: %s\n模型: %s\n\n译文过校验才写入，没过的列在日志里。确认继续？"
                % (len(todo), cfg.get("translate_base_url"), cfg.get("translate_model"))):
            return
        self.log_line("[补中文] 开始：%d 条…" % len(todo))

        def work():
            self.ui_queue.put(("trprog", (0, 1, "正在补中文 %d 条…" % len(todo))))
            texts = [cmd_en(self.commands[i]) for i in todo]
            trans, err = translate_texts(texts, cfg, log=self.log_line)
            if trans is None:
                self.log_line("[补中文] 中止：%s" % err)
                self.ui_queue.put(("trprog", (1, 1, "补中文失败 · %s" % err)))
                self.ui_queue.put(("cb", (lambda m=str(err): messagebox.showerror(
                    "补中文失败", m), None)))
                return
            pair, n = {}, 0
            for k, i in enumerate(todo):
                t = (trans[k] or "").strip()
                if not t:
                    continue
                c = self.commands[i]
                cid = c.get("id") if isinstance(c, dict) else None
                if isinstance(c, dict):
                    c["zh"] = t
                else:
                    self.commands[i] = {"en": str(c), "zh": t}
                if cid:
                    pair[cid] = t
                n += 1
            try:
                from add_case import set_zh_bulk
                if pair:
                    set_zh_bulk(pair)
            except Exception as e:
                self.log_line("[补中文] 写回全部语种失败: %s" % e)

            def done(_r=None):
                self.commands = self._load_lang_commands(self.lang_code)
                self._persist_commands()
                self.log_line("[补中文] 完成：%d 条已补（已同步全部语种）" % n)
                self.ui_queue.put(("trprog", (1, 1, "补中文完成 · %d 条已同步全部语种" % n)))
                messagebox.showinfo("补中文", "完成：%d 条已补（已同步全部语种）。" % n)
            self.ui_queue.put(("cb", (done, None)))
        threading.Thread(target=work, daemon=True).start()

    def _translate_all_langs(self):
        """补各语种待译。
        - 外语表: 只译当前语种并写回当前文件(= _auto_translate_lang)
        - 英文基准表/简中表: 扫全部语种 pending 逐语种写入(= fill_lang --all)
        不碰中文 —— 那是「补中文」的活。"""
        if self.lang_code not in (DEFAULT_LANG_CODE, "zh-CN"):
            self._auto_translate_lang()
            return
        pend = self._scan_pending_langs()
        if not pend:
            messagebox.showinfo("译全部语种", "所有语种都已就绪，没有待译内容。")
            return
        cfg = self._translate_cfg_ready()
        if not cfg:
            return
        n_pend = sum(len(v) for v in pend.values())
        if not messagebox.askyesno(
                "译全部语种",
                "将**联网**翻译 %d 个语种的 %d 条待译条目（中文不受影响）：\n\n"
                "接口: %s\n模型: %s\n\n译文过校验才写入，没过的列在日志里。确认继续？"
                % (len(pend), n_pend, cfg.get("translate_base_url"), cfg.get("translate_model"))):
            return
        self.log_line("[译语种] 开始：%d 个语种，%d 条…" % (len(pend), n_pend))

        def work():
            res = self._fill_pending_langs(cfg)

            def done(_r=None):
                self.commands = self._load_lang_commands(self.lang_code)
                self._persist_commands()
                n_lang = sum(v[0] for v in res.values())
                n_bad = sum(v[1] for v in res.values())
                self.log_line("[译语种] 完成：各语种写入 %d 条%s。" % (
                    n_lang, ("，%d 条未过校验见日志" % n_bad) if n_bad else ""))
                # 收尾事件: 保证进度栏一定会收到"完成"并收起(即使某个语种中途异常没推事件)
                self.ui_queue.put(("trprog", (1, 1, "翻译结束 · 各语种写入 %d 条%s" % (
                    n_lang, ("，%d 条未过校验" % n_bad) if n_bad else ""))))
                messagebox.showinfo("译全部语种", "完成：各语种写入 %d 条%s。" % (
                    n_lang, ("，%d 条未过校验见日志" % n_bad) if n_bad else ""))
            self.ui_queue.put(("cb", (done, None)))
        threading.Thread(target=work, daemon=True).start()

    def _scan_pending_langs(self):
        """扫全部语种文件, 返回 {语种代码: [待译 id]}。
        跳过英文基准(注意: 文件名是 commands_overseas.json, 代码是 en-GB,
        必须把 "overseas" 也排除, 否则基准表 192 条会被误当待译)、en-US、简中。"""
        import glob as _glob
        out = {}
        skip = {DEFAULT_LANG_CODE, "overseas", "en-US", "zh-CN"}
        for path in sorted(_glob.glob(os.path.join(APP_DIR, "commands_*.json"))):
            code = os.path.basename(path)[len("commands_"):-len(".json")]
            if code in skip:
                continue
            try:
                rows = load_json(path, None) or []
            except Exception:
                continue
            ids = [str(r.get("id") or "") for r in rows
                   if isinstance(r, dict) and (r.get("pending") or not str(r.get("cmd") or "").strip())]
            if ids:
                out[code] = ids
        return out

    def _fill_pending_langs(self, cfg):
        """把各语种文件里 pending 的条目按英文基准翻好写回各自文件。
        返回 {语种代码: (写入条数, 未过校验条数)}。zh-HK 从中文转繁体。"""
        try:
            from fill_lang import (translate as _fl_translate,
                                   zh_hk_batch as _fl_hk,
                                   validate as _fl_validate)
        except Exception as e:
            self.log_line("[翻译] 载入 fill_lang.py 失败: %s" % e)
            return {}
        base = {str(r.get("id")): r for r in (load_json(COMMANDS_PATH, None) or [])
                if isinstance(r, dict) and r.get("id")}
        res = {}
        # 2026-11-07: 逐语种进度条 —— 先扫一次拿总数, 每翻完一个语种推一格
        pend_all = self._scan_pending_langs()
        n_done = 0
        for code, ids in pend_all.items():
            n_done += 1
            self.ui_queue.put(("trprog", (n_done - 1, len(pend_all),
                                          "正在翻译 %s (%d/%d) · %d 条…"
                                          % (code, n_done, len(pend_all), len(ids)))))
            if code == DEFAULT_LANG_CODE:
                path = COMMANDS_PATH
            else:
                path = os.path.join(APP_DIR, "commands_%s.json" % code)
            rows = load_json(path, None) or []
            cids, texts = [], []
            for r in rows:
                if not isinstance(r, dict):
                    continue
                cid = str(r.get("id") or "")
                if cid not in ids:
                    continue
                # zh-HK 例外: 源用中文(从中文转繁体); 其余语种源用英文基准
                _fld = "zh" if code == "zh-HK" else "en"
                src = str((base.get(cid) or {}).get(_fld) or "").strip()
                if src:
                    cids.append(cid); texts.append(src)
            if not texts:
                self.log_line("[翻译] %s: 找不到英文基准源，跳过（跑 check_consistency.py 排查）" % code)
                self.ui_queue.put(("trprog", (n_done, len(pend_all),
                                              "跳过 %s (%d/%d) · 无英文基准源" % (code, n_done, len(pend_all)))))
                continue
            # zh-HK 例外: 从中文转繁体, 不从英文重翻(否则与简体语义分叉)
            # 2026-11-07 下午: 接口异常必须就地兜底 —— 原来一个语种抛异常会让整个
            # 翻译线程静默死掉, 进度条永远停在"正在翻译 xx"也不弹完成框(实测 zh-HK 卡死)。
            try:
                if code == "zh-HK":
                    trans, err = _fl_hk(texts, cfg, log=self.log_line)
                else:
                    trans, err = _fl_translate(texts, code, cfg, log=self.log_line)
            except Exception as _e:
                trans, err = None, "%s: %s" % (type(_e).__name__, _e)
            if trans is None:
                self.log_line("[翻译] %s: 失败 %s" % (code, err))
                res[code] = (0, len(texts))
                self.ui_queue.put(("trprog", (n_done, len(pend_all),
                                              "失败 %s (%d/%d) · %s" % (code, n_done, len(pend_all), err))))
                continue
            ok, bad = {}, 0
            for k, cid in enumerate(cids):
                t = (trans[k] or "").strip()
                good, why = _fl_validate(texts[k], t, code) if t else (False, "空译文")
                if good:
                    ok[cid] = t
                else:
                    bad += 1
                    self.log_line("    [未写入] %s %-6s %s | %r" % (code, cid, why, t[:40]))
            # 回译自检(2026-11-07): 语义反/漏翻结构校验看不见, 翻回英文比对。只报警不拦。
            if ok and code != "zh-HK":
                try:
                    from fill_lang import back_check_batch as _fl_back2
                    src_map = dict(zip(cids, texts))
                    _sus = _fl_back2(list(ok.keys()), [src_map[c] for c in ok],
                                     [ok[c] for c in ok], code, cfg, log=self.log_line)
                    if _sus:
                        self.log_line("[翻译] %s: %d 条回译存疑, 建议人眼过一遍再进批次"
                                      % (code, len(_sus)))
                except Exception as _e:
                    self.log_line("[翻译] %s: 回译自检跳过(%s)" % (code, _e))
            if ok:
                for r in rows:
                    cid = str(r.get("id") or "") if isinstance(r, dict) else ""
                    if cid in ok:
                        # 本项目约定: 非英文文件的 en 字段 = 译文
                        r["en"] = ok[cid]
                        r["cmd"] = ok[cid]
                        r.pop("pending", None)
                save_json(path, rows)
            res[code] = (len(ok), bad)
            self.log_line("[翻译] %s: 写入 %d 条%s" % (
                code, len(ok), ("，%d 条未过校验" % bad) if bad else ""))
            self.ui_queue.put(("trprog", (n_done, len(pend_all),
                                          "已完成 %s (%d/%d) · 写入 %d 条%s"
                                          % (code, n_done, len(pend_all), len(ok),
                                             ("，%d 条未过校验" % bad) if bad else ""))))
        return res

    def _auto_translate_lang(self):
        """在非英文语种表里点翻译: 把英文基准翻成当前语种, 补 cmd / 清 pending。
        只写当前语种文件(结构对齐在新增同步时已保证); 每条过校验才写入,
        没过的列在日志里人工处理 —— 与 fill_lang.py 同一套判据。"""
        code = self.lang_code
        todo = [c for c in self.commands
                if isinstance(c, dict) and (c.get("pending") or not str(c.get("cmd") or "").strip())]
        if not todo:
            messagebox.showinfo("自动翻译", "本语种所有用例都已就绪，无需翻译。"); return
        cfg = dict(self.cfg)
        _api = (cfg.get("translate_api") or "").strip().lower()
        _need_key = _api not in ("free", "mymemory", "免费")
        if (not _api) or (_need_key and not (cfg.get("translate_api_key") or "").strip()):
            messagebox.showinfo("自动翻译",
                                "当前翻译接口未启用或缺少配置，先看下「翻译设置」。\n\n"
                                "只想免费用的话：接口类型填 free（无需 Key）。")
            self._translate_settings()
            return
        if not messagebox.askyesno(
                "自动翻译",
                "将把英文基准**联网**翻译成当前语种（%s），共 %d 条：\n\n接口: %s\n模型: %s\n\n"
                "译文过校验才写入，没过的列在日志里人工处理。确认继续？"
                % (code, len(todo), cfg.get("translate_base_url"), cfg.get("translate_model"))):
            return
        self.log_line("[翻译] %s: 开始翻 %d 条…" % (code, len(todo)))

        def work():
            self.ui_queue.put(("trprog", (0, 1, "正在翻译 %s · %d 条…" % (code, len(todo)))))
            try:
                from fill_lang import (translate as _fl_translate,
                                       zh_hk_batch as _fl_hk,
                                       validate as _fl_validate,
                                       back_check_batch as _fl_back)
            except Exception as e:
                self.ui_queue.put(("cb", (lambda m=str(e): messagebox.showerror(
                    "自动翻译失败", "载入 fill_lang.py 失败: %s" % m), None)))
                return
            base = {str(r.get("id")): r for r in (load_json(COMMANDS_PATH, None) or [])
                    if isinstance(r, dict) and r.get("id")}
            cids, texts = [], []
            for c in todo:
                cid = str(c.get("id") or "")
                # zh-HK 例外: 源用中文(从中文转繁体); 其余语种源用英文基准
                _fld = "zh" if code == "zh-HK" else "en"
                src = (str((base.get(cid) or {}).get(_fld) or "").strip()
                       or cmd_en(c) or "").strip()
                if src:
                    cids.append(cid); texts.append(src)
            if not texts:
                self.ui_queue.put(("cb", (lambda: messagebox.showinfo(
                    "自动翻译", "没有可翻的条目（基准表里找不到英文源，先跑 check_consistency.py）。"), None)))
                return
            # zh-HK 例外: 从中文转繁体, 不从英文重翻(否则与简体语义分叉)
            # 2026-11-07 下午: 接口异常必须就地兜底 —— 原来一个语种抛异常会让整个
            # 翻译线程静默死掉, 进度条永远停在"正在翻译 xx"也不弹完成框(实测 zh-HK 卡死)。
            try:
                if code == "zh-HK":
                    trans, err = _fl_hk(texts, cfg, log=self.log_line)
                else:
                    trans, err = _fl_translate(texts, code, cfg, log=self.log_line)
            except Exception as _e:
                trans, err = None, "%s: %s" % (type(_e).__name__, _e)
            if trans is None:
                self.ui_queue.put(("trprog", (1, 1, "翻译 %s 失败 · %s" % (code, err))))
                self.ui_queue.put(("cb", (lambda m=str(err): messagebox.showerror("自动翻译失败", m), None)))
                return
            ok, bad = {}, []
            for k, cid in enumerate(cids):
                t = (trans[k] or "").strip()
                if not t:
                    bad.append((cid, "空译文")); continue
                good, why = _fl_validate(texts[k], t, code)
                if not good:
                    bad.append((cid, "%s | %r" % (why, t[:40]))); continue
                ok[cid] = t
            # 回译自检(2026-11-07): 语义反/漏翻结构校验看不见。只报警不拦。
            if ok and code != "zh-HK":
                try:
                    src_map = dict(zip(cids, texts))
                    _sus = _fl_back(list(ok.keys()), [src_map[c] for c in ok],
                                    [ok[c] for c in ok], code, cfg, log=self.log_line)
                    if _sus:
                        self.log_line("[翻译] %s: %d 条回译存疑, 建议人眼过一遍再进批次"
                                      % (code, len(_sus)))
                except Exception as _e:
                    self.log_line("[翻译] %s: 回译自检跳过(%s)" % (code, _e))

            def done():
                if ok:
                    for c in self.commands:
                        cid = str(c.get("id") or "") if isinstance(c, dict) else ""
                        if cid in ok:
                            # 本项目约定: 非英文文件的 en 字段 = 译文
                            c["en"] = ok[cid]
                            c["cmd"] = ok[cid]
                            c.pop("pending", None)
                    self._persist_commands()
                if bad:
                    self.log_line("[翻译] %s: 写入 %d 条，%d 条未过校验（人工处理）:"
                                  % (code, len(ok), len(bad)))
                    for cid, why in bad[:12]:
                        self.log_line("    [未写入] %-6s %s" % (cid, why))
                else:
                    self.log_line("[翻译] %s: %d 条全部写入" % (code, len(ok)))
                self.ui_queue.put(("trprog", (1, 1, "%s 完成 · 写入 %d 条%s" % (
                    code, len(ok), ("，%d 条未过校验" % len(bad)) if bad else ""))))
                messagebox.showinfo("自动翻译", "%s: 完成 %d 条%s。" % (
                    code, len(ok), ("，%d 条未过校验见日志" % len(bad)) if bad else ""))
            self.ui_queue.put(("cb", (done, None)))
        threading.Thread(target=work, daemon=True).start()

    def _import_xlsx(self):
        path = filedialog.askopenfilename(title="选择指令 xlsx", filetypes=[("Excel", "*.xlsx"), ("所有", "*.*")])
        if not path:
            return
        skip_words = ('command', 'instruction', 'commands', 'english', 'chinese',
                      '指令', '语音指令', '备注', '序号', '说明', '案例', '中文', '英文',
                      '用例', '测试用例', 'name')
        added = 0
        filled = 0
        try:
            # 按行识别中英文并配对: 优先级 表头认列 > 内容启发式
            rows = self._xlsx_rows(path)
            en_col, zh_col = self._xlsx_cols(rows)
            for cells in rows:
                ens, zhs = self._split_en_zh(cells, en_col, zh_col)
                for i, en in enumerate(ens):
                    en = en.strip()
                    if len(en) < 2 or not re.search(r'[A-Za-z]', en) or en.lower() in skip_words:
                        continue
                    zh = zhs[i] if i < len(zhs) else (zhs[0] if len(zhs) == 1 else "")
                    hit = next((c for c in self.commands if cmd_en(c) == en), None)
                    if hit is not None:
                        # 已存在: 只在原中文为空时补上, 不重复添加
                        if zh and not (cmd_zh(hit) or "").strip():
                            if isinstance(hit, dict):
                                hit["zh"] = zh
                                filled += 1
                        continue
                    self.commands.append({"en": en, "zh": zh}); added += 1
            self._persist_commands()
            messagebox.showinfo("导入完成", "新增 %d 条；补全中文 %d 条" % (added, filled))
        except Exception as e:
            messagebox.showerror("导入失败", str(e))

    def _build_items(self):
        # 2026-10-29: 「跑哪些」改由执行范围下拉决定(全部/当前选中/上次失败/未跑过),
        # 不再用列表"选中"兼任 —— 选中从此只管编辑/删除, 语义不再双关。
        items = self._scope_items()
        rounds = max(1, int(self.loop_rounds.get())); full = []
        for r in range(rounds):
            for seq, cmd in items:
                # 2026-10-11: 序号固定为【指令在列表里的第几条】, 轮次单独一个字段。
                # 原来把轮次拼进序号(如 "1-25"), 会被误读成"第1到25条"; 现为 (序号, 轮次, 指令)。
                full.append((seq, r + 1, cmd))
        return full

    def _start(self):
        self._collect_cfg()
        if self.engine.running:
            return
        # 2026-10-13: 「仅朗读」软开关打开 -> 走独立朗读通道,
        # 完全不碰车机/判定/结果(用户: 没连车机时也想用它朗读试听)。
        if bool(self.readonly_mode.get()):
            self._start_readonly()
            return
        # 2026-10-11: 开跑前刷新一次连接状态, 让标签反映真实情况(真正的拦截在 run_batch 的连接门)
        self._do_devices()
        # 2026-10-29: 按钮语义固定 —— 「开始压测」任何时刻都是"按当前执行范围从头跑"。
        # 如果此时还挂着断点, 说明用户是主动要重来, 那就丢掉断点并明说一声;
        # 想续跑请点提示条里的「继续压测」(不再让同一个按钮在不同时刻干不同的事)。
        if self._paused_items is not None and self._paused_offset < len(self._paused_items):
            self.log_line("[断点] 检测到上次中断在第 %d/%d 条 —— 你点的是「开始压测」, "
                          "将丢弃该断点从头跑；要接着跑请点上方提示条的「继续压测」"
                          % (self._paused_offset + 1, len(self._paused_items)))
            self._reset_resume(silent=True)
        elif self._paused_items is not None:
            self._reset_resume(silent=True)              # 断点其实已跑完 -> 清掉, 走全新一轮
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

    # ---------- 2026-10-13 新增: 「仅朗读」通道(不连车机/不判定/不出结果) ----------
    def _start_readonly(self):
        """把压测台当朗读器用: 只用 PC 语音念指令。

        需求(用户 2026-10-13): 车机不在线/只想试听语音时, 勾上「仅朗读」再点开始,
        就把指令念出来 —— 不查设备、不唤醒、不判定、不写结果表、不产 CSV/提报。
        念哪几条: 跟「只跑选中」一致(勾了只念选中的, 否则全表)。
        用哪种语言: 跟「语言」下拉框一致(英语=英文 voice / 阿拉伯语=阿语 voice)。
        唤醒词: 不念(这是纯试听; 要走完整唤醒流程请关掉本开关跑正常压测)。"""
        th = getattr(self, "_ro_thread", None)
        if th is not None and th.is_alive():
            self.log_line("[仅朗读] 已经在跑了, 等它结束或点「停止」")
            return
        full = self._build_items()
        if not full:
            messagebox.showinfo("提示", "没有可朗读的指令"); return
        rounds = max(1, int(self.loop_rounds.get()))
        lang = str(getattr(self, "lang_code", DEFAULT_LANG_CODE) or DEFAULT_LANG_CODE)
        # 2026-10-13: Tk 变量【只能主线程读】, 子线程读会破坏 Tk 内部状态
        # (实测: 子线程读 interval_sec 会把进度条值搞乱)。这里先取好再传进去。
        try:
            interval = max(0.0, float(self.interval_sec.get() or 0.0))
        except Exception:
            interval = 1.0
        # 2026-10-13 重要: PcSpeaker 必须在【使用它的那条线程】里创建。
        # SAPI 是 COM 对象, 在 UI 线程创建、却从工作线程 Speak 会报
        # COM 错误(-2147352567 发生意外) —— 因为 Tk 事件循环不泵 COM/OLE 消息,
        # 跨线程调用进不了 UI 线程的 STA。压测台原 run_batch 之所以没事,
        # 正是因为它在工作线程内部创建 speaker。所以下面 _worker 里再建。
        if getattr(self, "_ro_stop", None) is None:
            self._ro_stop = threading.Event()
        self._ro_stop.clear()
        self.btn_run.configure(state="disabled"); self.btn_restart.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        # 2026-11-07 修 bug: _build_items() 已按轮数展开(full 里每条自带轮次字段),
        # 这里绝不能再乘一轮 —— 原来统计和 worker 双层循环把 3 轮念成 9 遍。
        total = len(full)
        self.progress.configure(maximum=total, value=0)
        self.prog_lbl.configure(text="0/%d" % total)
        self.log_line("===== 仅朗读模式: %d 条 x %d 轮 = %d 次 (不连车机/不判定/不出结果) ====="
                      % (len(full) // rounds, rounds, total))
        self.log_line("      语言: %s (唤醒词不念, 纯试听; 要走完整流程请关掉「仅朗读」再跑)" % lang)

        def _worker():
            # 在本线程创建 speaker(见上面关于 COM/STA 的说明)
            sp = PcSpeaker(lang=lang)
            if not sp.ok:
                self.log_line("[仅朗读] PC 语音不可用: %s" % getattr(sp, "err", ""))
                self.ui_queue.put(("ro_finish", None))
                return
            self.log_line("      指令 voice: %s ｜ 输出: %s" % (
                getattr(sp, "voice_name", "?"), getattr(sp, "out_name", "?")))
            done = 0
            try:
                # full 已是「条数 x 轮数」的展开列表(每项带轮次 _rd), 单层遍历即可;
                # 日志里标出第几轮, 方便对账。
                for _seq, _rd, cmd in full:
                    if self._ro_stop.is_set():
                        break
                    text = cmd_en(cmd)
                    if not text:
                        continue
                    done += 1
                    self.show_prompt_ro(done, total, text)
                    rc, err = sp.say(text)
                    if rc != 0:
                        self.log_line("  [%d/%d] (第%d轮) %s  ← 朗读失败: %s" % (done, total, _rd, text, err))
                    else:
                        self.log_line("  [%d/%d] (第%d轮) %s" % (done, total, _rd, text))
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
        """【重头跑】(在断点提示条里): 丢弃断点, 按当前执行范围从第 1 条跑起。

        2026-10-29: 「▶ 开始压测」语义固定为"从头跑", 所以两者结果一致;
        本按钮存在的意义是给用户一个明确的"我就是要丢掉断点"的出口。
        """
        if self.engine.running:
            return
        self._reset_resume()
        self._start()

    def _resume(self):
        """【继续压测】(在断点提示条里): 从上次中断处接着跑, 已跑结果保留。"""
        if self.engine.running:
            return
        if self._paused_items is None:
            self._hide_resume_bar()
            return
        _full, _off = self._paused_items, self._paused_offset
        if _off >= len(_full):
            self._reset_resume(silent=True)
            self._start()
            return
        self.progress.configure(maximum=len(_full))
        self.btn_run.configure(state="disabled"); self.btn_restart.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        self._hide_resume_bar()
        self.log_line("===== 继续压测: 从第 %d/%d 条接着跑 (已完成 %d 条结果保留) ====="
                      % (_off + 1, len(_full), _off))
        # 续跑时先把【已完成的断点结果】回填到表里, 否则表格看着像凭空多出前半段
        for pr in (self._paused_results or []):
            self._on_row(pr)
        threading.Thread(
            target=self.engine.run_batch,
            args=(_full,),
            kwargs={"start_offset": _off, "prior_results": list(self._paused_results)},
            daemon=True).start()

    def _show_resume_bar(self, text):
        """显示断点提示条(插在执行范围行与按钮行之间), 并放开两个按钮。"""
        try:
            self.resume_lbl.configure(text=text)
            self.btn_resume.configure(state="normal")
            self.btn_restart.configure(state="normal")
            self.resume_bar.pack(fill="x", pady=(2, 0), before=self.btn_run.master)
        except Exception:
            pass

    def _hide_resume_bar(self):
        try:
            self.btn_resume.configure(state="disabled")
            self.btn_restart.configure(state="disabled")
            self.resume_bar.pack_forget()
        except Exception:
            pass

    def _reset_resume(self, silent=False):
        """清除断点状态。2026-10-29: 按钮文字固定, 不再改成「继续压测」。"""
        if self._paused_items is not None and not silent:
            self.log_line("[断点] 已清除, 下次点「开始压测」将从第 1 条跑起")
        self._paused_items = None
        self._paused_offset = 0
        self._paused_results = []
        try:
            self.btn_run.configure(text="▶ 开始压测", state="normal")
        except Exception:
            pass
        self._hide_resume_bar()

    def _stop(self):
        self.engine.stop_flag.set()
        # 2026-10-13: 「仅朗读」通道也要能停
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
        # 2026-10-14: 启动早期(__init__ 里加载语言表时) ui_queue 还没建 -> 暂存, 建好后补发,
        # 避免"语言包改了导致启动崩"这类问题。
        q = getattr(self, "ui_queue", None)
        if q is None:
            _p = getattr(self, "_pending_logs", None)
            if _p is None:
                _p = []
                self._pending_logs = _p
            _p.append(s)
            return
        q.put(("log", s))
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
    # 2026-10-11 新增: 压测线程每判定完一条就推给 UI, 让结果表【逐条实时追加】,
    # 而不是等全部跑完才一次性填表(用户 2026-10-11 明确要求)。
    def push_row(self, row, done, total):
        self.ui_queue.put(("row", (row, done, total)))

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                try:
                    if kind == "log":
                        self._append_log(str(payload))
                    elif kind == "tick":
                        # 2026-10-13 修: 原来用 step(), 但 ttk 的 step 到 maximum 会
                        # 【回绕到 0】(实测 max=2 时 step 两下: 1.0 -> 0.0),
                        # 于是"跑完最后一条进度条归零"(截图里 1 条跑完显示 0/1 就是它)。
                        # 改为绝对赋值并夹在 maximum 以内, 视觉与语义都正确。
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
                    elif kind == "trprog":
                        # 2026-11-07 翻译进度: (已完成语种数, 语种总数, 文案)。
                        # 进行中(d<t): 整栏出现; 完成/失败/跳过(d>=t): 显示结果, 停 2 秒自动收起。
                        d, t, txt = payload
                        try:
                            self._tr_token = getattr(self, "_tr_token", 0) + 1
                            _tok = self._tr_token
                            self.tr_bar.configure(maximum=max(int(t), 1), value=int(d))
                            self.tr_lbl.configure(text=str(txt))
                            if int(d) >= max(int(t), 1):
                                self.after(2000, lambda _k=_tok: self._tr_hide_if(_k))
                            else:
                                self._tr_show()
                        except Exception:
                            pass
                    elif kind == "prompt":
                        if payload is None:
                            self.prompt_lbl.configure(text="", bg="#0d47a1", height=2)
                        else:
                            idx, total, cmd = payload
                            self.prompt_lbl.configure(
                                text="🐾 自动执行  [%d/%d]   %s" % (idx, total, cmd), bg="#1b7f3b", height=2)
                    elif kind == "finish":
                        self._on_finish(payload[0], payload[1])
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
                    elif kind == "row":
                        self._on_row(payload[0])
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

    def _on_row(self, row):
        """压测线程每判定完一条就调一次(UI线程): 表格追加一行 + 滚动到底+ 刷新统计。

        2026-10-11 新增, 实现【逐条实时出结果】。
        结束时 _on_finish 仍会重填全表(幂等, 顺带把统计与断点逻辑走完),
        所以这里只管"看起来在动", 不承担最终一致性。"""
        try:
            self.tree.insert("", "end",
                             values=(row[0], row[1], row[2], row[3]), tags=(row[2],))
            self.tree.see(self.tree.get_children()[-1])   # 自动滚到最新一条
            self._refresh_summary_live()
        except Exception as e:
            self._append_log("[实时追加异常] %s: %s" % (type(e).__name__, e))

    def _locate_from_result(self, _e=None):
        """双击结果表某行 -> 左侧指令列表定位并选中该指令。"""
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0], "values") or ()
        if not vals:
            return
        try:
            idx = int(str(vals[0]).split("-")[0]) - 1     # 兼容旧格式 "1-25"
        except Exception:
            return
        if 0 <= idx < len(self.commands):
            self._locate_cmd(idx, "定位到第 %d 条失败")
            self.log_line("[结果] 已定位到第 %d 条: %s" % (idx + 1, cmd_en(self.commands[idx])))

    def _refresh_summary_live(self):
        """按当前表格内容刷新成功率标签(跑的过程中就跳数字)。"""
        try:
            vals = [self.tree.item(i, "values") for i in self.tree.get_children()]
            if not vals:
                return
            cnt = {}
            for v in vals:
                st = v[2] if len(v) > 2 else ""
                cnt[st] = cnt.get(st, 0) + 1
            total = len(vals); ok = cnt.get("PASS", 0)
            rate = (ok / total * 100) if total else 0
            self.summary_lbl.configure(
                text="共 %d  成功 %d  失败 %d  无应答 %d  错误 %d   成功率 %.1f%%"
                     % (total, ok, cnt.get("FAIL", 0), cnt.get("NO_RESP", 0),
                        cnt.get("ERR", 0), rate),
                foreground="#0a7d28" if rate >= 90 else "#c00")
        except Exception:
            pass

    def _on_finish(self, results, stopped=False):
        self._last_results = results
        self.tree.delete(*self.tree.get_children())
        cnt = {"PASS": 0, "FAIL": 0, "NO_RESP": 0, "ERR": 0}
        # 2026-10-29: 顺带记下"本轮跑过哪些"和"哪些没过", 供执行范围的
        # 「上次失败」「未跑过」两个选项使用(pytest --lf 的思路)。
        # 多轮时: 任一轮没过就算失败(值得复核), 跑过就记入已跑。
        _fail_now = set()
        for row in results:
            seq, cmd, status, detail = row[0], row[1], row[2], row[3]
            tts = row[4] if len(row) > 4 else ""
            try:
                _i = int(seq) - 1
                if 0 <= _i < len(self.commands):
                    self._ran_idx.add(_i)
                    if status in ("FAIL", "NO_RESP", "ERR"):
                        _fail_now.add(_i)
            except Exception:
                pass
            self.tree.insert("", "end", values=(seq, cmd, status, detail), tags=(status,))
            cnt[status] = cnt.get(status, 0) + 1
        self._failed_idx = _fail_now
        self._refresh_scope_info()
        total = len(results); ok = cnt.get("PASS", 0)
        rate = (ok / total * 100) if total else 0
        self.summary_lbl.configure(
            text="共 %d  成功 %d  失败 %d  无应答 %d  错误 %d   成功率 %.1f%%"
                 % (total, ok, cnt.get("FAIL", 0), cnt.get("NO_RESP", 0), cnt.get("ERR", 0), rate),
            foreground="#0a7d28" if rate >= 90 else "#c00")
        self.btn_stop.configure(state="disabled")
        self.engine.running = False
        if stopped and self._paused_items is not None and self._paused_offset < len(self._paused_items):
            # 暂停态: 保留断点。2026-10-29 起不再改主按钮文字, 改用提示条给出两个明确出口。
            self.btn_run.configure(state="normal")
            self._show_resume_bar(
                "上次中断在第 %d/%d 条（已完成 %d 条，成功 %d）→ 接着跑还是重头跑？"
                % (self._paused_offset + 1, len(self._paused_items), total, ok))
            self.log_line("===== 已暂停: 已完成 %d 条, 成功 %d (%.1f%%)。点提示条「继续压测」接着跑, 或「重头跑」 ====="
                          % (total, ok, rate))
        else:
            # 全部跑完(或中止时一条都没跑成): 清断点
            self._reset_resume(silent=True)
            self.log_line("===== 结束: 成功 %d/%d (%.1f%%) =====" % (ok, total, rate))
        if len(self._failed_idx):
            self.log_line("[执行范围] 本轮 %d 条没过 → 「执行范围」切到「上次失败 (%d)」可只重跑这些"
                          % (len(self._failed_idx), len(self._failed_idx)))
        if results:
            self.log_line("[报告] 已保存: " + self._write_csv(results))
            # 2026-11-07: 不再压测结束自动生成问题提报(用户要求), 只保留
            # 「生成问题提报」按钮的手动触发路径(_gen_fail_report -> _start_report_gen)。
            self.log_line("[提报] 本轮不自动生成问题提报，需要的话点「生成问题提报」按钮")

    def _start_report_gen(self, results, source="自动", on_done=None):
        """提报生成统一后台线程入口(自动/手动共用)。on_done(msg) 在主线程回调(可弹窗)。"""
        if getattr(self, "_report_gen_running", False):
            self.log_line("[提报] 上一份提报仍在生成中，本次(%s)跳过（看实时日志进度）" % source)
            return
        self._report_gen_running = True
        btn = getattr(self, "_btn_report", None)
        if btn:
            btn.state(["disabled"])
        self.log_line("[提报] (%s)开始生成：版本抓取 → 同类归并 → 离线规则综述（不调用模型，数秒完成）；期间界面正常可用…"
                      % source)

        def _worker():
            try:
                msg = write_fail_report(results, log=self.log_line)
            except Exception as e:
                msg = "[提报] 生成失败: %s" % e
            self._report_gen_running = False

            def _done():
                if btn:
                    try:
                        btn.state(["!disabled"])
                    except Exception:
                        pass
                self.log_line(msg)
                if on_done:
                    try:
                        on_done(msg)
                    except Exception:
                        pass

            try:
                self.after(0, _done)        # 回主线程收尾(线程安全)
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()

    def _gen_fail_report(self):
        """手动生成/刷新「问题提报」表单(唯一触发路径, 2026-11-07 起压测结束不再自动生成)。
        统一走 _start_report_gen 后台线程, 不阻塞 Tk 主线程。"""
        if not self._last_results:
            messagebox.showinfo("提示", "暂无结果可整理，先跑一轮压测"); return
        if getattr(self, "_report_gen_running", False):
            messagebox.showinfo("提示", "提报正在生成中，请看实时日志进度，稍候"); return
        self._start_report_gen(self._last_results, source="手动",
                               on_done=lambda msg: messagebox.showinfo("问题提报", msg))

    def _write_csv(self, results):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(RESULTS_DIR, "压测结果_%s.csv" % ts)
        header = ["序号", "指令", "结果", "判定详情", "TTS应答", "硬判定", "sigVal_前", "sigVal_后", "执行收敛(s)", "指令(中)", "时间", "唤醒响应(s)", "轮次"]
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            for r in results:
                # 补齐到 10 列(兼容旧版结果): 末列为中文翻译
                rr = list(r) + [""] * (len(header) - len(r))
                w.writerow(rr[:len(header)])
        return path

    def _export_csv(self):
        if not self._last_results:
            messagebox.showinfo("提示", "暂无结果可导出"); return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")], initialfile="压测结果.csv")
        if not path:
            return
        header = ["序号", "指令", "结果", "判定详情", "TTS应答", "硬判定", "sigVal_前", "sigVal_后", "执行收敛(s)", "指令(中)", "时间", "唤醒响应(s)", "轮次"]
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
        # 2026-10-29: 结果没了 -> "跑过哪些"也跟着清零, 「未跑过」才对得上。
        # 但「上次失败」故意保留: 清完表马上想只重跑失败项是常见动作。
        self._ran_idx = set()
        self._refresh_scope_info()

    def _make_workdir(self):
        """建本次会话工作目录。优先级: config.cache_dir -> 程序目录/cache/ -> 系统 Temp。
        2026-10-27 便携化: 新增"程序目录/cache/"这一级兜底, 装到无 D 盘的电脑上
        也能拿到稳定的本地缓存目录, 而不是只退到会被清理的系统 Temp。"""
        cands = []
        base = str(self.cfg.get("cache_dir", "") or "").strip()
        if base:
            cands.append(base)
        cands.append(os.path.join(APP_DIR, "cache"))
        for base in cands:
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
                print("[缓存目录不可用, 尝试下一个] %s: %s" % (base, e))
        return tempfile.mkdtemp(prefix="voicebench_")

    def _cleanup_stale_workdirs(self):
        """清掉 cache_dir / 程序目录 cache/ / 系统 Temp 里上次崩溃/kill 残留的 voicebench_* 空(或旧)目录。"""
        roots = []
        base = str(self.cfg.get("cache_dir", "") or "").strip()
        if base and os.path.isdir(base):
            roots.append(base)
        local_cache = os.path.join(APP_DIR, "cache")
        if os.path.isdir(local_cache):
            roots.append(local_cache)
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
