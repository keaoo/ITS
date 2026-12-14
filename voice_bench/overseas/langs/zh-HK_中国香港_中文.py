# -*- coding: utf-8 -*-
"""中文(中国香港)语言包 —— 2026-10-28 新建(试点语言 2/2)。

车机侧前提(2026-10-28 普查): 车机 UI 资源含 zh-HK(17 种之内, 词条 2168),
语音助手 aiassistant 资源 20 种也含 zh-HK —— 语音可用前提成立。
⚠️ 但"有资源≠语音真能用"(阿语反例), 首次实车须探活(切语言+念1条)确认。

⚠️ 朗读方案(重要): 本机【没有】zh-HK/粤语 SAPI voice, 只有 zh-CN 普通话 voice
(Microsoft Huihui/Kangkang/Yaoyao)。故本模块 cmd 用【普通话(繁中书写)】,
VOICE_HINTS 指向本机 zh-CN voice —— 无需装语音包, 立刻能跑。
  风险: 若实车探活发现车机 zh-HK 只认粤语(不认普通话), 则需:
    ① 把下方 cmd 全部改粤语; ② 装 Windows 粤语/zh-HK 语音包(约 +45MB); ③ 改 VOICE_HINTS。
  探活时务必验证"普通话指令能否唤醒并正确执行 zh-HK 车机"。
唤醒词: 沿用英文 "Hello IM"。

指令表: 与英文/德/阿/西/法完全一致的 74 条(同信号映射), cmd 用普通话繁中。
软判定正则: ⚠️ 全部为【初值/推测】, 简繁混合(车机 zh-HK 回复可能是繁中/粤语书面/简中),
  未实车校准! 首次实车跑后必须按车机实际应答逐条修正。
"""
CODE = "zh-HK"
NAME = "中文(香港)"
NAME_ZH = "中文(中国香港)"

WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"          # 唤醒词 Hello IM 是英文, 用 en voice 朗读

# PC SAPI voice: 本机有 zh-CN 普通话 voice, 直接复用(免装语音包)
VOICE_HINTS = (
    "Microsoft Huihui", "Microsoft Kangkang", "Microsoft Yaoyao",
    "Chinese", "zh-CN", "中文", "普通话", "Mandarin",
    "Huihui", "Kangkang", "Yaoyao",
)

