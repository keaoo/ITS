# -*- coding: utf-8 -*-
"""西语(西班牙语)共享数据 —— 供 es-ES / es-MX / es-CL 三个变体模块共享。

用法(见 langs/__init__.py「共享数据」约定):
  变体模块里写 `INCLUDE = "_es_comun"`, 本文件的公开常量会被注入变体命名空间,
  变体可以【直接用】也可以【自定义同名变量覆盖】。

本文件是【纯数据】: 只有常量赋值, 没有任何逻辑(红线要求)。
文件名下划线开头 -> 不会被当成一种语言列进下拉框。

2026-10-13 新建。为什么两个措辞版本:
  西班牙习惯 "Enciende / ventana"; 拉美(墨/智)习惯 "Prende / ventanilla"。
  车机 ASR 是否按地区分模型尚未实测 -> 两版都备着, 由变体各自选用, 实车校准后再定稿。

★ 维护规则(2026-10-13 实测确认, 别记错):
  · 改【短语库 / 数字词 / 唤醒词 / 语音匹配串 / 各类正则】-> 改本文件【一处】,
    三个西语变体立刻同时生效(变体没定义同名变量, 自动继承基类)。已实测。
  · 改【指令表】-> 本文件里有【两套】: `COMMANDS_STD`(西班牙) / `COMMANDS_LATAM`(拉美),
    要让三个地区都生效就得两套一起改(同一文件内、上下相邻, 不难)。
    只想改某一个地区 -> 在那个变体文件里覆盖 `COMMANDS = [...]`, 不影响其他变体。
  · 加新西语地区(如 es-AR) -> 新建一个 6 行变体文件声明 INCLUDE 即可, 本文件不用动。
"""

# ============ 唤醒词与语音 ============
# 阿语实测结论: 只有英文 "Hello IM" 能唤醒车机, 阿语唤醒无效 -> 唤醒这一步语言无关。
# 西语沿用同一策略(待西语实测确认); 唤醒词必须用英语 voice 念。
WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"

# PC SAPI 西语 voice 匹配串(装 Windows 西语语言包 + OneCore 搭桥后生效;
# 只装一个西语语音即可 —— 三个变体共用它)
# 2026-10-14 改为【按优先级排列】: 前面的关键词优先(主脚本 _pick_voice 逐层找),
# 专属名在前、通用兜底在后。原来把 "Spanish"/"Español" 放最前, 当 Helena 和 Sabina
# 同时装着时会永远选到 SAPI 列表里靠前的 Helena —— 实测 es-MX 被选成西班牙 voice。
VOICE_HINTS_STD = (
    "Helena",                 # 西班牙版 voice(专属, 最优先)
    "Spanish (Spain)",
    "es-ES", "Spain",
    "Sabina",                 # 兜底: 只装了墨西哥 voice 时也能用
)
VOICE_HINTS_LATAM = (
    "Sabina",                 # 墨西哥版 voice(专属, 最优先)
    "Spanish (Mexico)",
    "es-MX", "Mexico", "Latin American",
    "Helena",                 # 兜底: 只装了西班牙 voice 时也能用
)

# ============ 指令表(17 条: 空调9 / 座椅2 / 车窗2 / 媒体4) ============
# 与阿语/英文包同样的 17 个场景, 便于跨语言横向对比。
# cmd=念给车机的西语指令; zh=中文; sig=硬闭环信号; expect=期望; kind=场景标签

