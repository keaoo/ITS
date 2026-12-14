# -*- coding: utf-8 -*-
"""瑞典语(瑞典)语言包 —— 2026-10-28 批量生成(脚本 gen, 非手写)。

车机侧: aiassistant 资源含 sv-SE(20 语种之一); 音色 neural_speaker 已映射。
指令表: 与 fr/de/ar/es 完全一致的 74 条(同信号映射), cmd 由机翻初填。
软判定正则: ⚠️ 全部为【初值/机翻推测】, 未实车校准!
  首次实车跑后必须按车机实际应答逐条修正 REFUSE/SUCCESS/BOUNDARY 等。
朗读 voice: sv-SE-SofieNeural(在线神经语音, 主通道)。
"""
CODE = "sv-SE"
NAME = "Svenska"
NAME_ZH = "瑞典语(瑞典)"

WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"          # 唤醒词 Hello IM 是英文, 用 en voice 朗读

# PC SAPI 回退 voice 匹配串(本机大概率未装, 神经语音为主通道时仅作提示)
VOICE_HINTS = ('Sofie', 'Swedish', 'sv-SE', 'Sweden')

# ---------------- 指令表(74 条, 与 de/ar/es/fr 同信号映射) ----------------
# ---------------- 指令表(192 条, 与 commands_sv-SE.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_sv-SE.json 同步) ----------------
COMMANDS = [
    {'cmd': 'Stäng av klimatanläggningen', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Sätt på klimatanläggningen', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Sänk temperaturen på klimatanläggningen', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Sänk temperaturen på klimatanläggningen med 2 grader', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'Ställ in temperaturen på max', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Ställ in klimatanläggningen på min', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Ställ in temperaturen på klimatanläggningen på 21 grader', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': 'Höj temperaturen på klimatanläggningen', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Höj temperaturen på klimatanläggningen med 2 grader', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': 'Rikta luftflödet mot ansiktet', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Sänk fläkthastigheten', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Ställ in fläkthastigheten på max', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Ställ in fläkthastigheten på min', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Höj fläkthastigheten', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Stäng av avfrostningen', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Sätt på avfrostningen', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'God morgon', 'zh': '早上好'},
    {'cmd': 'Hur många år har MG funnits', 'zh': 'MG成立多少年'},
    {'cmd': 'Avböj', 'zh': '拒绝'},
    {'cmd': 'Bekräfta', 'zh': '确认'},
    {'cmd': 'Avsluta', 'zh': '退出'},
    {'cmd': 'Öppna sidan med tips', 'zh': '打开包含建议的页面'},
    {'cmd': 'Startsida', 'zh': '主页'},
    {'cmd': 'Sänk volymen', 'zh': '降低音量'},
    {'cmd': 'Ställ in volymen på max', 'zh': '将音量调到最大'},
    {'cmd': 'Ställ in volymen på min', 'zh': '将声音设置为最小值'},
    {'cmd': 'Ljud av', 'zh': '静音'},
    {'cmd': 'Ljud på', 'zh': '请取消静音'},
    {'cmd': 'Höj volymen', 'zh': '增大声音'},
    {'cmd': 'Ta bort från favoritlistan', 'zh': '从收藏列表中移除'},
    {'cmd': 'Ta bort den här kanalen från favoriter', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'Ta bort låten från mina favoriter', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'Stäng av Amazon Music', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'Stäng DAB-radio', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'Stäng av YouTube Music', 'zh': '关闭YouTube音乐'},
    {'cmd': 'Stäng av online musik', 'zh': '关闭在线音乐'},
    {'cmd': 'Stäng kanalen', 'zh': '关闭当前电台'},
    {'cmd': 'Stäng av musiken', 'zh': '关掉音乐'},
    {'cmd': 'Spara den här kanalen som favorit', 'zh': '将此电台保存为收藏'},
    {'cmd': 'Lägg till låten i favoriter', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'Upprepa alla', 'zh': '全部循环'},
    {'cmd': 'Upprepa den här låten', 'zh': '循环播放这首歌曲'},
    {'cmd': 'Stäng av shuffle', 'zh': '取消随机播放'},
    {'cmd': 'Shuffle', 'zh': '随机播放'},
    {'cmd': 'Nästa kanal', 'zh': '下一个频道'},
    {'cmd': 'Nästa låt', 'zh': '下一首'},
    {'cmd': 'Pausa radion', 'zh': '暂停收音机'},
    {'cmd': 'Stoppa musiken', 'zh': '停止播放音乐'},
    {'cmd': 'Spela min favoritkanal', 'zh': '播放我收藏的电台'},
    {'cmd': 'Spela min favoritmusik', 'zh': '播放我最喜欢的音乐'},
    {'cmd': 'Spela låtar med Michael Jackson', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'Sätt på Amazon Music', 'zh': '开启亚马逊音乐'},
    {'cmd': 'Spela musik från USB', 'zh': '播放 USB 音乐'},
    {'cmd': 'Sätt på YouTube Music', 'zh': '开启YouTube音乐'},
    {'cmd': 'Öppna online musik', 'zh': '打开在线音乐'},
    {'cmd': 'Spela låten Moonlight', 'zh': '播放歌曲《月光》'},
    {'cmd': 'Spela musik via Bluetooth', 'zh': '播放蓝牙音乐'},
    {'cmd': 'Spela musiken', 'zh': '请播放音乐'},
    {'cmd': 'Spela AM-radio', 'zh': '播放 AM 电台'},
    {'cmd': 'Sätt på DAB-radio', 'zh': '打开DAB'},
    {'cmd': 'Spela FM-radio', 'zh': '播放FM'},
    {'cmd': 'Öppna radion', 'zh': '打开收音机'},
    {'cmd': 'Föregående låt', 'zh': '上一首音乐'},
    {'cmd': 'Fortsätt', 'zh': '继续播放'},
    {'cmd': 'Fortsätt musiken', 'zh': '继续播放音乐'},
    {'cmd': 'Sänk skärmens ljusstyrka', 'zh': '降低屏幕亮度'},
    {'cmd': 'Ställ in skärmens ljusstyrka på max', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': 'Ställ in skärmens ljusstyrka på min', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'Höj skärmens ljusstyrka', 'zh': '提高屏幕亮度'},
    {'cmd': 'Hur är vädret', 'zh': '天气怎么样'},
    {'cmd': 'Hur blir vädret i Warszawa i morgon', 'zh': '华沙明天的天气如何'},
    {'cmd': 'Hur är vädret i Turin', 'zh': '都灵的天气如何'},
    {'cmd': 'Hur blir vädret i helgen', 'zh': '这个周末天气怎么样'},
    {'cmd': 'Stäng rutan', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'Öppna rutan', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'Sätt på automatisk klimatanläggning', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Stäng av automatisk luftcirkulation', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Sätt på automatisk recirkulation', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Stäng av utomhusluftcirkulation', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Sätt på utomhusluftcirkulation', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Stäng av recirkulation i kupén', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Sätt på recirkulation', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Stäng av klimatanläggningen på förarsidan', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Stäng av klimatanläggningen på passagerarsidan', 'zh': '关闭乘客的空调'},
    {'cmd': 'Sätt på klimatanläggningen på förarsidan', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Sätt på klimatanläggningen på passagerarsidan', 'zh': '打开乘客的空调'},
    {'cmd': 'Sänk temperaturen på förarsidan', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Sänk temperaturen på passagerarsidan', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Ställ in temperaturen på förarsidan på max', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Ställ in temperaturen på passagerarsidan på max', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Ställ in temperaturen på förarsidan på min', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Ställ in temperaturen på passagerarsidan på min', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Ställ in temperaturen på förarsidan på 22 grader', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'Ställ in temperaturen på passagerarsidan på 23 grader', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': 'Höj temperaturen på förarsidan', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Höj temperaturen på passagerarsidan', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Ställ in klimatanläggningen på fotläge', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Ställ in klimatanläggningen på ansikts- och fotläge', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Ställ in fläkthastigheten på förarsidan på max', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Ställ in fläkthastigheten på passagerarsidan på max', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Ställ in fläkthastigheten på förarsidan på min', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Ställ in fläkthastigheten på passagerarsidan på min', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Sänk fläkthastigheten på förarsidan', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Sänk fläkthastigheten på passagerarsidan', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Ställ in fläkthastigheten på förarsidan på nivå 3', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': 'Ställ in fläkthastigheten på passagerarsidan på nivå 4', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': 'Höj fläkthastigheten på förarsidan', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Höj fläkthastigheten på passagerarsidan', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Stäng av avfrostning av bakrutan', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Stäng av avfrostning av vindrutan', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Sätt på avfrostning av bakrutan', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Sätt på avfrostning av vindrutan', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Stäng av kylningsläge', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Sätt på kylningsläge', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Stäng av synkronisering av klimatanläggningen', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Sätt på synkronisering av temperaturzoner', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Stäng bagageutrymmet', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'Öppna bagageutrymmet', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': 'Stäng av stämningsbelysningen', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': 'Sätt på stämningsbelysningen', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'Höj volymen två steg', 'zh': '将音量增加两个级别'},
    {'cmd': 'Stäng Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': 'Pausa video från USB', 'zh': '暂停USB视频'},
    {'cmd': 'Öppna JOOX', 'zh': '打开JOOX'},
    {'cmd': 'Spela JOOX', 'zh': '播放 JOOX'},
    {'cmd': 'Öppna Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': 'Spela Spotify', 'zh': '播放Spotify音乐'},
    {'cmd': 'Öppna online video', 'zh': '打开在线视频'},
    {'cmd': 'Spela videon', 'zh': '播放视频'},
    {'cmd': 'Stäng av sätesvärmen', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sätt på sätesvärmen', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Stäng av sätesventilation', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sätt på sätesventilation', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Stäng av sätesvärmen bak till vänster', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Stäng av sätesvärmen bak till höger', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Stäng av sätesvärmen på förarsidan', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Stäng av sätesvärmen på passagerarsidan', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sätt på sätesvärmen bak till vänster', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sätt på sätesvärmen bak till höger', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sätt på sätesvärmen på förarsidan', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sätt på sätesvärmen på passagerarsidan', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Stäng av sätesventilation bak till vänster', 'zh': '关闭左后座椅通风'},
    {'cmd': 'Stäng av sätesventilation bak till höger', 'zh': '关闭右后排座椅通风'},
    {'cmd': 'Stäng av sätesventilation på förarsidan', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Stäng av sätesventilation på passagerarsidan', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sätt på sätesventilation bak till vänster', 'zh': '打开左后排座椅通风'},
    {'cmd': 'Sätt på sätesventilation bak till höger', 'zh': '打开右后排座椅通风'},
    {'cmd': 'Sätt på sätesventilation på förarsidan', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sätt på sätesventilation på passagerarsidan', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Stäng av rattvärmen', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'Sätt på rattvärmen', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'Stäng soltakets gardin', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'Öppna soltakets gardin', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'Öppna rutan på glänt', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Öppna de främre rutorna på glänt', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'Öppna de bakre rutorna på glänt', 'zh': '把后排车窗开一条缝'},
    {'cmd': 'Öppna förarrutan på glänt', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Öppna passagerarrutan på glänt', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'Öppna rutan halvvägs', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Öppna de främre rutorna halvvägs', 'zh': '打开前排窗户到中间'},
    {'cmd': 'Öppna de bakre rutorna halvvägs', 'zh': '打开后排窗户到中间'},
    {'cmd': 'Öppna förarrutan halvvägs', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Öppna passagerarrutan halvvägs', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Sätt på push-läge', 'zh': '开启推送模式'},
    {'cmd': 'Stäng av bogseringsläge', 'zh': '关闭拖曳模式'},
    {'cmd': 'Visa bilens aktuella position', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'Stäng kartan', 'zh': '关闭地图'},
    {'cmd': 'Avsluta navigationen', 'zh': '退出导航'},
    {'cmd': 'Navigera till mitt hem', 'zh': '前往我的房源'},
    {'cmd': 'Ta mig till kontoret', 'zh': '引导我去办公室'},
    {'cmd': 'Navigera till en snabbladdningsstation', 'zh': '导航至快速电池充电站'},
    {'cmd': 'Navigera till MG-återförsäljaren', 'zh': '前往MG经销商'},
    {'cmd': 'Hur tar jag mig till en pantbank', 'zh': '如何前往当铺'},
    {'cmd': 'Navigera till närmaste sjukhus', 'zh': '导航到附近的医院'},
    {'cmd': 'Visa kartan', 'zh': '显示地图'},
    {'cmd': 'Återställ kartan till standardstorlek', 'zh': '将地图恢复为默认大小'},
    {'cmd': 'Undvik avgiftsbelagda vägar', 'zh': '避开收费公路路线'},
    {'cmd': 'En ekonomisk rutt', 'zh': '一条经济的路线'},
    {'cmd': 'Den snabbaste rutten', 'zh': '最快捷的路线'},
    {'cmd': 'Byt till den kortaste rutten', 'zh': '更改为最近的路线'},
    {'cmd': 'Zooma ut kartan', 'zh': '地图缩小'},
    {'cmd': 'Zooma ut till minimum', 'zh': '缩小以最小化'},
    {'cmd': 'Zooma in', 'zh': '放大'},
    {'cmd': 'Zooma in till maximum', 'zh': '放大以最大化'},
    {'cmd': 'Hitta en bank på vägen', 'zh': '在途中查找银行'},
    {'cmd': 'Markera hemadressen', 'zh': '住址'},
    {'cmd': 'Starta resan', 'zh': '开始'},
    {'cmd': 'Ring tillbaka till det senaste samtalet', 'zh': '拨打最后一次回电'},
    {'cmd': 'Ring till en kontakt', 'zh': '给联系人振铃'},
    {'cmd': 'Ring till Alice Smiths mobilnummer', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'Ring 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'Ring igen', 'zh': '再次致电'},
]

# 数字词(档位/数量解析备用)
NUM_WORDS = {'en': 1, 'ett': 1, 'två': 2, 'tre': 3, 'fyra': 4, 'fem': 5, 'sex': 6, 'sju': 7, 'åtta': 8, 'nio': 9, 'tio': 10, 'elva': 11, 'tolv': 12, 'tretton': 13, 'fjorton': 14, 'femton': 15, 'sexton': 16, 'sjutton': 17, 'arton': 18, 'nitton': 19, 'tjugo': 20, 'tjugoett': 21, 'trettio': 30, 'trettioett': 31}

# ---------------- 软判定短语库(匹配【车机应答】) ----------------
# ⚠️ 初值/机翻推测, 未实车校准!
REFUSE_PHRASES = ['jag förstår inte', 'det förstod jag inte', 'jag kan inte', 'omöjligt', 'ursäkta', 'tyvärr', 'stöds inte', 'inte stöds', 'inte tillgänglig', 'försök igen', 'jag hörde inte', 'inte säker på att jag förstår', 'fortfarande under utveckling', 'gör det manuellt', 'vet inte']
REFUSE_WORDS = ['ursäkta', 'tyvärr']

CONDITION_FAIL = ['ingen källa', 'ingen media', 'anslut bluetooth', 'anslut din telefon', 'ingen enhet ansluten', 'inte ansluten', 'inget nätverk', 'nätverk otillgängligt', 'inte installerad', 'ingen nästa']

SUCCESS_LAST = '^ok[,.]|^ja[,.]|jag har .*?(?:satt på|stängt av|ställt in|öppnat|stängt|aktiverat|inaktiverat|höjt|sänkt|ändrat|sparat)|är nu|klart|klarat|utfört'

BOUNDARY = 'redan (?:på|av|öppen|stängd)|på maximum|på minimum|maximum|minimum|kan inte mer'

GOODBYE = 'hej då|vi ses|ha en bra dag|god kväll|till nästa gång'

WAKE_ACK = 'hur kan jag hjälpa|vad kan jag göra|jag lyssnar|ja,? (hur|vad)|hur kan jag hjälpa dig'

MISROUTE = []

CANCEL_INTENT = 'avbryt|glöm det|låt bli|jag vill inte'

DIALOGUE_CANCELLED = 'dialog (har )?avbrutits|avbruten|avbröts'

GREET_ONLY = '^(hej|hejsan|god morgon|god kväll|hallå)[.!]?$'

GREET_GENERIC = '^(hur kan jag hjälpa|jag lyssnar|vad kan jag göra|ja,? hur|till er tjänst).*$'

GREET_INTENT = 'hej|hejsan|god morgon|god kväll'
