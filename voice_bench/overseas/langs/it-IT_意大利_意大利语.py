# -*- coding: utf-8 -*-
"""意大利语(意大利)语言包 —— 2026-10-28 批量生成(脚本 gen, 非手写)。

车机侧: aiassistant 资源含 it-IT(20 语种之一); 音色 neural_speaker 已映射。
指令表: 与 fr/de/ar/es 完全一致的 74 条(同信号映射), cmd 由机翻初填。
软判定正则: ⚠️ 全部为【初值/机翻推测】, 未实车校准!
  首次实车跑后必须按车机实际应答逐条修正 REFUSE/SUCCESS/BOUNDARY 等。
朗读 voice: it-IT-ElsaNeural(在线神经语音, 主通道)。
"""
CODE = "it-IT"
NAME = "Italiano"
NAME_ZH = "意大利语(意大利)"

WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"          # 唤醒词 Hello IM 是英文, 用 en voice 朗读

# PC SAPI 回退 voice 匹配串(本机大概率未装, 神经语音为主通道时仅作提示)
VOICE_HINTS = ('Elsa', 'Italian', 'it-IT', 'Italy')

# ---------------- 指令表(74 条, 与 de/ar/es/fr 同信号映射) ----------------
# ---------------- 指令表(192 条, 与 commands_it-IT.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_it-IT.json 同步) ----------------
COMMANDS = [
    {'cmd': "Spegnere l'aria condizionata", 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': "Accendere l'aria condizionata", 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': "Abbassare la temperatura dell'aria condizionata", 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': "Abbassare la temperatura dell'aria condizionata di 2 gradi", 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'Impostare la temperatura al massimo', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': "Impostare l'aria condizionata al minimo", 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': "Impostare la temperatura dell'aria condizionata a 21 gradi", 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': "Alzare la temperatura dell'aria condizionata", 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': "Alzare la temperatura dell'aria condizionata di 2 gradi", 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': 'Dirigere il flusso d’aria verso il viso', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Abbassare la velocità della ventola', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Impostare la velocità della ventola al massimo', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Impostare la velocità della ventola al minimo', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Alzare la velocità della ventola', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Spegnere lo sbrinamento', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Accendere lo sbrinamento', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Buongiorno', 'zh': '早上好'},
    {'cmd': 'Quanti anni sono passati dalla fondazione di MG', 'zh': 'MG成立多少年'},
    {'cmd': 'Rifiuta', 'zh': '拒绝'},
    {'cmd': 'Conferma', 'zh': '确认'},
    {'cmd': 'Esci', 'zh': '退出'},
    {'cmd': 'Apri la pagina con i suggerimenti', 'zh': '打开包含建议的页面'},
    {'cmd': 'Pagina iniziale', 'zh': '主页'},
    {'cmd': 'Abbassare il volume', 'zh': '降低音量'},
    {'cmd': 'Impostare il volume al massimo', 'zh': '将音量调到最大'},
    {'cmd': 'Impostare il volume al minimo', 'zh': '将声音设置为最小值'},
    {'cmd': 'Muto', 'zh': '静音'},
    {'cmd': 'Togli il muto', 'zh': '请取消静音'},
    {'cmd': 'Alzare il volume', 'zh': '增大声音'},
    {'cmd': 'Rimuovi dalla lista dei preferiti', 'zh': '从收藏列表中移除'},
    {'cmd': 'Elimina questa emittente dai preferiti', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'Elimina la canzone dai miei preferiti', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'Spegnere Amazon Music', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'Chiudere la radio DAB', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'Spegnere YouTube Music', 'zh': '关闭YouTube音乐'},
    {'cmd': 'Spegnere la musica online', 'zh': '关闭在线音乐'},
    {'cmd': "Chiudere l'emittente", 'zh': '关闭当前电台'},
    {'cmd': 'Spegnere la musica', 'zh': '关掉音乐'},
    {'cmd': 'Salva questa emittente tra i preferiti', 'zh': '将此电台保存为收藏'},
    {'cmd': 'Aggiungi la canzone ai preferiti', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'Ripeti tutto', 'zh': '全部循环'},
    {'cmd': 'Ripeti questa canzone', 'zh': '循环播放这首歌曲'},
    {'cmd': 'Disattiva la riproduzione casuale', 'zh': '取消随机播放'},
    {'cmd': 'Riproduzione casuale', 'zh': '随机播放'},
    {'cmd': 'Emittente successiva', 'zh': '下一个频道'},
    {'cmd': 'Canzone successiva', 'zh': '下一首'},
    {'cmd': 'Mettere in pausa la radio', 'zh': '暂停收音机'},
    {'cmd': 'Fermare la musica', 'zh': '停止播放音乐'},
    {'cmd': 'Riproduci la mia emittente preferita', 'zh': '播放我收藏的电台'},
    {'cmd': 'Riproduci la mia musica preferita', 'zh': '播放我最喜欢的音乐'},
    {'cmd': 'Riproduci le canzoni di Michael Jackson', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'Accendere Amazon Music', 'zh': '开启亚马逊音乐'},
    {'cmd': 'Riprodurre la musica da USB', 'zh': '播放 USB 音乐'},
    {'cmd': 'Accendere YouTube Music', 'zh': '开启YouTube音乐'},
    {'cmd': 'Aprire la musica online', 'zh': '打开在线音乐'},
    {'cmd': 'Riproduci la canzone Moonlight', 'zh': '播放歌曲《月光》'},
    {'cmd': 'Riprodurre la musica Bluetooth', 'zh': '播放蓝牙音乐'},
    {'cmd': 'Riprodurre la musica', 'zh': '请播放音乐'},
    {'cmd': 'Riprodurre la radio AM', 'zh': '播放 AM 电台'},
    {'cmd': 'Accendere la radio DAB', 'zh': '打开DAB'},
    {'cmd': 'Riprodurre la radio FM', 'zh': '播放FM'},
    {'cmd': 'Aprire la radio', 'zh': '打开收音机'},
    {'cmd': 'Canzone precedente', 'zh': '上一首音乐'},
    {'cmd': 'Riprendi', 'zh': '继续播放'},
    {'cmd': 'Riprendere la musica', 'zh': '继续播放音乐'},
    {'cmd': 'Abbassare la luminosità dello schermo', 'zh': '降低屏幕亮度'},
    {'cmd': 'Impostare la luminosità dello schermo al massimo', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': 'Impostare la luminosità dello schermo al minimo', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'Alzare la luminosità dello schermo', 'zh': '提高屏幕亮度'},
    {'cmd': 'Che tempo fa', 'zh': '天气怎么样'},
    {'cmd': 'Che tempo farà domani a Varsavia', 'zh': '华沙明天的天气如何'},
    {'cmd': 'Che tempo fa a Torino', 'zh': '都灵的天气如何'},
    {'cmd': 'Che tempo farà questo fine settimana', 'zh': '这个周末天气怎么样'},
    {'cmd': 'Chiudere il finestrino', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'Aprire il finestrino', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'Accendere il modo automatico del climatizzatore', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Spegnere la circolazione automatica', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Accendere il ricircolo automatico', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Spegnere la presa aria esterna', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Accendere la presa aria esterna', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Spegnere il ricircolo abitacolo', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Accendere il ricircolo interno', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': "Spegnere l'aria condizionata del guidatore", 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': "Spegnere l'aria condizionata del passeggero", 'zh': '关闭乘客的空调'},
    {'cmd': "Accendere l'aria condizionata del guidatore", 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': "Accendere l'aria condizionata del passeggero", 'zh': '打开乘客的空调'},
    {'cmd': 'Abbassare la temperatura del guidatore', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Abbassare la temperatura del passeggero', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Impostare la temperatura del guidatore al massimo', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Impostare la temperatura del passeggero al massimo', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Impostare la temperatura del guidatore al minimo', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Impostare la temperatura del passeggero al minimo', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Impostare la temperatura del guidatore a 22 gradi', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'Impostare la temperatura del passeggero a 23 gradi', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': 'Alzare la temperatura del guidatore', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Alzare la temperatura del passeggero', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Imposta l’aria condizionata in modo piedi', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Imposta l’aria condizionata in modo viso e piedi', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Impostare la velocità della ventola del guidatore al massimo', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Impostare la velocità della ventola del passeggero al massimo', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Impostare la velocità della ventola del guidatore al minimo', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Impostare la velocità della ventola del passeggero al minimo', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Abbassare la velocità della ventola del guidatore', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Abbassare la velocità della ventola del passeggero', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Impostare la velocità della ventola del guidatore al livello 3', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': 'Impostare la velocità della ventola del passeggero al livello 4', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': 'Alzare la velocità della ventola del guidatore', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Alzare la velocità della ventola del passeggero', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Spegnere lo sbrinamento del lunotto', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Spegnere lo sbrinamento del parabrezza', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Accendere lo sbrinamento del lunotto', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Accendere lo sbrinamento del parabrezza', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Spegnere il modo raffreddamento', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Accendere il modo raffreddamento', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Spegnere la sincronizzazione del climatizzatore', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Accendere la sincronizzazione delle zone', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Chiudere il bagagliaio', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'Aprire il bagagliaio', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': "Spegnere l'illuminazione ambientale", 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': "Accendere l'illuminazione ambientale", 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'Alza il volume di due livelli', 'zh': '将音量增加两个级别'},
    {'cmd': 'Chiudere Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': 'Mettere in pausa il video da USB', 'zh': '暂停USB视频'},
    {'cmd': 'Aprire JOOX', 'zh': '打开JOOX'},
    {'cmd': 'Riprodurre JOOX', 'zh': '播放 JOOX'},
    {'cmd': 'Aprire Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': 'Riprodurre Spotify', 'zh': '播放Spotify音乐'},
    {'cmd': 'Aprire il video online', 'zh': '打开在线视频'},
    {'cmd': 'Riprodurre il video', 'zh': '播放视频'},
    {'cmd': 'Spegnere il riscaldamento del sedile', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Accendere il riscaldamento del sedile', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Spegnere la ventilazione del sedile', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Accendere la ventilazione del sedile', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Spegnere il riscaldamento del sedile posteriore sinistro', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Spegnere il riscaldamento del sedile posteriore destro', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Spegnere il riscaldamento del sedile del guidatore', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Spegnere il riscaldamento del sedile del passeggero', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Accendere il riscaldamento del sedile posteriore sinistro', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Accendere il riscaldamento del sedile posteriore destro', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Accendere il riscaldamento del sedile del guidatore', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Accendere il riscaldamento del sedile del passeggero', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Spegnere la ventilazione del sedile posteriore sinistro', 'zh': '关闭左后座椅通风'},
    {'cmd': 'Spegnere la ventilazione del sedile posteriore destro', 'zh': '关闭右后排座椅通风'},
    {'cmd': 'Spegnere la ventilazione del sedile del guidatore', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Spegnere la ventilazione del sedile del passeggero', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Accendere la ventilazione del sedile posteriore sinistro', 'zh': '打开左后排座椅通风'},
    {'cmd': 'Accendere la ventilazione del sedile posteriore destro', 'zh': '打开右后排座椅通风'},
    {'cmd': 'Accendere la ventilazione del sedile del guidatore', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Accendere la ventilazione del sedile del passeggero', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Spegnere il riscaldamento del volante', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'Accendere il riscaldamento del volante', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'Chiudere la tendina del tetto apribile', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'Aprire la tendina del tetto apribile', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'Apri il finestrino di un pelo', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Apri di un pelo i finestrini anteriori', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'Apri di un pelo i finestrini posteriori', 'zh': '把后排车窗开一条缝'},
    {'cmd': 'Apri di un pelo il finestrino del guidatore', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Apri di un pelo il finestrino del passeggero', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'Apri il finestrino a metà', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Apri a metà i finestrini anteriori', 'zh': '打开前排窗户到中间'},
    {'cmd': 'Apri a metà i finestrini posteriori', 'zh': '打开后排窗户到中间'},
    {'cmd': 'Apri a metà il finestrino del guidatore', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Apri a metà il finestrino del passeggero', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Accendere il modo push', 'zh': '开启推送模式'},
    {'cmd': 'Spegnere il modo traino', 'zh': '关闭拖曳模式'},
    {'cmd': 'Mostra la posizione attuale della macchina', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'Chiudere la mappa', 'zh': '关闭地图'},
    {'cmd': 'Esci dalla navigazione', 'zh': '退出导航'},
    {'cmd': 'Naviga verso casa mia', 'zh': '前往我的房源'},
    {'cmd': 'Portami in ufficio', 'zh': '引导我去办公室'},
    {'cmd': 'Naviga verso una stazione di ricarica rapida', 'zh': '导航至快速电池充电站'},
    {'cmd': 'Naviga verso il concessionario MG', 'zh': '前往MG经销商'},
    {'cmd': 'Come arrivo a un banco dei pegni', 'zh': '如何前往当铺'},
    {'cmd': 'Naviga verso l’ospedale più vicino', 'zh': '导航到附近的医院'},
    {'cmd': 'Mostra la mappa', 'zh': '显示地图'},
    {'cmd': 'Ripristina la mappa alle dimensioni predefinite', 'zh': '将地图恢复为默认大小'},
    {'cmd': 'Evita le strade a pedaggio', 'zh': '避开收费公路路线'},
    {'cmd': 'Un percorso economico', 'zh': '一条经济的路线'},
    {'cmd': 'Il percorso più veloce', 'zh': '最快捷的路线'},
    {'cmd': 'Passa al percorso più breve', 'zh': '更改为最近的路线'},
    {'cmd': 'Riduci la mappa', 'zh': '地图缩小'},
    {'cmd': 'Riduci al minimo', 'zh': '缩小以最小化'},
    {'cmd': 'Ingrandisci', 'zh': '放大'},
    {'cmd': 'Ingrandisci al massimo', 'zh': '放大以最大化'},
    {'cmd': 'Cerca una banca lungo il percorso', 'zh': '在途中查找银行'},
    {'cmd': 'Segna l’indirizzo di casa', 'zh': '住址'},
    {'cmd': 'Inizia il viaggio', 'zh': '开始'},
    {'cmd': 'Richiama l’ultimo numero', 'zh': '拨打最后一次回电'},
    {'cmd': 'Chiama un contatto', 'zh': '给联系人振铃'},
    {'cmd': 'Chiama il numero di cellulare di Alice Smith', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'Componi il 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'Richiama', 'zh': '再次致电'},
]

# 数字词(档位/数量解析备用)
NUM_WORDS = {'uno': 1, 'due': 2, 'tre': 3, 'quattro': 4, 'cinque': 5, 'sei': 6, 'sette': 7, 'otto': 8, 'nove': 9, 'dieci': 10, 'undici': 11, 'dodici': 12, 'tredici': 13, 'quattordici': 14, 'quindici': 15, 'sedici': 16, 'diciassette': 17, 'diciotto': 18, 'diciannove': 19, 'venti': 20, 'ventuno': 21, 'trenta': 30, 'trentuno': 31}

# ---------------- 软判定短语库(匹配【车机应答】) ----------------
# ⚠️ 初值/机翻推测, 未实车校准!
REFUSE_PHRASES = ['non ho capito', 'non capisco', 'non posso', 'impossibile', 'mi dispiace', 'non è supportato', 'non supportato', 'non disponibile', 'riprova', 'riprovi', 'non ho sentito', 'non sono sicuro di aver capito', 'ancora in sviluppo', 'fallo manualmente', 'non so']
REFUSE_WORDS = ['dispiace', 'scusa', 'scusi']

CONDITION_FAIL = ['nessuna fonte', 'nessun media', 'collega il bluetooth', 'connetti il telefono', 'nessun dispositivo connesso', 'non connesso', 'nessuna rete', 'rete non disponibile', 'non installato', 'nessun successivo']

SUCCESS_LAST = '^ok[,.]|ho .*?(?:acceso|spento|impostato|aperto|chiuso|attivato|disattivato|messo|alzato|abbassato|cambiato|salvato)|è (?:ora|adesso)|fatto|completato|eseguito'

BOUNDARY = 'già (?:acceso|spento|aperto|chiuso|al massimo|al minimo)|al massimo|al minimo|non posso di più'

GOODBYE = 'arrivederci|a presto|buona giornata|buona serata|alla prossima'

WAKE_ACK = 'come posso aiutarti|come posso aiutarla|ti ascolto|la ascolto|sì,? (come|che cosa)|come posso esserti utile'

MISROUTE = []

CANCEL_INTENT = 'annulla|lascia perdere|non voglio|cancella'

DIALOGUE_CANCELLED = 'dialogo (è stato )?annullato|annullato'

GREET_ONLY = '^(ciao|salve|buongiorno|buonasera|hey)[.!]?$'

GREET_GENERIC = '^(come posso (ti )?aiutare|ti ascolto|che cosa posso fare|sì,? come|al tuo servizio).*$'

GREET_INTENT = 'ciao|salve|buongiorno|buonasera'
