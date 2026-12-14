# -*- coding: utf-8 -*-
"""批量补译文 —— 把英文基准翻成某个语种, 写进该语种的 commands_<code>.json。

为什么需要它:
  add_case.py 新增的用例在 17 个非英文语种里是 pending(待译, cmd 为空, 不会被朗读)。
  一条条手填不现实; 但"机翻完直接跑"也不行(英文文本配本地音色, ASR 糊成近音串)。
  本脚本负责"机翻草稿"这一段, 译文仍需人工过一遍再进正式批次。

口径(2026-11-05 定):
  · 源语言只有一个: commands_overseas.json 里的 en。其他语种里的 en 字段已被译文覆盖,
    不能当源, 所以一律按 id 从基准表取英文。
  · 各语种独立从英文直翻, 不经过中文(EN->ZH->DE 是两跳误差叠加)。
  · 中文不归本脚本管: zh 由 fill_zh.py 维护(那份是共享的唯一中文), 本脚本绝不改 zh。
  · zh-HK 例外: 它的译文是中文的繁体, 所以从 zh 转, 不从英文翻。

用法:
  python fill_lang.py --list                          # 各语种还差几条
  python fill_lang.py --lang de-DE --ids c193,c194    # 只补指定条目
  python fill_lang.py --lang de-DE --all              # 补该语种全部待译
  python fill_lang.py --all                           # 补全部语种的全部待译
  python fill_lang.py --lang de-DE --ids c193 --set "Fenster ganz oeffnen"   # 人工指定
  python fill_lang.py --lang de-DE --all --dry        # 只打印不落盘
  python fill_lang.py --audit                         # 查同一中文在不同行的译文是否一致

安全措施:
  · 落盘前先备份到 _bak_filllang_<日期>/
  · 已有译文默认不覆盖(要覆盖加 --force)
  · 每条译文过校验(空/回显英文/串到中文/带机型注解/占位符丢失), 不过的不写入, 列出来人工处理
  · 写入后自动提示跑 check_consistency.py
"""
import argparse
import datetime
import glob
import json
import os
import re
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_case import apath, load, save, BASE, lang_files, lang_code_of  # noqa: E402

try:                                    # Windows 控制台打印泰语/阿语会炸, 统一走 UTF-8
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

CONFIG = 'config_overseas.json'

# 语种元信息: 提示词里要用的语言名 + 免费接口的 langpair 码 + 文字体系
LANG_META = {
    'de-DE': ('German (Germany)', 'Deutsch', 'latin', 'de-DE'),
    'fr-FR': ('French (France)', 'français', 'latin', 'fr-FR'),
    'it-IT': ('Italian (Italy)', 'italiano', 'latin', 'it-IT'),
    'es-ES': ('Spanish (Spain)', 'español', 'latin', 'es-ES'),
    'es-MX': ('Spanish (Mexico)', 'español (México)', 'latin', 'es-MX'),
    'es-CL': ('Spanish (Chile)', 'español (Chile)', 'latin', 'es-CL'),
    'pt-BR': ('Brazilian Portuguese', 'português (Brasil)', 'latin', 'pt-BR'),
    'nl-NL': ('Dutch (Netherlands)', 'Nederlands', 'latin', 'nl-NL'),
    'da-DK': ('Danish (Denmark)', 'dansk', 'latin', 'da-DK'),
    'sv-SE': ('Swedish (Sweden)', 'svenska', 'latin', 'sv-SE'),
    'nb-NO': ('Norwegian Bokmål', 'norsk bokmål', 'latin', 'nb-NO'),
    'ru-RU': ('Russian', 'русский', 'cyrillic', 'ru-RU'),
    'th-TH': ('Thai', 'ไทย', 'thai', 'th-TH'),
    'ar-SA': ('Arabic (Saudi Arabia)', 'العربية', 'arabic', 'ar-SA'),
    'ar-AE': ('Arabic (UAE)', 'العربية', 'arabic', 'ar-AE'),
    'he-IL': ('Hebrew', 'עברית', 'hebrew', 'he-IL'),
    'zh-HK': ('Traditional Chinese (Hong Kong)', '繁體中文', 'han', 'zh-TW'),
}
# 不需要翻译的: 英文本身就是源; zh-CN 的译文就是共享中文
SKIP = {'en-GB', 'en-US', 'zh-CN'}

