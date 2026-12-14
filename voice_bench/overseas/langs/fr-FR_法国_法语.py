# -*- coding: utf-8 -*-
"""法语(法国)语言包 —— 2026-10-28 新建(试点语言 1/2)。

车机侧前提(2026-10-28 普查): 车机 UI 资源含 fr-FR(在 smartercar res/ 17 种之内, 词条 2161),
语音助手 aiassistant 资源 20 种也含 fr-FR —— 故语音可用前提成立。
⚠️ 但"有资源≠语音真能用"(阿语反例), 首次实车须探活(切语言+念1条)确认。

唤醒词: 沿用英文 "Hello IM"(已验证阿语/西语/德语都只有英文唤醒词能唤醒车机)。
朗读 voice: 本机暂无 fr-FR SAPI voice, 须装 Windows 法语语言包(设置→语言→法语→语音)。
  装好后 VOICE_HINTS 子串应能命中(如 "Hortense"/"French"/"fr-FR")。
指令表: 与英文/德/阿/西完全一致的 74 条(同信号映射, 便于跨语言横向对比),
  cmd 列由 tmp_gen_74 的 T 表 fr 列翻译得到(2026-10-28)。
软判定正则: ⚠️ 全部为【初值/推测】, 按英文/德文包翻译填, 未实车校准!
  首次实车跑后必须按车机法语实际应答逐条修正 REFUSE/SUCCESS/BOUNDARY 等。
"""
CODE = "fr-FR"
NAME = "Français"
NAME_ZH = "法语(法国)"

WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"          # 唤醒词 Hello IM 是英文, 用 en voice 朗读

# PC SAPI 法语 voice 匹配串(装 Windows 法语语言包 + 重启后生效; 法语 voice 名通常含 Hortense/Julie/Paul)
VOICE_HINTS = (
    "Hortense", "Julie", "Paul",
    "French", "Français", "fr-FR", "France", "French (France)",
)

