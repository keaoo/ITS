"""
在线神经语言朗读器 —— 海外语音压测台专用
=========================================
替换 voice_bench_overseas.py 里的 PcSpeaker 朗读部分。

为什么不用 SAPI 直接念文本:
  本机 Windows 只装了 7 种 SAPI 音色(en-US/ar/de/es/zh-CN...), 车机支持 20 种,
  法语/粤语/意/荷/葡/俄/瑞典/丹麦/挪威/泰/希伯来 全都没有, 硬念会念成英文腔,
  车机 ASR 直接听错(实测: 法语 "Éteins la climatisation" 被听成 "It times lock...")。

为什么播放不走 SAPI.SpVoice.Speak(wav):
  实测 SAPI 播 wav 会实时重采样(edge-tts 输出 24kHz -> SAPI 内部 TTS 格式),
  播放不连续。改用 miniaudio 直接绑定耳机端点、按设备原生 48000Hz/2ch 播放。

设计要点:
  1. 音频统一重采样到设备原生格式(48000Hz 2ch S16) —— 零实时重采样
  2. 复用常驻 PlaybackDevice —— 避免每条指令都重新初始化音频流(会卡)
  3. 缓存: 同一 (voice, text) 只合成一次 —— 压测 74 条反复跑不重复走网络
  4. 计时口径不变: 返回"声音真正开始播出"的时刻, 供压测台算响应耗时
"""
import asyncio
import hashlib
import os
import tempfile
import threading
import time

import numpy as np
import sounddevice as sd

try:
    import edge_tts
except ImportError:
    edge_tts = None

try:
    import miniaudio
except ImportError:
    miniaudio = None

# ---------------------------------------------------------------- 常量

CACHE_DIR = os.path.join(tempfile.gettempdir(), "overseas_tts_cache")
os.makedirs(CACHE_DIR, exist_ok=True)


# ================================================================ 健康状态机
# 2026-10-29 加。要解决的问题(用户实测反馈):
#   断网 -> 自动回落本地 SAPI(正确); 但网络恢复后【回不到神经语言】——
#   界面状态灯明明变绿(它是独立线程单独合成一次), 实际朗读却还在走本地。
# 原因有两层:
#   ① 调用方一旦失败就把句柄置 None 并永久不再重试(一次性死锁);
#   ② 每次合成失败都要等 edge-tts 把超时走完(断网时常常 10s+),
#      整轮 192 条会慢到不可用, 不能"每条都无脑重试"。
# 解法: 熔断窗口 + 自动半开重试 —— 失败后冷却一小段(期间直接走本地, 零等待),
#       窗口一过自动再试一次; 一旦成功立刻切回神经语言。
_HEALTH = {
    "ok": True,          # 当前是否认为神经语言可用
    "fails": 0,          # 连续失败次数
    "cool_until": 0.0,   # 冷却截止时刻(time.time()), 之前不重试
    "reason": "",        # 最近一次失败原因
    "last_ok": 0.0,      # 最近一次成功时刻
    "last_fail": 0.0,    # 最近一次失败时刻
    "n_ok": 0,           # 累计成功
    "n_fail": 0,         # 累计失败
}
_HEALTH_LOCK = threading.Lock()

# 冷却时长: 首次失败短一些(可能只是抖一下), 连续失败逐步拉长, 上限 120s。
# 192 条一轮的节奏里, 最坏情况也就是每 120s 白等一次(约 8s), 不影响整体吞吐。
COOLDOWN_STEPS = (15.0, 30.0, 60.0, 120.0)
# 单次合成硬超时: 断网时 asyncio/TLS 握手可能长时间不 return, 不能无限等。
SYNTH_TIMEOUT = 8.0


def _cooldown_for(fails):
    i = fails - 1
    if i < 0:
        i = 0
    if i >= len(COOLDOWN_STEPS):
        return COOLDOWN_STEPS[-1]
    return COOLDOWN_STEPS[i]


def note_fail(reason=""):
    """合成失败 -> 记一笔并按连续失败次数进入冷却。"""
    now = time.time()
    with _HEALTH_LOCK:
        _HEALTH["fails"] += 1
        _HEALTH["n_fail"] += 1
        _HEALTH["last_fail"] = now
        _HEALTH["reason"] = str(reason or "")[:120]
        _HEALTH["ok"] = False
        _HEALTH["cool_until"] = now + _cooldown_for(_HEALTH["fails"])
        return dict(_HEALTH)