# 2026-11-07: 短词/借词本地词典 —— hello/OK/USB 这类词任何在线接口都可能在
# 某些语种回显或音译(实测 da 'hello' 被原样回显判"没翻"、es 接口返回 'testvalue')。
# 命中直接用, 不联网; 在 translate() 内部处理, GUI/命令行调用方无感。只增不改。
SHORT_LEXICON = {
    'hello': {
        'de-DE': 'Hallo', 'fr-FR': 'Bonjour', 'it-IT': 'Ciao', 'es-ES': 'Hola',
        'es-MX': 'Hola', 'es-CL': 'Hola', 'pt-BR': 'Olá', 'nl-NL': 'Hallo',
        'da-DK': 'Hej', 'sv-SE': 'Hej', 'nb-NO': 'Hei', 'ru-RU': 'Алло',
        'th-TH': 'สวัสดี', 'ar-SA': 'مرحبا', 'ar-AE': 'مرحبا', 'he-IL': 'אהלן',
    },
    'ok': {
        'de-DE': 'OK', 'fr-FR': 'OK', 'it-IT': 'OK', 'es-ES': 'OK', 'es-MX': 'OK',
        'es-CL': 'OK', 'pt-BR': 'OK', 'nl-NL': 'OK', 'da-DK': 'OK', 'sv-SE': 'OK',
        'nb-NO': 'OK', 'ru-RU': 'Хорошо', 'th-TH': 'ตกลง', 'ar-SA': 'حسناً',
        'ar-AE': 'حسناً', 'he-IL': 'בסדר',
    },
}


def lang_file(code):
    return apath('commands_%s.json' % code)


def read_cfg():
    p = apath(CONFIG)
    if not os.path.exists(p):
        return {}
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f) or {}
    except Exception:
        return {}


# ---------------------------------------------------------------- HTTP 很小, 不引第三方

def _post_json(url, payload, headers, timeout=60):
    import urllib.request
    h = {'Content-Type': 'application/json'}
    h.update(headers or {})
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'),
                                 headers=h, method='POST')
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8', 'replace'))


