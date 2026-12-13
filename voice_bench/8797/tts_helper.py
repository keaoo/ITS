# -*- coding: utf-8 -*-
"""
方言语音合成 + 同步播放 helper（由 D 盘 .tts_env 的 python 执行）。

主程序 voice_bench.py 用系统 python 启动，不 import edge_tts；
发音时 subprocess 调用本脚本：
    <venv_python> tts_helper.py say <文本> <嗓音ID> <缓存目录>

设计要点：
  1. edge-tts 在线合成 mp3，按 (嗓音+文本) 哈希缓存到 D 盘；命中缓存不联网。
  2. 用 Windows Media Player COM 同步播放，播完才退出（对齐原 SAPI.Speak 的阻塞语义）。
  3. 支持 --pregen 批量预合成，方便有网时一次性生成全部指令音频，现场无网也能压测。
"""
import sys
import os
import time
import hashlib
import asyncio

RATE = "+0%"        # 语速：与常速一致
VOLUME = "+0%"      # 音量：与常速一致


def _cache_path(text, voice, cache_dir):
    key = hashlib.md5((voice + "\x01" + text).encode("utf-8")).hexdigest()
    d = os.path.join(cache_dir, "tts_cache")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, key + ".mp3")


def _synth(text, voice, outpath):
    import edge_tts
    async def _run():
        c = edge_tts.Communicate(text, voice, rate=RATE, volume=VOLUME)
        await c.save(outpath)
    asyncio.run(_run())


def _play(path):
    """同步播放 mp3, 播完返回。用 Windows 自带 winmm(mciSendString), 不依赖 WMPlayer COM。
    wait 标志阻塞到播放结束; 无音频设备时快速返回错误而非挂死, 避免压测线程卡住。"""
    import ctypes
    path = os.path.abspath(path)
    winmm = ctypes.windll.winmm
    alias = "vbtts%d" % (int(time.time() * 1000) % 100000)
    r = winmm.mciSendStringW(u'open "%s" alias %s' % (path, alias), None, 0, None)
    if r != 0:
        r = winmm.mciSendStringW(u'open "%s" type mpegvideo alias %s' % (path, alias), None, 0, None)
        if r != 0:
            return -1, "mci open failed: %d" % r
    try:
        # 不带 wait: 异步启动, Python 层轮询状态, 可控超时, 不挂死
        r = winmm.mciSendStringW(u'play %s' % alias, None, 0, None)
        if r != 0:
            return -1, "mci play failed: %d" % r
        buf = ctypes.create_unicode_buffer(64)
        t0 = time.time()
        started = False
        while time.time() - t0 < 90:
            winmm.mciSendStringW(u'status %s mode' % alias, buf, 64, None)
            mode = buf.value.lower()
            if mode == "playing":
                started = True
            elif started and mode in ("stopped", "ready", ""):
                break
            elif mode in ("stopped", "") and not started and time.time() - t0 > 1.5:
                # 一直没进入 playing(多半无声卡), 别干等
                break
            time.sleep(0.1)
        return 0, ""
    finally:
        winmm.mciSendStringW(u'stop %s' % alias, None, 0, None)
        winmm.mciSendStringW(u'close %s' % alias, None, 0, None)


def cmd_say(args):
    # args: text voice cache_dir
    text = args[0]
    voice = args[1]
    cache_dir = args[2]
    path = _cache_path(text, voice, cache_dir)
    try:
        if not (os.path.exists(path) and os.path.getsize(path) > 1024):
            _synth(text, voice, path)
        if not (os.path.exists(path) and os.path.getsize(path) > 1024):
            return -1, "合成失败：无有效音频文件"
        return _play(path)
    except Exception as e:
        return -1, str(e)


def cmd_pregen(args):
    # args: commands_json voice cache_dir wake_word wake_voice
    import json
    commands_path, voice, cache_dir = args[0], args[1], args[2]
    wake = args[3] if len(args) > 3 else ""
    wake_voice = args[4] if len(args) > 4 else "zh-CN-XiaoxiaoNeural"
    with open(commands_path, "r", encoding="utf-8") as f:
        cmds = json.load(f)
    jobs = []
    if wake:
        jobs.append((wake, wake_voice))
    for c in cmds:
        jobs.append((str(c), voice))
    ok = 0
    fail = 0
    for i, (text, v) in enumerate(jobs):
        path = _cache_path(text, v, cache_dir)
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            ok += 1
            continue
        try:
            _synth(text, v, path)
            if os.path.exists(path) and os.path.getsize(path) > 1024:
                ok += 1
                print("PREGEN %d/%d OK  %s" % (i + 1, len(jobs), text[:30]), flush=True)
            else:
                fail += 1
                print("PREGEN %d/%d FAIL %s" % (i + 1, len(jobs), text[:30]), flush=True)
        except Exception as e:
            fail += 1
            print("PREGEN %d/%d ERR  %s : %s" % (i + 1, len(jobs), text[:30], str(e)[:80]), flush=True)
    print("PREGEN_DONE ok=%d fail=%d" % (ok, fail), flush=True)
    return 0, ""


def main():
    if len(sys.argv) < 2:
        print("usage: tts_helper.py say <text> <voice> <cache_dir> | --pregen <json> <voice> <cache_dir> [wake] [wake_voice]")
        sys.exit(2)
    if sys.argv[1] == "say":
        rc, err = cmd_say(sys.argv[2:5])
    elif sys.argv[1] == "--pregen":
        rc, err = cmd_pregen(sys.argv[2:])
    else:
        print("unknown command: " + sys.argv[1])
        sys.exit(2)
    if rc != 0:
        print("TTS_ERROR: " + str(err), file=sys.stderr, flush=True)
    sys.exit(rc)


if __name__ == "__main__":
    main()