def note_ok():
    """合成成功 -> 立刻解除熔断。返回 True 表示"这次是从故障里恢复的"。"""
    with _HEALTH_LOCK:
        recovered = (not _HEALTH["ok"]) or _HEALTH["fails"] > 0
        _HEALTH["ok"] = True
        _HEALTH["fails"] = 0
        _HEALTH["cool_until"] = 0.0
        _HEALTH["reason"] = ""
        _HEALTH["last_ok"] = time.time()
        _HEALTH["n_ok"] += 1
        return recovered


def available():
    """现在值得尝试神经语言吗? 廉价判断, 不发任何网络请求。

    熔断窗口内返回 False —— 调用方应直接走本地 SAPI, 不要空等超时。
    窗口一过返回 True —— 调用方再试一次(即"半开"), 由结果决定要不要继续熔断。
    """
    if edge_tts is None or miniaudio is None or sd is None:
        return False
    with _HEALTH_LOCK:
        if _HEALTH["cool_until"] and time.time() < _HEALTH["cool_until"]:
            return False
    return True


def cool_left():
    """还剩多少秒冷却(未冷却返回 0)。"""
    with _HEALTH_LOCK:
        rem = _HEALTH["cool_until"] - time.time()
        return max(0.0, rem) if _HEALTH["cool_until"] else 0.0


def health():
    """返回健康状态快照(界面/日志展示用)。"""
    with _HEALTH_LOCK:
        d = dict(_HEALTH)
    d["available"] = available()
    d["cool_left"] = round(cool_left(), 1)
    d["cached"] = cache_stats()["count"]
    return d


def reset_cooldown(reason=""):
    """外部探测到网络已恢复时调用 —— 立即解除冷却, 下一条指令就走神经语言。

    典型调用点: 界面状态灯每 60s 探活成功、或用户点了「重新检测」按钮。
    """
    with _HEALTH_LOCK:
        was_down = (not _HEALTH["ok"]) or _HEALTH["fails"] > 0
        _HEALTH["cool_until"] = 0.0
        if reason:
            _HEALTH["reason"] = str(reason)[:120]
    return was_down

# 车机支持 20 种语言 -> 微软神经音色精确地区匹配(2026-10-28 实测校验 OK=20/20)
# 比 Windows 本地语音包强在两点: ① 有 ar-AE/es-CL/zh-HK 等本地包给不出的地区口音
#                                ② 神经语言连读自然, 车机 ASR 识别率明显更高
NEURAL_VOICE_MAP = {
    "ar-AE": "ar-AE-FatimaNeural",
    "ar-SA": "ar-SA-ZariyahNeural",
    "da-DK": "da-DK-ChristelNeural",
    "de-DE": "de-DE-KatjaNeural",
    "en-GB": "en-GB-SoniaNeural",
    "en-US": "en-US-AriaNeural",
    "es-CL": "es-CL-CatalinaNeural",
    "es-ES": "es-ES-ElviraNeural",
    "es-MX": "es-MX-DaliaNeural",
    "fr-FR": "fr-FR-DeniseNeural",
    "he-IL": "he-IL-HilaNeural",
    "it-IT": "it-IT-ElsaNeural",
    "nb-NO": "nb-NO-PernilleNeural",
    "nl-NL": "nl-NL-ColetteNeural",
    "pt-BR": "pt-BR-FranciscaNeural",
    "ru-RU": "ru-RU-SvetlanaNeural",
    "sv-SE": "sv-SE-SofieNeural",
    "th-TH": "th-TH-PremwadeeNeural",
    "zh-CN": "zh-CN-XiaoxiaoNeural",
    "zh-HK": "zh-HK-HiuMaanNeural",
}
# 唤醒词实测只有英文有效(车机切阿语后也只有 "Hello IM" 能唤醒), 固定英文音色
WAKE_VOICE = "en-US-AriaNeural"


def resolve_voice(lang_code, for_wake=False):
    """语言代码 -> 神经音色名。未收录的语言按前缀降级匹配(en-XX->en-US)。"""
    if for_wake:
        return WAKE_VOICE
    if not lang_code:
        return WAKE_VOICE
    if lang_code in NEURAL_VOICE_MAP:
        return NEURAL_VOICE_MAP[lang_code]
    prefix = lang_code.split("-")[0].lower()
    for k, v in NEURAL_VOICE_MAP.items():
        if k.split("-")[0].lower() == prefix:
            return v
    return WAKE_VOICE