def _get_json(url, timeout=20):
    import urllib.request
    req = urllib.request.Request(url, headers={'User-Agent': 'voicebench/1.0'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8', 'replace'))


def _numbered(text, expect_n):
    got = {}
    for ln in (text or '').splitlines():
        m = re.match(r'\s*(\d+)\s*[.、)]\s*(.+?)\s*$', ln)
        if m:
            got[int(m.group(1))] = m.group(2).strip()
    if len(got) != expect_n:
        return None
    out = [got.get(i + 1, '') for i in range(expect_n)]
    return out if all(out) else None


SYS_TMPL = ("你是车载语音指令翻译助手。把每条英文语音指令翻译成【%(name)s】。"
            "要求：① 用该语言车主实际会说的口语化说法，不要书面语；"
            "② 条数严格一致，一行一条，格式为“序号. 译文”；"
            "③ 不要输出解释、注释、括号说明、引号或空行；"
            "④ 保留专有名词与占位符原样（如 MG、YouTube Music、Bluetooth、<number>、{0}）；"
            "⑤ 只输出译文本身。")


def _openai_batch(chunk, target_name, cfg, hints=None):
    api = (cfg.get('translate_api') or '').strip().lower()
    base = (cfg.get('translate_base_url') or '').strip().rstrip('/')
    key = (cfg.get('translate_api_key') or '').strip()
    model = (cfg.get('translate_model') or 'gpt-4o-mini').strip()
    user = '待翻译（共 %d 条）：\n%s' % (
        len(chunk), '\n'.join('%d. %s' % (i + 1, t) for i, t in enumerate(chunk)))
    sys_msg = SYS_TMPL % {'name': target_name}
    if hints:
        # 术语一致性 > 模型强弱: 同一词在 20 个语种里必须只有一种说法(见 glossary.py)
        sys_msg += '\n⑥ 以下术语必须沿用，不得换同义词：' + '；'.join(hints)
    data = _post_json(base + '/chat/completions', {
        'model': model, 'temperature': 0,
        'messages': [{'role': 'system', 'content': sys_msg},
                     {'role': 'user', 'content': user}],
        # qwen3 系列默认开思考模式, 翻译短句用不着, 还会把 60s 超时拖爆(实测)
        'enable_thinking': False,
    }, {'Authorization': 'Bearer ' + key})
    return _numbered(data['choices'][0]['message']['content'], len(chunk))


def _deepl_batch(chunk, dl_code, cfg):
    base = (cfg.get('translate_base_url') or '').strip().rstrip('/')
    key = (cfg.get('translate_api_key') or '').strip()
    data = _post_json(base + '/v2/translate',
                      {'text': list(chunk), 'target_lang': dl_code.split('-')[0].upper()},
                      {'Authorization': 'DeepL-Auth-Key ' + key})
    out = [t.get('text', '').strip() for t in data.get('translations', [])]
    return out if len(out) == len(chunk) and all(out) else None


def _free_one(text, pair, timeout=15):
    import html as _html
    from urllib.parse import quote
    url = ('https://api.mymemory.translated.net/get?q=%s&langpair=%s'
           % (quote(text or '', safe=''), pair))
    d = _get_json(url, timeout)
    t = ((d.get('responseData') or {}).get('translatedText') or '').strip()
    t = _html.unescape(t)
    if any(k in t.upper() for k in ('MYMEMORY WARNING', 'QUERY LENGTH LIMIT', 'INVALID LANGUAGE')):
        return ''
    return t


# ---------------------------------------------------------------- qwen-mt 专用翻译通道
# 2026-11-07: 阿里云 DashScope qwen-mt-turbo/plus, 92 语种专用翻译模型。
# 术语干预/领域提示走请求体顶层 translation_options 字段(OpenAI SDK 里叫 extra_body,
# 直连 HTTP 时就是顶层 JSON 键) —— 不要借道会改写请求体的代理/网关, 否则参数被静默丢弃。

# LANG_META 里没有的语种码(补中文/回译要用)显式映射
QWEN_LANG_OVERRIDE = {
    'en-GB': 'English', 'en-US': 'English', 'zh-CN': 'Chinese',
    'zh-HK': 'Traditional Chinese',
}


def _qwen_lang_name(code):
    if code in QWEN_LANG_OVERRIDE:
        return QWEN_LANG_OVERRIDE[code]
    meta = LANG_META.get(code)
    if not meta:
        return code
    return meta[0].split(' (')[0]        # 'German (Germany)' -> 'German'


QWEN_DOMAINS = '车载语音控制指令；短句；命令式语气；口语化'


def _qwen_mt_one(text, target, cfg, terms=None, source='English', timeout=40):
    base = (cfg.get('translate_base_url') or '').strip().rstrip('/')
    key = (cfg.get('translate_api_key') or '').strip()
    model = (cfg.get('translate_model') or 'qwen-mt-turbo').strip()
    opts = {'source_lang': source, 'target_lang': target, 'domains': QWEN_DOMAINS}
    if terms:
        opts['terms'] = terms
    data = _post_json(base + '/chat/completions', {
        'model': model, 'temperature': 0,
        'messages': [{'role': 'user', 'content': text}],
        'translation_options': opts,
    }, {'Authorization': 'Bearer ' + key}, timeout=timeout)
    return ((data['choices'][0]['message']['content'] or '')).strip()


def _script_ok(text, target):
    """译文保险丝: 目标语是非拉丁文字时, 译文必须含对应文字。
    治'通用模型收到指令当聊天, 回一大段英文'漏网(实测 cook dinner -> AI 长回答写入中文栏)。"""
    if not text:
        return False
    ranges = {'Chinese': (('\u4e00', '\u9fff'),),
              'Traditional Chinese': (('\u4e00', '\u9fff'),),
              'Thai': (('\u0e00', '\u0e7f'),),
              'Arabic': (('\u0600', '\u06ff'),),
              'Hebrew': (('\u0590', '\u05ff'),),
              'Russian': (('\u0400', '\u04ff'),),
              'Greek': (('\u0370', '\u03ff'),)}
    rg = ranges.get(target)
    if not rg:
        # 拉丁语系: 长度失控或带换行/markdown 的一律拒(正常车控短句绝不会这样)
        return len(text) < 200 and '\n' not in text and '**' not in text
    return any(lo <= c <= hi for lo, hi in rg for c in text)


def _qwen_mt_batch(chunk, code, cfg, terms=None, source='English', log=print, parallel=4):
    """翻译一批。model 为 qwen-mt-* 时走专用通道(逐条+translation_options);
    否则是通用大模型, 自动改走 SYS_TMPL 提示词批量 —— 通用模型不认 translation_options,
    会把指令当用户求助对话(实测回'我是AI不能控车')。"""
    model = (cfg.get('translate_model') or '').strip()
    target = _qwen_lang_name(code)
    if not model.startswith('qwen-mt'):
        res = _openai_batch(chunk, target, cfg)
        if res:
            res = [t if _script_ok(t, target) else '' for t in res]
        return res if res and all(res) else None
    out = [None] * len(chunk)

    def work(i):
        for attempt in (1, 2, 3):
            try:
                t = _qwen_mt_one(chunk[i], target, cfg, terms, source)
                if _script_ok(t, target):
                    out[i] = t
                    return
                log('    [!] qwen-mt 译文不像 %s: %r (第 %d 次)' % (target, t[:40], attempt))
            except Exception as e:
                log('    [!] qwen-mt %s: %s (第 %d 次)'
                    % (target, type(e).__name__ + ': ' + str(e)[:80], attempt))
            time.sleep(1.0 * attempt)

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=parallel) as ex:
        list(ex.map(work, range(len(chunk))))
    return out if all(out) else None


# ---------------------------------------------------------------- 回译自检
# 治"结构校验全过但语义反了"的译文(实测 nl 'daag'=再见 被当 hello 写入)。
# 译文翻回英文和源句比对词覆盖率, 低于阈值报警; 只报警不拦, 硬拦由调用方 --strict 决定。

# 英文停用词(回译比对时剔除, 虚词会虚高相似度); on/off/up/down/open/close 这类
# 开关方向词绝不进停用词 —— 它们翻反了就是功能反了(实测 off 翻成 on, 词集法抓不住)
EN_STOP = {'the', 'a', 'an', 'to', 'of', 'my', 'me', 'for', 'please', 'and',
           'at', 'in', 'is', 'it', 'that', 'this'}
# 开关/方向词: 源句里有而回译里没有 => 必报警
DIRECTION_WORDS = {'on', 'off', 'up', 'down', 'open', 'close', 'increase',
                   'decrease', 'raise', 'lower', 'start', 'stop'}


def _en_norm(s):
    s = re.sub(r'[^\w\s]', ' ', (s or '').lower())
    return set(w for w in s.split() if w and w not in EN_STOP)


def _back_similar(src, back):
    """返回 (覆盖率, 是否必报)。覆盖率 = 停用词过滤后源关键词被回译命中的比例;
    开关方向词源有回译无 => 必报(语义反了)。"""
    a, b = _en_norm(src), _en_norm(back)
    if not a or not b:
        return 0.0, True
    cov = len(a & b) / float(len(a))
    miss_dir = (DIRECTION_WORDS & a) - b
    return cov, bool(miss_dir)


def _back_openai(chunk, code, cfg):
    """回译走通用模型(提示词路径)。专用通道 translation_options 通用模型不认,
    会把译文当求助对话执行(实测回译出来一段'我是语言模型')。"""
    name = _qwen_lang_name(code)
    sys_msg = ("你是车载语音指令回译助手。把每条【%s】语音指令翻译回英文。"
               "要求：条数严格一致，一行一条，格式“序号. 译文”；"
               "不要输出解释、注释或空行；只输出译文本身。" % name)
    user = '待回译（共 %d 条）：\n%s' % (
        len(chunk), '\n'.join('%d. %s' % (i + 1, t) for i, t in enumerate(chunk)))
    base = (cfg.get('translate_base_url') or '').strip().rstrip('/')
    key = (cfg.get('translate_api_key') or '').strip()
    model = (cfg.get('translate_model') or 'qwen-mt-turbo').strip()
    data = _post_json(base + '/chat/completions', {
        'model': model, 'temperature': 0, 'enable_thinking': False,
        'messages': [{'role': 'system', 'content': sys_msg},
                     {'role': 'user', 'content': user}],
    }, {'Authorization': 'Bearer ' + key})
    return _numbered(data['choices'][0]['message']['content'], len(chunk))


def back_check_batch(cids, srcs, gots, code, cfg, log=print, threshold=0.55):
    """回译自检。返回可疑列表 [(cid, sim, back, src)]。
    仅 qwen-mt 通道启用(免费接口回译也是垃圾进垃圾出); 词典命中的条目跳过
    (hello->Hej 回译必像 hi, 属正常误报)。"""
    api = (cfg.get('translate_api') or '').strip().lower()
    if api not in ('qwen-mt', 'dashscope', 'qwen'):
        return []
    idx = []
    for k, (s, t) in enumerate(zip(srcs, gots)):
        if not (t or '').strip():
            continue
        lex = SHORT_LEXICON.get((s or '').strip().lower(), {}).get(code)
        if lex and lex == (t or '').strip():
            continue
        idx.append(k)
    if not idx:
        return []
    model = (cfg.get('translate_model') or '').strip().lower()
    if model.startswith('qwen-mt'):
        backs = _qwen_mt_batch([gots[k] for k in idx], 'en-GB', cfg, None,
                               source=_qwen_lang_name(code), log=log)
    else:
        backs = _back_openai([gots[k] for k in idx], code, cfg)
    if not backs:
        log('    [回译] 回译请求失败, 本批跳过自检')
        return []
    out = []
    for k, back in zip(idx, backs):
        sim, must = _back_similar(srcs[k], back)
        if sim < threshold or must:
            out.append((cids[k], round(sim, 2), (back or '')[:40], srcs[k]))
            log('    [回译存疑] %-6s 相似度=%.2f%s 源=%r 回译=%r'
                % (cids[k], sim, '(开关方向词缺失)' if must else '',
                   srcs[k], (back or '')[:40]))
    return out


# ---------------------------------------------------------------- 校验

CJK = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf]')
META = re.compile(r'(译文|翻译[:：]|translation[:：]|here is|以下是|\(.*?\)|（.*?）)', re.I)
TOKEN = re.compile(r'<\w+>|\{\d*\}|%\d*[sd]')
# 2026-11-07: 免费接口(MyMemory)偶发回显占位/错误串, 之前能直接混进语料
#   (实测 en->es 返回 'testvalue' 被当正常译文写入)
GARBAGE = re.compile(
    r'^(test\s*value|no query specified|please select two distinct languages'
    r'|query length limit exceeded|invalid language pair|translation unavailable)$', re.I)
