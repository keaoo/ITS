# -*- coding: utf-8 -*-
"""判卷规则外置加载器 (2026-11-30)

压测台的「判卷标准」(拒绝话术/成功话术/边界通过/硬失败特征/信号映射...)
原本全部硬编码在 voice_bench_overseas.py 里。本加载器把它们外置到:
    rules/judgment_rules.json

设计原则(宁可不生效, 不能判错):
  * 文件缺失 / JSON 损坏 / 条目非法 -> 对应条目回落内置默认, 引擎照常跑;
  * 短语名单类(refuse_phrases 等) -> 外置条目【追加】到内置名单后, 不会丢内置条目;
  * 正则类(带 _re 结尾)         -> 【整体替换】内置正则; 编译失败则保留默认并提示;
  * 信号映射类(win/hvac/seat)   -> 按键覆盖, 未提到的键保留内置值;
  * 日志取证格式(showTTSText / on notify / SOME-IP 抓取正则)不在外置范围 ——
    它们是"取证耳朵", 与车机固件日志格式强绑定, 改错会导致整轮数据作废。
"""
import json
import os
import re

APP_DIR = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(APP_DIR, "rules", "judgment_rules.json")


def load_rules():
    """读取外置规则。返回 (data, msg): data=None 表示不加载(文件缺失/损坏)。"""
    if not os.path.exists(RULES_PATH):
        return None, "未找到 rules/judgment_rules.json, 使用内置默认判卷规则"
    try:
        with open(RULES_PATH, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return None, "rules/judgment_rules.json 顶层不是 JSON 对象, 忽略"
        return data, ""
    except Exception as e:
        return None, "rules/judgment_rules.json 解析失败(%s), 本次使用内置默认" % e


def apply(mod, data, notes):
    """把外置规则合并进主引擎模块 mod(voice_bench_overseas)。
    notes: 字符串列表, 逐条说明生效情况(启动后回显到 GUI 日志)。"""
    tr = data.get("text_rules")
    sr = data.get("signal_rules")
    tr = tr if isinstance(tr, dict) else {}
    sr = sr if isinstance(sr, dict) else {}

    # ---------- 短语/名单类: 追加合并 ----------
    def merge_str_list(attr, items):
        cur = [str(x) for x in getattr(mod, attr)]
        add = 0
        for x in (items or []):
            x = str(x).strip()
            if x and x not in cur:
                cur.append(x)
                add += 1
        if add:
            setattr(mod, attr, cur)
            notes.append("[规则] %s 追加 %d 条外置条目" % (attr, add))

    merge_str_list("REFUSE_PHRASES", tr.get("refuse_phrases"))
    merge_str_list("REFUSE_WORDS", tr.get("refuse_words"))
    merge_str_list("CONDITION_FAIL", tr.get("condition_fail"))

    # TELEMETRY_DENY 是 dict(键为信号名), 追加键
    deny = sr.get("telemetry_deny")
    if isinstance(deny, list) and deny:
        cur = dict(getattr(mod, "TELEMETRY_DENY"))
        add = 0
        for k in deny:
            k = str(k).strip()
            if k and k not in cur:
                cur[k] = True
                add += 1
        if add:
            setattr(mod, "TELEMETRY_DENY", cur)
            notes.append("[规则] TELEMETRY_DENY 追加 %d 个噪声信号" % add)

    # ACTUATOR_PREFIXES 是 tuple, 追加前缀
    pre = sr.get("actuator_prefixes")
    if isinstance(pre, list) and pre:
        cur = tuple(getattr(mod, "ACTUATOR_PREFIXES"))
        add = tuple(str(x).strip() for x in pre
                    if str(x).strip() and str(x).strip() not in cur)
        if add:
            setattr(mod, "ACTUATOR_PREFIXES", cur + add)
            notes.append("[规则] ACTUATOR_PREFIXES 追加 %d 个前缀" % len(add))

    # SVC_RELEVANCE: [{"cmd": "指令关键词正则", "keywords": ["服务名片段", ...]}]
    svc = sr.get("svc_relevance")
    if isinstance(svc, list) and svc:
        cur = list(getattr(mod, "SVC_RELEVANCE"))
        add = 0
        for item in svc:
            try:
                pat = str(item["cmd"]).strip()
                kws = [str(k) for k in item.get("keywords", [])]
                if pat and kws:
                    cur.append((pat, kws))
                    add += 1
            except Exception:
                notes.append("[规则] ⚠ svc_relevance 条目格式错, 已跳过: %r" % (item,))
        if add:
            setattr(mod, "SVC_RELEVANCE", cur)
            notes.append("[规则] SVC_RELEVANCE 追加 %d 条服务相关性" % add)

    # MISROUTE_RULES: [{"phrase": "应答短语", "cmd_re": "指令不应含的正则"}]
    mis = sr.get("misroute_rules")
    if isinstance(mis, list) and mis:
        cur = list(getattr(mod, "MISROUTE_RULES"))
        add = 0
        for item in mis:
            try:
                phrase = str(item["phrase"])
                pat = re.compile(str(item["cmd_re"]), re.IGNORECASE)
                cur.append((phrase, pat))
                add += 1
            except Exception as e:
                notes.append("[规则] ⚠ misroute_rules 条目非法(%s), 已跳过" % e)
        if add:
            setattr(mod, "MISROUTE_RULES", cur)
            notes.append("[规则] MISROUTE_RULES 追加 %d 条错路由规则" % add)

    # ---------- 正则类: 整体替换(非法回落默认) ----------
    def rep_re(attr, key, flags=re.IGNORECASE):
        pat = tr.get(key)
        if pat is None or str(pat).strip() == "":
            return
        try:
            setattr(mod, attr, re.compile(str(pat), flags))
            notes.append("[规则] %s 已由外置配置替换" % attr)
        except Exception as e:
            notes.append("[规则] ⚠ %s 外置正则非法(%s), 保留内置默认" % (attr, e))

    rep_re("GOODBYE_RE", "goodbye_re")
    rep_re("WAKE_ACK_RE", "wake_ack_re")
    rep_re("RE_FAIL_HARD", "hard_fail_re")
    rep_re("_BOUNDARY_RE", "boundary_re")
    rep_re("SUCCESS_LAST_RE", "success_last_re")
    rep_re("SUCC_IN_TTS_RE", "success_in_tts_re")
    rep_re("CANCEL_INTENT_RE", "cancel_intent_re")
    rep_re("RE_DIALOGUE_CANCELLED", "dialogue_cancelled_re")
    rep_re("GREET_ONLY_RE", "greet_only_re")
    rep_re("GREET_GENERIC_RE", "greet_generic_re")
    rep_re("GREET_INTENT_RE", "greet_intent_re")
    rep_re("CAR_CTRL_CN_RE", "car_ctrl_keywords_cn", flags=0)   # 中文关键词原逻辑不区分大小写无关
    rep_re("CAR_CTRL_EN_RE", "car_ctrl_keywords_en")

    # ---------- 信号映射类: 按键覆盖 ----------
    for attr, key in (("WIN_SIGNALS", "win_signals"),
                      ("HVAC_SIGNALS", "hvac_signals"),
                      ("SEAT_SIGNALS", "seat_signals")):
        d = sr.get(key)
        if isinstance(d, dict) and d:
            cur = dict(getattr(mod, attr))
            cur.update({str(k): str(v) for k, v in d.items()})
            setattr(mod, attr, cur)
            notes.append("[规则] %s 覆盖/新增 %d 个键" % (attr, len(d)))

    # ---------- 标量类: 覆盖 ----------
    scalars = (("car_ctrl_on", "CAR_CTRL_ON", str),
               ("car_ctrl_off", "CAR_CTRL_OFF", str),
               ("ac_temp_lo", "AC_TEMP_LO", float),
               ("ac_temp_hi", "AC_TEMP_HI", float),
               ("ac_temp_lo_floor", "AC_TEMP_LO_FLOOR", float),
               ("ac_temp_hi_ceil", "AC_TEMP_HI_CEIL", float))
    for key, attr, cast in scalars:
        if key in sr:
            try:
                setattr(mod, attr, cast(sr[key]))
                notes.append("[规则] %s = %r (外置覆盖)" % (attr, getattr(mod, attr)))
            except Exception:
                notes.append("[规则] ⚠ %s 值非法(%r), 保留内置默认" % (key, sr[key]))