# 设备原生格式(实测: 耳机 (2- Realtek(R) Audio) = 48000Hz / 2ch)
NATIVE_SR = 48000
NATIVE_CH = 2
BUFFER_MSEC = 250          # 大缓冲, 抗抖动
DEVICE_HINT = ("耳机", "2-")  # 旧兜底: 命中 "耳机 (2- Realtek(R) Audio)"

_lock = threading.Lock()
_dev = None                # 常驻 PlaybackDevice
_dev_id = None
_sr = NATIVE_SR
_PREFERRED = None          # 显式指定的输出端点名(子串), None=跟随系统默认


# ================================================================ 输出端点选择
# 2026-10-30 改。旧行为是【写死 DEVICE_HINT=("耳机","2-")】, 永不跟随系统默认,
# 实测后果(用户报的正是这个):
#   外接扬声器插上后, Windows 里它落在「扬声器 (2- Realtek(R) Audio)」端点,
#   而代码死活往「耳机 (2- Realtek(R) Audio)」端点送音频 —— 那个孔没接设备,
#   Realtek 回落到电脑自带喇叭 => 听感就是"声音从电脑出来, 外接扬声器不响"。
# 新优先级:
#   ① 显式指定  (config audio_output / set_output_device)  <- 推荐, 界面可下拉
#   ② 系统默认输出端点(同名在 WASAPI 里找一遍)
#   ③ 旧行为 DEVICE_HINT 兜底
#   ④ 第一个 WASAPI 输出端点
def _wasapi_index():
    try:
        for i, h in enumerate(sd.query_hostapis()):
            if "WASAPI" in h["name"]:
                return i
    except Exception:
        pass
    return None


def list_outputs():
    """列出可选输出端点(WASAPI)。返回 [(index, name, samplerate), ...]。"""
    out = []
    try:
        wasapi = _wasapi_index()
        for i, d in enumerate(sd.query_devices()):
            if d["max_output_channels"] <= 0:
                continue
            if wasapi is not None and d["hostapi"] != wasapi:
                continue
            out.append((i, d["name"], int(d["default_samplerate"]) or NATIVE_SR))
    except Exception:
        pass
    return out


def default_output_name():
    """Windows 当前默认输出设备的名字(PortAudio 视角)。拿不到返回 ''。"""
    try:
        return (sd.query_devices(kind="output") or {}).get("name", "") or ""
    except Exception:
        return ""


def _find_device(name):
    """按名字子串找端点(大小写不敏感)。返回 (index, name, sr) 或 None。"""
    low = (name or "").strip().lower()
    if not low:
        return None
    for item in list_outputs():
        if low in item[1].lower():
            return item
    return None


def _resolve_target(name):
    """给定端点名(空=跟随系统默认) 解析出 (index, sr); 名字对不上返回 None。"""
    global _dev_id, _sr, _PREFERRED
    name = (name or "").strip()
    if name:
        hit = _find_device(name)
        return None if hit is None else (hit[0], hit[2])
    # 跟随默认: 借 _pick_device_id 的完整逻辑算一遍(算完还原, 不改动当前选择)。
    # 注意必须同时清掉 _PREFERRED —— 否则上一次的显式指定会把自己解析成"没变",
    # 于是永远切不回系统默认(实测踩过)。
    saved_id, saved_sr, saved_pref = _dev_id, _sr, _PREFERRED
    _dev_id, _PREFERRED = None, None
    try:
        _pick_device_id()
        return _dev_id, _sr
    finally:
        _dev_id, _sr, _PREFERRED = saved_id, saved_sr, saved_pref


