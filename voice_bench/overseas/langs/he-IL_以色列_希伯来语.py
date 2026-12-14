# -*- coding: utf-8 -*-
"""希伯来语(以色列)语言包 —— 2026-10-28 批量生成(脚本 gen, 非手写)。

车机侧: aiassistant 资源含 he-IL(20 语种之一); 音色 neural_speaker 已映射。
指令表: 与 fr/de/ar/es 完全一致的 74 条(同信号映射), cmd 由机翻初填。
软判定正则: ⚠️ 全部为【初值/机翻推测】, 未实车校准!
  首次实车跑后必须按车机实际应答逐条修正 REFUSE/SUCCESS/BOUNDARY 等。
朗读 voice: he-IL-HilaNeural(在线神经语音, 主通道)。注意: 希伯来语为 RTL 文本, 车机 UI 若未适配 RTL 可能显示异常, 属车机侧问题。
"""
CODE = "he-IL"
NAME = "עברית"
NAME_ZH = "希伯来语(以色列)"

WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"          # 唤醒词 Hello IM 是英文, 用 en voice 朗读

# PC SAPI 回退 voice 匹配串(本机大概率未装, 神经语音为主通道时仅作提示)
VOICE_HINTS = ('Hila', 'Hebrew', 'he-IL', 'Israel')