# ---------------- 指令表(74 条, 与 de/ar/es/fr 同信号映射) ----------------
# ---------------- 指令表(192 条, 与 commands_zh-HK.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_zh-HK.json 同步) ----------------
COMMANDS = [
    {'cmd': '關閉冷氣', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '開啓冷氣', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '降低冷氣溫度', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': '將冷氣溫度降低2度', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': '將溫度調至最高', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': '將冷氣調至最冷', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': '將冷氣溫度調節到21度', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': '提高冷氣溫度', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': '將冷氣溫度提高2度', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': '將冷氣風向設為吹臉', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '降低風量', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': '將風量設定為最大化', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': '請把風量調到最低', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': '提高風量', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': '關閉除霜', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '開啓除霜功能', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '早上好', 'zh': '早上好'},
    {'cmd': 'MG成立多少年', 'zh': 'MG成立多少年'},
    {'cmd': '拒絕', 'zh': '拒绝'},
    {'cmd': '確認', 'zh': '确认'},
    {'cmd': '退出', 'zh': '退出'},
    {'cmd': '打開包含建議的頁面', 'zh': '打开包含建议的页面'},
    {'cmd': '主頁', 'zh': '主页'},
    {'cmd': '降低音量', 'zh': '降低音量'},
    {'cmd': '將音量調到最大', 'zh': '将音量调到最大'},
    {'cmd': '將聲音設定為最小值', 'zh': '将声音设置为最小值'},
    {'cmd': '靜音', 'zh': '静音'},
    {'cmd': '請取消靜音', 'zh': '请取消静音'},
    {'cmd': '增大聲音', 'zh': '增大声音'},
    {'cmd': '從收藏列表中移除', 'zh': '从收藏列表中移除'},
    {'cmd': '從收藏夾中刪除此頻道', 'zh': '从收藏夹中删除此频道'},
    {'cmd': '從我的收藏中刪除歌曲', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': '關閉亞馬遜音樂', 'zh': '关闭亚马逊音乐'},
    {'cmd': '關閉 DAB 收音機', 'zh': '关闭 DAB 收音机'},
    {'cmd': '關閉YouTube音樂', 'zh': '关闭YouTube音乐'},
    {'cmd': '關閉線上音樂', 'zh': '关闭在线音乐'},
    {'cmd': '關閉當前電臺', 'zh': '关闭当前电台'},
    {'cmd': '關掉音樂', 'zh': '关掉音乐'},
    {'cmd': '將此電臺保存為收藏', 'zh': '将此电台保存为收藏'},
    {'cmd': '將歌曲添加為收藏夾', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': '全部循環', 'zh': '全部循环'},
    {'cmd': '循環播放這首歌曲', 'zh': '循环播放这首歌曲'},
    {'cmd': '取消隨機播放', 'zh': '取消随机播放'},
    {'cmd': '隨機播放', 'zh': '随机播放'},
    {'cmd': '下一個頻道', 'zh': '下一个频道'},
    {'cmd': '下一首', 'zh': '下一首'},
    {'cmd': '暫停收音機', 'zh': '暂停收音机'},
    {'cmd': '停止播放音樂', 'zh': '停止播放音乐'},
    {'cmd': '播放我收藏的電臺', 'zh': '播放我收藏的电台'},
    {'cmd': '播放我最喜歡的音樂', 'zh': '播放我最喜欢的音乐'},
    {'cmd': '播放邁克爾·傑克遜的歌曲', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': '開啓亞馬遜音樂', 'zh': '开启亚马逊音乐'},
    {'cmd': '播放 USB 音樂', 'zh': '播放 USB 音乐'},
    {'cmd': '開啓YouTube音樂', 'zh': '开启YouTube音乐'},
    {'cmd': '打開線上音樂', 'zh': '打开在线音乐'},
    {'cmd': '播放歌曲《月光》', 'zh': '播放歌曲《月光》'},
    {'cmd': '播放藍牙音樂', 'zh': '播放蓝牙音乐'},
    {'cmd': '請播放音樂', 'zh': '请播放音乐'},
    {'cmd': '播放 AM 電臺', 'zh': '播放 AM 电台'},
    {'cmd': '打開DAB', 'zh': '打开DAB'},
    {'cmd': '播放FM', 'zh': '播放FM'},
    {'cmd': '打開收音機', 'zh': '打开收音机'},
    {'cmd': '上一首音樂', 'zh': '上一首音乐'},
    {'cmd': '繼續播放', 'zh': '继续播放'},
    {'cmd': '繼續播放音樂', 'zh': '继续播放音乐'},
    {'cmd': '降低螢幕亮度', 'zh': '降低屏幕亮度'},
    {'cmd': '將螢幕亮度設定為最大值', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': '將螢幕亮度設定為最暗', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': '提高螢幕亮度', 'zh': '提高屏幕亮度'},
    {'cmd': '天氣怎麼樣', 'zh': '天气怎么样'},
    {'cmd': '華沙明天的天氣如何', 'zh': '华沙明天的天气如何'},
    {'cmd': '都靈的天氣如何', 'zh': '都灵的天气如何'},
    {'cmd': '這個周末天氣怎麼樣', 'zh': '这个周末天气怎么样'},
    {'cmd': '關閉車窗', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': '打開車窗', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': '開啓冷氣自動模式', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '關閉自動循環', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': '開啓自動內循環', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': '關閉外循環', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': '開啓外循環', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '關閉車內空氣內循環', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': '切換到內循環', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '關閉司機的冷氣', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '關閉乘客的冷氣', 'zh': '关闭乘客的空调'},
    {'cmd': '開啓司機的冷氣', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '打開乘客的冷氣', 'zh': '打开乘客的空调'},
    {'cmd': '降低駕駛員側的溫度', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': '降低乘客側的溫度', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': '將駕駛員側的溫度設定為最高', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': '將乘客側溫度設定為最高', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': '將駕駛員側的溫度設定為最低', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': '將乘客側溫度設定為最低', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': '將駕駛員側溫度設定為22度', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': '將乘客側溫度設定為23度', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': '增加駕駛員側的溫度', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': '提高乘客側溫度', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': '將駕駛員的冷氣設定為腳踏模式', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': '將副駕冷氣設為吹臉吹腳模式', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '將駕駛員的風量設定為最大值', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': '將乘客的風量設定為最大值', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': '將司機的風量設定為最低', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': '將乘客的風量調至最低', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': '降低駕駛員的風量', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': '降低乘客的風量', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': '將駕駛員的風量設定為三級', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': '將乘客的風量設定為四級', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': '提高駕駛員的風量', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': '增加乘客的風量', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': '關閉後窗除霜模式', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '關閉前除霜模式', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '開啓後窗除霜模式', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '打開前風擋除霜模式', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '關閉冷氣製冷模式', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '開啓冷氣製冷模式', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '關閉冷氣同步', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '開啓溫區同步', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '合上車尾箱', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': '打開車尾箱', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': '關閉環境照明', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': '打開環境照明', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': '將音量增加兩個級別', 'zh': '将音量增加两个级别'},
    {'cmd': '關閉 Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': '暫停USB影片', 'zh': '暂停USB视频'},
    {'cmd': '打開JOOX', 'zh': '打开JOOX'},
    {'cmd': '播放 JOOX', 'zh': '播放 JOOX'},
    {'cmd': '打開 Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': '播放Spotify音樂', 'zh': '播放Spotify音乐'},
    {'cmd': '打開線上影片', 'zh': '打开在线视频'},
    {'cmd': '播放影片', 'zh': '播放视频'},
    {'cmd': '關閉座椅加熱', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '開啓座椅加熱', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '關閉座椅通風', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '開啓座椅通風', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '關閉左後排座椅加熱', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '關閉右後排座椅加熱', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '關閉主駕座椅加熱', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '關閉副駕座椅加熱', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '打開左後排座椅加熱', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '打開右後排座椅加熱', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '開啓主駕座椅加熱功能', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '激活副駕座椅加熱', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '關閉左後座椅通風', 'zh': '关闭左后座椅通风'},
    {'cmd': '關閉右後排座椅通風', 'zh': '关闭右后排座椅通风'},
    {'cmd': '關閉主駕座椅通風', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '關閉副駕座椅通風', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '打開左後排座椅通風', 'zh': '打开左后排座椅通风'},
    {'cmd': '打開右後排座椅通風', 'zh': '打开右后排座椅通风'},
    {'cmd': '開啓主駕座椅通風系統', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '開啓副駕座椅通風', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '關閉方向盤加熱', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': '打開方向盤加熱', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': '合上天窗窗簾', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': '打開天窗窗簾', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': '把車窗開一條縫', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': '把前排車窗開一條縫', 'zh': '把前排车窗开一条缝'},
    {'cmd': '把後排車窗開一條縫', 'zh': '把后排车窗开一条缝'},
    {'cmd': '把主駕車窗開一條縫', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': '把副駕車窗開一條縫', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': '把車窗降一半', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': '打開前排窗戶到中間', 'zh': '打开前排窗户到中间'},
    {'cmd': '打開後排窗戶到中間', 'zh': '打开后排窗户到中间'},
    {'cmd': '把主駕車窗開到一半', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': '把副駕車窗開到一半', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': '開啓推送模式', 'zh': '开启推送模式'},
    {'cmd': '關閉拖曳模式', 'zh': '关闭拖曳模式'},
    {'cmd': '告訴我們車輛的當前位置', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': '關閉地圖', 'zh': '关闭地图'},
    {'cmd': '退出導航', 'zh': '退出导航'},
    {'cmd': '前往我的房源', 'zh': '前往我的房源'},
    {'cmd': '引導我去辦公室', 'zh': '引导我去办公室'},
    {'cmd': '導航至快速電池充電站', 'zh': '导航至快速电池充电站'},
    {'cmd': '前往MG經銷商', 'zh': '前往MG经销商'},
    {'cmd': '如何前往當鋪', 'zh': '如何前往当铺'},
    {'cmd': '導航到附近的醫院', 'zh': '导航到附近的医院'},
    {'cmd': '顯示地圖', 'zh': '显示地图'},
    {'cmd': '將地圖恢復為默認大小', 'zh': '将地图恢复为默认大小'},
    {'cmd': '避開收費公路路線', 'zh': '避开收费公路路线'},
    {'cmd': '一條經濟的路線', 'zh': '一条经济的路线'},
    {'cmd': '最快捷的路線', 'zh': '最快捷的路线'},
    {'cmd': '更改為最近的路線', 'zh': '更改为最近的路线'},
    {'cmd': '地圖縮小', 'zh': '地图缩小'},
    {'cmd': '縮小以最小化', 'zh': '缩小以最小化'},
    {'cmd': '放大', 'zh': '放大'},
    {'cmd': '放大以最大化', 'zh': '放大以最大化'},
    {'cmd': '在途中搜尋銀行', 'zh': '在途中查找银行'},
    {'cmd': '住址', 'zh': '住址'},
    {'cmd': '開始', 'zh': '开始'},
    {'cmd': '撥打最後一次回電', 'zh': '拨打最后一次回电'},
    {'cmd': '給聯繫人振鈴', 'zh': '给联系人振铃'},
    {'cmd': '撥打愛麗絲·史密斯的手機號', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': '撥打03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': '再次致電', 'zh': '再次致电'},
]

# 中文数字词(档位/数量解析备用)
NUM_WORDS = {
    "一": 1, "二": 2, "兩": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6,
    "七": 7, "八": 8, "九": 9, "十": 10, "十一": 11, "十二": 12,
}

# ---------------- 软判定短语库(匹配【车机 zh-HK 应答】) ----------------
# ⚠️ 全部为初值(简繁混合, 车机 zh-HK 回复可能是繁中/粤语书面/简中), 未实车校准!
# 首次实车后必须按实际应答修正 REFUSE/SUCCESS/BOUNDARY 等。
REFUSE_PHRASES = [
    "不支持", "唔支援", "無法", "无法", "不能", "唔可以",
    "沒聽懂", "没听懂", "聽唔明", "听唔明", "聽唔到", "听唔到",
    "抱歉", "唔好意思", "對唔住", "對不起",
    "沒找到", "没找到", "找不到", "不可以",
    "沒有辦法", "没有办法", "暫不支持", "暂不支持",
    "仲喺開發緊", "还在开发中", "請重試", "请重试",
    "唔肯定聽唔聽得明", "唔明你講咩",
]
REFUSE_WORDS = ["唔好意思", "對唔住", "抱歉", "sorry"]

CONDITION_FAIL = [
    "沒有媒體源", "没有媒体源", "無媒體", "无媒体",
    "請先連接藍牙", "请先连接蓝牙", "請連接", "请连接",
    "登入", "登录", "冇設備連接", "没有连接设备",
    "網絡不可用", "网络不可用", "未安裝", "未安装", "冇安裝",
    "沒有下一個", "没有下一个", "冇下一個",
    "唔可以咁做", "不能这样做",
]

# 成功话术(时序最后一句命中即认为动作成了)
# ⚠️ 初值: 覆盖繁中/粤语书面/简中常见成功句式
SUCCESS_LAST = (r"已(經)?(開啟|開|關閉|關|打開|熄|幫你開|幫你關)|"
                r"已設(定)?(到)?(最小|最大)|"
                r"成功|搞掂|完成|為您(開啟|關閉)|幫你(開|關)|已經(開|關)")

BOUNDARY = (r"已經(係|是)?(開|關|開啟|關閉)|"
            r"已經(到|喺)?(最大|最小)|"
            r"唔可以(再|更加)|不能(再|更)|已經喺")

GOODBYE = (r"再見|拜拜|慢慢走|有咩再搵我|多謝|多谢")

WAKE_ACK = (r"有咩可以幫你|我可以點幫你|我聽緊|請講|咩事|有咩吩咐|"
            r"有什麼可以幫你|有什麼吩咐")

MISROUTE = [
    ("地圖", r"地圖|導航|路線|nav"),
]

CANCEL_INTENT = r"取消|唔要|算啦|唔理|唔使|唔使啦"

DIALOGUE_CANCELLED = r"對話(已)?取消|取消咗|對話取消"

GREET_ONLY = r"^(你好|嗨|哈囉|早晨|晚上好|你好呀)[.!]?$"

GREET_GENERIC = (r"^(有咩可以幫你|我聽緊|請講|咩事|有咩吩咐|"
                 r"有什麼可以幫你).*$")

GREET_INTENT = r"你好|嗨|哈囉|早晨"