# ---------------- 指令表(74 条, 与 de/ar/es 同信号映射) ----------------
# ---------------- 指令表(192 条, 与 commands_fr-FR.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_fr-FR.json 同步) ----------------
COMMANDS = [
    {'cmd': 'Éteins la climatisation', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Allume la climatisation', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Baisse la température de la climatisation', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Diminuer la température du climatiseur de 2 degrés', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'Mets la température au maximum', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'régler ac sur le plus froid', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Régler la température CA à 21 degrés', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': 'Augmente la température de la climatisation', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Augmenter la température du climatiseur de 2 degrés', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': "Régler la direction du flux d'air sur la face", 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Diminuer la vitesse du ventilateur', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Mets le ventilateur au maximum', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Mets le ventilateur au minimum', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Augmenter la vitesse du ventilateur', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Désactive le dégivrage', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Activer le dégivrage', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Bonjour', 'zh': '早上好'},
    {'cmd': "Combien d'années MG a-t-elle été fondée", 'zh': 'MG成立多少年'},
    {'cmd': 'décliner', 'zh': '拒绝'},
    {'cmd': 'confirmer', 'zh': '确认'},
    {'cmd': 'Quitter', 'zh': '退出'},
    {'cmd': 'Tournez la page avec les conseils', 'zh': '打开包含建议的页面'},
    {'cmd': 'page d’accueil', 'zh': '主页'},
    {'cmd': 'Baisse le volume', 'zh': '降低音量'},
    {'cmd': 'Mets le volume au maximum', 'zh': '将音量调到最大'},
    {'cmd': 'Mets le son au minimum', 'zh': '将声音设置为最小值'},
    {'cmd': 'Coupe le son', 'zh': '静音'},
    {'cmd': 'Réactive le son', 'zh': '请取消静音'},
    {'cmd': 'Augmente le volume', 'zh': '增大声音'},
    {'cmd': 'Annuler de la liste des favoris', 'zh': '从收藏列表中移除'},
    {'cmd': 'supprimer cette chaîne des favoris', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'Effacer la chanson de mes favoris', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'Désactiver la musique Amazon', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'fermer la radio dab', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'Désactiver la musique sur YouTube', 'zh': '关闭YouTube音乐'},
    {'cmd': 'Désactiver la musique en ligne', 'zh': '关闭在线音乐'},
    {'cmd': 'fermer la station', 'zh': '关闭当前电台'},
    {'cmd': 'Désactiver la musique', 'zh': '关掉音乐'},
    {'cmd': 'enregistrer cette station comme favorite', 'zh': '将此电台保存为收藏'},
    {'cmd': 'ajouter la chanson en favoris', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'Bouclez tout', 'zh': '全部循环'},
    {'cmd': 'boucle cette chanson', 'zh': '循环播放这首歌曲'},
    {'cmd': 'Annuler la musique shuffle', 'zh': '取消随机播放'},
    {'cmd': 'mélanger', 'zh': '随机播放'},
    {'cmd': 'Canal suivant', 'zh': '下一个频道'},
    {'cmd': 'Chanson suivante', 'zh': '下一首'},
    {'cmd': 'mettre la radio en pause', 'zh': '暂停收音机'},
    {'cmd': 'Arrêtez de jouer de la musique', 'zh': '停止播放音乐'},
    {'cmd': 'jouer ma radio préférée', 'zh': '播放我收藏的电台'},
    {'cmd': 'Écouter ma musique préférée', 'zh': '播放我最喜欢的音乐'},
    {'cmd': 'Écouter les chansons de Michael Jackson', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'Activer la musique amazon', 'zh': '开启亚马逊音乐'},
    {'cmd': "Lire de la musique à partir d'une source USB", 'zh': '播放 USB 音乐'},
    {'cmd': 'Activer la musique YouTube', 'zh': '开启YouTube音乐'},
    {'cmd': 'La musique en ligne', 'zh': '打开在线音乐'},
    {'cmd': 'Jouer la chanson Moonlight', 'zh': '播放歌曲《月光》'},
    {'cmd': 'Musique Bluetooth', 'zh': '播放蓝牙音乐'},
    {'cmd': "Jouez de la musique s'il", 'zh': '请播放音乐'},
    {'cmd': 'Jouer AM', 'zh': '播放 AM 电台'},
    {'cmd': 'Activer le DAB', 'zh': '打开DAB'},
    {'cmd': 'Écouter FM', 'zh': '播放FM'},
    {'cmd': 'Joue AM', 'zh': '打开收音机'},
    {'cmd': 'Musique précédente', 'zh': '上一首音乐'},
    {'cmd': 'Reprends', 'zh': '继续播放'},
    {'cmd': 'Continuer à jouer de la musique', 'zh': '继续播放音乐'},
    {'cmd': 'Baisse la luminosité de l’écran', 'zh': '降低屏幕亮度'},
    {'cmd': "Régler la luminosité de l'écran au maximum", 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': "Réglez la luminosité de l'écran sur la plus sombre", 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'Augmente la luminosité de l’écran', 'zh': '提高屏幕亮度'},
    {'cmd': "J'ai très soif", 'zh': '天气怎么样'},
    {'cmd': 'Quel temps fera-t-il demain à Varsovie ?', 'zh': '华沙明天的天气如何'},
    {'cmd': 'Quel temps fait-il à Turin ?', 'zh': '都灵的天气如何'},
    {'cmd': 'quel temps fait-il ce week-end?', 'zh': '这个周末天气怎么样'},
    {'cmd': 'Ferme la fenêtre', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'Ouvre la fenêtre', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'Activer le mode CA automatique', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Désactive la circulation automatique', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': "Activer la recirculation automatique de l'air", 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': "Désactiver la circulation de l'air extérieur", 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': "Activer la circulation d'air externe", 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Désactiver la recirculation de la cabine', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': "Passer à la circulation d'air intérieur", 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Désactiver la climatisation du conducteur', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Désactiver la climatisation des passagers', 'zh': '关闭乘客的空调'},
    {'cmd': 'Activer la climatisation du conducteur', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Activer la climatisation des passagers', 'zh': '打开乘客的空调'},
    {'cmd': 'Baisser la température côté conducteur', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Diminuer la température côté passager', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Réglez la température du côté du conducteur sur max', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Réglez la température du côté passager sur max', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Réglez la température du côté du conducteur au minimum', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Réglez la température côté passager au minimum', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Réglez la température du côté du conducteur à 22 degrés', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'Réglez la température côté passager à 23 degrés', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': 'Augmenter la température du côté du conducteur', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Augmenter la température côté passager', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Régler la climatisation du conducteur en mode pied', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Réglez la climatisation des passenges en mode visage et pied', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Réglez la vitesse du ventilateur du conducteur au maximum', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Réglez la vitesse du ventilateur du passager au maximum', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Régler la vitesse du ventilateur du conducteur au minimum', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Régler la vitesse du ventilateur du passager au minimum', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Baisser la vitesse du ventilateur du conducteur', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Diminuer la vitesse du ventilateur du passager', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Régler la vitesse du ventilateur du conducteur au niveau trois', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': 'Réglez la vitesse du ventilateur du passager au niveau quatre', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': 'Augmenter la vitesse du ventilateur du conducteur', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Augmenter la vitesse du ventilateur du passager', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Désactiver le mode dégivrage de la lunette arrière', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Désactiver le mode dégivrage avant', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Activer le mode dégivrage de la lunette arrière', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Activez le mode de dégivrage du pare-brise avant', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Désactiver le mode de refroidissement CA', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Activer le mode de refroidissement CA', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Désactive la synchronisation de la climatisation', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Activer la synchronisation de la zone de température', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Fermer le coffre arrière', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'Ouvre le coffre', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': "Éteindre l'éclairage ambiant", 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': "Allumez l'éclairage ambiant", 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'Augmenter le volume de deux niveaux', 'zh': '将音量增加两个级别'},
    {'cmd': 'Fermer Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': 'Mettre en pause la vidéo USB', 'zh': '暂停USB视频'},
    {'cmd': 'Ouvre JOOX', 'zh': '打开JOOX'},
    {'cmd': 'Jouer à JOOX', 'zh': '播放 JOOX'},
    {'cmd': 'Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': 'MUSIQUE SPOTIFY', 'zh': '播放Spotify音乐'},
    {'cmd': 'Vidéo en ligne', 'zh': '打开在线视频'},
    {'cmd': 'Ouvre la vidéo en ligne', 'zh': '播放视频'},
    {'cmd': 'Éteigne le chauffage du siège', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Active le chauffage du siège', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Éteigne la ventilation du siège', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Allume la ventilation du siège', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Désactiver le chauffage du siège arrière gauche', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Désactiver le chauffage du siège arrière droit', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Désactiver le chauffage du siège conducteur', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Désactiver le chauffage du siège passager', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Allumez le chauffage du siège arrière gauche', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Activer le chauffage du siège arrière droit', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Activer le chauffage du siège du conducteur', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Activer le chauffage du siège passager', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Désactiver la ventilation du siège rea gauche', 'zh': '关闭左后座椅通风'},
    {'cmd': 'Désactiver la ventilation du siège arrière droit', 'zh': '关闭右后排座椅通风'},
    {'cmd': 'Désactiver la ventilation du siège conducteur', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Désactiver la ventilation du siège passager', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Activer la ventilation du siège arrière gauche', 'zh': '打开左后排座椅通风'},
    {'cmd': 'Activer la ventilation du siège arrière droit', 'zh': '打开右后排座椅通风'},
    {'cmd': 'Activer la ventilation du siège conducteur', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Activer la ventilation du siège passager', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Éteigne le chauffage du volant', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'Allume le chauffage du volant', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'Fermez le rideau du toit ouvrant', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'Ouvrez le rideau du toit ouvrant', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'Fermez la fenêtre pour juste une fissure', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Fermez les fenêtres de la rangée avant pour juste une fissure', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'Fermez les fenêtres de la rangée arrière à une seule fissure', 'zh': '把后排车窗开一条缝'},
    {'cmd': 'Ouvrez la fenêtre du conducteur à une seule fissure', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Ouvrez la fenêtre du passager à une seule fissure', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'Descendez la fenêtre vers le milieu', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Ouvrir les fenêtres de la première rangée au milieu', 'zh': '打开前排窗户到中间'},
    {'cmd': 'Ouvrir les fenêtres de la rangée arrière vers le milieu', 'zh': '打开后排窗户到中间'},
    {'cmd': 'Ouvrez la fenêtre du conducteur au milieu', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Ouvrez la fenêtre du passager au milieu', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Activer le mode Push', 'zh': '开启推送模式'},
    {'cmd': 'Désactiver le mode remorquage', 'zh': '关闭拖曳模式'},
    {'cmd': "Indiquez-nous l'emplacement actuel de la voiture", 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'fermer carte', 'zh': '关闭地图'},
    {'cmd': 'Quitter la navigation', 'zh': '退出导航'},
    {'cmd': 'Accéder à mon logement', 'zh': '前往我的房源'},
    {'cmd': 'me diriger vers le bureau', 'zh': '引导我去办公室'},
    {'cmd': 'Accédez aux stations de charge rapide de la batterie', 'zh': '导航至快速电池充电站'},
    {'cmd': 'Accédez au concessionnaire MG', 'zh': '前往MG经销商'},
    {'cmd': 'Comment se rendre à un prêteur sur gages', 'zh': '如何前往当铺'},
    {'cmd': "Accédez à l'hôpital à proximité", 'zh': '导航到附近的医院'},
    {'cmd': 'Afficher la carte', 'zh': '显示地图'},
    {'cmd': 'restaurer la carte à sa taille par défaut', 'zh': '将地图恢复为默认大小'},
    {'cmd': "éviter l'itinéraire de la voie de péage", 'zh': '避开收费公路路线'},
    {'cmd': 'un itinéraire économique', 'zh': '一条经济的路线'},
    {'cmd': "L'itinéraire le plus rapide possible", 'zh': '最快捷的路线'},
    {'cmd': "Passer à l'itinéraire le plus proche", 'zh': '更改为最近的路线'},
    {'cmd': 'Carte : zoom arrière', 'zh': '地图缩小'},
    {'cmd': 'Réduire pour minimiser', 'zh': '缩小以最小化'},
    {'cmd': 'Zoom avant', 'zh': '放大'},
    {'cmd': 'Effectuez un zoom avant pour maximiser', 'zh': '放大以最大化'},
    {'cmd': 'Trouvez une banque en chemin', 'zh': '在途中查找银行'},
    {'cmd': 'Adresse du domicile', 'zh': '住址'},
    {'cmd': 'Commencer la course', 'zh': '开始'},
    {'cmd': 'Composer le dernier rappel', 'zh': '拨打最后一次回电'},
    {'cmd': 'Donnez une bague à un contact', 'zh': '给联系人振铃'},
    {'cmd': "Appelez le numéro de téléphone portable d'Alice Smith", 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'Composez le 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'Appeler à nouveau', 'zh': '再次致电'},
]

# 法语数字词(档位/数量解析备用)
NUM_WORDS = {
    "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6,
    "sept": 7, "huit": 8, "neuf": 9, "dix": 10, "onze": 11, "douze": 12,
    "treize": 13, "quatorze": 14, "quinze": 15, "seize": 16,
    "dix-sept": 17, "dix-huit": 18, "dix-neuf": 19,
    "vingt": 20, "vingt-et-un": 21, "trente": 30, "trente et un": 31,
}

# ---------------- 软判定短语库(匹配【车机法语应答】) ----------------
# ⚠️ 全部为初值(按英文/德文包翻译推测), 未实车校准! 首次实车后必须按实际应答修正。
REFUSE_PHRASES = [
    "je ne comprends pas", "je n'ai pas compris", "pas compris", "ne peut pas",
    "impossible", "désolé", "je suis désolé", "je ne peux pas",
    "cela ne peut pas être fait", "encore en développement", "je travaille encore dessus",
    "veuillez réessayer", "réessayez", "je n'ai pas entendu", "pas entendu",
    "pas sûr d'avoir compris", "indisponible", "non supporté", "n'est pas supporté",
    "pas disponible", "ne fonctionne pas", "je ne sais pas",
    "ne peut pas être fait par la voix", "faites-le manuellement",
]
REFUSE_WORDS = ["désolé", "pardon", "navré"]

CONDITION_FAIL = [
    "aucune source", "pas de média", "aucun média", "pas de source",
    "connectez le bluetooth", "veuillez connecter", "connectez votre téléphone",
    "connectez-vous", "aucun appareil connecté", "pas connecté",
    "pas de réseau", "réseau indisponible", "pas installé",
    "n'est pas en cours d'exécution", "pas en cours d'exécution",
    "pas de suivant", "il n'y a pas de suivant",
]

# 成功话术(时序最后一句命中即认为动作成了)
# ⚠️ 初值: 法语 "J'ai allumé/éteint/réglé..." 或 "Ok, ..." 开头
SUCCESS_LAST = (r"^ok[,.]|"
                r"j'ai .*?(?:allumé|éteint|réglé|ouvert|fermé|activé|désactivé|"
                r"mis|augmenté|diminué|changé)|"
                r"est (?:maintenant|nous)|fait|terminé|effectué")

BOUNDARY = (r"déjà (?:allumé|éteint|ouvert|fermé|au maximum|au minimum)|"
            r"au maximum|au minimum|ne peut plus (?:plus|davantage)")

GOODBYE = (r"au revoir|à bientôt|bonne journée|bonne soirée|à la prochaine|"
           r"si vous avez besoin")

WAKE_ACK = (r"comment puis-je vous aider|que puis-je faire pour vous|"
            r"je vous écoute|oui,? (comment|que)|comment puis-je t'aider|"
            r"je t'écoute")

MISROUTE = [
    ("carte", r"carte|navigation|itinéraire|naviguer"),
]

CANCEL_INTENT = r"annuler|abandonner|oublie|laisse tomber|je ne veux pas"

DIALOGUE_CANCELLED = r"dialogue (a été )?annulé|annulé"

GREET_ONLY = r"^(bonjour|salut|coucou|bonsoir|hey)[.!]?$"

GREET_GENERIC = (r"^(comment puis-je (vous )?aider|je vous écoute|"
                 r"que puis-je faire|oui,? comment|à votre service).*$")

GREET_INTENT = r"bonjour|salut|bonsoir|coucou"
