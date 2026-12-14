# -*- coding: utf-8 -*-
"""德语(德国)语言包 —— 2026-10-14 新建。

车机侧前提(2026-10-14 实测): 车机语言列表含 de-DE(资源在 smartercar res/de-DE, 2160 词条)。
车机自己用词(已核对): 车窗=Fenster / 座椅=Sitz, Beifahrersitz / 音量=Lautstärke / 空调=A/C, Klimaanlage。

唤醒词: 沿用英文 "Hello IM"(阿语/西语实测: 只有英文唤醒词能唤醒车机; 德语待实测确认)。
指令表: 与英文/阿语/西语包相同的 17 个场景, 便于跨语言横向对比。
带 sig/expect 的走硬闭环(信号语义与英文包一致); 不带的(媒体类)走软判定。
措辞为通用德语, **待实车校准**。
"""
CODE = "de-DE"
NAME = "Deutsch"
NAME_ZH = "德语(德国)"

WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"

# PC SAPI 德语 voice 匹配串(装 Windows 德语语言包 + OneCore 搭桥后生效;
# Stefan=男声, Hedda=女声 —— 用户偏好男声, 故 Stefan 优先)
VOICE_HINTS = (
    "Stefan", "Hedda",
    "German", "Deutsch", "de-DE", "German (Germany)",
)

