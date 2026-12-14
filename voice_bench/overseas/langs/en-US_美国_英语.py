# -*- coding: utf-8 -*-
"""英语(美国)语言包 —— 2026-10-28 批量生成。

数据全部共享自 en-GB(默认英文包): COMMANDS 为空 -> 与 en-GB 一样走
commands_overseas.json(历史行为零变化)。本文件只声明身份。
要单独定制本变体 -> 在本文件里覆盖同名变量即可(覆盖优先于基类)。

INCLUDE 机制见 langs/__init__.py「共享数据」约定。
朗读 voice: en-US-AriaNeural(在线神经语音, 主通道) / 本机 SAPI 有 Zira 可作回退。
"""
INCLUDE = "en-GB_英国_英语"

CODE = "en-US"
NAME = "English (United States)"   # 车机语言菜单显示名
NAME_ZH = "英语(美国)"              # 压测台下拉框里的中文名

# PC SAPI 回退 voice 匹配串(美式音色通常名含 Zira/David)
VOICE_HINTS = ("Zira", "David", "American", "en-US", "United States")
