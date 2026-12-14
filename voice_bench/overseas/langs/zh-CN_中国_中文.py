# -*- coding: utf-8 -*-
"""中文(中国大陆)语言包 —— 2026-10-28 批量生成(脚本 gen, 非手写)。

车机侧: aiassistant 资源含 zh-CN(20 语种之一); 音色 neural_speaker 已映射。
指令表: 与 fr/de/ar/es 完全一致的 74 条(同信号映射), cmd 由机翻初填。
软判定正则: ⚠️ 全部为【初值/机翻推测】, 未实车校准!
  首次实车跑后必须按车机实际应答逐条修正 REFUSE/SUCCESS/BOUNDARY 等。
朗读 voice: zh-CN-XiaoxiaoNeural(在线) / 本机 SAPI 有 Huihui 可作回退。
"""
CODE = "zh-CN"
NAME = "中文(简体)"
NAME_ZH = "中文(中国大陆)"

WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"          # 唤醒词 Hello IM 是英文, 用 en voice 朗读

# PC SAPI 回退 voice 匹配串(本机大概率未装, 神经语音为主通道时仅作提示)
VOICE_HINTS = ('Huihui', 'Yaoyao', 'Kangkang', 'Chinese', 'zh-CN')

# ---------------- 指令表(74 条, 与 de/ar/es/fr 同信号映射) ----------------
# ---------------- 指令表(192 条, 与 commands_zh-CN.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_zh-CN.json 同步) ----------------
COMMANDS = [
    {'cmd': '关闭空调', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '开启空调', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '降低空调温度', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': '将空调温度降低2度', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': '将温度调至最高', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': '将空调调至最冷', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': '将空调温度调节到21度', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': '提高空调温度', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': '将空调温度提高2度', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': '将空调风向设为吹脸', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '降低风量', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': '将风量设置为最大化', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': '请把风量调到最低', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': '提高风量', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': '关闭除霜', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '开启除霜功能', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '早上好', 'zh': '早上好'},
    {'cmd': 'MG成立多少年', 'zh': 'MG成立多少年'},
    {'cmd': '拒绝', 'zh': '拒绝'},
    {'cmd': '确认', 'zh': '确认'},
    {'cmd': '退出', 'zh': '退出'},
    {'cmd': '打开包含建议的页面', 'zh': '打开包含建议的页面'},
    {'cmd': '主页', 'zh': '主页'},
    {'cmd': '降低音量', 'zh': '降低音量'},
    {'cmd': '将音量调到最大', 'zh': '将音量调到最大'},
    {'cmd': '将声音设置为最小值', 'zh': '将声音设置为最小值'},
    {'cmd': '静音', 'zh': '静音'},
    {'cmd': '请取消静音', 'zh': '请取消静音'},
    {'cmd': '增大声音', 'zh': '增大声音'},
    {'cmd': '从收藏列表中移除', 'zh': '从收藏列表中移除'},
    {'cmd': '从收藏夹中删除此频道', 'zh': '从收藏夹中删除此频道'},
    {'cmd': '从我的收藏中删除歌曲', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': '关闭亚马逊音乐', 'zh': '关闭亚马逊音乐'},
    {'cmd': '关闭 DAB 收音机', 'zh': '关闭 DAB 收音机'},
    {'cmd': '关闭YouTube音乐', 'zh': '关闭YouTube音乐'},
    {'cmd': '关闭在线音乐', 'zh': '关闭在线音乐'},
    {'cmd': '关闭当前电台', 'zh': '关闭当前电台'},
    {'cmd': '关掉音乐', 'zh': '关掉音乐'},
    {'cmd': '将此电台保存为收藏', 'zh': '将此电台保存为收藏'},
    {'cmd': '将歌曲添加为收藏夹', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': '全部循环', 'zh': '全部循环'},
    {'cmd': '循环播放这首歌曲', 'zh': '循环播放这首歌曲'},
    {'cmd': '取消随机播放', 'zh': '取消随机播放'},
    {'cmd': '随机播放', 'zh': '随机播放'},
    {'cmd': '下一个频道', 'zh': '下一个频道'},
    {'cmd': '下一首', 'zh': '下一首'},
    {'cmd': '暂停收音机', 'zh': '暂停收音机'},
    {'cmd': '停止播放音乐', 'zh': '停止播放音乐'},
    {'cmd': '播放我收藏的电台', 'zh': '播放我收藏的电台'},
    {'cmd': '播放我最喜欢的音乐', 'zh': '播放我最喜欢的音乐'},
    {'cmd': '播放迈克尔·杰克逊的歌曲', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': '开启亚马逊音乐', 'zh': '开启亚马逊音乐'},
    {'cmd': '播放 USB 音乐', 'zh': '播放 USB 音乐'},
    {'cmd': '开启YouTube音乐', 'zh': '开启YouTube音乐'},
    {'cmd': '打开在线音乐', 'zh': '打开在线音乐'},
    {'cmd': '播放歌曲《月光》', 'zh': '播放歌曲《月光》'},
    {'cmd': '播放蓝牙音乐', 'zh': '播放蓝牙音乐'},
    {'cmd': '请播放音乐', 'zh': '请播放音乐'},
    {'cmd': '播放 AM 电台', 'zh': '播放 AM 电台'},
    {'cmd': '打开DAB', 'zh': '打开DAB'},
    {'cmd': '播放FM', 'zh': '播放FM'},
    {'cmd': '打开收音机', 'zh': '打开收音机'},
    {'cmd': '上一首音乐', 'zh': '上一首音乐'},
    {'cmd': '继续播放', 'zh': '继续播放'},
    {'cmd': '继续播放音乐', 'zh': '继续播放音乐'},
    {'cmd': '降低屏幕亮度', 'zh': '降低屏幕亮度'},
    {'cmd': '将屏幕亮度设置为最大值', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': '将屏幕亮度设置为最暗', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': '提高屏幕亮度', 'zh': '提高屏幕亮度'},
    {'cmd': '天气怎么样', 'zh': '天气怎么样'},
    {'cmd': '华沙明天的天气如何', 'zh': '华沙明天的天气如何'},
    {'cmd': '都灵的天气如何', 'zh': '都灵的天气如何'},
    {'cmd': '这个周末天气怎么样', 'zh': '这个周末天气怎么样'},
    {'cmd': '关闭车窗', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': '打开车窗', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': '开启空调自动模式', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '关闭自动循环', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': '开启自动内循环', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': '关闭外循环', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': '开启外循环', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '关闭车内空气内循环', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': '切换到内循环', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '关闭司机的空调', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '关闭乘客的空调', 'zh': '关闭乘客的空调'},
    {'cmd': '开启司机的空调', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '打开乘客的空调', 'zh': '打开乘客的空调'},
    {'cmd': '降低驾驶员侧的温度', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': '降低乘客侧的温度', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': '将驾驶员侧的温度设置为最高', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': '将乘客侧温度设置为最高', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': '将驾驶员侧的温度设置为最低', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': '将乘客侧温度设置为最低', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': '将驾驶员侧温度设置为22度', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': '将乘客侧温度设置为23度', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': '增加驾驶员侧的温度', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': '提高乘客侧温度', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': '将驾驶员的空调设置为脚踏模式', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': '将副驾空调设为吹脸吹脚模式', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '将驾驶员的风量设置为最大值', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': '将乘客的风量设置为最大值', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': '将司机的风量设置为最低', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': '将乘客的风量调至最低', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': '降低驾驶员的风量', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': '降低乘客的风量', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': '将驾驶员的风量设置为三级', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': '将乘客的风量设置为四级', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': '提高驾驶员的风量', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': '增加乘客的风量', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': '关闭后窗除霜模式', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '关闭前除霜模式', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '开启后窗除霜模式', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '打开前风挡除霜模式', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '关闭空调制冷模式', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '开启空调制冷模式', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '关闭空调同步', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': '开启温区同步', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': '合上后备箱', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': '打开后备箱', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': '关闭环境照明', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': '打开环境照明', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': '将音量增加两个级别', 'zh': '将音量增加两个级别'},
    {'cmd': '关闭 Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': '暂停USB视频', 'zh': '暂停USB视频'},
    {'cmd': '打开JOOX', 'zh': '打开JOOX'},
    {'cmd': '播放 JOOX', 'zh': '播放 JOOX'},
    {'cmd': '打开 Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': '播放Spotify音乐', 'zh': '播放Spotify音乐'},
    {'cmd': '打开在线视频', 'zh': '打开在线视频'},
    {'cmd': '播放视频', 'zh': '播放视频'},
    {'cmd': '关闭座椅加热', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '开启座椅加热', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '关闭座椅通风', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '开启座椅通风', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '关闭左后排座椅加热', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '关闭右后排座椅加热', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '关闭主驾座椅加热', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '关闭副驾座椅加热', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '打开左后排座椅加热', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '打开右后排座椅加热', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '开启主驾座椅加热功能', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '激活副驾座椅加热', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '关闭左后座椅通风', 'zh': '关闭左后座椅通风'},
    {'cmd': '关闭右后排座椅通风', 'zh': '关闭右后排座椅通风'},
    {'cmd': '关闭主驾座椅通风', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '关闭副驾座椅通风', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': '打开左后排座椅通风', 'zh': '打开左后排座椅通风'},
    {'cmd': '打开右后排座椅通风', 'zh': '打开右后排座椅通风'},
    {'cmd': '开启主驾座椅通风系统', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '开启副驾座椅通风', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': '关闭方向盘加热', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': '打开方向盘加热', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': '合上天窗窗帘', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': '打开天窗窗帘', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': '把车窗开一条缝', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': '把前排车窗开一条缝', 'zh': '把前排车窗开一条缝'},
    {'cmd': '把后排车窗开一条缝', 'zh': '把后排车窗开一条缝'},
    {'cmd': '把主驾车窗开一条缝', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': '把副驾车窗开一条缝', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': '把车窗降一半', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': '打开前排窗户到中间', 'zh': '打开前排窗户到中间'},
    {'cmd': '打开后排窗户到中间', 'zh': '打开后排窗户到中间'},
    {'cmd': '把主驾车窗开到一半', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': '把副驾车窗开到一半', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': '开启推送模式', 'zh': '开启推送模式'},
    {'cmd': '关闭拖曳模式', 'zh': '关闭拖曳模式'},
    {'cmd': '告诉我们车辆的当前位置', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': '关闭地图', 'zh': '关闭地图'},
    {'cmd': '退出导航', 'zh': '退出导航'},
    {'cmd': '前往我的房源', 'zh': '前往我的房源'},
    {'cmd': '引导我去办公室', 'zh': '引导我去办公室'},
    {'cmd': '导航至快速电池充电站', 'zh': '导航至快速电池充电站'},
    {'cmd': '前往MG经销商', 'zh': '前往MG经销商'},
    {'cmd': '如何前往当铺', 'zh': '如何前往当铺'},
    {'cmd': '导航到附近的医院', 'zh': '导航到附近的医院'},
    {'cmd': '显示地图', 'zh': '显示地图'},
    {'cmd': '将地图恢复为默认大小', 'zh': '将地图恢复为默认大小'},
    {'cmd': '避开收费公路路线', 'zh': '避开收费公路路线'},
    {'cmd': '一条经济的路线', 'zh': '一条经济的路线'},
    {'cmd': '最快捷的路线', 'zh': '最快捷的路线'},
    {'cmd': '更改为最近的路线', 'zh': '更改为最近的路线'},
    {'cmd': '地图缩小', 'zh': '地图缩小'},
    {'cmd': '缩小以最小化', 'zh': '缩小以最小化'},
    {'cmd': '放大', 'zh': '放大'},
    {'cmd': '放大以最大化', 'zh': '放大以最大化'},
    {'cmd': '在途中查找银行', 'zh': '在途中查找银行'},
    {'cmd': '住址', 'zh': '住址'},
    {'cmd': '开始', 'zh': '开始'},
    {'cmd': '拨打最后一次回电', 'zh': '拨打最后一次回电'},
    {'cmd': '给联系人振铃', 'zh': '给联系人振铃'},
    {'cmd': '拨打爱丽丝·史密斯的手机号', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': '拨打03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': '再次致电', 'zh': '再次致电'},
]

# 数字词(档位/数量解析备用)
NUM_WORDS = {'一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10, '十一': 11, '十二': 12, '十三': 13, '十四': 14, '十五': 15, '十六': 16, '十七': 17, '十八': 18, '十九': 19, '二十': 20, '二十一': 21, '三十': 30, '三十一': 31}

# ---------------- 软判定短语库(匹配【车机应答】) ----------------
# ⚠️ 初值/机翻推测, 未实车校准!
REFUSE_PHRASES = ['听不懂', '没听清', '没听懂', '不明白', '无法', '做不到', '抱歉', '对不起', '不好意思', '不支持', '暂不支持', '不可用', '再试一次', '再说一遍', '还在开发中', '请手动', '不知道']
REFUSE_WORDS = ['抱歉', '对不起', '不好意思']

CONDITION_FAIL = ['没有音源', '没有媒体', '请连接蓝牙', '请连接手机', '没有连接', '没有网络', '网络不可用', '未安装', '没有下一首', '没有上一首']

SUCCESS_LAST = '^好的|^ok|^行,?|已(?:经)?(?:打开|关闭|开启|调|设|设置|增大|减小|切换|收藏)|现在是|完成了|好了'

BOUNDARY = '已经(?:打开|关闭|是最大|是最小|最大|最小)|已经是最大|已经是最小|不能再(?:大|小|高|低)了'

GOODBYE = '再见|拜拜|祝你愉快|有需要再叫我|下次再聊'

WAKE_ACK = '有什么可以帮您|我能帮您什么|我在听|请讲|好的,? (怎么|什么)|为您服务'

MISROUTE = []

CANCEL_INTENT = '取消|算了|不要了|不玩了'

DIALOGUE_CANCELLED = '(对话)?已取消|取消(?:了)?'

GREET_ONLY = '^(你好|您好|嗨|哈喽|hi|hello)[.!]?$'

GREET_GENERIC = '^(有什么可以帮您|我能帮您什么|我在听|请讲|好的,?怎么|为您服务).*$'

GREET_INTENT = '你好|您好|嗨|哈喽'