def set_output_device(name):
    """显式指定输出端点(子串匹配)。传 ''/None 表示跟随系统默认。

    返回 (ok, 实际生效的端点名)。名字对不上时【不生效】, 保持原选择(不能出哑音频)。
    只有端点真的变了才重建常驻流 —— 幂等调用不该打断正在播放的那一路。
    """
    global _PREFERRED, _dev_id, _dev, _sr
    tgt = _resolve_target(name)
    if tgt is None:
        return False, current_device_name()
    with _lock:
        pref = (name or "").strip() or None
        if _dev is not None and _dev_id == tgt[0]:
            _PREFERRED, _sr = pref, tgt[1]      # 端点没变, 复用流
            return True, current_device_name()
        old, _dev = _dev, None
        _dev_id, _sr, _PREFERRED = tgt[0], tgt[1], pref
    if old is not None:
        try:
            old.stop()
            old.close()
        except Exception:
            pass
    return True, current_device_name()


def current_device_name():
    """当前生效的输出端点名(界面/日志展示用)。"""
    try:
        i = _pick_device_id()
        if i is None:
            return "系统默认(未指定)"
        return sd.query_devices()[i]["name"]
    except Exception:
        return "?"


# ---------------------------------------------------------------- 音频转换

def mp3_bytes_to_native(mp3_path_or_bytes, sr=None):
    """
    mp3 -> 设备原生格式 ndarray(float32, 交错立体声)。
    直接用 decode_file 的 sample_rate/nchannels 参数让 miniaudio 在解码时一次性重采样,
    而不是播放时实时重采样(后者会导致播放断续)。

    2026-10-30: sr 默认取【当前输出端点】的原生采样率(端点变了也要跟着变,
    否则解码 48k 往 44.1k 端点写会变调/爆音)。
    """
    if not sr:
        _pick_device_id()          # 确保 _sr 已按当前端点刷新
        sr = _sr or NATIVE_SR
    sr = int(sr)
    dec = miniaudio.decode_file(
        mp3_path_or_bytes,
        output_format=miniaudio.SampleFormat.FLOAT32,
        nchannels=NATIVE_CH,
        sample_rate=sr,
    )
    arr = np.frombuffer(dec.samples.tobytes(), dtype=np.float32).copy()
    if dec.nchannels == 2:
        # 已经是立体声, 整段归一化即可
        peak = float(np.abs(arr).max()) or 1.0
        arr = arr / peak * 0.9
    else:
        mono = arr
        peak = float(np.abs(mono).max()) or 1.0
        mono = mono / peak * 0.9
        arr = np.repeat(mono, NATIVE_CH)
    n = len(arr) // NATIVE_CH * NATIVE_CH
    return arr[:n].astype(np.float32)


def _frames_gen(samples, block=4096):
    """切成小块喂给 miniaudio, 块大小需 = 帧数(每帧 ch 个采样)"""
    n = len(samples) // NATIVE_CH * NATIVE_CH
    samples = samples[:n]
    for i in range(0, n, block * NATIVE_CH):
        yield samples[i:i + block * NATIVE_CH]


# ---------------------------------------------------------------- 设备管理

def _pick_device_id():
    """
    按优先级挑输出端点(详见上方「输出端点选择」注释):
      ① 显式指定  ② 系统默认  ③ 旧 DEVICE_HINT 兜底  ④ 第一个 WASAPI 输出
    为什么限定 WASAPI + 48000Hz:
      实测该端点在 WASAPI 下原生就是 48000Hz, 音频不经重采样直接进缓冲;
      MME/DirectSound 通道标称 44100Hz, 会被音频引擎二次转换(抖动来源)。
    """
    global _dev_id, _sr
    if _dev_id is not None:
        return _dev_id

    # ① 显式指定
    if _PREFERRED:
        hit = _find_device(_PREFERRED)
        if hit is not None:
            _dev_id, _sr = hit[0], hit[2]
            return _dev_id

    # ② 系统当前默认输出端点
    dflt = default_output_name()
    if dflt:
        hit = _find_device(dflt)
        if hit is not None:
            _dev_id, _sr = hit[0], hit[2]
            return _dev_id

    # ③ 旧行为兜底: 「耳机 (2- Realtek(R) Audio)」
    for i, n, sr in list_outputs():
        if all(k in n for k in DEVICE_HINT):
            _dev_id, _sr = i, sr
            return _dev_id

    # ④ 实在没有 -> 第一个 WASAPI 输出端点
    outs = list_outputs()
    if outs:
        _dev_id, _sr = outs[0][0], outs[0][2]
    return _dev_id


