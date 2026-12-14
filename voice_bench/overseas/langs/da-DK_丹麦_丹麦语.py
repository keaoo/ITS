# -*- coding: utf-8 -*-
"""丹麦语(丹麦)语言包 —— 2026-10-28 批量生成(脚本 gen, 非手写)。

车机侧: aiassistant 资源含 da-DK(20 语种之一); 音色 neural_speaker 已映射。
指令表: 与 fr/de/ar/es 完全一致的 74 条(同信号映射), cmd 由机翻初填。
软判定正则: ⚠️ 全部为【初值/机翻推测】, 未实车校准!
  首次实车跑后必须按车机实际应答逐条修正 REFUSE/SUCCESS/BOUNDARY 等。
朗读 voice: da-DK-ChristelNeural(在线神经语音, 主通道)。
"""
CODE = "da-DK"
NAME = "Dansk"
NAME_ZH = "丹麦语(丹麦)"

WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"          # 唤醒词 Hello IM 是英文, 用 en voice 朗读

# PC SAPI 回退 voice 匹配串(本机大概率未装, 神经语音为主通道时仅作提示)
VOICE_HINTS = ('Christel', 'Danish', 'da-DK', 'Denmark')

# ---------------- 指令表(74 条, 与 de/ar/es/fr 同信号映射) ----------------
# ---------------- 指令表(192 条, 与 commands_da-DK.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_da-DK.json 同步) ----------------
COMMANDS = [
    {'cmd': 'Sluk klimaanlægget', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Tænd klimaanlægget', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Sænk temperaturen på klimaanlægget', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Sænk temperaturen på klimaanlægget med 2 grader', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'Indstil temperaturen til maksimum', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Indstil klimaanlægget til minimum', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Indstil temperaturen på klimaanlægget til 21 grader', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': 'Hæv temperaturen på klimaanlægget', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Hæv temperaturen på klimaanlægget med 2 grader', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': 'Ret luftstrømmen mod ansigtet', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Sænk blæserhastigheden', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Indstil blæserhastigheden til maksimum', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Indstil blæserhastigheden til minimum', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Hæv blæserhastigheden', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Sluk afrimningen', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Tænd afrimningen', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Godmorgen', 'zh': '早上好'},
    {'cmd': 'Hvor mange år har MG eksisteret', 'zh': 'MG成立多少年'},
    {'cmd': 'Afvis', 'zh': '拒绝'},
    {'cmd': 'Bekræft', 'zh': '确认'},
    {'cmd': 'Afslut', 'zh': '退出'},
    {'cmd': 'Åbn siden med tips', 'zh': '打开包含建议的页面'},
    {'cmd': 'Startside', 'zh': '主页'},
    {'cmd': 'Sænk lydstyrken', 'zh': '降低音量'},
    {'cmd': 'Indstil lydstyrken til maksimum', 'zh': '将音量调到最大'},
    {'cmd': 'Indstil lydstyrken til minimum', 'zh': '将声音设置为最小值'},
    {'cmd': 'Sluk lyden', 'zh': '静音'},
    {'cmd': 'Tænd lyden', 'zh': '请取消静音'},
    {'cmd': 'Hæv lydstyrken', 'zh': '增大声音'},
    {'cmd': 'Fjern fra favoritlisten', 'zh': '从收藏列表中移除'},
    {'cmd': 'Slet denne kanal fra favoritter', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'Slet sangen fra mine favoritter', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'Sluk Amazon Music', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'Luk DAB-radio', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'Sluk YouTube Music', 'zh': '关闭YouTube音乐'},
    {'cmd': 'Sluk online musik', 'zh': '关闭在线音乐'},
    {'cmd': 'Luk kanalen', 'zh': '关闭当前电台'},
    {'cmd': 'Sluk musikken', 'zh': '关掉音乐'},
    {'cmd': 'Gem denne kanal som favorit', 'zh': '将此电台保存为收藏'},
    {'cmd': 'Føj sangen til favoritter', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'Gentag alle', 'zh': '全部循环'},
    {'cmd': 'Gentag denne sang', 'zh': '循环播放这首歌曲'},
    {'cmd': 'Sluk shuffle', 'zh': '取消随机播放'},
    {'cmd': 'Shuffle', 'zh': '随机播放'},
    {'cmd': 'Næste kanal', 'zh': '下一个频道'},
    {'cmd': 'Næste sang', 'zh': '下一首'},
    {'cmd': 'Sæt radioen på pause', 'zh': '暂停收音机'},
    {'cmd': 'Stop musikken', 'zh': '停止播放音乐'},
    {'cmd': 'Afspil min favoritkanal', 'zh': '播放我收藏的电台'},
    {'cmd': 'Afspil min favoritmusik', 'zh': '播放我最喜欢的音乐'},
    {'cmd': 'Afspil sange med Michael Jackson', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'Tænd Amazon Music', 'zh': '开启亚马逊音乐'},
    {'cmd': 'Afspil musik fra USB', 'zh': '播放 USB 音乐'},
    {'cmd': 'Tænd YouTube Music', 'zh': '开启YouTube音乐'},
    {'cmd': 'Åbn online musik', 'zh': '打开在线音乐'},
    {'cmd': 'Afspil sangen Moonlight', 'zh': '播放歌曲《月光》'},
    {'cmd': 'Afspil musik fra Bluetooth', 'zh': '播放蓝牙音乐'},
    {'cmd': 'Afspil musikken', 'zh': '请播放音乐'},
    {'cmd': 'Afspil AM-radio', 'zh': '播放 AM 电台'},
    {'cmd': 'Tænd DAB-radio', 'zh': '打开DAB'},
    {'cmd': 'Afspil FM-radio', 'zh': '播放FM'},
    {'cmd': 'Åbn radioen', 'zh': '打开收音机'},
    {'cmd': 'Forrige sang', 'zh': '上一首音乐'},
    {'cmd': 'Fortsæt', 'zh': '继续播放'},
    {'cmd': 'Fortsæt musikken', 'zh': '继续播放音乐'},
    {'cmd': 'Sænk skærmens lysstyrke', 'zh': '降低屏幕亮度'},
    {'cmd': 'Indstil skærmens lysstyrke til maksimum', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': 'Indstil skærmens lysstyrke til minimum', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'Hæv skærmens lysstyrke', 'zh': '提高屏幕亮度'},
    {'cmd': 'Hvordan er vejret', 'zh': '天气怎么样'},
    {'cmd': 'Hvordan bliver vejret i Warszawa i morgen', 'zh': '华沙明天的天气如何'},
    {'cmd': 'Hvordan er vejret i Torino', 'zh': '都灵的天气如何'},
    {'cmd': 'Hvordan bliver vejret i weekenden', 'zh': '这个周末天气怎么样'},
    {'cmd': 'Luk ruden', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'Åbn ruden', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'Tænd automatisk klimaanlæg', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Sluk automatisk luftcirkulation', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Tænd automatisk recirkulation', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Sluk udeluftcirkulation', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Tænd udeluftcirkulation', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Sluk recirkulation i kabinen', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Tænd recirkulation', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Sluk klimaanlægget på førersiden', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Sluk klimaanlægget på passagersiden', 'zh': '关闭乘客的空调'},
    {'cmd': 'Tænd klimaanlægget på førersiden', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Tænd klimaanlægget på passagersiden', 'zh': '打开乘客的空调'},
    {'cmd': 'Sænk temperaturen på førersiden', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Sænk temperaturen på passagersiden', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Indstil temperaturen på førersiden til maksimum', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Indstil temperaturen på passagersiden til maksimum', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Indstil temperaturen på førersiden til minimum', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Indstil temperaturen på passagersiden til minimum', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Indstil temperaturen på førersiden til 22 grader', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'Indstil temperaturen på passagersiden til 23 grader', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': 'Hæv temperaturen på førersiden', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Hæv temperaturen på passagersiden', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Indstil klimaanlægget til fodmodus', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Indstil klimaanlægget til ansigt- og fodmodus', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Indstil blæserhastigheden på førersiden til maksimum', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Indstil blæserhastigheden på passagersiden til maksimum', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Indstil blæserhastigheden på førersiden til minimum', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Indstil blæserhastigheden på passagersiden til minimum', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Sænk blæserhastigheden på førersiden', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Sænk blæserhastigheden på passagersiden', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Indstil blæserhastigheden på førersiden til niveau 3', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': 'Indstil blæserhastigheden på passagersiden til niveau 4', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': 'Hæv blæserhastigheden på førersiden', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Hæv blæserhastigheden på passagersiden', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Sluk afrimning af bagruden', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Sluk afrimning af forruden', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Tænd afrimning af bagruden', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Tænd afrimning af forruden', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Sluk kølemodus', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Tænd kølemodus', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Sluk synkronisering af klimaanlægget', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Tænd synkronisering af temperaturzoner', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Luk bagagerummet', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'Åbn bagagerummet', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': 'Sluk stemningsbelysningen', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': 'Tænd stemningsbelysningen', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'Hæv lydstyrken to trin', 'zh': '将音量增加两个级别'},
    {'cmd': 'Luk Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': 'Sæt video fra USB på pause', 'zh': '暂停USB视频'},
    {'cmd': 'Åbn JOOX', 'zh': '打开JOOX'},
    {'cmd': 'Afspil JOOX', 'zh': '播放 JOOX'},
    {'cmd': 'Åbn Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': 'Afspil Spotify', 'zh': '播放Spotify音乐'},
    {'cmd': 'Åbn online video', 'zh': '打开在线视频'},
    {'cmd': 'Afspil videoen', 'zh': '播放视频'},
    {'cmd': 'Sluk sædevarmen', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Tænd sædevarmen', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sluk sædeventilation', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Tænd sædeventilation', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sluk sædevarmen bagest til venstre', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sluk sædevarmen bagest til højre', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sluk sædevarmen på førersiden', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sluk sædevarmen på passagersiden', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Tænd sædevarmen bagest til venstre', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Tænd sædevarmen bagest til højre', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Tænd sædevarmen på førersiden', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Tænd sædevarmen på passagersiden', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sluk sædeventilation bagest til venstre', 'zh': '关闭左后座椅通风'},
    {'cmd': 'Sluk sædeventilation bagest til højre', 'zh': '关闭右后排座椅通风'},
    {'cmd': 'Sluk sædeventilation på førersiden', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sluk sædeventilation på passagersiden', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Tænd sædeventilation bagest til venstre', 'zh': '打开左后排座椅通风'},
    {'cmd': 'Tænd sædeventilation bagest til højre', 'zh': '打开右后排座椅通风'},
    {'cmd': 'Tænd sædeventilation på førersiden', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Tænd sædeventilation på passagersiden', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sluk ratvarmen', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'Tænd ratvarmen', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'Luk soltagets gardin', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'Åbn soltagets gardin', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'Åbn ruden på klem', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Åbn de forreste ruder på klem', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'Åbn de bagerste ruder på klem', 'zh': '把后排车窗开一条缝'},
    {'cmd': 'Åbn førerruden på klem', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Åbn passagerruden på klem', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'Åbn ruden halvt', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Åbn de forreste ruder halvt', 'zh': '打开前排窗户到中间'},
    {'cmd': 'Åbn de bagerste ruder halvt', 'zh': '打开后排窗户到中间'},
    {'cmd': 'Åbn førerruden halvt', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Åbn passagerruden halvt', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Tænd push-tilstand', 'zh': '开启推送模式'},
    {'cmd': 'Sluk bugseringstilstand', 'zh': '关闭拖曳模式'},
    {'cmd': 'Vis bilens aktuelle placering', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'Luk kortet', 'zh': '关闭地图'},
    {'cmd': 'Afslut navigationen', 'zh': '退出导航'},
    {'cmd': 'Naviger til mit hjem', 'zh': '前往我的房源'},
    {'cmd': 'Før mig til kontoret', 'zh': '引导我去办公室'},
    {'cmd': 'Naviger til en hurtiglader', 'zh': '导航至快速电池充电站'},
    {'cmd': 'Naviger til MG-forhandleren', 'zh': '前往MG经销商'},
    {'cmd': 'Hvordan kommer jeg til en pantelåner', 'zh': '如何前往当铺'},
    {'cmd': 'Naviger til det nærmeste hospital', 'zh': '导航到附近的医院'},
    {'cmd': 'Vis kortet', 'zh': '显示地图'},
    {'cmd': 'Nulstil kortet til standardstørrelse', 'zh': '将地图恢复为默认大小'},
    {'cmd': 'Undgå betalingsveje', 'zh': '避开收费公路路线'},
    {'cmd': 'En økonomisk rute', 'zh': '一条经济的路线'},
    {'cmd': 'Den hurtigste rute', 'zh': '最快捷的路线'},
    {'cmd': 'Skift til den korteste rute', 'zh': '更改为最近的路线'},
    {'cmd': 'Zoom ud på kortet', 'zh': '地图缩小'},
    {'cmd': 'Zoom ud til minimum', 'zh': '缩小以最小化'},
    {'cmd': 'Zoom ind', 'zh': '放大'},
    {'cmd': 'Zoom ind til maksimum', 'zh': '放大以最大化'},
    {'cmd': 'Find en bank på vejen', 'zh': '在途中查找银行'},
    {'cmd': 'Markér hjemmeadressen', 'zh': '住址'},
    {'cmd': 'Start turen', 'zh': '开始'},
    {'cmd': 'Ring det sidste opkald tilbage', 'zh': '拨打最后一次回电'},
    {'cmd': 'Ring til en kontakt', 'zh': '给联系人振铃'},
    {'cmd': 'Ring til Alice Smiths mobilnummer', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'Ring til 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'Ring igen', 'zh': '再次致电'},
]

# 数字词(档位/数量解析备用)
NUM_WORDS = {'en': 1, 'et': 1, 'to': 2, 'tre': 3, 'fire': 4, 'fem': 5, 'seks': 6, 'syv': 7, 'otte': 8, 'ni': 9, 'ti': 10, 'elleve': 11, 'tolv': 12, 'tretten': 13, 'fjorten': 14, 'femten': 15, 'seksten': 16, 'sytten': 17, 'atten': 18, 'nitten': 19, 'tyve': 20, 'enogtyve': 21, 'tredive': 30, 'enogtredive': 31}

# ---------------- 软判定短语库(匹配【车机应答】) ----------------
# ⚠️ 初值/机翻推测, 未实车校准!
REFUSE_PHRASES = ['jeg forstår ikke', 'det forstod jeg ikke', 'jeg kan ikke', 'umuligt', 'undskyld', 'understøttes ikke', 'ikke understøttet', 'ikke tilgængelig', 'prøv igen', 'jeg hørte dig ikke', 'ikke sikker på at jeg forstod', 'stadig under udvikling', 'gør det manuelt', 'ved ikke']
REFUSE_WORDS = ['undskyld', 'beklager']

CONDITION_FAIL = ['ingen kilde', 'ingen medier', 'tilslut bluetooth', 'tilslut din telefon', 'ingen enhed tilsluttet', 'ikke tilsluttet', 'intet netværk', 'netværk utilgængeligt', 'ikke installeret', 'ingen næste']

SUCCESS_LAST = '^ok[,.]|^ja[,.]|jeg har .*?(?:tændt|slukket|indstillet|åbnet|lukket|aktiveret|deaktiveret|hævet|sænket|ændret|gemt)|er nu|færdig|gjort|udført'

BOUNDARY = 'allerede (?:tændt|slukket|åben|lukket)|ved maksimum|ved minimum|maksimum|minimum|kan ikke mere'

GOODBYE = 'farvel|hej hej|god dag|vi ses|til næste gang'

WAKE_ACK = 'hvordan kan jeg hjælpe|hvad kan jeg gøre|jeg lytter|ja,? (hvordan|hvad)|hvordan kan jeg hjælpe dig'

MISROUTE = []

CANCEL_INTENT = 'annuller|glem det|lad være|jeg vil ikke'

DIALOGUE_CANCELLED = 'dialog (er )?annulleret|annulleret'

GREET_ONLY = '^(hej|goddag|godmorgen|godaften|halløj)[.!]?$'

GREET_GENERIC = '^(hvordan kan jeg hjælpe|jeg lytter|hvad kan jeg gøre|ja,? hvordan|til din tjeneste).*$'

GREET_INTENT = 'hej|goddag|godmorgen|godaften'