# —— 西班牙版措辞 ——
# ---------------- COMMANDS_STD(192 条, 与 commands_es-ES.json 同步) ----------------
COMMANDS_STD = [
    {'cmd': 'Apagar el climatizador', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Encender el climatizador', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Bajar la temperatura del climatizador', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Bajar la temperatura del climatizador 2 grados', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura al máximo', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Poner el climatizador al mínimo', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del climatizador a 21 grados', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': 'Subir la temperatura del climatizador', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Subir la temperatura del climatizador 2 grados', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': 'Dirigir el aire hacia la cara', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Bajar la velocidad del ventilador', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador al máximo', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador al mínimo', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Subir la velocidad del ventilador', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar el desempañado', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Encender el desempañado', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Buenos días', 'zh': '早上好'},
    {'cmd': 'Cuántos años lleva MG fundada', 'zh': 'MG成立多少年'},
    {'cmd': 'Rechazar', 'zh': '拒绝'},
    {'cmd': 'Confirmar', 'zh': '确认'},
    {'cmd': 'Salir', 'zh': '退出'},
    {'cmd': 'Abrir la página con los consejos', 'zh': '打开包含建议的页面'},
    {'cmd': 'Página de inicio', 'zh': '主页'},
    {'cmd': 'Bajar el volumen', 'zh': '降低音量'},
    {'cmd': 'Poner el volumen al máximo', 'zh': '将音量调到最大'},
    {'cmd': 'Poner el volumen al mínimo', 'zh': '将声音设置为最小值'},
    {'cmd': 'Silenciar', 'zh': '静音'},
    {'cmd': 'Quitar el silencio', 'zh': '请取消静音'},
    {'cmd': 'Subir el volumen', 'zh': '增大声音'},
    {'cmd': 'Quitar de la lista de favoritos', 'zh': '从收藏列表中移除'},
    {'cmd': 'Eliminar esta emisora de favoritos', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'Eliminar la canción de mis favoritos', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'Apagar Amazon Music', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'Cerrar la radio DAB', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'Apagar YouTube Music', 'zh': '关闭YouTube音乐'},
    {'cmd': 'Apagar la música en línea', 'zh': '关闭在线音乐'},
    {'cmd': 'Cerrar la emisora', 'zh': '关闭当前电台'},
    {'cmd': 'Apagar la música', 'zh': '关掉音乐'},
    {'cmd': 'Guardar esta emisora como favorita', 'zh': '将此电台保存为收藏'},
    {'cmd': 'Añadir la canción a favoritos', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'Repetir todo', 'zh': '全部循环'},
    {'cmd': 'Repetir esta canción', 'zh': '循环播放这首歌曲'},
    {'cmd': 'Desactivar la reproducción aleatoria', 'zh': '取消随机播放'},
    {'cmd': 'Reproducción aleatoria', 'zh': '随机播放'},
    {'cmd': 'Siguiente emisora', 'zh': '下一个频道'},
    {'cmd': 'Siguiente canción', 'zh': '下一首'},
    {'cmd': 'Pausar la radio', 'zh': '暂停收音机'},
    {'cmd': 'Detener la música', 'zh': '停止播放音乐'},
    {'cmd': 'Reproducir mi emisora favorita', 'zh': '播放我收藏的电台'},
    {'cmd': 'Reproducir mi música favorita', 'zh': '播放我最喜欢的音乐'},
    {'cmd': 'Reproducir canciones de Michael Jackson', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'Encender Amazon Music', 'zh': '开启亚马逊音乐'},
    {'cmd': 'Reproducir la música del USB', 'zh': '播放 USB 音乐'},
    {'cmd': 'Encender YouTube Music', 'zh': '开启YouTube音乐'},
    {'cmd': 'Abrir la música en línea', 'zh': '打开在线音乐'},
    {'cmd': 'Reproducir la canción Moonlight', 'zh': '播放歌曲《月光》'},
    {'cmd': 'Reproducir la música por Bluetooth', 'zh': '播放蓝牙音乐'},
    {'cmd': 'Reproducir la música', 'zh': '请播放音乐'},
    {'cmd': 'Reproducir la radio AM', 'zh': '播放 AM 电台'},
    {'cmd': 'Encender la radio DAB', 'zh': '打开DAB'},
    {'cmd': 'Reproducir la radio FM', 'zh': '播放FM'},
    {'cmd': 'Abrir la radio', 'zh': '打开收音机'},
    {'cmd': 'Canción anterior', 'zh': '上一首音乐'},
    {'cmd': 'Continuar', 'zh': '继续播放'},
    {'cmd': 'Continuar la música', 'zh': '继续播放音乐'},
    {'cmd': 'Bajar el brillo de la pantalla', 'zh': '降低屏幕亮度'},
    {'cmd': 'Poner el brillo de la pantalla al máximo', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': 'Poner el brillo de la pantalla al mínimo', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'Subir el brillo de la pantalla', 'zh': '提高屏幕亮度'},
    {'cmd': 'Qué tiempo hace', 'zh': '天气怎么样'},
    {'cmd': 'Qué tiempo hará mañana en Varsovia', 'zh': '华沙明天的天气如何'},
    {'cmd': 'Qué tiempo hace en Turín', 'zh': '都灵的天气如何'},
    {'cmd': 'Qué tiempo hará este fin de semana', 'zh': '这个周末天气怎么样'},
    {'cmd': 'Cerrar la ventanilla', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'Abrir la ventanilla', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'Encender el modo automático del climatizador', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar la circulación automática', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Encender la recirculación automática', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Apagar la circulación de aire exterior', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Encender la circulación de aire exterior', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar la recirculación del habitáculo', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Encender la recirculación de aire', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Apagar el climatizador del conductor', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Apagar el climatizador del acompañante', 'zh': '关闭乘客的空调'},
    {'cmd': 'Encender el climatizador del conductor', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Encender el climatizador del acompañante', 'zh': '打开乘客的空调'},
    {'cmd': 'Bajar la temperatura del conductor', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Bajar la temperatura del acompañante', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del conductor al máximo', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del acompañante al máximo', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del conductor al mínimo', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del acompañante al mínimo', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del conductor a 22 grados', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del acompañante a 23 grados', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': 'Subir la temperatura del conductor', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Subir la temperatura del acompañante', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Poner el climatizador en modo pies', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Poner el climatizador en modo cara y pies', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del conductor al máximo', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del acompañante al máximo', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del conductor al mínimo', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del acompañante al mínimo', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Bajar la velocidad del ventilador del conductor', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Bajar la velocidad del ventilador del acompañante', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del conductor al nivel 3', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del acompañante al nivel 4', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': 'Subir la velocidad del ventilador del conductor', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Subir la velocidad del ventilador del acompañante', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar el desempañado trasero', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Apagar el desempañado delantero', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Encender el desempañado trasero', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Encender el desempañado delantero', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar el modo refrigeración', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Encender el modo refrigeración', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar la sincronización del climatizador', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Encender la sincronización de zonas', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Cerrar el maletero', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'Abrir el maletero', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': 'Apagar la iluminación ambiental', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': 'Encender la iluminación ambiental', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'Subir el volumen dos niveles', 'zh': '将音量增加两个级别'},
    {'cmd': 'Cerrar Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': 'Pausar el vídeo del USB', 'zh': '暂停USB视频'},
    {'cmd': 'Abrir JOOX', 'zh': '打开JOOX'},
    {'cmd': 'Reproducir JOOX', 'zh': '播放 JOOX'},
    {'cmd': 'Abrir Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': 'Reproducir Spotify', 'zh': '播放Spotify音乐'},
    {'cmd': 'Abrir el vídeo en línea', 'zh': '打开在线视频'},
    {'cmd': 'Reproducir el vídeo', 'zh': '播放视频'},
    {'cmd': 'Apagar la calefacción del asiento', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Encender la calefacción del asiento', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Apagar la ventilación del asiento', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Encender la ventilación del asiento', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Apagar la calefacción del asiento trasera izquierda', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Apagar la calefacción del asiento trasera derecha', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Apagar la calefacción del asiento del conductor', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Apagar la calefacción del asiento del acompañante', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Encender la calefacción del asiento trasera izquierda', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Encender la calefacción del asiento trasera derecha', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Encender la calefacción del asiento del conductor', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Encender la calefacción del asiento del acompañante', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Apagar la ventilación del asiento trasera izquierda', 'zh': '关闭左后座椅通风'},
    {'cmd': 'Apagar la ventilación del asiento trasera derecha', 'zh': '关闭右后排座椅通风'},
    {'cmd': 'Apagar la ventilación del asiento del conductor', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Apagar la ventilación del asiento del acompañante', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Encender la ventilación del asiento trasera izquierda', 'zh': '打开左后排座椅通风'},
    {'cmd': 'Encender la ventilación del asiento trasera derecha', 'zh': '打开右后排座椅通风'},
    {'cmd': 'Encender la ventilación del asiento del conductor', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Encender la ventilación del asiento del acompañante', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Apagar la calefacción del volante', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'Encender la calefacción del volante', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'Cerrar la cortina del techo solar', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'Abrir la cortina del techo solar', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'Abrir la ventanilla un poco', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Abrir un poco las ventanillas delanteras', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'Abrir un poco las ventanillas traseras', 'zh': '把后排车窗开一条缝'},
    {'cmd': 'Abrir un poco la ventanilla del conductor', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Abrir un poco la ventanilla del acompañante', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'Bajar la ventanilla hasta la mitad', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Bajar hasta la mitad las ventanillas delanteras', 'zh': '打开前排窗户到中间'},
    {'cmd': 'Bajar hasta la mitad las ventanillas traseras', 'zh': '打开后排窗户到中间'},
    {'cmd': 'Bajar hasta la mitad la ventanilla del conductor', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Bajar hasta la mitad la ventanilla del acompañante', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Encender el modo push', 'zh': '开启推送模式'},
    {'cmd': 'Apagar el modo remolque', 'zh': '关闭拖曳模式'},
    {'cmd': 'Mostrar la ubicación actual del coche', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'Cerrar el mapa', 'zh': '关闭地图'},
    {'cmd': 'Salir de la navegación', 'zh': '退出导航'},
    {'cmd': 'Navegar a mi casa', 'zh': '前往我的房源'},
    {'cmd': 'Llévame a la oficina', 'zh': '引导我去办公室'},
    {'cmd': 'Navegar a una estación de carga rápida', 'zh': '导航至快速电池充电站'},
    {'cmd': 'Navegar al concesionario MG', 'zh': '前往MG经销商'},
    {'cmd': 'Cómo llegar a una casa de empeños', 'zh': '如何前往当铺'},
    {'cmd': 'Navegar al hospital más cercano', 'zh': '导航到附近的医院'},
    {'cmd': 'Mostrar el mapa', 'zh': '显示地图'},
    {'cmd': 'Restablecer el mapa a su tamaño original', 'zh': '将地图恢复为默认大小'},
    {'cmd': 'Evitar las carreteras de peaje', 'zh': '避开收费公路路线'},
    {'cmd': 'Una ruta económica', 'zh': '一条经济的路线'},
    {'cmd': 'La ruta más rápida', 'zh': '最快捷的路线'},
    {'cmd': 'Cambiar a la ruta más corta', 'zh': '更改为最近的路线'},
    {'cmd': 'Alejar el mapa', 'zh': '地图缩小'},
    {'cmd': 'Alejar al mínimo', 'zh': '缩小以最小化'},
    {'cmd': 'Acercar', 'zh': '放大'},
    {'cmd': 'Acercar al máximo', 'zh': '放大以最大化'},
    {'cmd': 'Buscar un banco por el camino', 'zh': '在途中查找银行'},
    {'cmd': 'Marcar la dirección de casa', 'zh': '住址'},
    {'cmd': 'Iniciar el viaje', 'zh': '开始'},
    {'cmd': 'Devolver la última llamada', 'zh': '拨打最后一次回电'},
    {'cmd': 'Llamar a un contacto', 'zh': '给联系人振铃'},
    {'cmd': 'Llamar al móvil de Alice Smith', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'Marcar el 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'Volver a llamar', 'zh': '再次致电'},
]

# —— 拉美(墨西哥/智利)版措辞 ——
# 与上面 COMMANDS_STD 逐条对齐, 只有 4 个词不同(开=Prende / 车窗=ventanilla)。
# 故意写成完整字面量而不用循环生成: 本文件是【纯数据】, 不留任何逻辑(红线)。
# ---------------- COMMANDS_LATAM(192 条, 与 commands_es-ES.json 同步) ----------------
COMMANDS_LATAM = [
    {'cmd': 'Apagar el climatizador', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Encender el climatizador', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Bajar la temperatura del climatizador', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Bajar la temperatura del climatizador 2 grados', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura al máximo', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Poner el climatizador al mínimo', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del climatizador a 21 grados', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': 'Subir la temperatura del climatizador', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Subir la temperatura del climatizador 2 grados', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': 'Dirigir el aire hacia la cara', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Bajar la velocidad del ventilador', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador al máximo', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador al mínimo', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Subir la velocidad del ventilador', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar el desempañado', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Encender el desempañado', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Buenos días', 'zh': '早上好'},
    {'cmd': 'Cuántos años lleva MG fundada', 'zh': 'MG成立多少年'},
    {'cmd': 'Rechazar', 'zh': '拒绝'},
    {'cmd': 'Confirmar', 'zh': '确认'},
    {'cmd': 'Salir', 'zh': '退出'},
    {'cmd': 'Abrir la página con los consejos', 'zh': '打开包含建议的页面'},
    {'cmd': 'Página de inicio', 'zh': '主页'},
    {'cmd': 'Bajar el volumen', 'zh': '降低音量'},
    {'cmd': 'Poner el volumen al máximo', 'zh': '将音量调到最大'},
    {'cmd': 'Poner el volumen al mínimo', 'zh': '将声音设置为最小值'},
    {'cmd': 'Silenciar', 'zh': '静音'},
    {'cmd': 'Quitar el silencio', 'zh': '请取消静音'},
    {'cmd': 'Subir el volumen', 'zh': '增大声音'},
    {'cmd': 'Quitar de la lista de favoritos', 'zh': '从收藏列表中移除'},
    {'cmd': 'Eliminar esta emisora de favoritos', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'Eliminar la canción de mis favoritos', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'Apagar Amazon Music', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'Cerrar la radio DAB', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'Apagar YouTube Music', 'zh': '关闭YouTube音乐'},
    {'cmd': 'Apagar la música en línea', 'zh': '关闭在线音乐'},
    {'cmd': 'Cerrar la emisora', 'zh': '关闭当前电台'},
    {'cmd': 'Apagar la música', 'zh': '关掉音乐'},
    {'cmd': 'Guardar esta emisora como favorita', 'zh': '将此电台保存为收藏'},
    {'cmd': 'Añadir la canción a favoritos', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'Repetir todo', 'zh': '全部循环'},
    {'cmd': 'Repetir esta canción', 'zh': '循环播放这首歌曲'},
    {'cmd': 'Desactivar la reproducción aleatoria', 'zh': '取消随机播放'},
    {'cmd': 'Reproducción aleatoria', 'zh': '随机播放'},
    {'cmd': 'Siguiente emisora', 'zh': '下一个频道'},
    {'cmd': 'Siguiente canción', 'zh': '下一首'},
    {'cmd': 'Pausar la radio', 'zh': '暂停收音机'},
    {'cmd': 'Detener la música', 'zh': '停止播放音乐'},
    {'cmd': 'Reproducir mi emisora favorita', 'zh': '播放我收藏的电台'},
    {'cmd': 'Reproducir mi música favorita', 'zh': '播放我最喜欢的音乐'},
    {'cmd': 'Reproducir canciones de Michael Jackson', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'Encender Amazon Music', 'zh': '开启亚马逊音乐'},
    {'cmd': 'Reproducir la música del USB', 'zh': '播放 USB 音乐'},
    {'cmd': 'Encender YouTube Music', 'zh': '开启YouTube音乐'},
    {'cmd': 'Abrir la música en línea', 'zh': '打开在线音乐'},
    {'cmd': 'Reproducir la canción Moonlight', 'zh': '播放歌曲《月光》'},
    {'cmd': 'Reproducir la música por Bluetooth', 'zh': '播放蓝牙音乐'},
    {'cmd': 'Reproducir la música', 'zh': '请播放音乐'},
    {'cmd': 'Reproducir la radio AM', 'zh': '播放 AM 电台'},
    {'cmd': 'Encender la radio DAB', 'zh': '打开DAB'},
    {'cmd': 'Reproducir la radio FM', 'zh': '播放FM'},
    {'cmd': 'Abrir la radio', 'zh': '打开收音机'},
    {'cmd': 'Canción anterior', 'zh': '上一首音乐'},
    {'cmd': 'Continuar', 'zh': '继续播放'},
    {'cmd': 'Continuar la música', 'zh': '继续播放音乐'},
    {'cmd': 'Bajar el brillo de la pantalla', 'zh': '降低屏幕亮度'},
    {'cmd': 'Poner el brillo de la pantalla al máximo', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': 'Poner el brillo de la pantalla al mínimo', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'Subir el brillo de la pantalla', 'zh': '提高屏幕亮度'},
    {'cmd': 'Qué tiempo hace', 'zh': '天气怎么样'},
    {'cmd': 'Qué tiempo hará mañana en Varsovia', 'zh': '华沙明天的天气如何'},
    {'cmd': 'Qué tiempo hace en Turín', 'zh': '都灵的天气如何'},
    {'cmd': 'Qué tiempo hará este fin de semana', 'zh': '这个周末天气怎么样'},
    {'cmd': 'Cerrar la ventanilla', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'Abrir la ventanilla', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'Encender el modo automático del climatizador', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar la circulación automática', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Encender la recirculación automática', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Apagar la circulación de aire exterior', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Encender la circulación de aire exterior', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar la recirculación del habitáculo', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Encender la recirculación de aire', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Apagar el climatizador del conductor', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Apagar el climatizador del acompañante', 'zh': '关闭乘客的空调'},
    {'cmd': 'Encender el climatizador del conductor', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Encender el climatizador del acompañante', 'zh': '打开乘客的空调'},
    {'cmd': 'Bajar la temperatura del conductor', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Bajar la temperatura del acompañante', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del conductor al máximo', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del acompañante al máximo', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del conductor al mínimo', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del acompañante al mínimo', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del conductor a 22 grados', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'Poner la temperatura del acompañante a 23 grados', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': 'Subir la temperatura del conductor', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Subir la temperatura del acompañante', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Poner el climatizador en modo pies', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Poner el climatizador en modo cara y pies', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del conductor al máximo', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del acompañante al máximo', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del conductor al mínimo', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del acompañante al mínimo', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Bajar la velocidad del ventilador del conductor', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Bajar la velocidad del ventilador del acompañante', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del conductor al nivel 3', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': 'Poner la velocidad del ventilador del acompañante al nivel 4', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': 'Subir la velocidad del ventilador del conductor', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Subir la velocidad del ventilador del acompañante', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar el desempañado trasero', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Apagar el desempañado delantero', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Encender el desempañado trasero', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Encender el desempañado delantero', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar el modo refrigeración', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Encender el modo refrigeración', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Apagar la sincronización del climatizador', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Encender la sincronización de zonas', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Cerrar el maletero', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'Abrir el maletero', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': 'Apagar la iluminación ambiental', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': 'Encender la iluminación ambiental', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'Subir el volumen dos niveles', 'zh': '将音量增加两个级别'},
    {'cmd': 'Cerrar Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': 'Pausar el vídeo del USB', 'zh': '暂停USB视频'},
    {'cmd': 'Abrir JOOX', 'zh': '打开JOOX'},
    {'cmd': 'Reproducir JOOX', 'zh': '播放 JOOX'},
    {'cmd': 'Abrir Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': 'Reproducir Spotify', 'zh': '播放Spotify音乐'},
    {'cmd': 'Abrir el vídeo en línea', 'zh': '打开在线视频'},
    {'cmd': 'Reproducir el vídeo', 'zh': '播放视频'},
    {'cmd': 'Apagar la calefacción del asiento', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Encender la calefacción del asiento', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Apagar la ventilación del asiento', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Encender la ventilación del asiento', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Apagar la calefacción del asiento trasera izquierda', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Apagar la calefacción del asiento trasera derecha', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Apagar la calefacción del asiento del conductor', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Apagar la calefacción del asiento del acompañante', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Encender la calefacción del asiento trasera izquierda', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Encender la calefacción del asiento trasera derecha', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Encender la calefacción del asiento del conductor', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Encender la calefacción del asiento del acompañante', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Apagar la ventilación del asiento trasera izquierda', 'zh': '关闭左后座椅通风'},
    {'cmd': 'Apagar la ventilación del asiento trasera derecha', 'zh': '关闭右后排座椅通风'},
    {'cmd': 'Apagar la ventilación del asiento del conductor', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Apagar la ventilación del asiento del acompañante', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Encender la ventilación del asiento trasera izquierda', 'zh': '打开左后排座椅通风'},
    {'cmd': 'Encender la ventilación del asiento trasera derecha', 'zh': '打开右后排座椅通风'},
    {'cmd': 'Encender la ventilación del asiento del conductor', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Encender la ventilación del asiento del acompañante', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Apagar la calefacción del volante', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'Encender la calefacción del volante', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'Cerrar la cortina del techo solar', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'Abrir la cortina del techo solar', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'Abrir la ventanilla un poco', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Abrir un poco las ventanillas delanteras', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'Abrir un poco las ventanillas traseras', 'zh': '把后排车窗开一条缝'},
    {'cmd': 'Abrir un poco la ventanilla del conductor', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Abrir un poco la ventanilla del acompañante', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'Bajar la ventanilla hasta la mitad', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Bajar hasta la mitad las ventanillas delanteras', 'zh': '打开前排窗户到中间'},
    {'cmd': 'Bajar hasta la mitad las ventanillas traseras', 'zh': '打开后排窗户到中间'},
    {'cmd': 'Bajar hasta la mitad la ventanilla del conductor', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Bajar hasta la mitad la ventanilla del acompañante', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Encender el modo push', 'zh': '开启推送模式'},
    {'cmd': 'Apagar el modo remolque', 'zh': '关闭拖曳模式'},
    {'cmd': 'Mostrar la ubicación actual del coche', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'Cerrar el mapa', 'zh': '关闭地图'},
    {'cmd': 'Salir de la navegación', 'zh': '退出导航'},
    {'cmd': 'Navegar a mi casa', 'zh': '前往我的房源'},
    {'cmd': 'Llévame a la oficina', 'zh': '引导我去办公室'},
    {'cmd': 'Navegar a una estación de carga rápida', 'zh': '导航至快速电池充电站'},
    {'cmd': 'Navegar al concesionario MG', 'zh': '前往MG经销商'},
    {'cmd': 'Cómo llegar a una casa de empeños', 'zh': '如何前往当铺'},
    {'cmd': 'Navegar al hospital más cercano', 'zh': '导航到附近的医院'},
    {'cmd': 'Mostrar el mapa', 'zh': '显示地图'},
    {'cmd': 'Restablecer el mapa a su tamaño original', 'zh': '将地图恢复为默认大小'},
    {'cmd': 'Evitar las carreteras de peaje', 'zh': '避开收费公路路线'},
    {'cmd': 'Una ruta económica', 'zh': '一条经济的路线'},
    {'cmd': 'La ruta más rápida', 'zh': '最快捷的路线'},
    {'cmd': 'Cambiar a la ruta más corta', 'zh': '更改为最近的路线'},
    {'cmd': 'Alejar el mapa', 'zh': '地图缩小'},
    {'cmd': 'Alejar al mínimo', 'zh': '缩小以最小化'},
    {'cmd': 'Acercar', 'zh': '放大'},
    {'cmd': 'Acercar al máximo', 'zh': '放大以最大化'},
    {'cmd': 'Buscar un banco por el camino', 'zh': '在途中查找银行'},
    {'cmd': 'Marcar la dirección de casa', 'zh': '住址'},
    {'cmd': 'Iniciar el viaje', 'zh': '开始'},
    {'cmd': 'Devolver la última llamada', 'zh': '拨打最后一次回电'},
    {'cmd': 'Llamar a un contacto', 'zh': '给联系人振铃'},
    {'cmd': 'Llamar al móvil de Alice Smith', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'Marcar el 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'Volver a llamar', 'zh': '再次致电'},
]

# ============ 西语数字词(档位/数量解析备用) ============
NUM_WORDS = {
    "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6,
    "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12,
    "quince": 15, "dieciséis": 16, "diecisiete": 17, "dieciocho": 18,
    "veinte": 20, "veintiuno": 21, "veintidós": 22, "veintitrés": 23,
    "veinticuatro": 24, "veinticinco": 25, "veintiocho": 28,
    "treinta": 30, "treinta y uno": 31, "treinta y dos": 32,
}

# ============ 软判定短语库(匹配【车机西语应答】) ============
# 拒绝/听不懂/做不到
REFUSE_PHRASES = [
    "no puedo", "no lo puedo", "no es posible", "no se puede", "no soy capaz",
    "no entiendo", "no te he entendido", "no he entendido", "repítelo",
    "vuelve a decirlo", "inténtalo de nuevo", "prueba otra vez",
    "sigo trabajando en", "no está disponible", "no está instalado",
    "no está soportado", "no lo soporta", "lo siento", "perdona",
    "no puedo hacerlo por voz", "no tengo acceso",
]
# 拒绝类短词(\b 词边界)
REFUSE_WORDS = ["lo siento", "perdona"]

# 听懂了但前置条件不满足
# 2026-10-13 实车校准: 车机西语词表里 "Asegúrese de que el asiento del copiloto esté libre"
# (control_seat_adjust_passenger_fold_precondition_tts) 就是典型的前置条件提示
CONDITION_FAIL = [
    "no hay fuente de medios", "no hay medios", "no hay ninguna fuente",
    "conecta el bluetooth", "por favor, conecta", "inicia sesión",
    "no hay dispositivo conectado", "sin conexión a internet", "desconectado",
    "en reproducción", "no hay siguiente", "asegúrese de que",
]

# 成功话术(时序最后一句命中即认为动作成了)
# 2026-10-13 实车校准: 车机西语应答原话以 "Bien, ..." 开头
# (车机词表 PromptToneOpenSuccessTTSReplyText = "Bien, el interruptor ${0} está encendido")
SUCCESS_LAST = (r"he (?:encendido|apagado|ajustado|abierto|cerrado|puesto|"
                r"subido|bajado|activado|desactivado)|"
                r"se ha (?:encendido|apagado|ajustado|abierto|cerrado)|"
                r"ya está|listo|^bien,")

# 已在极限值(未变化属预期)
# 2026-10-14 实车校准: 车机原话 "Ya en modo cerrado." / "Ya en modo abierto."
# (对应德语 "Bereits im geschlossenen Modus." —— 车机明确表示已是目标状态, 不该报缺陷)
BOUNDARY = (r"ya en modo (?:cerrado|abierto)|"
            r"ya está (?:en|al) (?:el )?(?:mínimo|máximo)|"
            r"no puede (?:subir|bajar) más|"
            r"está en el (?:mínimo|máximo)")

# 结束语/系统语(不算指令回复)
# 2026-10-13 实车校准: 车机词表 voice_voiceprint_custom_name_tts =
# "Hola, ${0}. Encantado de conocerle" -> 加入 "encantado de conocerl"(词尾变位不定)
GOODBYE = (r"adiós|hasta luego|hasta pronto|nos vemos|chao|chau|"
           r"ha sido un placer|si necesitas algo más")

# 唤醒应答(不算指令执行结果)
WAKE_ACK = (r"¿en qué puedo ayudarte|en qué te puedo ayudar|¿qué necesitas|"
            r"te escucho|aquí estoy|dime|¿en qué te ayudo")

# 语义错路由: 应答出现地图类话术而指令不是地图类
MISROUTE = [
    ("mapa", r"mapa|navegación|navegar|ruta"),
]

# 取消类意图 / 对话被取消
CANCEL_INTENT = r"cancelar|cancela|anular|olvídalo|déjalo"
DIALOGUE_CANCELLED = r"diálogo cancelado|he cancelado"

# 纯问候应答(被误识别)
# 2026-10-13 实车校准: 车机原话 "Hola, ${0}. Encantado de conocerle"(声纹识别时说的)
# 带人名前缀 -> 用 .* 包住, 不能只锚开头
GREET_ONLY = r"^(hola|buenos días|buenas tardes|buenas noches|qué tal)[.!]?$"
GREET_GENERIC = (r"^(¿en qué puedo ayudarte.*|te escucho.*|dime.*|"
                 r"aquí estoy.*|¿qué necesitas.*|"
                 r".*encantado de conocerl.*)$")
GREET_INTENT = r"hola|buenos días|buenas tardes|buenas noches"