def _get_device():
    """
    复用常驻音频流(关键):
      每次播放都新建/关闭音频流会让 WASAPI 重新建立会话, 首帧被吞 -> 听感断续。
      这里全局只开一次, 预热 60ms 静音后再正式播。
    """
    global _dev
    if _dev is not None:
        return _dev
    _pick_device_id()
    _dev = sd.OutputStream(
        device=_dev_id,
        samplerate=_sr,
        channels=NATIVE_CH,
        blocksize=2048,
        latency="high",          # 大缓冲, 抗系统抖动
    )
    _dev.start()
    # 预热: 60ms 静音, 让 WASAPI 会话与缓冲就位
    _dev.write(np.zeros((int(_sr * 0.06), NATIVE_CH), dtype=np.float32))
    time.sleep(0.18)
    return _dev


def shutdown():
    global _dev
    if _dev is not None:
        try:
            _dev.stop()
            _dev.close()
        except Exception:
            pass
        _dev = None


# ---------------------------------------------------------------- 合成 + 播放

def cache_key(voice, text):
    return hashlib.md5(("%s|%s" % (voice, text)).encode("utf-8")).hexdigest()


def cache_path(voice, text):
    return os.path.join(CACHE_DIR, cache_key(voice, text) + ".mp3")


def has_cache(voice, text):
    """这条 (音色,文本) 本地有没有现成音频? 有则断网也能原音播放, 无需出网。

    压测价值: 192 条跑过一轮后基本都在缓存里 —— 此后临时断网, 依然能用正确的
    外语发音念完, 不会退化成本地英文腔, 跑测结果不会失真。
    """
    p = cache_path(voice, text)
    try:
        return os.path.exists(p) and os.path.getsize(p) >= 512
    except Exception:
        return False


def _asyncio_save(voice, text, path, timeout=SYNTH_TIMEOUT):
    """在子线程里跑一次合成并落盘, 带硬超时。

    为什么必须加超时: 断网时 edge-tts 的 DNS/TLS/WebSocket 握手可能长时间不 return,
    asyncio.run 会一直挂着 —— 192 条×10s 就把整轮压测拖垮了。
    超时后留 daemon 线程自生自灭, 同时删掉可能写了一半的 mp3(否则下一次会被
    当成"有效缓存"直接播放一段哑音频)。
    """
    if edge_tts is None:
        raise RuntimeError("未安装 edge-tts")

    box = {}

    def worker():
        try:
            async def _go():
                await edge_tts.Communicate(text, voice).save(path)
            asyncio.run(_go())
            box["ok"] = True
        except BaseException as e:            # noqa: BLE001 - 必须吞掉一切
            box["err"] = e

    th = threading.Thread(target=worker, daemon=True)
    th.start()
    th.join(timeout)
    if th.is_alive():
        note_fail("合成超时(>%.0fs)" % timeout)
        _discard(path)
        raise RuntimeError("合成超时(>%.0fs) —— 疑似断网" % timeout)
    if not box.get("ok"):
        note_fail(_fmt_err(box.get("err")))
        _discard(path)
        raise box.get("err") or RuntimeError("合成失败")
    n = os.path.getsize(path) if os.path.exists(path) else 0
    if n < 512:
        note_fail("返回音频过小(%d 字节)" % n)
        _discard(path)
        raise RuntimeError("服务端返回音频过小(%d 字节), 疑似被拦截" % n)
    note_ok()


def _discard(path):
    """删掉可能写了一半的缓存文件(留着会被当成有效缓存 → 播一段哑音频)"""
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass


def synth(voice, text):
    """合成并返回原生格式 ndarray。带磁盘缓存。"""
    key = hashlib.md5(("%s|%s" % (voice, text)).encode("utf-8")).hexdigest()
    mp3 = os.path.join(CACHE_DIR, key + ".mp3")
    if not os.path.exists(mp3) or os.path.getsize(mp3) < 512:
        _asyncio_save(voice, text, mp3)
    return mp3_bytes_to_native(mp3)


def _play_samples(samples):
    """把 ndarray(交错立体声) 写进常驻流并等真正播完"""
    dev = _get_device()
    dur = len(samples) / NATIVE_CH / _sr
    lat = float(getattr(dev, "latency", 0.0) or 0.0)
    if lat <= 0:
        lat = 0.12
    with _lock:
        dev.write(samples.reshape(-1, NATIVE_CH))
        # 数据进缓冲后还要等缓冲排空, 否则返回太早(下一句会打断上一句)
        time.sleep(dur * 0.15 + lat + 0.10)
    return dur


