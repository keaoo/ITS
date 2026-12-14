# -*- coding: utf-8 -*-
"""压测台语言模块包(2026-10-12 新增)。

每种语言/地区一个独立模块, 按【国家_语言】命名(与车机设置里的语言列表 1:1,
以后增删语言只动本目录, 引擎和其他模块零感知):

  en-GB_英国_英语.py       现有英文词表原样抽取(默认语言, 行为零变化)
  ar-AE_阿联酋_阿拉伯语.py  阿拉伯语(阿联酋), 第一个新语言模块

模块约定(暴露以下名字; 缺失字段由主脚本 apply_lang_pack 保持原常量不变):
  CODE / NAME / NAME_ZH    语言代码 / 车机语言对话框显示名 / 中文名
  WAKE_WORD                该语言下车机唤醒词(主脚本切语言时自动填到界面唤醒词框)
  VOICE_HINTS              PC SAPI voice 描述匹配串列表(选朗读 voice 用)
  COMMANDS                 指令表 [{"cmd","zh","sig","expect","kind"}...]
                           cmd=念给车机的指令; sig/expect/kind 可选(显式硬闭环映射);
                           英文包留空 -> 仍走 commands_overseas.json(与历史一致)
  NUM_WORDS                数字词 {词: 数}(档位/数量解析用)
  REFUSE_PHRASES           拒绝类短语(子串匹配)
  REFUSE_WORDS             拒绝类短词(\b 词边界匹配)
  CONDITION_FAIL           条件不满足短语(子串匹配)
  SUCCESS_LAST / BOUNDARY / GOODBYE / WAKE_ACK / CANCEL_INTENT /
  DIALOGUE_CANCELLED / GREET_ONLY / GREET_GENERIC / GREET_INTENT
                           正则源串(主脚本负责编译)
  MISROUTE                 [(应答子串, 指令正则源), ...] 语义错路由规则

共享数据(2026-10-13 新增, 用户授权):
  同一语言族的多个地区变体(如西班牙语 es-ES / es-MX / es-CL)可以共享一份数据,
  避免"改一条指令要改三处"。做法**不是**在语言模块里写 import 代码, 而是:
    · 共享数据放 `_` 开头的文件(如 `_es_comun.py`) —— 下划线 = 不是语言, 不进下拉框;
      该文件仍是【纯数据】, 只有常量赋值, 没有逻辑;
    · 变体模块声明 `INCLUDE = "_es_comun"`, 加载器会先把基类的公开名字注入进来
      再执行本模块 —— 于是模块内可以直接写 COMMANDS = COMMANDS_LATAM 这类覆盖,
      等于 `from _es_comun import *` 之后再按需覆盖;
    · 变体里凡是自己定义过的名字优先(覆盖基类), 没定义的自动继承基类。
  好处: 改一处三处生效、杜绝变体漂移、变体文件只剩几行、加新地区只要几行。
  代价: 基类写坏会同时影响该族全部变体(靠回归测试兜)。

红线: 本包只放"数据 + 正则源", 不放任何逻辑(合并逻辑一律留在本加载器/主脚本侧);
      主脚本是唯一使用者。
"""
import os
import re
import importlib.util

LANG_DIR = os.path.dirname(os.path.abspath(__file__))


def _load_module(path, _depth=0):
    """按文件路径加载语言模块(不入 sys.modules, 每次全新执行, 改文件即生效)。

    支持 INCLUDE 共享数据: 先用纯文本探测本文件声明的 INCLUDE, 把基类的公开名字
    注入命名空间后, 再执行本模块 —— 模块内即可直接引用/覆盖基类里的常量。
    (递归上限 2 层: 只有变体可以 INCLUDE, 基类不允许再 INCLUDE。)
    """
    name = "bench_lang_" + os.path.splitext(os.path.basename(path))[0].replace("-", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    if _depth < 2:
        try:
            with open(path, "r", encoding="utf-8") as f:
                src = f.read()
            m = re.search(r'^\s*INCLUDE\s*=\s*["\']([^"\']+)["\']', src, re.M)
            if m:
                base_path = os.path.join(LANG_DIR, m.group(1) + ".py")
                if os.path.isfile(base_path):
                    base = _load_module(base_path, _depth + 1)
                    for k in dir(base):
                        if not k.startswith("_"):
                            setattr(mod, k, getattr(base, k))
        except Exception:
            pass                      # 基类取不到就让本模块自己报缺失, 不阻断加载
    spec.loader.exec_module(mod)
    return mod


def _lang_files():
    """全部语言模块(跳过 __init__ 与 `_` 开头的共享数据文件)。"""
    out = []
    try:
        for fn in sorted(os.listdir(LANG_DIR)):
            if fn.endswith(".py") and fn != "__init__.py" and not fn.startswith("_"):
                out.append(os.path.join(LANG_DIR, fn))
    except Exception:
        pass
    return out


def available():
    """扫描全部语言模块 -> [(code, 中文名, 车机显示名)]; 加载失败的跳过。"""
    out = []
    for p in _lang_files():
        try:
            m = _load_module(p)
            out.append((getattr(m, "CODE", "?"), getattr(m, "NAME_ZH", "?"),
                        getattr(m, "NAME", "")))
        except Exception:
            continue
    return out


def load(code):
    """按语言代码找模块并加载 -> 模块对象; 找不到/加载失败返回 None。"""
    for p in _lang_files():
        try:
            m = _load_module(p)
        except Exception:
            continue
        if getattr(m, "CODE", None) == code:
            return m
    return None