# ---------------- 指令表(74 条, 与 de/ar/es/fr 同信号映射) ----------------
# ---------------- 指令表(192 条, 与 commands_he-IL.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_he-IL.json 同步) ----------------
COMMANDS = [
    {'cmd': 'כבה את המזגן', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'הדלק את המזגן', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'הנמך את טמפרטורת המזגן', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'הנמך את טמפרטורת המזגן ב-2 מעלות', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'הגדר את הטמפרטורה למקסימום', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'הגדר את המזגן למינימום', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'הגדר את טמפרטורת המזגן ל-21 מעלות', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': 'הגבר את טמפרטורת המזגן', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'הגבר את טמפרטורת המזגן ב-2 מעלות', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': 'כוון את זרימת האוויר לפנים', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'הנמך את מהירות המאוורר', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'הגדר את מהירות המאוורר למקסימום', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'הגדר את מהירות המאוורר למינימום', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'הגבר את מהירות המאוורר', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'כבה את הפשרת השמשות', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'הדלק את הפשרת השמשות', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'בוקר טוב', 'zh': '早上好'},
    {'cmd': 'כמה שנים קיימת MG', 'zh': 'MG成立多少年'},
    {'cmd': 'דחה', 'zh': '拒绝'},
    {'cmd': 'אשר', 'zh': '确认'},
    {'cmd': 'צא', 'zh': '退出'},
    {'cmd': 'פתח את הדף עם הטיפים', 'zh': '打开包含建议的页面'},
    {'cmd': 'דף הבית', 'zh': '主页'},
    {'cmd': 'הנמך את עוצמת הקול', 'zh': '降低音量'},
    {'cmd': 'הגדר את עוצמת הקול למקסימום', 'zh': '将音量调到最大'},
    {'cmd': 'הגדר את עוצמת הקול למינימום', 'zh': '将声音设置为最小值'},
    {'cmd': 'השתק', 'zh': '静音'},
    {'cmd': 'בטל השתקה', 'zh': '请取消静音'},
    {'cmd': 'הגבר את עוצמת הקול', 'zh': '增大声音'},
    {'cmd': 'הסר מרשימת המועדפים', 'zh': '从收藏列表中移除'},
    {'cmd': 'מחק את התחנה הזו מהמועדפים', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'מחק את השיר מהמועדפים שלי', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'כבה את Amazon Music', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'סגור את רדיו DAB', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'כבה את YouTube Music', 'zh': '关闭YouTube音乐'},
    {'cmd': 'כבה את מוזיקה מקוונת', 'zh': '关闭在线音乐'},
    {'cmd': 'סגור את התחנה', 'zh': '关闭当前电台'},
    {'cmd': 'כבה את המוזיקה', 'zh': '关掉音乐'},
    {'cmd': 'שמור את התחנה הזו כמועדפת', 'zh': '将此电台保存为收藏'},
    {'cmd': 'הוסף את השיר למועדפים', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'נגן הכל בחזרה', 'zh': '全部循环'},
    {'cmd': 'חזור על השיר הזה', 'zh': '循环播放这首歌曲'},
    {'cmd': 'בטל נגינה אקראית', 'zh': '取消随机播放'},
    {'cmd': 'נגינה אקראית', 'zh': '随机播放'},
    {'cmd': 'התחנה הבאה', 'zh': '下一个频道'},
    {'cmd': 'השיר הבא', 'zh': '下一首'},
    {'cmd': 'השהה את הרדיו', 'zh': '暂停收音机'},
    {'cmd': 'עצור את המוזיקה', 'zh': '停止播放音乐'},
    {'cmd': 'נגן את תחנת הרדיו המועדפת עליי', 'zh': '播放我收藏的电台'},
    {'cmd': 'נגן את המוזיקה האהובה עליי', 'zh': '播放我最喜欢的音乐'},
    {'cmd': "נגן שירים של מייקל ג'קסון", 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'הדלק את Amazon Music', 'zh': '开启亚马逊音乐'},
    {'cmd': 'נגן מוזיקה מ-USB', 'zh': '播放 USB 音乐'},
    {'cmd': 'הדלק את YouTube Music', 'zh': '开启YouTube音乐'},
    {'cmd': 'פתח את מוזיקה מקוונת', 'zh': '打开在线音乐'},
    {'cmd': 'נגן את השיר Moonlight', 'zh': '播放歌曲《月光》'},
    {'cmd': 'נגן מוזיקה מבלוטות', 'zh': '播放蓝牙音乐'},
    {'cmd': 'נגן המוזיקה', 'zh': '请播放音乐'},
    {'cmd': 'נגן רדיו AM', 'zh': '播放 AM 电台'},
    {'cmd': 'הדלק את רדיו DAB', 'zh': '打开DAB'},
    {'cmd': 'נגן רדיו FM', 'zh': '播放FM'},
    {'cmd': 'פתח את הרדיו', 'zh': '打开收音机'},
    {'cmd': 'השיר הקודם', 'zh': '上一首音乐'},
    {'cmd': 'המשך', 'zh': '继续播放'},
    {'cmd': 'המשך את המוזיקה', 'zh': '继续播放音乐'},
    {'cmd': 'הנמך את בהירות המסך', 'zh': '降低屏幕亮度'},
    {'cmd': 'הגדר את בהירות המסך למקסימום', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': 'הגדר את בהירות המסך למינימום', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'הגבר את בהירות המסך', 'zh': '提高屏幕亮度'},
    {'cmd': 'מה מזג האוויר', 'zh': '天气怎么样'},
    {'cmd': 'מה יהיה מזג האוויר מחר בוורשה', 'zh': '华沙明天的天气如何'},
    {'cmd': 'מה מזג האוויר בטורינו', 'zh': '都灵的天气如何'},
    {'cmd': 'מה יהיה מזג האוויר בסוף השבוע', 'zh': '这个周末天气怎么样'},
    {'cmd': 'סגור את החלון', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'פתח את החלון', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'הדלק את מצב אוטומטי של המזגן', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'כבה את זרימת אוויר אוטומטית', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'הדלק את מיחזור אוויר אוטומטי', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'כבה את כניסת אוויר חיצוני', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'הדלק את כניסת אוויר חיצוני', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'כבה את מיחזור אוויר בתא הנוסעים', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'הדלק את מיחזור אוויר פנימי', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'כבה את המזגן בצד הנהג', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'כבה את המזגן בצד הנוסע', 'zh': '关闭乘客的空调'},
    {'cmd': 'הדלק את המזגן בצד הנהג', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'הדלק את המזגן בצד הנוסע', 'zh': '打开乘客的空调'},
    {'cmd': 'הנמך את הטמפרטורה בצד הנהג', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'הנמך את הטמפרטורה בצד הנוסע', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'הגדר את הטמפרטורה בצד הנהג למקסימום', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'הגדר את הטמפרטורה בצד הנוסע למקסימום', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'הגדר את הטמפרטורה בצד הנהג למינימום', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'הגדר את הטמפרטורה בצד הנוסע למינימום', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'הגדר את הטמפרטורה בצד הנהג ל-22 מעלות', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'הגדר את הטמפרטורה בצד הנוסע ל-23 מעלות', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': 'הגבר את הטמפרטורה בצד הנהג', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'הגבר את הטמפרטורה בצד הנוסע', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'כוון את המזגן לרגליים', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'כוון את המזגן לפנים ולרגליים', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'הגדר את מהירות המאוורר בצד הנהג למקסימום', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'הגדר את מהירות המאוורר בצד הנוסע למקסימום', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'הגדר את מהירות המאוורר בצד הנהג למינימום', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'הגדר את מהירות המאוורר בצד הנוסע למינימום', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'הנמך את מהירות המאוורר בצד הנהג', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'הנמך את מהירות המאוורר בצד הנוסע', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'הגדר את מהירות המאוורר בצד הנהג לרמה 3', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': 'הגדר את מהירות המאוורר בצד הנוסע לרמה 4', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': 'הגבר את מהירות המאוורר בצד הנהג', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'הגבר את מהירות המאוורר בצד הנוסע', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'כבה את הפשרת החלון האחורי', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'כבה את הפשרת השמשה הקדמית', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'הדלק את הפשרת החלון האחורי', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'הדלק את הפשרת השמשה הקדמית', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'כבה את מצב קירור', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'הדלק את מצב קירור', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'כבה את סנכרון המזגן', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'הדלק את סנכרון אזורי הטמפרטורה', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'סגור את תא המטען', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'פתח את תא המטען', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': 'כבה את תאורת האווירה', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': 'הדלק את תאורת האווירה', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'הגבר את עוצמת הקול בשתי רמות', 'zh': '将音量增加两个级别'},
    {'cmd': 'סגור את Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': 'השהה את וידאו מ-USB', 'zh': '暂停USB视频'},
    {'cmd': 'פתח את JOOX', 'zh': '打开JOOX'},
    {'cmd': 'נגן JOOX', 'zh': '播放 JOOX'},
    {'cmd': 'פתח את Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': 'נגן Spotify', 'zh': '播放Spotify音乐'},
    {'cmd': 'פתח את וידאו מקוון', 'zh': '打开在线视频'},
    {'cmd': 'נגן הווידאו', 'zh': '播放视频'},
    {'cmd': 'כבה את חימום המושב', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'הדלק את חימום המושב', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'כבה את אוורור המושב', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'הדלק את אוורור המושב', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'כבה את חימום המושב מאחור משמאל', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'כבה את חימום המושב מאחור מימין', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'כבה את חימום המושב בצד הנהג', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'כבה את חימום המושב בצד הנוסע', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'הדלק את חימום המושב מאחור משמאל', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'הדלק את חימום המושב מאחור מימין', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'הדלק את חימום המושב בצד הנהג', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'הדלק את חימום המושב בצד הנוסע', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'כבה את אוורור המושב מאחור משמאל', 'zh': '关闭左后座椅通风'},
    {'cmd': 'כבה את אוורור המושב מאחור מימין', 'zh': '关闭右后排座椅通风'},
    {'cmd': 'כבה את אוורור המושב בצד הנהג', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'כבה את אוורור המושב בצד הנוסע', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'הדלק את אוורור המושב מאחור משמאל', 'zh': '打开左后排座椅通风'},
    {'cmd': 'הדלק את אוורור המושב מאחור מימין', 'zh': '打开右后排座椅通风'},
    {'cmd': 'הדלק את אוורור המושב בצד הנהג', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'הדלק את אוורור המושב בצד הנוסע', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'כבה את חימום ההגה', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'הדלק את חימום ההגה', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'סגור את וילון גג השמש', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'פתח את וילון גג השמש', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'פתח את החלון מעט', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'פתח מעט את החלונות הקדמיים', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'פתח מעט את החלונות האחוריים', 'zh': '把后排车窗开一条缝'},
    {'cmd': 'פתח מעט את חלון הנהג', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'פתח מעט את חלון הנוסע', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'פתח את החלון עד החצי', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'פתח את החלונות הקדמיים עד החצי', 'zh': '打开前排窗户到中间'},
    {'cmd': 'פתח את החלונות האחוריים עד החצי', 'zh': '打开后排窗户到中间'},
    {'cmd': 'פתח את חלון הנהג עד החצי', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'פתח את חלון הנוסע עד החצי', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'הדלק את מצב push', 'zh': '开启推送模式'},
    {'cmd': 'כבה את מצב גרירה', 'zh': '关闭拖曳模式'},
    {'cmd': 'הראה את המיקום הנוכחי של הרכב', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'סגור את המפה', 'zh': '关闭地图'},
    {'cmd': 'צא מהניווט', 'zh': '退出导航'},
    {'cmd': 'נווט לבית שלי', 'zh': '前往我的房源'},
    {'cmd': 'נווט למשרד', 'zh': '引导我去办公室'},
    {'cmd': 'נווט לעמדת טעינה מהירה', 'zh': '导航至快速电池充电站'},
    {'cmd': 'נווט לסוכנות MG', 'zh': '前往MG经销商'},
    {'cmd': 'איך מגיעים לחנות משכון', 'zh': '如何前往当铺'},
    {'cmd': 'נווט לבית החולים הקרוב', 'zh': '导航到附近的医院'},
    {'cmd': 'הראה את המפה', 'zh': '显示地图'},
    {'cmd': 'החזר את המפה לגודל הרגיל', 'zh': '将地图恢复为默认大小'},
    {'cmd': 'הימנע מכבישי אגרה', 'zh': '避开收费公路路线'},
    {'cmd': 'מסלול חסכוני', 'zh': '一条经济的路线'},
    {'cmd': 'המסלול המהיר ביותר', 'zh': '最快捷的路线'},
    {'cmd': 'עבור למסלול הקצר ביותר', 'zh': '更改为最近的路线'},
    {'cmd': 'הקטן את המפה', 'zh': '地图缩小'},
    {'cmd': 'הקטן למינימום', 'zh': '缩小以最小化'},
    {'cmd': 'הגדל', 'zh': '放大'},
    {'cmd': 'הגדל למקסימום', 'zh': '放大以最大化'},
    {'cmd': 'מצא בנק בדרך', 'zh': '在途中查找银行'},
    {'cmd': 'סמן את כתובת הבית', 'zh': '住址'},
    {'cmd': 'התחל את הנסיעה', 'zh': '开始'},
    {'cmd': 'התקשר חזרה לשיחה האחרונה', 'zh': '拨打最后一次回电'},
    {'cmd': 'התקשר לאיש קשר', 'zh': '给联系人振铃'},
    {'cmd': 'התקשר למספר הנייד של Alice Smith', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'חייג 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'התקשר שוב', 'zh': '再次致电'},
]

# 数字词(档位/数量解析备用)
NUM_WORDS = {'אחד': 1, 'אחת': 1, 'שתיים': 2, 'שניים': 2, 'שלוש': 3, 'ארבע': 4, 'חמש': 5, 'שש': 6, 'שבע': 7, 'שמונה': 8, 'תשע': 9, 'עשר': 10, 'עשרה': 10, 'אחת עשרה': 11, 'שתים עשרה': 12, 'שלוש עשרה': 13, 'ארבע עשרה': 14, 'חמש עשרה': 15, 'שש עשרה': 16, 'שבע עשרה': 17, 'שמונה עשרה': 18, 'תשע עשרה': 19, 'עשרים': 20, 'עשרים ואחת': 21, 'שלושים': 30, 'שלושים ואחת': 31}

# ---------------- 软判定短语库(匹配【车机应答】) ----------------
# ⚠️ 初值/机翻推测, 未实车校准!
REFUSE_PHRASES = ['לא הבנתי', 'אני לא מבין', 'לא שמעתי', 'אני לא יכול', 'בלתי אפשרי', 'סליחה', 'צר לי', 'לא נתמך', 'לא זמין', 'נסה שוב', 'חזור שוב', 'עדיין בפיתוח', 'עשה זאת ידנית', 'לא יודע']
REFUSE_WORDS = ['סליחה', 'צר לי']

CONDITION_FAIL = ['אין מקור', 'אין מדיה', "חבר את הבלוטות'", 'חבר את הטלפון', 'אין מכשיר מחובר', 'לא מחובר', 'אין רשת', 'הרשת לא זמינה', 'לא מותקן', 'אין הבא']

SUCCESS_LAST = '^בסדר|^טוב[,.]|(?:הדלקתי|כיביתי|הגדרתי|פתחתי|סגרתי|הפעלתי|ביטלתי|הגברתי|הנמכתי|שיניתי|שמרתי)|עכשיו|הושלם|בוצע'

BOUNDARY = 'כבר (?:דלוק|כבוי|פתוח|סגור)|במקסימום|במינימום|מקסימום|מינימום|לא יכול יותר'

GOODBYE = 'להתראות|ביי|יום טוב|ערב טוב|נתראה'

WAKE_ACK = 'איך אני יכול לעזור|במה אוכל לסייע|אני מקשיב|כן,? (איך|מה)|בשירותך'

MISROUTE = []

CANCEL_INTENT = 'בטל|שכח מזה|לא רוצה|תן לזה'

DIALOGUE_CANCELLED = 'השיחה (בוטלה)|בוטל'

GREET_ONLY = '^(שלום|היי|בוקר טוב|ערב טוב|הי)[.!]?$'

GREET_GENERIC = '^(איך אני יכול לעזור|אני מקשיב|במה אוכל לסייע|כן,? איך|בשירותך).*$'

GREET_INTENT = 'שלום|היי|בוקר טוב|ערב טוב'
