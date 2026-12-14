# -*- coding: utf-8 -*-
"""荷兰语(荷兰)语言包 —— 2026-10-28 批量生成(脚本 gen, 非手写)。

车机侧: aiassistant 资源含 nl-NL(20 语种之一); 音色 neural_speaker 已映射。
指令表: 与 fr/de/ar/es 完全一致的 74 条(同信号映射), cmd 由机翻初填。
软判定正则: ⚠️ 全部为【初值/机翻推测】, 未实车校准!
  首次实车跑后必须按车机实际应答逐条修正 REFUSE/SUCCESS/BOUNDARY 等。
朗读 voice: nl-NL-ColetteNeural(在线神经语音, 主通道)。
"""
CODE = "nl-NL"
NAME = "Nederlands"
NAME_ZH = "荷兰语(荷兰)"

WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"          # 唤醒词 Hello IM 是英文, 用 en voice 朗读

# PC SAPI 回退 voice 匹配串(本机大概率未装, 神经语音为主通道时仅作提示)
VOICE_HINTS = ('Colette', 'Dutch', 'nl-NL', 'Netherlands')

# ---------------- 指令表(74 条, 与 de/ar/es/fr 同信号映射) ----------------
# ---------------- 指令表(192 条, 与 commands_nl-NL.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_nl-NL.json 同步) ----------------
COMMANDS = [
    {'cmd': 'de airconditioning uitschakelen', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'de airconditioning inschakelen', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de airconditioning verlagen', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de airconditioning met 2 graden verlagen', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'de temperatuur op maximaal zetten', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'de airconditioning op minimaal zetten', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de airconditioning op 21 graden zetten', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de airconditioning verhogen', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de airconditioning met 2 graden verhogen', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': 'De luchtstroom naar het gezicht richten', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid verlagen', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid op maximaal zetten', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid op minimaal zetten', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid verhogen', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'de ontwaseming uitschakelen', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'de ontwaseming inschakelen', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Goedemorgen', 'zh': '早上好'},
    {'cmd': 'Hoeveel jaar bestaat MG al', 'zh': 'MG成立多少年'},
    {'cmd': 'Weigeren', 'zh': '拒绝'},
    {'cmd': 'Bevestigen', 'zh': '确认'},
    {'cmd': 'Afsluiten', 'zh': '退出'},
    {'cmd': 'De pagina met tips openen', 'zh': '打开包含建议的页面'},
    {'cmd': 'Startpagina', 'zh': '主页'},
    {'cmd': 'het volume verlagen', 'zh': '降低音量'},
    {'cmd': 'het volume op maximaal zetten', 'zh': '将音量调到最大'},
    {'cmd': 'het volume op minimaal zetten', 'zh': '将声音设置为最小值'},
    {'cmd': 'Dempen', 'zh': '静音'},
    {'cmd': 'Geluid weer aan', 'zh': '请取消静音'},
    {'cmd': 'het volume verhogen', 'zh': '增大声音'},
    {'cmd': 'Uit de favorietenlijst verwijderen', 'zh': '从收藏列表中移除'},
    {'cmd': 'Dit station uit de favorieten verwijderen', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'Het nummer uit mijn favorieten verwijderen', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'Amazon Music uitschakelen', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'de DAB-radio sluiten', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'YouTube Music uitschakelen', 'zh': '关闭YouTube音乐'},
    {'cmd': 'de online muziek uitschakelen', 'zh': '关闭在线音乐'},
    {'cmd': 'het station sluiten', 'zh': '关闭当前电台'},
    {'cmd': 'de muziek uitschakelen', 'zh': '关掉音乐'},
    {'cmd': 'Dit station als favoriet opslaan', 'zh': '将此电台保存为收藏'},
    {'cmd': 'Het nummer aan favorieten toevoegen', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'Alles herhalen', 'zh': '全部循环'},
    {'cmd': 'Dit nummer herhalen', 'zh': '循环播放这首歌曲'},
    {'cmd': 'Shuffle uitzetten', 'zh': '取消随机播放'},
    {'cmd': 'Shuffle', 'zh': '随机播放'},
    {'cmd': 'Volgend station', 'zh': '下一个频道'},
    {'cmd': 'Volgend nummer', 'zh': '下一首'},
    {'cmd': 'de radio pauzeren', 'zh': '暂停收音机'},
    {'cmd': 'de muziek stoppen', 'zh': '停止播放音乐'},
    {'cmd': 'Mijn favoriete station afspelen', 'zh': '播放我收藏的电台'},
    {'cmd': 'Mijn favoriete muziek afspelen', 'zh': '播放我最喜欢的音乐'},
    {'cmd': 'Nummers van Michael Jackson afspelen', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'Amazon Music inschakelen', 'zh': '开启亚马逊音乐'},
    {'cmd': 'de muziek van USB afspelen', 'zh': '播放 USB 音乐'},
    {'cmd': 'YouTube Music inschakelen', 'zh': '开启YouTube音乐'},
    {'cmd': 'de online muziek openen', 'zh': '打开在线音乐'},
    {'cmd': 'Het nummer Moonlight afspelen', 'zh': '播放歌曲《月光》'},
    {'cmd': 'de Bluetooth-muziek afspelen', 'zh': '播放蓝牙音乐'},
    {'cmd': 'de muziek afspelen', 'zh': '请播放音乐'},
    {'cmd': 'de AM-radio afspelen', 'zh': '播放 AM 电台'},
    {'cmd': 'de DAB-radio inschakelen', 'zh': '打开DAB'},
    {'cmd': 'de FM-radio afspelen', 'zh': '播放FM'},
    {'cmd': 'de radio openen', 'zh': '打开收音机'},
    {'cmd': 'Vorig nummer', 'zh': '上一首音乐'},
    {'cmd': 'Hervatten', 'zh': '继续播放'},
    {'cmd': 'de muziek hervatten', 'zh': '继续播放音乐'},
    {'cmd': 'de schermhelderheid verlagen', 'zh': '降低屏幕亮度'},
    {'cmd': 'de schermhelderheid op maximaal zetten', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': 'de schermhelderheid op minimaal zetten', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'de schermhelderheid verhogen', 'zh': '提高屏幕亮度'},
    {'cmd': 'Hoe is het weer', 'zh': '天气怎么样'},
    {'cmd': 'Hoe is het weer morgen in Warschau', 'zh': '华沙明天的天气如何'},
    {'cmd': 'Hoe is het weer in Turijn', 'zh': '都灵的天气如何'},
    {'cmd': 'Hoe is het weer dit weekend', 'zh': '这个周末天气怎么样'},
    {'cmd': 'het raam sluiten', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'het raam openen', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'de automatische airconditioning inschakelen', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'de automatische circulatie uitschakelen', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'de automatische recirculatie inschakelen', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'de buitenluchtcirculatie uitschakelen', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'de buitenluchtcirculatie inschakelen', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'de interieur recirculatie uitschakelen', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'de recirculatie inschakelen', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'de airconditioning van de bestuurder uitschakelen', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'de airconditioning van de passagier uitschakelen', 'zh': '关闭乘客的空调'},
    {'cmd': 'de airconditioning van de bestuurder inschakelen', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'de airconditioning van de passagier inschakelen', 'zh': '打开乘客的空调'},
    {'cmd': 'de temperatuur van de bestuurder verlagen', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de passagier verlagen', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de bestuurder op maximaal zetten', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de passagier op maximaal zetten', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de bestuurder op minimaal zetten', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de passagier op minimaal zetten', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de bestuurder op 22 graden zetten', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de passagier op 23 graden zetten', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de bestuurder verhogen', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'de temperatuur van de passagier verhogen', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'De airconditioning op voetstand zetten', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'De airconditioning op gezicht- en voetstand zetten', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid van de bestuurder op maximaal zetten', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid van de passagier op maximaal zetten', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid van de bestuurder op minimaal zetten', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid van de passagier op minimaal zetten', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid van de bestuurder verlagen', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid van de passagier verlagen', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid van de bestuurder op stand 3 zetten', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid van de passagier op stand 4 zetten', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid van de bestuurder verhogen', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'de ventilatorsnelheid van de passagier verhogen', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'de achterruitontwaseming uitschakelen', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'de voorruitontwaseming uitschakelen', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'de achterruitontwaseming inschakelen', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'de voorruitontwaseming inschakelen', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'de koelmodus uitschakelen', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'de koelmodus inschakelen', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'de airconditioning-synchronisatie uitschakelen', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'de zonesynchronisatie inschakelen', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'de kofferbak sluiten', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'de kofferbak openen', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': 'de sfeerverlichting uitschakelen', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': 'de sfeerverlichting inschakelen', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'Het volume met twee niveaus verhogen', 'zh': '将音量增加两个级别'},
    {'cmd': 'Amazon Music sluiten', 'zh': '关闭 Amazon Music'},
    {'cmd': 'de USB-video pauzeren', 'zh': '暂停USB视频'},
    {'cmd': 'JOOX openen', 'zh': '打开JOOX'},
    {'cmd': 'JOOX afspelen', 'zh': '播放 JOOX'},
    {'cmd': 'Amazon Music openen', 'zh': '打开 Amazon Music'},
    {'cmd': 'Spotify afspelen', 'zh': '播放Spotify音乐'},
    {'cmd': 'de online video openen', 'zh': '打开在线视频'},
    {'cmd': 'de video afspelen', 'zh': '播放视频'},
    {'cmd': 'de stoelverwarming uitschakelen', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'de stoelverwarming inschakelen', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'de stoelventilatie uitschakelen', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'de stoelventilatie inschakelen', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'de stoelverwarming linksachter uitschakelen', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'de stoelverwarming rechtsachter uitschakelen', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'de stoelverwarming van de bestuurder uitschakelen', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'de stoelverwarming van de passagier uitschakelen', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'de stoelverwarming linksachter inschakelen', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'de stoelverwarming rechtsachter inschakelen', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'de stoelverwarming van de bestuurder inschakelen', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'de stoelverwarming van de passagier inschakelen', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'de stoelventilatie linksachter uitschakelen', 'zh': '关闭左后座椅通风'},
    {'cmd': 'de stoelventilatie rechtsachter uitschakelen', 'zh': '关闭右后排座椅通风'},
    {'cmd': 'de stoelventilatie van de bestuurder uitschakelen', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'de stoelventilatie van de passagier uitschakelen', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'de stoelventilatie linksachter inschakelen', 'zh': '打开左后排座椅通风'},
    {'cmd': 'de stoelventilatie rechtsachter inschakelen', 'zh': '打开右后排座椅通风'},
    {'cmd': 'de stoelventilatie van de bestuurder inschakelen', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'de stoelventilatie van de passagier inschakelen', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'de stuurwielverwarming uitschakelen', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'de stuurwielverwarming inschakelen', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'het zonnedakgordijn sluiten', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'het zonnedakgordijn openen', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'Het raam op een kier zetten', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'De voorste ramen op een kier zetten', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'De achterste ramen op een kier zetten', 'zh': '把后排车窗开一条缝'},
    {'cmd': 'Het raam van de bestuurder op een kier zetten', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Het raam van de passagier op een kier zetten', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'Het raam half openen', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'De voorste ramen half openen', 'zh': '打开前排窗户到中间'},
    {'cmd': 'De achterste ramen half openen', 'zh': '打开后排窗户到中间'},
    {'cmd': 'Het raam van de bestuurder half openen', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Het raam van de passagier half openen', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'de push-modus inschakelen', 'zh': '开启推送模式'},
    {'cmd': 'de sleepmodus uitschakelen', 'zh': '关闭拖曳模式'},
    {'cmd': 'De huidige locatie van de auto weergeven', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'de kaart sluiten', 'zh': '关闭地图'},
    {'cmd': 'De navigatie afsluiten', 'zh': '退出导航'},
    {'cmd': 'Navigeer naar mijn huis', 'zh': '前往我的房源'},
    {'cmd': 'Breng me naar het kantoor', 'zh': '引导我去办公室'},
    {'cmd': 'Navigeer naar een snellaadstation', 'zh': '导航至快速电池充电站'},
    {'cmd': 'Navigeer naar de MG-dealer', 'zh': '前往MG经销商'},
    {'cmd': 'Hoe kom ik bij een pandjeshuis', 'zh': '如何前往当铺'},
    {'cmd': 'Navigeer naar het dichtstbijzijnde ziekenhuis', 'zh': '导航到附近的医院'},
    {'cmd': 'De kaart weergeven', 'zh': '显示地图'},
    {'cmd': 'De kaart terugzetten naar de standaardgrootte', 'zh': '将地图恢复为默认大小'},
    {'cmd': 'Tolwegen vermijden', 'zh': '避开收费公路路线'},
    {'cmd': 'Een zuinige route', 'zh': '一条经济的路线'},
    {'cmd': 'De snelste route', 'zh': '最快捷的路线'},
    {'cmd': 'Wisselen naar de kortste route', 'zh': '更改为最近的路线'},
    {'cmd': 'Uitzoomen', 'zh': '地图缩小'},
    {'cmd': 'Uitzoomen tot minimum', 'zh': '缩小以最小化'},
    {'cmd': 'Inzoomen', 'zh': '放大'},
    {'cmd': 'Inzoomen tot maximum', 'zh': '放大以最大化'},
    {'cmd': 'Zoek een bank onderweg', 'zh': '在途中查找银行'},
    {'cmd': 'Het thuisadres markeren', 'zh': '住址'},
    {'cmd': 'De rit starten', 'zh': '开始'},
    {'cmd': 'Het laatste gesprek terugbellen', 'zh': '拨打最后一次回电'},
    {'cmd': 'Een contact bellen', 'zh': '给联系人振铃'},
    {'cmd': 'Het mobiele nummer van Alice Smith bellen', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'Bel het nummer 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'Opnieuw bellen', 'zh': '再次致电'},
]

# 数字词(档位/数量解析备用)
NUM_WORDS = {'één': 1, 'een': 1, 'twee': 2, 'drie': 3, 'vier': 4, 'vijf': 5, 'zes': 6, 'zeven': 7, 'acht': 8, 'negen': 9, 'tien': 10, 'elf': 11, 'twaalf': 12, 'dertien': 13, 'veertien': 14, 'vijftien': 15, 'zestien': 16, 'zeventien': 17, 'achttien': 18, 'negentien': 19, 'twintig': 20, 'eenentwintig': 21, 'dertig': 30, 'eenendertig': 31}

# ---------------- 软判定短语库(匹配【车机应答】) ----------------
# ⚠️ 初值/机翻推测, 未实车校准!
REFUSE_PHRASES = ['ik begrijp je niet', 'dat begrijp ik niet', 'ik kan niet', 'onmogelijk', 'sorry', 'wordt niet ondersteund', 'niet ondersteund', 'niet beschikbaar', 'probeer het opnieuw', 'probeer opnieuw', 'ik heb je niet gehoord', 'niet zeker of ik het begrijp', 'nog in ontwikkeling', 'doe het handmatig', 'weet ik niet']
REFUSE_WORDS = ['sorry', 'excuses']

CONDITION_FAIL = ['geen bron', 'geen media', 'verbind bluetooth', 'verbind je telefoon', 'geen apparaat verbonden', 'niet verbonden', 'geen netwerk', 'netwerk niet beschikbaar', 'niet geïnstalleerd', 'geen volgende']

SUCCESS_LAST = '^ok[,.]|ik heb .*?(?:aan|uit|ingesteld|geopend|gesloten|geactiveerd|gedeactiveerd|verhoogd|verlaagd|veranderd|opgeslagen)|staat nu|klaar|voltooid|uitgevoerd'

BOUNDARY = 'staat al (?:aan|uit|open|dicht)|al op het maximum|al op het minimum|het maximum|het minimum|kan niet meer'

GOODBYE = 'tot ziens|doei|fijne dag|goede avond|tot de volgende'

WAKE_ACK = 'hoe kan ik je helpen|wat kan ik doen|ik luister|ja,? (hoe|wat)|hoe kan ik u helpen'

MISROUTE = []

CANCEL_INTENT = 'annuleren|vergeet het|laat maar|ik wil niet'

DIALOGUE_CANCELLED = 'dialog (is )?geannuleerd|geannuleerd'

GREET_ONLY = '^(hallo|hoi|goedemorgen|goedenmiddag|goedenavond|hey)[.!]?$'

GREET_GENERIC = '^(hoe kan ik (je|u) helpen|ik luister|wat kan ik doen|ja,? hoe|tot uw dienst).*$'

GREET_INTENT = 'hallo|hoi|goedemorgen|goedenmiddag|goedenavond'
