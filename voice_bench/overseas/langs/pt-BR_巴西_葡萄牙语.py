# -*- coding: utf-8 -*-
"""葡萄牙语(巴西)语言包 —— 2026-10-28 批量生成(脚本 gen, 非手写)。

车机侧: aiassistant 资源含 pt-BR(20 语种之一); 音色 neural_speaker 已映射。
指令表: 与 fr/de/ar/es 完全一致的 74 条(同信号映射), cmd 由机翻初填。
软判定正则: ⚠️ 全部为【初值/机翻推测】, 未实车校准!
  首次实车跑后必须按车机实际应答逐条修正 REFUSE/SUCCESS/BOUNDARY 等。
朗读 voice: pt-BR-FranciscaNeural(在线神经语音, 主通道)。
"""
CODE = "pt-BR"
NAME = "Português (Brasil)"
NAME_ZH = "葡萄牙语(巴西)"

WAKE_WORD = "Hello IM"
WAKE_VOICE_LANG = "en-GB"          # 唤醒词 Hello IM 是英文, 用 en voice 朗读

# PC SAPI 回退 voice 匹配串(本机大概率未装, 神经语音为主通道时仅作提示)
VOICE_HINTS = ('Francisca', 'Portuguese', 'pt-BR', 'Brazil')

# ---------------- 指令表(74 条, 与 de/ar/es/fr 同信号映射) ----------------
# ---------------- 指令表(192 条, 与 commands_pt-BR.json 同步) ----------------
# ---------------- 指令表(192 条, 与 commands_pt-BR.json 同步) ----------------
COMMANDS = [
    {'cmd': 'Desligar o ar-condicionado', 'zh': '关闭空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Ligar o ar-condicionado', 'zh': '开启空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Diminuir a temperatura do ar-condicionado', 'zh': '降低空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Diminuir a temperatura do ar-condicionado em 2 graus', 'zh': '将空调温度降低2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', -2], 'kind': 'hvac'},
    {'cmd': 'Colocar a temperatura no máximo', 'zh': '将温度调至最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Colocar o ar-condicionado no mínimo', 'zh': '将空调调至最冷', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Colocar a temperatura do ar-condicionado em 21 graus', 'zh': '将空调温度调节到21度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 21], 'kind': 'hvac'},
    {'cmd': 'Aumentar a temperatura do ar-condicionado', 'zh': '提高空调温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Aumentar a temperatura do ar-condicionado em 2 graus', 'zh': '将空调温度提高2度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dabs', 2], 'kind': 'hvac'},
    {'cmd': 'Dirigir o fluxo de ar para o rosto', 'zh': '将空调风向设为吹脸', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Diminuir a velocidade do ventilador', 'zh': '降低风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Colocar a velocidade do ventilador no máximo', 'zh': '将风量设置为最大化', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Colocar a velocidade do ventilador no mínimo', 'zh': '请把风量调到最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Aumentar a velocidade do ventilador', 'zh': '提高风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Desligar o desembaçador', 'zh': '关闭除霜', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Ligar o desembaçador', 'zh': '开启除霜功能', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Bom dia', 'zh': '早上好'},
    {'cmd': 'Há quantos anos a MG foi fundada', 'zh': 'MG成立多少年'},
    {'cmd': 'Recusar', 'zh': '拒绝'},
    {'cmd': 'Confirmar', 'zh': '确认'},
    {'cmd': 'Sair', 'zh': '退出'},
    {'cmd': 'Abrir a página com as dicas', 'zh': '打开包含建议的页面'},
    {'cmd': 'Página inicial', 'zh': '主页'},
    {'cmd': 'Diminuir o volume', 'zh': '降低音量'},
    {'cmd': 'Colocar o volume no máximo', 'zh': '将音量调到最大'},
    {'cmd': 'Colocar o volume no mínimo', 'zh': '将声音设置为最小值'},
    {'cmd': 'Silenciar', 'zh': '静音'},
    {'cmd': 'Tirar do silencioso', 'zh': '请取消静音'},
    {'cmd': 'Aumentar o volume', 'zh': '增大声音'},
    {'cmd': 'Remover da lista de favoritos', 'zh': '从收藏列表中移除'},
    {'cmd': 'Excluir esta estação dos favoritos', 'zh': '从收藏夹中删除此频道'},
    {'cmd': 'Excluir a música dos meus favoritos', 'zh': '从我的收藏中删除歌曲'},
    {'cmd': 'Desligar Amazon Music', 'zh': '关闭亚马逊音乐'},
    {'cmd': 'Fechar o rádio DAB', 'zh': '关闭 DAB 收音机'},
    {'cmd': 'Desligar YouTube Music', 'zh': '关闭YouTube音乐'},
    {'cmd': 'Desligar a música online', 'zh': '关闭在线音乐'},
    {'cmd': 'Fechar a estação', 'zh': '关闭当前电台'},
    {'cmd': 'Desligar a música', 'zh': '关掉音乐'},
    {'cmd': 'Salvar esta estação como favorita', 'zh': '将此电台保存为收藏'},
    {'cmd': 'Adicionar a música aos favoritos', 'zh': '将歌曲添加为收藏夹'},
    {'cmd': 'Repetir tudo', 'zh': '全部循环'},
    {'cmd': 'Repetir esta música', 'zh': '循环播放这首歌曲'},
    {'cmd': 'Desativar a reprodução aleatória', 'zh': '取消随机播放'},
    {'cmd': 'Reprodução aleatória', 'zh': '随机播放'},
    {'cmd': 'Próxima estação', 'zh': '下一个频道'},
    {'cmd': 'Próxima música', 'zh': '下一首'},
    {'cmd': 'Pausar o rádio', 'zh': '暂停收音机'},
    {'cmd': 'Parar a música', 'zh': '停止播放音乐'},
    {'cmd': 'Tocar minha estação favorita', 'zh': '播放我收藏的电台'},
    {'cmd': 'Tocar minha música favorita', 'zh': '播放我最喜欢的音乐'},
    {'cmd': 'Tocar músicas de Michael Jackson', 'zh': '播放迈克尔·杰克逊的歌曲'},
    {'cmd': 'Ligar Amazon Music', 'zh': '开启亚马逊音乐'},
    {'cmd': 'Tocar a música do USB', 'zh': '播放 USB 音乐'},
    {'cmd': 'Ligar YouTube Music', 'zh': '开启YouTube音乐'},
    {'cmd': 'Abrir a música online', 'zh': '打开在线音乐'},
    {'cmd': 'Tocar a música Moonlight', 'zh': '播放歌曲《月光》'},
    {'cmd': 'Tocar a música por Bluetooth', 'zh': '播放蓝牙音乐'},
    {'cmd': 'Tocar a música', 'zh': '请播放音乐'},
    {'cmd': 'Tocar o rádio AM', 'zh': '播放 AM 电台'},
    {'cmd': 'Ligar o rádio DAB', 'zh': '打开DAB'},
    {'cmd': 'Tocar o rádio FM', 'zh': '播放FM'},
    {'cmd': 'Abrir o rádio', 'zh': '打开收音机'},
    {'cmd': 'Música anterior', 'zh': '上一首音乐'},
    {'cmd': 'Continuar', 'zh': '继续播放'},
    {'cmd': 'Continuar a música', 'zh': '继续播放音乐'},
    {'cmd': 'Diminuir o brilho da tela', 'zh': '降低屏幕亮度'},
    {'cmd': 'Colocar o brilho da tela no máximo', 'zh': '将屏幕亮度设置为最大值'},
    {'cmd': 'Colocar o brilho da tela no mínimo', 'zh': '将屏幕亮度设置为最暗'},
    {'cmd': 'Aumentar o brilho da tela', 'zh': '提高屏幕亮度'},
    {'cmd': 'Como está o tempo', 'zh': '天气怎么样'},
    {'cmd': 'Como estará o tempo amanhã em Varsóvia', 'zh': '华沙明天的天气如何'},
    {'cmd': 'Como está o tempo em Turim', 'zh': '都灵的天气如何'},
    {'cmd': 'Como estará o tempo neste fim de semana', 'zh': '这个周末天气怎么样'},
    {'cmd': 'Fechar o vidro', 'zh': '关闭车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 0, 'kind': 'window'},
    {'cmd': 'Abrir o vidro', 'zh': '打开车窗', 'sig': 'ctrl.window.driver_ctrl', 'expect': 100, 'kind': 'window'},
    {'cmd': 'Ligar o modo automático do ar-condicionado', 'zh': '开启空调自动模式', 'sig': 'ctrl.ac.auto_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Desligar a circulação automática', 'zh': '关闭自动循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Ligar a recirculação automática', 'zh': '开启自动内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Desligar a circulação de ar externo', 'zh': '关闭外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Ligar a circulação de ar externo', 'zh': '开启外循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Desligar a recirculação da cabine', 'zh': '关闭车内空气内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['chg', None], 'kind': 'hvac'},
    {'cmd': 'Ligar a recirculação interna', 'zh': '切换到内循环', 'sig': 'ctrl.ac.loop_mode', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Desligar o ar-condicionado do motorista', 'zh': '关闭司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Desligar o ar-condicionado do passageiro', 'zh': '关闭乘客的空调'},
    {'cmd': 'Ligar o ar-condicionado do motorista', 'zh': '开启司机的空调', 'sig': 'ctrl.ac.power_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Ligar o ar-condicionado do passageiro', 'zh': '打开乘客的空调'},
    {'cmd': 'Diminuir a temperatura do motorista', 'zh': '降低驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Diminuir a temperatura do passageiro', 'zh': '降低乘客侧的温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep-', 0.5], 'kind': 'hvac'},
    {'cmd': 'Colocar a temperatura do motorista no máximo', 'zh': '将驾驶员侧的温度设置为最高', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Colocar a temperatura do passageiro no máximo', 'zh': '将乘客侧温度设置为最高', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['ge', 31], 'kind': 'hvac'},
    {'cmd': 'Colocar a temperatura do motorista no mínimo', 'zh': '将驾驶员侧的温度设置为最低', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Colocar a temperatura do passageiro no mínimo', 'zh': '将乘客侧温度设置为最低', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['le', 16], 'kind': 'hvac'},
    {'cmd': 'Colocar a temperatura do motorista em 22 graus', 'zh': '将驾驶员侧温度设置为22度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['eq', 22], 'kind': 'hvac'},
    {'cmd': 'Colocar a temperatura do passageiro em 23 graus', 'zh': '将乘客侧温度设置为23度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['eq', 23], 'kind': 'hvac'},
    {'cmd': 'Aumentar a temperatura do motorista', 'zh': '增加驾驶员侧的温度', 'sig': 'ctrl.ac.driver_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Aumentar a temperatura do passageiro', 'zh': '提高乘客侧温度', 'sig': 'ctrl.ac.passenger_temperature', 'expect': ['dstep+', 0.5], 'kind': 'hvac'},
    {'cmd': 'Colocar o ar-condicionado no modo pés', 'zh': '将驾驶员的空调设置为脚踏模式', 'sig': 'ctrl.ac.driver_air_mode', 'expect': ['eq', 2], 'kind': 'hvac'},
    {'cmd': 'Colocar o ar-condicionado no modo rosto e pés', 'zh': '将副驾空调设为吹脸吹脚模式', 'sig': 'ctrl.ac.passenger_air_mode', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Colocar a velocidade do ventilador do motorista no máximo', 'zh': '将驾驶员的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Colocar a velocidade do ventilador do passageiro no máximo', 'zh': '将乘客的风量设置为最大值', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['ge', 10], 'kind': 'hvac'},
    {'cmd': 'Colocar a velocidade do ventilador do motorista no mínimo', 'zh': '将司机的风量设置为最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Colocar a velocidade do ventilador do passageiro no mínimo', 'zh': '将乘客的风量调至最低', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['le', 1], 'kind': 'hvac'},
    {'cmd': 'Diminuir a velocidade do ventilador do motorista', 'zh': '降低驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Diminuir a velocidade do ventilador do passageiro', 'zh': '降低乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sdn', 1], 'kind': 'hvac'},
    {'cmd': 'Colocar a velocidade do ventilador do motorista no nível 3', 'zh': '将驾驶员的风量设置为三级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 3], 'kind': 'hvac'},
    {'cmd': 'Colocar a velocidade do ventilador do passageiro no nível 4', 'zh': '将乘客的风量设置为四级', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['eq', 4], 'kind': 'hvac'},
    {'cmd': 'Aumentar a velocidade do ventilador do motorista', 'zh': '提高驾驶员的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Aumentar a velocidade do ventilador do passageiro', 'zh': '增加乘客的风量', 'sig': 'ctrl.ac.front_blower_level', 'expect': ['sup', 1], 'kind': 'hvac'},
    {'cmd': 'Desligar o desembaçador traseiro', 'zh': '关闭后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Desligar o desembaçador dianteiro', 'zh': '关闭前除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Ligar o desembaçador traseiro', 'zh': '开启后窗除霜模式', 'sig': 'ctrl.ac.rear_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Ligar o desembaçador dianteiro', 'zh': '打开前风挡除霜模式', 'sig': 'ctrl.ac.front_defrost', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Desligar o modo resfriamento', 'zh': '关闭空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Ligar o modo resfriamento', 'zh': '开启空调制冷模式', 'sig': 'ctrl.ac.compressor_switch', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Desligar a sincronização do ar-condicionado', 'zh': '关闭空调同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 0], 'kind': 'hvac'},
    {'cmd': 'Ligar a sincronização das zonas', 'zh': '开启温区同步', 'sig': 'ctrl.ac.dual_ctrl_status', 'expect': ['eq', 1], 'kind': 'hvac'},
    {'cmd': 'Fechar o porta-malas', 'zh': '合上后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 0, 'kind': 'door'},
    {'cmd': 'Abrir o porta-malas', 'zh': '打开后备箱', 'sig': 'ctrl.door.elec_plg_open_percent', 'expect': 100, 'kind': 'door'},
    {'cmd': 'Desligar a iluminação ambiente', 'zh': '关闭环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 2], 'kind': 'light'},
    {'cmd': 'Ligar a iluminação ambiente', 'zh': '打开环境照明', 'sig': 'ctrl.ambient_light.switch', 'expect': ['eq', 1], 'kind': 'light'},
    {'cmd': 'Aumentar o volume em dois níveis', 'zh': '将音量增加两个级别'},
    {'cmd': 'Fechar Amazon Music', 'zh': '关闭 Amazon Music'},
    {'cmd': 'Pausar o vídeo do USB', 'zh': '暂停USB视频'},
    {'cmd': 'Abrir JOOX', 'zh': '打开JOOX'},
    {'cmd': 'Tocar JOOX', 'zh': '播放 JOOX'},
    {'cmd': 'Abrir Amazon Music', 'zh': '打开 Amazon Music'},
    {'cmd': 'Tocar Spotify', 'zh': '播放Spotify音乐'},
    {'cmd': 'Abrir o vídeo online', 'zh': '打开在线视频'},
    {'cmd': 'Tocar o vídeo', 'zh': '播放视频'},
    {'cmd': 'Desligar o aquecimento do banco', 'zh': '关闭座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Ligar o aquecimento do banco', 'zh': '开启座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Desligar a ventilação do banco', 'zh': '关闭座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Ligar a ventilação do banco', 'zh': '开启座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Desligar o aquecimento do banco traseiro esquerdo', 'zh': '关闭左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Desligar o aquecimento do banco traseiro direito', 'zh': '关闭右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Desligar o aquecimento do banco do motorista', 'zh': '关闭主驾座椅加热', 'sig': 'ctrl.seat.driver_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Desligar o aquecimento do banco do passageiro', 'zh': '关闭副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Ligar o aquecimento do banco traseiro esquerdo', 'zh': '打开左后排座椅加热', 'sig': 'ctrl.seat.left_rear_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Ligar o aquecimento do banco traseiro direito', 'zh': '打开右后排座椅加热', 'sig': 'ctrl.seat.right_seat_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Ligar o aquecimento do banco do motorista', 'zh': '开启主驾座椅加热功能', 'sig': 'ctrl.seat.driver_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Ligar o aquecimento do banco do passageiro', 'zh': '激活副驾座椅加热', 'sig': 'ctrl.seat.passenger_heating', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Desligar a ventilação do banco traseiro esquerdo', 'zh': '关闭左后座椅通风'},
    {'cmd': 'Desligar a ventilação do banco traseiro direito', 'zh': '关闭右后排座椅通风'},
    {'cmd': 'Desligar a ventilação do banco do motorista', 'zh': '关闭主驾座椅通风', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Desligar a ventilação do banco do passageiro', 'zh': '关闭副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['eq', 0], 'kind': 'seat'},
    {'cmd': 'Ligar a ventilação do banco traseiro esquerdo', 'zh': '打开左后排座椅通风'},
    {'cmd': 'Ligar a ventilação do banco traseiro direito', 'zh': '打开右后排座椅通风'},
    {'cmd': 'Ligar a ventilação do banco do motorista', 'zh': '开启主驾座椅通风系统', 'sig': 'ctrl.seat.driver_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Ligar a ventilação do banco do passageiro', 'zh': '开启副驾座椅通风', 'sig': 'ctrl.seat.passenger_ventilation', 'expect': ['ge', 1], 'kind': 'seat'},
    {'cmd': 'Desligar o aquecimento do volante', 'zh': '关闭方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 2], 'kind': 'steer'},
    {'cmd': 'Ligar o aquecimento do volante', 'zh': '打开方向盘加热', 'sig': 'ctrl.steering_wheel.smart_heating_switch', 'expect': ['eq', 1], 'kind': 'steer'},
    {'cmd': 'Fechar a cortina do teto solar', 'zh': '合上天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 0, 'kind': 'sunroof'},
    {'cmd': 'Abrir a cortina do teto solar', 'zh': '打开天窗窗帘', 'sig': 'ctrl.sunroof.shade_percentage', 'expect': 100, 'kind': 'sunroof'},
    {'cmd': 'Abrir o vidro um pouquinho', 'zh': '把车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Abrir um pouquinho os vidros dianteiros', 'zh': '把前排车窗开一条缝'},
    {'cmd': 'Abrir um pouquinho os vidros traseiros', 'zh': '把后排车窗开一条缝'},
    {'cmd': 'Abrir um pouquinho o vidro do motorista', 'zh': '把主驾车窗开一条缝', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['ge', 1], 'kind': 'window'},
    {'cmd': 'Abrir um pouquinho o vidro do passageiro', 'zh': '把副驾车窗开一条缝', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [3, 30]], 'kind': 'window'},
    {'cmd': 'Abrir o vidro até a metade', 'zh': '把车窗降一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Abrir até a metade os vidros dianteiros', 'zh': '打开前排窗户到中间'},
    {'cmd': 'Abrir até a metade os vidros traseiros', 'zh': '打开后排窗户到中间'},
    {'cmd': 'Abrir até a metade o vidro do motorista', 'zh': '把主驾车窗开到一半', 'sig': 'ctrl.window.driver_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Abrir até a metade o vidro do passageiro', 'zh': '把副驾车窗开到一半', 'sig': 'ctrl.window.passenger_ctrl', 'expect': ['range', [40, 60]], 'kind': 'window'},
    {'cmd': 'Ligar o modo push', 'zh': '开启推送模式'},
    {'cmd': 'Desligar o modo reboque', 'zh': '关闭拖曳模式'},
    {'cmd': 'Mostrar a localização atual do carro', 'zh': '告诉我们车辆的当前位置'},
    {'cmd': 'Fechar o mapa', 'zh': '关闭地图'},
    {'cmd': 'Sair da navegação', 'zh': '退出导航'},
    {'cmd': 'Navegar para minha casa', 'zh': '前往我的房源'},
    {'cmd': 'Me leve ao escritório', 'zh': '引导我去办公室'},
    {'cmd': 'Navegar para um posto de recarga rápida', 'zh': '导航至快速电池充电站'},
    {'cmd': 'Navegar para a concessionária MG', 'zh': '前往MG经销商'},
    {'cmd': 'Como chegar a uma casa de penhores', 'zh': '如何前往当铺'},
    {'cmd': 'Navegar para o hospital mais próximo', 'zh': '导航到附近的医院'},
    {'cmd': 'Mostrar o mapa', 'zh': '显示地图'},
    {'cmd': 'Restaurar o mapa ao tamanho padrão', 'zh': '将地图恢复为默认大小'},
    {'cmd': 'Evitar estradas com pedágio', 'zh': '避开收费公路路线'},
    {'cmd': 'Uma rota econômica', 'zh': '一条经济的路线'},
    {'cmd': 'A rota mais rápida', 'zh': '最快捷的路线'},
    {'cmd': 'Mudar para a rota mais curta', 'zh': '更改为最近的路线'},
    {'cmd': 'Reduzir o mapa', 'zh': '地图缩小'},
    {'cmd': 'Reduzir ao mínimo', 'zh': '缩小以最小化'},
    {'cmd': 'Ampliar', 'zh': '放大'},
    {'cmd': 'Ampliar ao máximo', 'zh': '放大以最大化'},
    {'cmd': 'Procurar um banco no caminho', 'zh': '在途中查找银行'},
    {'cmd': 'Marcar o endereço de casa', 'zh': '住址'},
    {'cmd': 'Iniciar a viagem', 'zh': '开始'},
    {'cmd': 'Retornar a última ligação', 'zh': '拨打最后一次回电'},
    {'cmd': 'Ligar para um contato', 'zh': '给联系人振铃'},
    {'cmd': 'Ligar para o celular de Alice Smith', 'zh': '拨打爱丽丝·史密斯的手机号'},
    {'cmd': 'Discar 03009880039029', 'zh': '拨打03009880039029'},
    {'cmd': 'Ligar novamente', 'zh': '再次致电'},
]

# 数字词(档位/数量解析备用)
NUM_WORDS = {'um': 1, 'uma': 1, 'dois': 2, 'duas': 2, 'três': 3, 'quatro': 4, 'cinco': 5, 'seis': 6, 'sete': 7, 'oito': 8, 'nove': 9, 'dez': 10, 'onze': 11, 'doze': 12, 'treze': 13, 'quatorze': 14, 'quinze': 15, 'dezesseis': 16, 'dezessete': 17, 'dezoito': 18, 'dezenove': 19, 'vinte': 20, 'vinte e um': 21, 'trinta': 30, 'trinta e um': 31}

# ---------------- 软判定短语库(匹配【车机应答】) ----------------
# ⚠️ 初值/机翻推测, 未实车校准!
REFUSE_PHRASES = ['não entendi', 'não compreendi', 'não posso', 'impossível', 'desculpe', 'não é suportado', 'não suportado', 'indisponível', 'tente novamente', 'tenta de novo', 'não ouvi', 'não tenho certeza se entendi', 'ainda em desenvolvimento', 'faça manualmente', 'não sei']
REFUSE_WORDS = ['desculpe', 'desculpa', 'poxa']

CONDITION_FAIL = ['nenhuma fonte', 'nenhuma mídia', 'conecte o bluetooth', 'conecte seu telefone', 'nenhum dispositivo conectado', 'não conectado', 'sem rede', 'rede indisponível', 'não instalado', 'não há próxima']

SUCCESS_LAST = '^ok[,.]|^certo[,.]|(?:liguei|desliguei|ajustei|abri|fechei|ativei|desativei|aumentei|diminuí|mudei|salvei)|está agora|pronto|concluído|feito'

BOUNDARY = 'já (?:ligado|desligado|aberto|fechado|no máximo|no mínimo)|no máximo|no mínimo|não posso mais'

GOODBYE = 'tchau|até logo|tenha um bom dia|boa noite|até a próxima'

WAKE_ACK = 'como posso ajudar|em que posso ajudar|estou ouvindo|pode falar|sim,? (como|o quê)|como posso te ajudar'

MISROUTE = []

CANCEL_INTENT = 'cancelar|esqueça|deixa lá|não quero'

DIALOGUE_CANCELLED = 'diálogo (foi )?cancelado|cancelado'

GREET_ONLY = '^(oi|olá|bom dia|boa tarde|boa noite|ei)[.!]?$'

GREET_GENERIC = '^(como posso (te )?ajudar|estou ouvindo|o que posso fazer|sim,? como|às ordens).*$'

GREET_INTENT = 'oi|olá|bom dia|boa tarde|boa noite'