# 阿拉伯语 Presentation Forms-B (U+FB50–FDFF / FE70–FEFF): 视觉字形, 不是标准字母,
#   神经语音朗读/车机 ASR 都会崩(实测 'ﻼﻫﺍ' 就是 hello 的字形编码)
PRESENTATION = re.compile(r'[\uFB50-\uFDFF\uFE70-\uFEFF]')

PROPER = ('MG', 'IM', 'YouTube', 'YouTube Music', 'Bluetooth', 'Apple CarPlay',
          'Android Auto', 'Spotify', 'USB', 'AM', 'FM', 'GPS', 'AC', 'A/C')


def validate(src, got, code):
    """返回 (ok, 原因)。宁可拦下来人工看一眼, 也别把坏译文写进去。"""
    t = (got or '').strip()
    if not t:
        return False, '空译文'
    if GARBAGE.match(t):
        return False, '接口返回占位/错误串'
    if PRESENTATION.search(t):
        return False, '阿语字形编码(Presentation Forms), 要标准阿拉伯字母'
    meta = LANG_META.get(code)
    script = meta[2] if meta else 'latin'
    if script not in ('han',) and CJK.search(t):
        return False, '串到中文了'
    if t.lower() == (src or '').strip().lower():
        return False, '和英文原文一样(没翻)'
    if re.match(r'^\s*\d+\s*[.、)]', t):
        return False, '带序号残留'
    if META.search(t) and script != 'han':
        return False, '带注解/括号说明'
    if len(t) > 4 * max(len(src), 12):
        return False, '长度异常(疑似解释)'
    miss = [x for x in TOKEN.findall(src or '') if x not in t]
    if miss:
        return False, '占位符丢失: %s' % ','.join(miss)
    for p in PROPER:                     # 专名必须原样保留(大小写不敏感比对)
        if p in (src or '') and p.lower() not in t.lower():
            return False, '专名丢失: %s' % p
    return True, ''


