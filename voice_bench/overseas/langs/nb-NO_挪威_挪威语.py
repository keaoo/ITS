# -*- coding: utf-8 -*-
"""挪威语(挪威)语言包 —— 2026-10-28 批量生成(脚本 gen, 非手写)。

车机侧: aiassistant 资源含 nb-NO(20 语种之一); 音色 neural_speaker 已映射。
指令表: 与 fr/de/ar/es 完全一致的 74 条(同信号映射), cmd 由机翻初填。
软判定正则: ⚠️ 全部为【初值/机翻推测】, 未实车校准!
  首次实车跑后必须按车机实际应答逐条修正 REFUSE/SUCCESS/BOUNDARY 等。
朗读 voice: nb-NO-PernilleNeural(在线神经语音, 主通道)。
"""
CODE = "nb-NO"
NAME = "Norsk"
NAME_ZH = "挪威语(挪威)"

WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"          # 唤醒词 Hello IM 是英文, 用 en voice 朗读

# PC SAPI 回退 voice 匹配串(本机大概率未装, 神经语音为主通道时仅作提示)
VOICE_HINTS = ('Pernille', 'Norwegian', 'nb-NO', 'Norway')

# ---------------- 指令表(74 条, 与 de/ar/es/fr 同信号映射) ----------------
# ---------------- 指令表(192 条, 与 commands_nb-NO.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_nb-NO.json 同步) ----------------
COMMANDS = [
    {'cmd': 'Skru av klimaanlegget', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Skru på klimaanlegget', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Senk temperaturen på klimaanlegget', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Senk temperaturen på klimaanlegget med 2 grader', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'Still temperaturen til maksimum', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Still klimaanlegget til minimum', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Still temperaturen på klimaanlegget til 21 grader', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': 'Øk temperaturen på klimaanlegget', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Øk temperaturen på klimaanlegget med 2 grader', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': 'Rett luftstrømmen mot ansiktet', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Senk viftehastigheten', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Still viftehastigheten til maksimum', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Still viftehastigheten til minimum', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Øk viftehastigheten', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Skru av avrimingen', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Skru på avrimingen', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'God morgen', 'zh': '早上好'},
    {'cmd': 'Hvor mange år har MG eksistert', 'zh': 'MG成立多少年'},
    {'cmd': 'Avslå', 'zh': '拒绝'},
    {'cmd': 'Bekreft', 'zh': '确认'},
    {'cmd': 'Avslutt', 'zh': '退出'},
    {'cmd': 'Åpne siden med tips', 'zh': '打开包含建议的页面'},
    {'cmd': 'Startside', 'zh': '主页'},
    {'cmd': 'Senk lydstyrken', 'zh': '降低音量'},
    {'cmd': 'Still lydstyrken til maksimum', 'zh': '将音量调到最大'},
    {'cmd': 'Still lydstyrken til minimum', 'zh': '将声音设置为最小值'},
    {'cmd': 'Lyd av', 'zh': '静音'},
    {'cmd': 'Lyd på', 'zh': '请取消静音'},
    {'cmd': 'Øk lydstyrken', 'zh': '增大声音'},
    {'cmd': 'Fjern fra favorittlisten', 'zh': '从收藏列表中移除'},
    {'cmd': 'Slett denne kanalen fra favoritter', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'Slett sangen fra mine favoritter', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'Skru av Amazon Music', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'Lukk DAB-radio', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'Skru av YouTube Music', 'zh': '关闭YouTube音乐'},
    {'cmd': 'Skru av online musikk', 'zh': '关闭在线音乐'},
    {'cmd': 'Lukk kanalen', 'zh': '关闭当前电台'},
    {'cmd': 'Skru av musikken', 'zh': '关掉音乐'},
    {'cmd': 'Lagre denne kanalen som favoritt', 'zh': '将此电台保存为收藏'},
    {'cmd': 'Legg sangen til i favoritter', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'Gjenta alle', 'zh': '全部循环'},
    {'cmd': 'Gjenta denne sangen', 'zh': '循环播放这首歌曲'},
    {'cmd': 'Slå av shuffle', 'zh': '取消随机播放'},
    {'cmd': 'Shuffle', 'zh': '随机播放'},
    {'cmd': 'Neste kanal', 'zh': '下一个频道'},
    {'cmd': 'Neste sang', 'zh': '下一首'},
    {'cmd': 'Pause radioen', 'zh': '暂停收音机'},
    {'cmd': 'Stopp musikken', 'zh': '停止播放音乐'},
    {'cmd': 'Spill min favorittkanal', 'zh': '播放我收藏的电台'},
    {'cmd': 'Spill min favorittmusikk', 'zh': '播放我最喜欢的音乐'},
    {'cmd': 'Spill sanger med Michael Jackson', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'Skru på Amazon Music', 'zh': '开启亚马逊音乐'},
    {'cmd': 'Spill musikk fra USB', 'zh': '播放 USB 音乐'},
    {'cmd': 'Skru på YouTube Music', 'zh': '开启YouTube音乐'},
    {'cmd': 'Åpne online musikk', 'zh': '打开在线音乐'},
    {'cmd': 'Spill sangen Moonlight', 'zh': '播放歌曲《月光》'},
    {'cmd': 'Spill musikk via Bluetooth', 'zh': '播放蓝牙音乐'},
    {'cmd': 'Spill musikken', 'zh': '请播放音乐'},
    {'cmd': 'Spill AM-radio', 'zh': '播放 AM 电台'},
    {'cmd': 'Skru på DAB-radio', 'zh': '打开DAB'},
    {'cmd': 'Spill FM-radio', 'zh': '播放FM'},
    {'cmd': 'Åpne radioen', 'zh': '打开收音机'},
    {'cmd': 'Forrige sang', 'zh': '上一首音乐'},
    {'cmd': 'Fortsett', 'zh': '继续播放'},
    {'cmd': 'Fortsett musikken', 'zh': '继续播放音乐'},
    {'cmd': 'Senk skjermens lysstyrke', 'zh': '降低屏幕亮度'},
    {'cmd': 'Still skjermens lysstyrke til maksimum', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': 'Still skjermens lysstyrke til minimum', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'Øk skjermens lysstyrke', 'zh': '提高屏幕亮度'},
    {'cmd': 'Hvordan er været', 'zh': '天气怎么样'},
    {'cmd': 'Hvordan blir været i Warszawa i morgen', 'zh': '华沙明天的天气如何'},
    {'cmd': 'Hvordan er været i Torino', 'zh': '都灵的天气如何'},
    {'cmd': 'Hvordan blir været i helgen', 'zh': '这个周末天气怎么样'},
    {'cmd': 'Lukk vinduet', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'Åpne vinduet', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'Skru på automatisk klimaanlegg', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Skru av automatisk luftsirkulasjon', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Skru på automatisk resirkulasjon', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Skru av uteluftsirkulasjon', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Skru på uteluftsirkulasjon', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Skru av resirkulasjon i kupeen', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Skru på resirkulasjon', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Skru av klimaanlegget på førersiden', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Skru av klimaanlegget på passasjersiden', 'zh': '关闭乘客的空调'},
    {'cmd': 'Skru på klimaanlegget på førersiden', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Skru på klimaanlegget på passasjersiden', 'zh': '打开乘客的空调'},
    {'cmd': 'Senk temperaturen på førersiden', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Senk temperaturen på passasjersiden', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Still temperaturen på førersiden til maksimum', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Still temperaturen på passasjersiden til maksimum', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Still temperaturen på førersiden til minimum', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Still temperaturen på passasjersiden til minimum', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Still temperaturen på førersiden til 22 grader', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'Still temperaturen på passasjersiden til 23 grader', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': 'Øk temperaturen på førersiden', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Øk temperaturen på passasjersiden', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Still klimaanlegget til fotmodus', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Still klimaanlegget til ansikt- og fotmodus', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Still viftehastigheten på førersiden til maksimum', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Still viftehastigheten på passasjersiden til maksimum', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Still viftehastigheten på førersiden til minimum', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Still viftehastigheten på passasjersiden til minimum', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Senk viftehastigheten på førersiden', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Senk viftehastigheten på passasjersiden', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Still viftehastigheten på førersiden til nivå 3', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': 'Still viftehastigheten på passasjersiden til nivå 4', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': 'Øk viftehastigheten på førersiden', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Øk viftehastigheten på passasjersiden', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Skru av avriming av bakruten', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Skru av avriming av frontruten', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Skru på avriming av bakruten', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Skru på avriming av frontruten', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Skru av kjølemodus', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Skru på kjølemodus', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Skru av synkronisering av klimaanlegget', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Skru på synkronisering av temperatursoner', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Lukk bagasjerommet', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'Åpne bagasjerommet', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': 'Skru av stemmningsbelysningen', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': 'Skru på stemmningsbelysningen', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'Øk lydstyrken to trinn', 'zh': '将音量增加两个级别'},
    {'cmd': 'Lukk Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': 'Pause video fra USB', 'zh': '暂停USB视频'},
    {'cmd': 'Åpne JOOX', 'zh': '打开JOOX'},
    {'cmd': 'Spill JOOX', 'zh': '播放 JOOX'},
    {'cmd': 'Åpne Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': 'Spill Spotify', 'zh': '播放Spotify音乐'},
    {'cmd': 'Åpne online video', 'zh': '打开在线视频'},
    {'cmd': 'Spill videoen', 'zh': '播放视频'},
    {'cmd': 'Skru av setevarme', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Skru på setevarme', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Skru av seteventilasjon', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Skru på seteventilasjon', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Skru av setevarme bak til venstre', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Skru av setevarme bak til høyre', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Skru av setevarme på førersiden', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Skru av setevarme på passasjersiden', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Skru på setevarme bak til venstre', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Skru på setevarme bak til høyre', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Skru på setevarme på førersiden', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Skru på setevarme på passasjersiden', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Skru av seteventilasjon bak til venstre', 'zh': '关闭左后座椅通风'},
    {'cmd': 'Skru av seteventilasjon bak til høyre', 'zh': '关闭右后排座椅通风'},
    {'cmd': 'Skru av seteventilasjon på førersiden', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Skru av seteventilasjon på passasjersiden', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Skru på seteventilasjon bak til venstre', 'zh': '打开左后排座椅通风'},
    {'cmd': 'Skru på seteventilasjon bak til høyre', 'zh': '打开右后排座椅通风'},
    {'cmd': 'Skru på seteventilasjon på førersiden', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Skru på seteventilasjon på passasjersiden', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Skru av rattvarme', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'Skru på rattvarme', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'Lukk soltakets gardin', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'Åpne soltakets gardin', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'Åpne vinduet på gløtt', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Åpne de fremre vinduene på gløtt', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'Åpne de bakre vinduene på gløtt', 'zh': '把后排车窗开一条缝'},
    {'cmd': 'Åpne førervinduet på gløtt', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Åpne passasjervinduet på gløtt', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'Åpne vinduet halvveis', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Åpne de fremre vinduene halvveis', 'zh': '打开前排窗户到中间'},
    {'cmd': 'Åpne de bakre vinduene halvveis', 'zh': '打开后排窗户到中间'},
    {'cmd': 'Åpne førervinduet halvveis', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Åpne passasjervinduet halvveis', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Skru på push-modus', 'zh': '开启推送模式'},
    {'cmd': 'Skru av tauemodus', 'zh': '关闭拖曳模式'},
    {'cmd': 'Vis bilens nåværende posisjon', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'Lukk kartet', 'zh': '关闭地图'},
    {'cmd': 'Avslutt navigasjonen', 'zh': '退出导航'},
    {'cmd': 'Naviger til mitt hjem', 'zh': '前往我的房源'},
    {'cmd': 'Ta meg til kontoret', 'zh': '引导我去办公室'},
    {'cmd': 'Naviger til en hurtigladestasjon', 'zh': '导航至快速电池充电站'},
    {'cmd': 'Naviger til MG-forhandleren', 'zh': '前往MG经销商'},
    {'cmd': 'Hvordan kommer jeg til en pantelåner', 'zh': '如何前往当铺'},
    {'cmd': 'Naviger til nærmeste sykehus', 'zh': '导航到附近的医院'},
    {'cmd': 'Vis kartet', 'zh': '显示地图'},
    {'cmd': 'Tilbakestill kartet til standardstørrelse', 'zh': '将地图恢复为默认大小'},
    {'cmd': 'Unngå bomveier', 'zh': '避开收费公路路线'},
    {'cmd': 'En økonomisk rute', 'zh': '一条经济的路线'},
    {'cmd': 'Den raskeste ruten', 'zh': '最快捷的路线'},
    {'cmd': 'Bytt til den korteste ruten', 'zh': '更改为最近的路线'},
    {'cmd': 'Zoom ut av kartet', 'zh': '地图缩小'},
    {'cmd': 'Zoom ut til minimum', 'zh': '缩小以最小化'},
    {'cmd': 'Zoom inn', 'zh': '放大'},
    {'cmd': 'Zoom inn til maksimum', 'zh': '放大以最大化'},
    {'cmd': 'Finn en bank på veien', 'zh': '在途中查找银行'},
    {'cmd': 'Marker hjemmeadressen', 'zh': '住址'},
    {'cmd': 'Start turen', 'zh': '开始'},
    {'cmd': 'Ring tilbake til siste samtale', 'zh': '拨打最后一次回电'},
    {'cmd': 'Ring til en kontakt', 'zh': '给联系人振铃'},
    {'cmd': 'Ring til Alice Smiths mobilnummer', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'Ring 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'Ring igjen', 'zh': '再次致电'},
]

# 数字词(档位/数量解析备用)
NUM_WORDS = {'en': 1, 'ett': 1, 'to': 2, 'tre': 3, 'fire': 4, 'fem': 5, 'seks': 6, 'sju': 7, 'syv': 7, 'åtte': 8, 'ni': 9, 'ti': 10, 'elleve': 11, 'tolv': 12, 'tretten': 13, 'fjorten': 14, 'femten': 15, 'seksten': 16, 'sytten': 17, 'atten': 18, 'nitten': 19, 'tjue': 20, 'tjueen': 21, 'tretti': 30, 'trettien': 31}

# ---------------- 软判定短语库(匹配【车机应答】) ----------------
# ⚠️ 初值/机翻推测, 未实车校准!
REFUSE_PHRASES = ['jeg forstår ikke', 'det forsto jeg ikke', 'jeg kan ikke', 'umulig', 'beklager', 'støttes ikke', 'ikke støttet', 'ikke tilgjengelig', 'prøv igjen', 'jeg hørte deg ikke', 'ikke sikker på at jeg forstår', 'fortsatt under utvikling', 'gjør det manuelt', 'vet ikke']
REFUSE_WORDS = ['beklager', 'unnskyld']

CONDITION_FAIL = ['ingen kilde', 'ingen medier', 'koble til bluetooth', 'koble til telefonen', 'ingen enhet tilkoblet', 'ikke tilkoblet', 'ingen nettverk', 'nettverk utilgjengelig', 'ikke installert', 'ingen neste']

SUCCESS_LAST = '^ok[,.]|^ja[,.]|jeg har .*?(?:slått på|slått av|stilt inn|åpnet|lukket|aktivert|deaktivert|hevet|senket|endret|lagret)|er nå|ferdig|gjort|utført'

BOUNDARY = 'allerede (?:på|av|åpen|lukket)|på maksimum|på minimum|maksimum|minimum|kan ikke mer'

GOODBYE = 'ha det|vi ses|god dag|ha en fin dag|til neste gang'

WAKE_ACK = 'hvordan kan jeg hjelpe|hva kan jeg gjøre|jeg lytter|ja,? (hvordan|hva)|hvordan kan jeg hjelpe deg'

MISROUTE = []

CANCEL_INTENT = 'avbryt|glem det|la være|jeg vil ikke'

DIALOGUE_CANCELLED = 'dialog (ble )?avbrutt|avbrutt'

GREET_ONLY = '^(hei|god morgen|god kveld|hallo|hei hei)[.!]?$'

GREET_GENERIC = '^(hvordan kan jeg hjelpe|jeg lytter|hva kan jeg gjøre|ja,? hvordan|til din tjeneste).*$'

GREET_INTENT = 'hei|god morgen|god kveld|hallo'