# ---------------- 指令表(17 条) ----------------
# ---------------- 指令表(192 条, 与 commands_de-DE.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_de-DE.json 同步) ----------------
COMMANDS = [
    {'cmd': 'Klimaanlage ausschalten', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Klimaanlage einschalten', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Temperatur der Klimaanlage verringern', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Temperatur der Klimaanlage um 2 Grad verringern', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'Temperatur auf Maximum stellen', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Klimaanlage auf Minimum stellen', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Temperatur der Klimaanlage auf 21 Grad stellen', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': 'Temperatur der Klimaanlage erhöhen', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Temperatur der Klimaanlage um 2 Grad erhöhen', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': 'Luftstromrichtung auf Gesicht stellen', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe verringern', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe auf Maximum stellen', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe auf Minimum stellen', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe erhöhen', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Enteisung ausschalten', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Enteisung einschalten', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Guten Morgen', 'zh': '早上好'},
    {'cmd': 'Wie lange gibt es MG schon', 'zh': 'MG成立多少年'},
    {'cmd': 'Ablehnen', 'zh': '拒绝'},
    {'cmd': 'Bestätigen', 'zh': '确认'},
    {'cmd': 'Beenden', 'zh': '退出'},
    {'cmd': 'Seite mit Tipps öffnen', 'zh': '打开包含建议的页面'},
    {'cmd': 'Startseite', 'zh': '主页'},
    {'cmd': 'Lautstärke verringern', 'zh': '降低音量'},
    {'cmd': 'Lautstärke auf Maximum stellen', 'zh': '将音量调到最大'},
    {'cmd': 'Lautstärke auf Minimum stellen', 'zh': '将声音设置为最小值'},
    {'cmd': 'Ton aus', 'zh': '静音'},
    {'cmd': 'Ton ein', 'zh': '请取消静音'},
    {'cmd': 'Lautstärke erhöhen', 'zh': '增大声音'},
    {'cmd': 'Aus der Favoritenliste entfernen', 'zh': '从收藏列表中移除'},
    {'cmd': 'Diesen Sender aus den Favoriten löschen', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'Dieses Lied aus meinen Favoriten löschen', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'Amazon Music ausschalten', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'DAB-Radio schließen', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'YouTube Music ausschalten', 'zh': '关闭YouTube音乐'},
    {'cmd': 'Online-Musik ausschalten', 'zh': '关闭在线音乐'},
    {'cmd': 'Sender schließen', 'zh': '关闭当前电台'},
    {'cmd': 'Musik ausschalten', 'zh': '关掉音乐'},
    {'cmd': 'Diesen Sender als Favorit speichern', 'zh': '将此电台保存为收藏'},
    {'cmd': 'Dieses Lied zu den Favoriten hinzufügen', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'Alle wiederholen', 'zh': '全部循环'},
    {'cmd': 'Dieses Lied wiederholen', 'zh': '循环播放这首歌曲'},
    {'cmd': 'Zufallswiedergabe ausschalten', 'zh': '取消随机播放'},
    {'cmd': 'Zufallswiedergabe', 'zh': '随机播放'},
    {'cmd': 'Nächster Sender', 'zh': '下一个频道'},
    {'cmd': 'Nächstes Lied', 'zh': '下一首'},
    {'cmd': 'Radio pausieren', 'zh': '暂停收音机'},
    {'cmd': 'Musik stoppen', 'zh': '停止播放音乐'},
    {'cmd': 'Meinen Lieblingssender abspielen', 'zh': '播放我收藏的电台'},
    {'cmd': 'Meine Lieblingsmusik abspielen', 'zh': '播放我最喜欢的音乐'},
    {'cmd': 'Lieder von Michael Jackson abspielen', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'Amazon Music einschalten', 'zh': '开启亚马逊音乐'},
    {'cmd': 'USB-Musik abspielen', 'zh': '播放 USB 音乐'},
    {'cmd': 'YouTube Music einschalten', 'zh': '开启YouTube音乐'},
    {'cmd': 'Online-Musik öffnen', 'zh': '打开在线音乐'},
    {'cmd': 'Das Lied Moonlight abspielen', 'zh': '播放歌曲《月光》'},
    {'cmd': 'Bluetooth-Musik abspielen', 'zh': '播放蓝牙音乐'},
    {'cmd': 'Musik abspielen', 'zh': '请播放音乐'},
    {'cmd': 'AM-Radio abspielen', 'zh': '播放 AM 电台'},
    {'cmd': 'DAB-Radio einschalten', 'zh': '打开DAB'},
    {'cmd': 'FM-Radio abspielen', 'zh': '播放FM'},
    {'cmd': 'Radio öffnen', 'zh': '打开收音机'},
    {'cmd': 'Vorheriges Lied', 'zh': '上一首音乐'},
    {'cmd': 'Fortsetzen', 'zh': '继续播放'},
    {'cmd': 'Musik fortsetzen', 'zh': '继续播放音乐'},
    {'cmd': 'Bildschirmhelligkeit verringern', 'zh': '降低屏幕亮度'},
    {'cmd': 'Bildschirmhelligkeit auf Maximum stellen', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': 'Bildschirmhelligkeit auf Minimum stellen', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'Bildschirmhelligkeit erhöhen', 'zh': '提高屏幕亮度'},
    {'cmd': 'Wie ist das Wetter', 'zh': '天气怎么样'},
    {'cmd': 'Wie ist das Wetter morgen in Warschau', 'zh': '华沙明天的天气如何'},
    {'cmd': 'Wie ist das Wetter in Turin', 'zh': '都灵的天气如何'},
    {'cmd': 'Wie ist das Wetter am Wochenende', 'zh': '这个周末天气怎么样'},
    {'cmd': 'Fenster schließen', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'Fenster öffnen', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'Klimaautomatik einschalten', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'automatische Umluft ausschalten', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'automatische Umluft einschalten', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Außenluftzufuhr ausschalten', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Außenluftzufuhr einschalten', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Innenraumumluft ausschalten', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Umluft einschalten', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Klimaanlage des Fahrers ausschalten', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Klimaanlage des Beifahrers ausschalten', 'zh': '关闭乘客的空调'},
    {'cmd': 'Klimaanlage des Fahrers einschalten', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Klimaanlage des Beifahrers einschalten', 'zh': '打开乘客的空调'},
    {'cmd': 'Temperatur des Fahrers verringern', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Temperatur des Beifahrers verringern', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Temperatur des Fahrers auf Maximum stellen', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Temperatur des Beifahrers auf Maximum stellen', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Temperatur des Fahrers auf Minimum stellen', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Temperatur des Beifahrers auf Minimum stellen', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Temperatur des Fahrers auf 22 Grad stellen', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'Temperatur des Beifahrers auf 23 Grad stellen', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': 'Temperatur des Fahrers erhöhen', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Temperatur des Beifahrers erhöhen', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Klimaanlage auf Fußmodus stellen', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Klimaanlage auf Gesicht- und Fußmodus stellen', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe des Fahrers auf Maximum stellen', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe des Beifahrers auf Maximum stellen', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe des Fahrers auf Minimum stellen', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe des Beifahrers auf Minimum stellen', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe des Fahrers verringern', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe des Beifahrers verringern', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe des Fahrers auf Stufe 3 stellen', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe des Beifahrers auf Stufe 4 stellen', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe des Fahrers erhöhen', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Lüfterstufe des Beifahrers erhöhen', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Heckscheibenenteisung ausschalten', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Frontscheibenenteisung ausschalten', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Heckscheibenenteisung einschalten', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Frontscheibenenteisung einschalten', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Kühlmodus ausschalten', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Kühlmodus einschalten', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Klimasynchronisation ausschalten', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Temperaturzonensynchronisation einschalten', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Kofferraum schließen', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'Kofferraum öffnen', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': 'Ambientebeleuchtung ausschalten', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': 'Ambientebeleuchtung einschalten', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'Lautstärke um zwei Stufen erhöhen', 'zh': '将音量增加两个级别'},
    {'cmd': 'Amazon Music schließen', 'zh': '关闭 Amazon Music'},
    {'cmd': 'USB-Video pausieren', 'zh': '暂停USB视频'},
    {'cmd': 'JOOX öffnen', 'zh': '打开JOOX'},
    {'cmd': 'JOOX abspielen', 'zh': '播放 JOOX'},
    {'cmd': 'Amazon Music öffnen', 'zh': '打开 Amazon Music'},
    {'cmd': 'Spotify abspielen', 'zh': '播放Spotify音乐'},
    {'cmd': 'Online-Video öffnen', 'zh': '打开在线视频'},
    {'cmd': 'Video abspielen', 'zh': '播放视频'},
    {'cmd': 'Sitzheizung ausschalten', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sitzheizung einschalten', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sitzbelüftung ausschalten', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sitzbelüftung einschalten', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sitzheizung hinten links ausschalten', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sitzheizung hinten rechts ausschalten', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sitzheizung des Fahrers ausschalten', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sitzheizung des Beifahrers ausschalten', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sitzheizung hinten links einschalten', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sitzheizung hinten rechts einschalten', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sitzheizung des Fahrers einschalten', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sitzheizung des Beifahrers einschalten', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sitzbelüftung hinten links ausschalten', 'zh': '关闭左后座椅通风'},
    {'cmd': 'Sitzbelüftung hinten rechts ausschalten', 'zh': '关闭右后排座椅通风'},
    {'cmd': 'Sitzbelüftung des Fahrers ausschalten', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sitzbelüftung des Beifahrers ausschalten', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Sitzbelüftung hinten links einschalten', 'zh': '打开左后排座椅通风'},
    {'cmd': 'Sitzbelüftung hinten rechts einschalten', 'zh': '打开右后排座椅通风'},
    {'cmd': 'Sitzbelüftung des Fahrers einschalten', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Sitzbelüftung des Beifahrers einschalten', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Lenkradheizung ausschalten', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'Lenkradheizung einschalten', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'Schiebedachrollo schließen', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'Schiebedachrollo öffnen', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'Fenster einen Spalt öffnen', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Vordere Fenster einen Spalt öffnen', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'Hintere Fenster einen Spalt öffnen', 'zh': '把后排车窗开一条缝'},
    {'cmd': 'Fahrerfenster einen Spalt öffnen', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Beifahrerfenster einen Spalt öffnen', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'Fenster zur Hälfte öffnen', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Vordere Fenster bis zur Mitte öffnen', 'zh': '打开前排窗户到中间'},
    {'cmd': 'Hintere Fenster bis zur Mitte öffnen', 'zh': '打开后排窗户到中间'},
    {'cmd': 'Fahrerfenster bis zur Mitte öffnen', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Beifahrerfenster bis zur Mitte öffnen', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Push-Modus einschalten', 'zh': '开启推送模式'},
    {'cmd': 'Abschleppmodus ausschalten', 'zh': '关闭拖曳模式'},
    {'cmd': 'Aktuellen Standort des Fahrzeugs anzeigen', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'Karte schließen', 'zh': '关闭地图'},
    {'cmd': 'Navigation beenden', 'zh': '退出导航'},
    {'cmd': 'Navigiere zu meinem Zuhause', 'zh': '前往我的房源'},
    {'cmd': 'Navigiere zum Büro', 'zh': '引导我去办公室'},
    {'cmd': 'Navigiere zur nächsten Schnellladestation', 'zh': '导航至快速电池充电站'},
    {'cmd': 'Navigiere zum MG-Händler', 'zh': '前往MG经销商'},
    {'cmd': 'Wie komme ich zum Pfandhaus', 'zh': '如何前往当铺'},
    {'cmd': 'Navigiere zum nächsten Krankenhaus', 'zh': '导航到附近的医院'},
    {'cmd': 'Karte anzeigen', 'zh': '显示地图'},
    {'cmd': 'Karte auf Standardgröße zurücksetzen', 'zh': '将地图恢复为默认大小'},
    {'cmd': 'Mautstraßen vermeiden', 'zh': '避开收费公路路线'},
    {'cmd': 'Eine sparsame Route', 'zh': '一条经济的路线'},
    {'cmd': 'Die schnellste Route', 'zh': '最快捷的路线'},
    {'cmd': 'Zur kürzesten Route wechseln', 'zh': '更改为最近的路线'},
    {'cmd': 'Karte verkleinern', 'zh': '地图缩小'},
    {'cmd': 'Auf Minimum verkleinern', 'zh': '缩小以最小化'},
    {'cmd': 'Vergrößern', 'zh': '放大'},
    {'cmd': 'Auf Maximum vergrößern', 'zh': '放大以最大化'},
    {'cmd': 'Finde eine Bank unterwegs', 'zh': '在途中查找银行'},
    {'cmd': 'Adresse als Zuhause markieren', 'zh': '住址'},
    {'cmd': 'Fahrt starten', 'zh': '开始'},
    {'cmd': 'Letzten Anrufer zurückrufen', 'zh': '拨打最后一次回电'},
    {'cmd': 'Einen Kontakt anrufen', 'zh': '给联系人振铃'},
    {'cmd': 'Alice Smiths Handynummer anrufen', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'Wähle die 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'Nochmal anrufen', 'zh': '再次致电'},
]

# 德语数字词(档位/数量解析备用)
NUM_WORDS = {
    "eins": 1, "eine": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6,
    "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwölf": 12,
    "fünfzehn": 15, "sechzehn": 16, "siebzehn": 17, "achtzehn": 18,
    "zwanzig": 20, "einundzwanzig": 21, "zweiundzwanzig": 22, "dreiundzwanzig": 23,
    "achtundzwanzig": 28, "dreißig": 30, "einunddreißig": 31, "zweiunddreißig": 32,
}

# ---------------- 软判定短语库(匹配【车机德语应答】) ----------------
REFUSE_PHRASES = [
    "das kann ich nicht", "ich kann das nicht", "nicht möglich", "geht nicht",
    "ich verstehe nicht", "habe ich nicht verstanden", "nicht gehört",
    "wiederhole", "noch einmal", "versuche es erneut", "nochmal bitte",
    "ich arbeite noch daran", "nicht unterstützt", "nicht verfügbar",
    "nicht eingerichtet", "tut mir leid", "entschuldigung", "das geht nicht",
]
REFUSE_WORDS = ["tut mir leid", "entschuldigung"]

# 2026-10-14 实车收集(必须补, 否则软判定会把"未实现"误判成 PASS):
#   "Das ist etwas, an dem ich noch arbeite. Hoffentlich werde ich es bald bewältigen können."
#   "Hmm, ich bin nicht sicher, ob ich richtig verstanden habe. Können Sie es bitte anders formulieren?"
#   "Entschuldigung, diese Funktion wird von der Sprachausgabe nicht unterstützt."
REFUSE_PHRASES += [
    "an dem ich noch arbeite", "etwas, an dem ich noch arbeite",
    "nicht sicher, ob ich richtig verstanden habe", "anders formulieren",
    "von der sprachausgabe nicht unterstützt", "nicht unterstützt",
]

CONDITION_FAIL = [
    "keine musikquelle", "kein medium", "keine medien", "keine quelle",
    "verbinde das bluetooth", "bitte verbinde", "bitte melde dich an",
    "kein gerät verbunden", "keine internetverbindung", "nicht verbunden",
    "wird abgespielt", "kein nächster",
    # 2026-10-14 实车校准: 车机前置条件提示原话
    # control_seat_adjust_passenger_fold_precondition_tts =
    #   "Stellen Sie sicher, dass der Beifahrersitz frei von Passagieren ist"
    "stellen sie sicher",
    # 2026-10-14 实车收集: 无媒体源/当前页无媒体
    "keine medien verfügbar", "sind keine medien verfügbar", "keine medien auf der",
]

# 成功话术(时序最后一句命中即认为动作成了)
# 注意: 德语宾语在中间且可长可短 —— "Ich habe die Klimaanlage eingeschaltet" /
# "Ich habe die Temperatur auf 22 Grad eingestellt", 所以 "ich habe" 与分词之间
# 允许夹任意多个词(2026-10-14 实测: 先设 {0,3} 不够, 温度句夹了 5 个词)
SUCCESS_LAST = (r"^okay,|"                    # 车机原话以 "Okay, ..." 开头(2026-10-14 实车校准)
                r"ich habe .*?(?:eingeschaltet|ausgeschaltet|"
                r"eingestellt|geöffnet|geschlossen|erhöht|gesenkt|"
                r"aktiviert|deaktiviert|gestellt)|"
                r"ist (?:jetzt|nun)|erledigt|fertig|in ordnung")

BOUNDARY = (r"bereits im (?:geschlossenen|geöffneten) modus|"     # 车机原话: "Bereits im geschlossenen Modus."
            r"bereits (?:auf|im) (?:dem )?(?:maximum|minimum)|"
            r"höchste stufe|niedrigste stufe|"
            r"kann nicht (?:weiter|mehr)")

GOODBYE = (r"auf wiedersehen|tschüss|bis später|bis bald|"
           r"bis zum nächsten mal|war mir ein vergnügen|"
           r"wenn du noch etwas brauchst")

WAKE_ACK = (r"wie kann ich (?:dir|ihnen) helfen|was kann ich für (?:dich|sie) tun|"
            r"ich höre (?:dich|zu)|sprich (?:mit mir|bitte)|"
            r"ja bitte|bitte schön|wie kann ich helfen")

MISROUTE = [
    ("karte", r"karte|navigation|route|navigieren"),
]

CANCEL_INTENT = r"abbrechen|stornieren|vergiss es|lass das"
DIALOGUE_CANCELLED = r"dialog abgebrochen|abgebrochen|abgebrochen"

# 2026-10-14 实车校准: 车机词表 voice_voiceprint_custom_name_tts =
# "Hallo ${0}, schön, Sie kennenzulernen" -> 问候语带人名前缀, 用 .* 包住
GREET_ONLY = r"^(hallo|guten tag|guten morgen|guten abend|hi|servus|moin)[.!]?$"
GREET_GENERIC = (r"^(wie kann ich.*|ich höre.*|sprich.*|"
                 r"bitte schön.*|ja bitte.*|"
                 r".*(?:schön|freut mich), sie kennenzulernen.*)$")
GREET_INTENT = r"hallo|guten tag|guten morgen|guten abend|servus|moin"