# ---------------------------------------------------------------- 翻译调度

def translate(chunk, code, cfg, provider=None, log=print):
    """一次翻一批。返回 (译文列表 or None, 错误信息)。"""
    api = (provider or cfg.get('translate_api') or 'free').strip().lower()
    meta = LANG_META.get(code)
    if not meta:
        return None, '未知语种 %s' % code
    name, _native, _script, pair = meta
    # 短词词典: 命中直接用, 不联网(2026-11-07 加)
    out = [None] * len(chunk)
    pending_idx = []
    for i, t in enumerate(chunk):
        hit = SHORT_LEXICON.get((t or '').strip().lower(), {}).get(code)
        if hit:
            out[i] = hit
        else:
            pending_idx.append(i)
    if not pending_idx:
        return out, ''
    sub = [chunk[i] for i in pending_idx]
    # 术语提示: 只挑这批句子里真用到的词。免费接口/DeepL 不支持提示词, 跳过即可。
    hints = []
    term_pairs = []                      # qwen-mt 用结构化 terms
    try:
        import glossary as _gl
        bag = set()
        for t in sub:
            for en, want in _gl.for_text(t, code):
                bag.add('%s = %s' % (en, want))
                term_pairs.append({'source': en, 'target': want})
        hints = sorted(bag)
    except Exception:
        hints = []
    for attempt in (1, 2, 3):
        try:
            _model = (cfg.get('translate_model') or '').strip().lower()
            if api in ('qwen-mt', 'dashscope', 'qwen') and _model.startswith('qwen-mt'):
                # 专用翻译模型(qwen-mt-plus/flash): 术语/领域走 translation_options 参数
                res = _qwen_mt_batch(sub, code, cfg, term_pairs, log=log)
                if res and len(res) == len(sub) and all(res):
                    for i, t in zip(pending_idx, res):
                        out[i] = t
                    return out, ''
                log('    [!] 第 %d 次返回条数不符, 重试' % attempt)
            elif api in ('qwen-mt', 'dashscope', 'qwen'):
                # 阿里云 Key + 通用模型(qwen3.5-flash 等): 走提示词批量, 别用
                # translation_options —— 通用模型不认, 会把指令当求助对话执行(实测)
                res = _openai_batch(sub, name, cfg, hints)
                if res and len(res) == len(sub):
                    for i, t in zip(pending_idx, res):
                        out[i] = t
                    return out, ''
                log('    [!] 第 %d 次返回条数不符, 重试' % attempt)
            elif api in ('free', 'mymemory', '免费'):
                out = []
                for t in chunk:
                    got = _free_one(t, 'en|%s' % pair)
                    out.append(got)
                    time.sleep(0.35)
                return out, ''
            if api == 'deepl':
                res = _deepl_batch(sub, pair, cfg)
            else:
                res = _openai_batch(sub, name, cfg, hints)
            if res and len(res) == len(sub):
                for i, t in zip(pending_idx, res):
                    out[i] = t
                return out, ''
            log('    [!] 第 %d 次返回条数不符, 重试' % attempt)
        except Exception as e:
            log('    [!] %s: %s (第 %d 次)' % (type(e).__name__, str(e)[:90], attempt))
        time.sleep(1.2 * attempt)
    return None, '连续 3 次失败'


