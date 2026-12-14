# -*- coding: utf-8 -*-
"""西班牙语(墨西哥)语言包 —— 2026-10-13 新建。

数据全部共享自 `_es_comun.py`(纯数据基类), 本文件只声明身份 + 选择哪套措辞。
改指令/短语/数字词 -> 只改 `_es_comun.py` 一处, 三个西语变体同时生效。
要单独定制本变体 -> 在本文件里覆盖同名变量即可(如 COMMANDS = [...] 或 VOICE_HINTS = (...)),
  覆盖优先于基类, 不影响其他变体。

INCLUDE = "_es_comun" 是加载器支持的共享声明(见 langs/__init__.py「共享数据」约定)。
唤醒词 Hello IM / 唤醒 voice 英语(en-GB) 也继承自基类(阿语实测: 只有英文唤醒词能唤醒)。
"""
INCLUDE = "_es_comun"

CODE = "es-MX"
NAME = "Español (México)"          # 车机语言菜单显示名
NAME_ZH = "西班牙语(墨西哥)"         # 压测台下拉框里的中文名

# 措辞版本: 西班牙用 Prende / ventanilla(拉美习惯)
COMMANDS = COMMANDS_LATAM
VOICE_HINTS = VOICE_HINTS_LATAM
