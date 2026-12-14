# -*- coding: utf-8 -*-
"""英语(英国)语言包 —— 2026-10-12 从 voice_bench_overseas.py 原样抽取。

⚠️ 本文件是现有英文词表的逐字符拷贝(一个字符都没改), 目的是:
  主脚本启动时加载本包 -> 全局常量被 rebind 成与本包相同的值 -> 英文路径行为零变化。
  以后要改英文判定口径, 改这里就行(但务必同步 review 对历史结果的影响)。

唤醒词: Hello IM(海外版 2026-09-04 确认)。
指令表: 留空 —— 英文指令仍走 commands_overseas.json(与历史完全一致)。
"""
CODE = "en-GB"
NAME = "English"
NAME_ZH = "英语(英国)"

WAKE_WORD = "Hello IM"

# PC SAPI voice 描述匹配串(原 VOICE_HINTS["en"], 原样)
VOICE_HINTS = ("Microsoft Zira", "ZiraPro", "Microsoft Hazel", "Microsoft George",
               "Microsoft Linda", "Microsoft Aria", "Microsoft Jenny",
               "English", "United States", "United Kingdom", "Australia", "Female", "Male")

# 指令表留空: 英文指令走 commands_overseas.json(主脚本逻辑不变)
# ---------------- 指令表(192 条, 与 commands_en-GB.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_en-US.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_en-GB.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_en-US.json 同步) ----------------
COMMANDS = [
    {'cmd': 'Turn off air conditioning', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Turn on air conditioning', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Decrease air conditioning temperature', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Decrease air conditioner temperature by 2 degrees', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'Turn the temperature to maximum', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'set ac to coldest', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Adjust AC temperature to 21 degrees', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': 'Increase air conditioning temperature', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Increase air conditioner temperature by 2 degrees', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': 'Set air flow direction to face', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Decrease fan speed', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Set fan speed to maximise', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'lowest fan speed please', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Increase fan speed', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Turn off defrost', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Turn on defrost', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Good morning', 'zh': '早上好'},
    {'cmd': 'How many years has MG been founded', 'zh': 'MG成立多少年'},
    {'cmd': 'decline', 'zh': '拒绝'},
    {'cmd': 'confirm', 'zh': '确认'},
    {'cmd': 'Quit', 'zh': '退出'},
    {'cmd': 'Turn on the page with the tips', 'zh': '打开包含建议的页面'},
    {'cmd': 'home page', 'zh': '主页'},
    {'cmd': 'decrease the sound level', 'zh': '降低音量'},
    {'cmd': 'Set the volume to highest degree', 'zh': '将音量调到最大'},
    {'cmd': 'Set the sound to minimum', 'zh': '将声音设置为最小值'},
    {'cmd': 'Mute', 'zh': '静音'},
    {'cmd': 'Please unmute', 'zh': '请取消静音'},
    {'cmd': 'increase the sound', 'zh': '增大声音'},
    {'cmd': 'Cancel from favourites list', 'zh': '从收藏列表中移除'},
    {'cmd': 'delete this channel from favourites', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'Erase the song from my favourites', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'Turn off amazon music', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'close dab radio', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'Turn off youtube music', 'zh': '关闭YouTube音乐'},
    {'cmd': 'Turn off online music', 'zh': '关闭在线音乐'},
    {'cmd': 'close the station', 'zh': '关闭当前电台'},
    {'cmd': 'turn off music', 'zh': '关掉音乐'},
    {'cmd': 'save this station as favourite', 'zh': '将此电台保存为收藏'},
    {'cmd': 'add the song as favourites', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'Loop all', 'zh': '全部循环'},
    {'cmd': 'loop this song', 'zh': '循环播放这首歌曲'},
    {'cmd': 'Cancel shuffle music', 'zh': '取消随机播放'},
    {'cmd': 'shuffle', 'zh': '随机播放'},
    {'cmd': 'next channel', 'zh': '下一个频道'},
    {'cmd': 'Next song', 'zh': '下一首'},
    {'cmd': 'pause radio', 'zh': '暂停收音机'},
    {'cmd': 'Stop playing the music', 'zh': '停止播放音乐'},
    {'cmd': 'play my favourite radio', 'zh': '播放我收藏的电台'},
    {'cmd': 'Play my favourite music', 'zh': '播放我最喜欢的音乐'},
    {'cmd': "Play Michael Jackson's songs", 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'Turn on amazon music', 'zh': '开启亚马逊音乐'},
    {'cmd': 'Play music from USB source', 'zh': '播放 USB 音乐'},
    {'cmd': 'Turn on youtube music', 'zh': '开启YouTube音乐'},
    {'cmd': 'open online music', 'zh': '打开在线音乐'},
    {'cmd': 'Play the song moonlight', 'zh': '播放歌曲《月光》'},
    {'cmd': 'Play bluetooth music', 'zh': '播放蓝牙音乐'},
    {'cmd': 'Play music please', 'zh': '请播放音乐'},
    {'cmd': 'play AM', 'zh': '播放 AM 电台'},
    {'cmd': 'Switch DAB on', 'zh': '打开DAB'},
    {'cmd': 'play FM', 'zh': '播放FM'},
    {'cmd': 'open the radio', 'zh': '打开收音机'},
    {'cmd': 'The previous music', 'zh': '上一首音乐'},
    {'cmd': 'Resume', 'zh': '继续播放'},
    {'cmd': 'Continue playing music', 'zh': '继续播放音乐'},
    {'cmd': 'Decrease screen brightness', 'zh': '降低屏幕亮度'},
    {'cmd': 'Set screen brightness to maximum', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': 'Set screen brightness to darkest', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'Increase screen brightness', 'zh': '提高屏幕亮度'},
    {'cmd': 'How is the weather', 'zh': '天气怎么样'},
    {'cmd': 'What is the weather in Warsaw tomorrow', 'zh': '华沙明天的天气如何'},
    {'cmd': 'What is the weather in Turin', 'zh': '都灵的天气如何'},
    {'cmd': "How's the weather this weekend", 'zh': '这个周末天气怎么样'},
    {'cmd': 'Close window', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'Open window', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'Turn on auto AC mode', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Turn off the auto circulation', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Enable automatic air recirculation', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Turn off outside air circulation', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Enable external air circulation', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Disable cabin recirculation', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Switch to inside air circulation', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': "Turn off driver's air conditioning", 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': "Turn off passenger's air conditioning", 'zh': '关闭乘客的空调'},
    {'cmd': "Turn on driver's air conditioning", 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': "Turn on passenger's air conditioning", 'zh': '打开乘客的空调'},
    {'cmd': 'Lower the temperature on the drivers side', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Decrease the temperature for passenger side', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': "Set the driver's side temperature to max", 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Set the passenger side temperature to max', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': "Set the driver's side temperature to minimum", 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Set the passenger side temperature to minimum', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': "Set the driver's side temperature to 22 degrees", 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'Set the passenger side temperature to 23 degrees', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': "Increase the driver's side temperature", 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Increase the passenger side temperature', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': "Set driver's air conditioning to foot mode", 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Set passenges air conditioning to face and foot mode', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': "Set the driver's fan speed to maximum", 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': "Set the passenger's fan speed to maximum", 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': "Set the driver's fan speed to minimum", 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': "Adjust the passenger's fan speed to minimum", 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': "Lower the driver's fan speed", 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': "Decrease the passenger's fan speed", 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': "Set driver's fan speed to level three", 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': "Set passenger's fan speed to level four", 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': "Increase the driver's fan speed", 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': "Increase the passenger's fan speed", 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Turn off rear window defrost mode', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Turn off front defrost mode', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Turn on rear window defrost mode', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Turn on the front windshield defrost mode', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Turn off AC cooling mode', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Turn on AC cooling mode', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Turn off AC sync', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Turn on temperature zone sync', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Close the rear trunk', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'Open the rear trunk', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': 'Turn off ambient lighting', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': 'Switch on the ambient lighting', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'Increase the volume by two levels', 'zh': '将音量增加两个级别'},
    {'cmd': 'Close Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': 'Pause USB Video', 'zh': '暂停USB视频'},
    {'cmd': 'Open JOOX', 'zh': '打开JOOX'},
    {'cmd': 'Play JOOX', 'zh': '播放 JOOX'},
    {'cmd': 'Open Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': 'Play Spotify Music', 'zh': '播放Spotify音乐'},
    {'cmd': 'Open Online Video', 'zh': '打开在线视频'},
    {'cmd': 'Play video', 'zh': '播放视频'},
    {'cmd': 'Turn off seat heating', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Active seat heating', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Turn off seat ventilation', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Turn on seat ventilation', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Turn off left rear seat heating', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Turn off right rear seat heating', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Turn off driver seat heating', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Turn off passenger seat heating', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Turn on left rear seat heating', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Turn on right rear seat heating', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Turn on driver seat heating', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Activate passenger seat heating', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Turn off left rea  seat ventilation', 'zh': '关闭左后座椅通风'},
    {'cmd': 'Turn off right rear seat ventilation', 'zh': '关闭右后排座椅通风'},
    {'cmd': "Turn off driver's seat ventilation", 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Turn off passenger seat ventilation', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Turn on left rear seat ventilation', 'zh': '打开左后排座椅通风'},
    {'cmd': 'Turn on right rear seat ventilation', 'zh': '打开右后排座椅通风'},
    {'cmd': "Turn on driver's seat ventilation", 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Turn on passenger seat ventilation', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Turn off steering wheel heating', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'Turn on steering wheel heating', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'Close the sunroof curtain', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'Open the sunroof curtain', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'Close the window to just a crack', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Close the front row windows to just a crack', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'Close the rear row windows to just a crack', 'zh': '把后排车窗开一条缝'},
    {'cmd': "Open the driver's window to just a crack", 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': "Open the passenger's window to just a crack", 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'Roll down the window to the middle', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Open front row windows to the middle', 'zh': '打开前排窗户到中间'},
    {'cmd': 'Open rear row windows to the middle', 'zh': '打开后排窗户到中间'},
    {'cmd': "Open the driver's window to the middle", 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': "Open the passenger's window to the middle", 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Turn on Push Mode', 'zh': '开启推送模式'},
    {'cmd': 'Turn off Towing Mode', 'zh': '关闭拖曳模式'},
    {'cmd': "Tell us the car's current location", 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'close map', 'zh': '关闭地图'},
    {'cmd': 'Exit the navigation', 'zh': '退出导航'},
    {'cmd': 'Navigate to my home', 'zh': '前往我的房源'},
    {'cmd': 'direct me to office', 'zh': '引导我去办公室'},
    {'cmd': 'Navigate me to fast battery charging stations', 'zh': '导航至快速电池充电站'},
    {'cmd': 'Navigate to MG dealership', 'zh': '前往MG经销商'},
    {'cmd': 'How to get to a pawn shop', 'zh': '如何前往当铺'},
    {'cmd': 'Navigate to nearby hospital', 'zh': '导航到附近的医院'},
    {'cmd': 'Display map', 'zh': '显示地图'},
    {'cmd': 'restore the map to its default size', 'zh': '将地图恢复为默认大小'},
    {'cmd': 'avoid tollway route', 'zh': '避开收费公路路线'},
    {'cmd': 'an economical route', 'zh': '一条经济的路线'},
    {'cmd': 'The fastest route possible', 'zh': '最快捷的路线'},
    {'cmd': 'Change to the nearest route', 'zh': '更改为最近的路线'},
    {'cmd': 'map zoom out', 'zh': '地图缩小'},
    {'cmd': 'Zoom out to minimise', 'zh': '缩小以最小化'},
    {'cmd': 'Zoom in', 'zh': '放大'},
    {'cmd': 'Zoom in to maximise', 'zh': '放大以最大化'},
    {'cmd': 'Find a bank on the way', 'zh': '在途中查找银行'},
    {'cmd': 'mark home address', 'zh': '住址'},
    {'cmd': 'Start the trip', 'zh': '开始'},
    {'cmd': 'Dial the last call back', 'zh': '拨打最后一次回电'},
    {'cmd': 'Give a contact a ring', 'zh': '给联系人振铃'},
    {'cmd': "Ring up Alice Smith's mobile number", 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'Dial the 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'call again', 'zh': '再次致电'},
]

# 英文数字词(原 _NUM_WORDS, 原样)
NUM_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
}

# ---- 以下为原模块级常量的逐字符拷贝(正则给源串, 由主脚本编译) ----

REFUSE_PHRASES = [
    # 中文
    "不支持", "无法", "不能", "没听懂", "抱歉", "没找到", "不可以", "没有办法", "暂不支持",
    # 英文: 能力/不支持
    "not supported", "doesn't support", "does not support", "supported by voice",
    # 英文: 没听懂/没听清
    "i don't understand", "i do not understand", "didn't understand", "did not understand",
    "didn't catch", "did not catch", "didn't hear", "did not hear",
    "not sure i understood", "not sure i understand",
    "can you try rephrasing", "rephrasing it",
    "could you repeat", "can you say that again", "please try again",
    # 英文: 做不到/还在开发
    "still working on", "i can't do that", "i cannot do that",
    "can't help with", "cannot help with", "unable to process", "unable to handle",
    "not available",
    # 语音明确做不了/需手动 (DAB 实测: “This feature can't be performed by voice... do it manually”)
    "can't be performed by voice", "cannot be performed by voice",
    "feature can't be", "feature cannot be", "do it manually",
    # 车门类实测 (2026-09-29 FX1): "Voice control cannot close/lock/open/unlock the door(s)"
    "voice control can't", "voice control cannot",
]

REFUSE_WORDS = ["sorry", "pardon"]

CONDITION_FAIL = [
    "no media source", "no media available",
    "connect to bluetooth first", "please connect", "connect your phone",
    "sign in", "log in", "no device connected", "no phone connected",
    "no usb device", "insert a usb", "network is unavailable", "network unavailable",
    "no internet", "no online", "cannot connect", "can't connect",
    # 2026-09-27 补: 海外车"应用未在运行/未安装"的口语变体(没接到就当没执行)
    "currently running", "currently installed", "isn't running",
    # 2026-10-12 补: 同一语义的其它说法(放"条件不满足"而不是"语音拒绝")
    "is not installed", "isn't installed", "no next source", "there is no next",
]

GOODBYE = r"\bgoodbye\b|let me know if you need|have a (nice|good)|see you (later|soon)"

WAKE_ACK = (r"how can i (assist|help)|how may i (assist|help)|hello,? how|"
            r"what can i do for you|how can i be of (assistance|service)|"
            r"i'?m listening|how can i help you")

SUCCESS_LAST = (r"is now (?:open|closed|on|off)\b|is set to (?:minimum|maximum)\b|\bsuccessfully\b|"
                r"already (?:off|on|open|closed)\b|\bcurrently in\b")

BOUNDARY = (r"already at the (minimum|maximum|lowest|highest)|already in\b|"
            r"already the (lowest|highest)|"
            r"already (?:at|set to) (?:the )?(?:min|max)\b")

MISROUTE = [
    ("map function", r"\bmap\b|navigation|\bnav\b"),
]

CANCEL_INTENT = r"\bcancel\b|reject|decline|refuse|don't agree|\bno\b"

DIALOGUE_CANCELLED = r"dialogue (has been )?cancelled"

GREET_ONLY = r"^(hello|hi|hey)[.!]?$"

GREET_GENERIC = (r"^(how can i (assist|help)( you( today)?)?\??|"
                 r"i'?m listening\??|"
                 r"what can i do( for you)?\??|"
                 r"how may i help( you)?\??|"
                 r"please (speak|tell) me( what.*)?|"
                 r"i'?m here( to help)?\??|"
                 r"at your service[?.]?)\s*$")

GREET_INTENT = r"\bhello\b|\bhi\b|\bhey\b|\bgreet"