def zh_hk_batch(chunk, cfg, provider=None, log=print):
    """zh-HK: 从中文转繁体(不从英文重翻, 否则与 zh-CN 语义分叉)。"""
    api = (provider or cfg.get('translate_api') or 'free').strip().lower()
    if api in ('free', 'mymemory', '免费'):
        out = []
        for t in chunk:
            out.append(_free_one(t, 'zh-CN|zh-TW'))
            time.sleep(0.35)
        return out, ''
    base = (cfg.get('translate_base_url') or '').strip().rstrip('/')
    key = (cfg.get('translate_api_key') or '').strip()
    model = (cfg.get('translate_model') or 'gpt-4o-mini').strip()
    user = '\n'.join('%d. %s' % (i + 1, t) for i, t in enumerate(chunk))
    data = _post_json(base + '/chat/completions', {
        'model': model, 'temperature': 0,
        'messages': [{'role': 'system', 'content':
                      '把下面每条简体中文车载指令转成香港繁体中文，用词按港式习惯'
                      '（空调→冷氣、后视镜→倒後鏡）。一行一条，格式“序号. 译文”，不要解释。'},
                     {'role': 'user', 'content': user}],
    }, {'Authorization': 'Bearer ' + key})
    res = _numbered(data['choices'][0]['message']['content'], len(chunk))
    return (res, '') if res else (None, '返回条数不符')


# ---------------------------------------------------------------- 主流程

def pending_ids(rows):
    return [r.get('id') for r in rows
            if isinstance(r, dict) and (not (r.get('cmd') or '').strip() or r.get('pending'))]