def speak(voice, text, volume=1.0):
    """
    合成并播放。同步阻塞, 播完返回。
    返回 dict: {dur, synth_sec, play_sec, device}

    2026-10-29: 成败记账放在这一层(synth 之外还有解码/播放两个环节会抛错),
    任何一步失败都要进熔断, 否则下次还会照走网络 —— 一轮 192 条全白等超时。
    """
    t0 = time.time()
    try:
        samples = synth(voice, text)
    except Exception as e:
        note_fail(_fmt_err(e))
        raise
    try:
        if volume != 1.0:
            samples = samples * volume
        t1 = time.time()
        dur = _play_samples(samples)
    except Exception as e:
        note_fail("播放失败: %s" % _fmt_err(e))
        raise
    t2 = time.time()
    note_ok()
    return {
        "dur": dur,
        "synth_sec": t1 - t0,
        "play_sec": t2 - t1,
        "device": current_device_name(),
    }


def speak_wav_file(path):
    """直接播放本地 wav/mp3 文件(调试用)"""
    return _play_samples(mp3_bytes_to_native(path))


def play_test_tone(device_name=None, freq=440.0, sec=1.2):
    """不联网试听: 往指定(或当前)端点播一声提示音 —— 用来确认到底哪个设备在响。

    压测前的必备动作: 界面选完输出端点点一下「试听」, 耳朵确认外接扬声器真的出声了,
    再开跑。否则会重现"代码写死耳机端点 -> 声音从电脑自带喇叭出来"的假成功。

    返回 (ok:bool, 端点名:str, 时长/错误信息)。
    """
    try:
        if device_name:
            ok, name = set_output_device(device_name)
            if not ok:
                return False, name, "端点不存在: %s" % device_name
        else:
            name = current_device_name()
        _pick_device_id()
        n = int(_sr * sec)
        t = np.arange(n, dtype=np.float32) / float(_sr)
        # 30ms 淡入淡出, 防止爆音
        env = np.minimum(np.minimum(t / 0.03, (sec - t) / 0.03), 1.0).astype(np.float32)
        tone = (np.sin(2.0 * np.pi * freq * t) * 0.35 * env).astype(np.float32)
        dur = _play_samples(np.repeat(tone, NATIVE_CH).astype(np.float32))
        return True, name, round(dur, 2)
    except Exception as e:
        return False, current_device_name(), "%s: %s" % (type(e).__name__, str(e)[:100])


# ---------------------------------------------------------------- 探活(驱动界面状态灯)

PROBE_TEXT = "OK"
_PROBE_FILE = os.path.join(CACHE_DIR, "_probe_online.mp3")


def cache_stats():
    """已缓存的合成音频条数/体积 —— 断网时这些仍能正常朗读。"""
    try:
        fs = [f for f in os.listdir(CACHE_DIR)
              if f.endswith(".mp3") and not f.startswith("_probe")]
        return {"count": len(fs),
                "bytes": sum(os.path.getsize(os.path.join(CACHE_DIR, f)) for f in fs)}
    except Exception:
        return {"count": 0, "bytes": 0}


def _fmt_err(e):
    """把 edge-tts 的异常翻成人能看懂的中文原因(界面状态灯用)。"""
    if e is None:
        return "未知错误"
    s = "%s: %s" % (type(e).__name__, e)
    low = s.lower()
    # 注: s 里已含异常类名(type(e).__name__), 可按类名兜底, 别只靠英文文案
    if ("getaddrinfo" in low or "gaierror" in low or "dnserror" in low
            or "name or service" in low or "nodename" in low
            or "name resolution" in low):
        return "DNS 解析失败(无网络 / 未配代理)"
    if "timed out" in low or "timeout" in low:
        return "连接超时(网络不通或被防火墙拦)"
    if "connectionreset" in low or "connection aborted" in low or "econnreset" in low:
        return "连接被重置(防火墙 / 安全软件拦截)"
    if "handshake" in low or "403" in s or "401" in s:
        return "服务端拒绝(%s)" % s.split(":")[0]
    if "noaudio" in low.replace(" ", ""):
        return "服务端未返回音频"
    if "ssl" in low or "certificate" in low:
        return "SSL 校验失败(公司代理常见)"
    return s[:90]


