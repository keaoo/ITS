# -*- coding: utf-8 -*-
"""阿拉伯语(沙特)语言包 —— 2026-10-28 批量生成。

数据全部共享自 ar-AE(同一阿语族), 本文件只声明身份。
改指令/短语/数字词 -> 只改 ar-AE 模块一处, 阿联酋/沙特两个变体同时生效。
要单独定制本变体 -> 在本文件里覆盖同名变量即可(覆盖优先于基类)。

INCLUDE 机制见 langs/__init__.py「共享数据」约定。
唤醒词 Hello IM / 唤醒 voice 英语(en-GB) 继承自基类(实测: 只有英文唤醒词能唤醒)。
朗读 voice: ar-SA-ZariyahNeural(在线神经语音, 主通道)。
"""
INCLUDE = "ar-AE_阿联酋_阿拉伯语"

CODE = "ar-SA"
NAME = "العربية (السعودية)"        # 车机语言菜单显示名
NAME_ZH = "阿拉伯语(沙特)"          # 压测台下拉框里的中文名

# PC SAPI 回退 voice 匹配串(沙特音色通常名含 Hoda/Naayf)
VOICE_HINTS = ("Hoda", "Naayf", "Arabic", "ar-SA", "Saudi")