def run_lang(code, ids, cfg, args, base_by_id):
    path = lang_file(code)
    if not os.path.exists(path):
        print('  [跳过] %s 没有对应文件' % code)
        return 0, 0
    rows = load(path)
    by_id = {r.get('id'): r for r in rows if isinstance(r, dict)}
    todo = [i for i in ids if i in by_id]
    if not todo:
        return 0, 0
    if code == 'zh-HK':
        src = {i: (base_by_id.get(i) or {}).get('zh', '') for i in todo}
        empty = [i for i in todo if not (src[i] or '').strip()]
        if empty:
            print('  [跳过] zh-HK: 这些条目还没有中文, 先跑 fill_zh.py --list: %s'
                  % ', '.join(empty[:6]))
            todo = [i for i in todo if i not in empty]
            if not todo:
                return 0, 0
        src_name = 'zh'
    else:
        src = {i: (base_by_id.get(i) or {}).get('en', '') for i in todo}
        src_name = 'en'
    bad_src = [i for i in todo if not (src[i] or '').strip()]
    if bad_src:
        print('  [跳过] %s: 基准表里没有英文原文: %s' % (code, ', '.join(bad_src[:6])))
        todo = [i for i in todo if i not in bad_src]
        if not todo:
            return 0, 0

    print('  %s: %s 条 (源: %s)' % (code, len(todo), src_name))
    ok_n, bad, gloss_warn = 0, [], []
    BATCH = 40 if (args.provider or cfg.get('translate_api')) in ('free', 'mymemory', '免费') else 10
    for si in range(0, len(todo), BATCH):
        chunk_ids = todo[si:si + BATCH]
        chunk = [src[i] for i in chunk_ids]
        if args.dry:
            for cid, t in zip(chunk_ids, chunk):
                print('    %-6s %s' % (cid, t[:70]))
            continue
        if code == 'zh-HK':
            res, err = zh_hk_batch(chunk, cfg, args.provider)
        else:
            res, err = translate(chunk, code, cfg, args.provider)
        if res is None:
            print('    [中止] %s' % err)
            bad.extend((c, '请求失败: %s' % err) for c in chunk_ids)
            break
        # 回译自检(2026-11-07): 结构校验看不见语义反/漏翻, 翻回英文比对词覆盖率。
        # 阈值默认 0.55; --strict 时未过的按"未写入"处理, 默认只报警不拦。
        good = [(cid, s, t) for cid, s, t in zip(chunk_ids, chunk, res)
                if validate(s, t, code)[0]]
        if good and not args.dry:
            sus = back_check_batch([g[0] for g in good], [g[1] for g in good],
                                   [g[2] for g in good], code, cfg,
                                   log=print, threshold=args.back_threshold)
            sus_ids = {x[0] for x in sus}
        else:
            sus_ids = set()
        for cid, s, t in zip(chunk_ids, chunk, res):
            if cid in sus_ids:
                why = '回译自检未过(阈值 %.2f, 见上方日志)' % args.back_threshold
                if args.strict:
                    bad.append((cid, why))
                    continue
            good, why = validate(s, t, code)
            if not good:
                bad.append((cid, '%s | %r' % (why, (t or '')[:50])))
                continue
            # 术语只提示不拦截: 存量译文本身可能就不统一, 拦下来会堵住整批补译
            try:
                import glossary as _gl
                miss = _gl.check(s, t, code)
            except Exception:
                miss = []
            if miss:
                gloss_warn.append((cid, miss[0][1], (t or '')[:40]))
            r = by_id[cid]
            r['en'] = t                     # 本项目的约定: 非英文文件的 en 就是译文
            r['cmd'] = t
            r.pop('pending', None)
            ok_n += 1
            if args.verbose:
                print('    %-6s %s' % (cid, t[:70]))

    if not args.dry and ok_n:
        if args.backup:
            bak = apath('_bak_filllang_%s' % datetime.date.today().strftime('%Y%m%d'))
            os.makedirs(bak, exist_ok=True)
            shutil.copy2(path, os.path.join(bak, os.path.basename(path)))
        save(path, rows)
    for cid, why in bad:
        print('    [未写入] %-6s %s' % (cid, why))
    for cid, want, t in gloss_warn[:8]:
        print('    [术语] %-6s 未沿用 %r: %r' % (cid, want, t))
    if len(gloss_warn) > 8:
        print('    [术语] 另有 %d 条, 跑 python glossary.py --audit 看全量' % (len(gloss_warn) - 8))
    return ok_n, len(bad)


def audit():
    """同一句中文在不同语种文件里译文不一致 -> 术语漂移。只报告, 不改。"""
    base = load(apath(BASE))
    zh2id = {}
    for r in base:
        z = (r.get('zh') or '').strip()
        if z:
            zh2id.setdefault(z, []).append(r.get('id'))
    dup = {z: ids for z, ids in zh2id.items() if len(ids) > 1}
    print('基准表 %d 条, 中文重复的语义组 %d 组' % (len(base), len(dup)))
    if dup:
        for z, ids in list(dup.items())[:10]:
            print('  %r -> %s' % (z, ','.join(ids)))
    total = 0
    for p in lang_files():
        code = lang_code_of(p)
        if code in SKIP or code not in LANG_META:
            continue
        rows = {r.get('id'): r for r in load(p) if isinstance(r, dict)}
        drift = []
        for z, ids in dup.items():
            vals = {(rows.get(i) or {}).get('cmd') or '' for i in ids if i in rows}
            vals = {v for v in vals if v.strip()}
            if len(vals) > 1:
                drift.append((z, ids, vals))
        if drift:
            print('  [%s] %d 组译文不一致:' % (code, len(drift)))
            for z, ids, vals in drift[:5]:
                print('     %r: %s' % (z, ' / '.join(sorted(vals))[:120]))
        total += len(drift)
    print('\n合计漂移组: %d' % total)