def probe(timeout=6.0, voice=None):
    """
    真·探活: 绕过缓存, 真合成一小段(走网络), 用来驱动界面状态灯。

    为什么不用 ping: 压测机常常"能上内网、上不了微软服务", ping 通不代表 edge-tts 通;
    反之被代理拦了也不代表完全断网。只有真合成一次, 才能反映"这一句到底能不能念对"。

    返回 dict:
      ok         bool  神经语言当前可用
      reason     str   不可用时的人话原因(可用时为空)
      latency_ms int   一次合成往返耗时
      voice      str   探测用的音色
      cached     int   本地已缓存条数(断网时这些还能用)
    """
    v = voice or WAKE_VOICE
    out = {"ok": False, "reason": "", "latency_ms": 0, "voice": v,
           "cached": cache_stats()["count"]}

    if edge_tts is None:
        out["reason"] = "依赖缺失: edge-tts 未安装"
        return out
    if miniaudio is None:
        out["reason"] = "依赖缺失: miniaudio 未安装"
        return out
    if sd is None:
        out["reason"] = "依赖缺失: sounddevice 未安装"
        return out

    box = {}

    def worker():
        try:
            async def _go():
                await edge_tts.Communicate(PROBE_TEXT, v).save(_PROBE_FILE)
            asyncio.run(_go())
            box["ok"] = True
        except BaseException as e:          # 探活要吞掉一切异常
            box["err"] = e

    t0 = time.time()
    th = threading.Thread(target=worker, daemon=True)
    th.start()
    th.join(timeout)
    out["latency_ms"] = int((time.time() - t0) * 1000)

    if th.is_alive():
        # 线程还在跑 = 卡在网络上; 留它自生自灭(daemon), 下次探活重新来
        out["reason"] = "合成超时(>%.0fs)" % timeout
        return out
    if not box.get("ok"):
        out["reason"] = _fmt_err(box.get("err"))
        return out

    n = os.path.getsize(_PROBE_FILE) if os.path.exists(_PROBE_FILE) else 0
    try:
        os.remove(_PROBE_FILE)
    except Exception:
        pass
    if n < 256:
        out["reason"] = "返回音频过小(%d 字节), 疑似被拦截" % n
        note_fail(out["reason"])
    else:
        out["ok"] = True
        # 关键: 探活成功 = 网络回来了 -> 立刻解除熔断, 下一条指令就重新走神经语言
        reset_cooldown()
    return out


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "list":
        # 列出可选输出端点: python neural_speaker.py list
        print("系统默认输出:", default_output_name() or "?")
        print("当前生效    :", current_device_name())
        print("-" * 60)
        for i, n, sr in list_outputs():
            print("[%2d] %-46s %dHz" % (i, n[:46], sr))
        raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "tone":
        # 指定端点试听(不联网): python neural_speaker.py tone 扬声器
        dev = sys.argv[2] if len(sys.argv) > 2 else None
        ok, name, info = play_test_tone(dev)
        print("试听%s | 端点=%s | %s" % ("成功" if ok else "失败", name, info))
        shutdown()
        raise SystemExit(0 if ok else 1)
    if len(sys.argv) > 1 and sys.argv[1] == "probe":
        # 只探活不出声: python neural_speaker.py probe [voice] [timeout]
        r = probe(float(sys.argv[3]) if len(sys.argv) > 3 else 6.0,
                  sys.argv[2] if len(sys.argv) > 2 else None)
        print("神经语言: %s | %s | %dms | 音色=%s | 已缓存 %d 条"
              % ("在线" if r["ok"] else "离线", r["reason"] or "-",
                 r["latency_ms"], r["voice"], r["cached"]))
        raise SystemExit(0 if r["ok"] else 1)
    v = sys.argv[1] if len(sys.argv) > 1 else "en-US-AriaNeural"
    t = sys.argv[2] if len(sys.argv) > 2 else "Hello IM, how many years has MG been founded"
    print("voice=%s" % v)
    print("text =%s" % t)
    r = speak(v, t)
    print("音频时长 %.2fs | 合成 %.2fs | 播放阻塞 %.2fs | 设备 %s"
          % (r["dur"], r["synth_sec"], r["play_sec"], r["device"]))
    shutdown()