def main():
    ap = argparse.ArgumentParser(description='批量补译文（英文 -> 单语种）')
    ap.add_argument('--list', action='store_true', help='各语种还差几条')
    ap.add_argument('--audit', action='store_true', help='查同一中文的译文是否一致')
    ap.add_argument('--lang', help='语种代码，如 de-DE；可逗号分隔多个')
    ap.add_argument('--all', action='store_true', help='所有语种（配合 --ids 或全部待译）')
    ap.add_argument('--ids', help='指定 id，逗号分隔；默认取全部待译')
    ap.add_argument('--set', dest='set_text', help='人工指定译文（只配 1 个 id + 1 个语种）')
    ap.add_argument('--force', action='store_true', help='已有译文也覆盖')
    ap.add_argument('--provider', choices=['openai', 'deepl', 'free'], help='临时换接口')
    ap.add_argument('--back-threshold', type=float, default=0.55,
                    help='回译自检相似度阈值(默认 0.55, 低于则报警)')
    ap.add_argument('--strict', action='store_true',
                    help='回译自检未过的按"未写入"处理(默认只报警不拦)')
    ap.add_argument('--dry', action='store_true', help='只打印, 不落盘')
    ap.add_argument('--verbose', action='store_true', help='逐条打印译文')
    ap.add_argument('--no-backup', dest='backup', action='store_false', help='不备份')
    a = ap.parse_args()
    a.backup = getattr(a, 'backup', True)

    base = load(apath(BASE))
    base_by_id = {r.get('id'): r for r in base}

    if a.audit:
        audit()
        return 0

    # --list: 每个语种缺多少
    if a.list or (not a.lang and not a.all and not a.ids):
        print('%-10s %6s  %s' % ('代码', '待译', 'id'))
        tot = 0
        for p in lang_files():
            code = lang_code_of(p)
            if code in SKIP:
                continue
            rows = load(p)
            ids = pending_ids(rows)
            tot += len(ids)
            hint = '' if code in LANG_META else '   (无语言元信息, 不支持自动翻译)'
            print('%-10s %6d  %s%s' % (code, len(ids),
                                       ', '.join(ids[:8]) + (' …' if len(ids) > 8 else ''),
                                       hint))
        print('\n待译合计: %d' % tot)
        if tot:
            print('补法: python fill_lang.py --lang de-DE --all --dry   （先试跑看效果）')
        return 0

    cfg = read_cfg()
    api = (a.provider or cfg.get('translate_api') or 'free').lower()
    if api not in ('free', 'mymemory', '免费'):
        if not (cfg.get('translate_api_key') or '').strip():
            print('[!] 当前接口 %s 没有配 API Key，先看「翻译设置」或改用 --provider free' % api)
            return 2
    print('接口: %s  模型: %s' % (api, cfg.get('translate_model', '-')))

    codes = []
    if a.all:
        for p in lang_files():
            c = lang_code_of(p)
            if c not in SKIP:
                codes.append(c)
    if a.lang:
        codes = [x.strip() for x in a.lang.split(',') if x.strip()]
    codes = [c for c in codes if c not in SKIP]

    ids = None
    if a.ids:
        ids = [x.strip() for x in a.ids.split(',') if x.strip()]
        unknown = [i for i in ids if i not in base_by_id]
        if unknown:
            print('[!] 基准表里没有这些 id: %s' % ', '.join(unknown))
            return 2

    ok_total, bad_total = 0, 0
    for code in codes:
        if code not in LANG_META:
            print('  [跳过] %s 没有语言元信息，无法自动翻译' % code)
            continue
        # --set 是人工指定的译文, 不受"是否待译"限制(常用于改机翻不对的那条)
        if a.set_text:
            if len(codes) != 1 or not ids or len(ids) != 1:
                print('--set 只能配 1 个语种 + 1 个 id'); return 2
            path = lang_file(code)
            rows_all = load(path)
            hit = False
            for r in rows_all:
                if r.get('id') == ids[0]:
                    r['en'] = a.set_text
                    r['cmd'] = a.set_text
                    r.pop('pending', None)
                    hit = True
            if not hit:
                print('  %s 里没有 %s' % (code, ids[0])); return 2
            if not a.dry:
                save(path, rows_all)
            print('  %s %s <- %r%s' % (code, ids[0], a.set_text, '（试跑，未落盘）' if a.dry else ''))
            ok_total += 1
            continue
        rows = load(lang_file(code)) if os.path.exists(lang_file(code)) else []
        if ids is None:
            todo = pending_ids(rows)
        else:
            by_id = {r.get('id'): r for r in rows if isinstance(r, dict)}
            todo = [i for i in ids
                    if i in by_id and (a.force or (not (by_id[i].get('cmd') or '').strip()
                                                   or by_id[i].get('pending')))]
        if not todo:
            print('  %s 没有待译条目' % code)
            continue
        ok, bad = run_lang(code, todo, cfg, a, base_by_id)
        ok_total += ok
        bad_total += bad

    if a.dry:
        print('\n[试跑] 未写入任何文件。去掉 --dry 才落盘。')
        return 0
    print('\n完成: 写入 %d 条, 未写入 %d 条' % (ok_total, bad_total))
    if ok_total:
        print('下一步: python check_consistency.py   # 确认 20 语种结构仍对齐')
        print('       译文仍是机翻草稿, 进正式批次前请人工过一遍(尤其 ar/he/th)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
