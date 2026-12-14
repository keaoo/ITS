# -*- coding: utf-8 -*-
"""术语表 —— 让同一个车控词在 20 个语种里只有一种说法。

为什么需要:
  机翻最容易出的问题不是"翻错", 而是"翻得不一样": 同一句「座椅加热」,
  de-DE 这行是 Sitzheizung、下一行变成 Sitzheizung vorne、再过一条成了 Heizung。
  单条看都能用, 合起来就是一个语种里三套叫法 —— 真车 ASR 和人工核对都会被拖死。
  术语一致性比换更贵的翻译模型有效得多(见 SKILL.md)。

怎么来:
  `--build` 不靠人工瞎写, 而是从**已有 194 条语料反推**: 找出英文含某词的全部用例,
  看这些用例在各语种里共用的最长片段。它反映的是"你已经认可的译法", 锁定它。
  覆盖率不足 70% 或精确率不足 80% 的不收录(说明该语料本身说法就不统一, 先别锁)。

怎么用:
  python glossary.py --build            # 从语料反推并写 glossary.json(备份旧的)
  python glossary.py --audit            # 查现有译文有没有违反术语表
  python glossary.py --show             # 看当前术语表

fill_lang.py 会自动读本表: 翻 openai/deepl 时把术语塞进提示词, 机翻结果若没沿用
术语会被列到「术语待确认」里(不拦住写入, 因为存量译文本身可能就不统一)。
"""
import argparse
import datetime
import json
import os
import re
import shutil
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_case import apath, load as load_json_file, BASE, lang_code_of, lang_files  # noqa: E402
from fill_lang import LANG_META  # noqa: E402

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

GLOSSARY = 'glossary.json'

# 候选英文词(车控高频)。只做起点, 反推时以语料为准: 语料里不出现的词根本不收录。
CANDIDATES = [
    ('air conditioning', '空调'),
    ('air conditioner', '空调'),
    ('seat heating', '座椅加热'),
    ('seat ventilation', '座椅通风'),
    ('seat', '座椅'),
    ('sunroof', '天窗'),
    ('window', '车窗'),
    ('wiper', '雨刷'),
    ('temperature', '温度'),
    ('fan', '风扇'),
    ('volume', '音量'),
    ('navigation', '导航'),
    ('music', '音乐'),
    ('radio', '收音机'),
    ('map', '地图'),
    ('bluetooth', '蓝牙'),
    ('fog light', '雾灯'),
    ('headlight', '大灯'),
    ('recycle', '内循环'),
]

# 人工修订: 反推不出来的(动词干扰/语料本身两种说法)由这里兜底, 优先级最高。
# 依据是语料里 "Open window / Close window" 两行的公共名词(见 2026-11-05 快照)。
MANUAL = {
    'window': {
        'ar-AE': 'النافذة', 'ar-SA': 'النافذة', 'da-DK': 'rude', 'de-DE': 'fenster',
        'es-CL': 'ventanilla', 'es-ES': 'ventanilla', 'es-MX': 'ventanilla',
        'fr-FR': 'fenêtre', 'he-IL': 'חלון', 'it-IT': 'finestrino', 'nb-NO': 'vindu',
        'nl-NL': 'raam', 'pt-BR': 'vidro', 'ru-RU': 'окно', 'sv-SE': 'ruta',
        'th-TH': 'กระจก',
    },
    'temperature': {'ar-AE': 'درجة الحرارة', 'ar-SA': 'درجة الحرارة'},
    'fan': {'ar-AE': 'سرعة المروحة', 'ar-SA': 'سرعة المروحة'},
}


# ---------------------------------------------------------------- 存取

def load():
    p = apath(GLOSSARY)
    if not os.path.exists(p):
        return {'terms': []}
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def save(data):
    p = apath(GLOSSARY)
    if os.path.exists(p):
        bak = apath('_bak_glossary')
        os.makedirs(bak, exist_ok=True)
        shutil.copyfile(p, os.path.join(bak, 'glossary_%s.json'
                                        % datetime.datetime.now().strftime('%Y%m%d_%H%M%S')))
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)


def terms_of(data=None):
    return (data or load()).get('terms', [])


# ---------------------------------------------------------------- 反推

STOP = {'the', 'a', 'an', 'to', 'of', 'my', 'your', 'in', 'on', 'at', 'is', 'it', 'and',
        'for', 'with', 'by', 'from', 'please', 'del', 'de', 'la', 'el', 'los', 'las',
        'le', 'les', 'des', 'du', 'der', 'die', 'das', 'dem', 'den', 'il', 'lo', 'gli',
        'i', 'o', 'os', 'as', 'um', 'uma', 'een', 'het', 'en', 'ett', 'og', 'på', 'til',
        'den', 'det', 'och', 'att', 'den', 'naar', 'voor', 'van'}


# 车控指令里的动词。术语必须是名词: 德语 window 的反推结果会锁成
# 'öffnen'(打开) —— 覆盖率也高, 但它描述的是动作, 拿它当术语会误导后续翻译。
VERBS = {
    'open', 'close', 'set', 'turn', 'increase', 'decrease', 'navigate', 'play', 'call',
    'dial', 'raise', 'lower', 'adjust', 'switch', 'start', 'stop',
    'öffnen', 'schließen', 'einschalten', 'ausschalten', 'erhöhen', 'verringern',
    'senken', 'einstellen', 'navigiere', 'spiele', 'stelle',
    'abrir', 'abre', 'cerrar', 'cierra', 'subir', 'bajar', 'aumentar', 'disminuir',
    'encender', 'apagar', 'poner', 'navegar',
    'ouvrir', 'ouvre', 'fermer', 'ferme', 'augmenter', 'diminuer', 'allumer', 'éteindre',
    'apri', 'aprire', 'chiudi', 'chiudere', 'aumenta', 'diminuisci', 'accendi', 'spegni',
    'aumente', 'diminua', 'ligue', 'desligue', 'fechar', 'feche',
    'openen', 'sluiten', 'sluit', 'verhoog', 'verlaag',
    'öppna', 'stäng', 'åpne', 'lukk', 'skru', 'øk', 'senk',
    'открой', 'закрой', 'включи', 'выключи', 'увеличь', 'уменьши',
    'افتح', 'أغلق', 'اغلق', 'شغل', 'أوقف', 'اوقف', 'قم', 'اضبط',
    'פתח', 'סגור', 'הפעל', 'כבה',
    'เปิด', 'ปิด', 'เพิ่ม', 'ลด',
}


def _is_verb(s):
    return s.strip().lower() in VERBS


def _chunks(text, script):
    """把一段译文拆成可比片段。

    拉丁系/阿拉伯/希伯来按词(1~3 词) —— 按字切会把阿语单词切碎(انتقل -> انتق);
    汉字/泰语按字(2~6 字) —— 它们没有空格, 只能按字。
    """
    t = (text or '').lower().strip()
    if not t:
        return set()
    if script in ('han', 'thai'):
        out = set()
        for n in range(2, 7):
            for i in range(0, max(0, len(t) - n + 1)):
                s = t[i:i + n].strip()
                if s and ' ' not in s:
                    out.add(s)
        return out
    words = re.findall(r"[^\W_]+", t)
    out = set()
    for n in (1, 2, 3):
        for i in range(0, max(0, len(words) - n + 1)):
            out.add(' '.join(words[i:i + n]))
    return out


def _trim(s):
    """去掉两头的介词/冠词: 'del asiento' -> 'asiento'。"""
    w = s.split()
    while len(w) > 1 and w[0] in STOP:
        w.pop(0)
    while len(w) > 1 and w[-1] in STOP:
        w.pop()
    return ' '.join(w)


def _derive(rows_by_code, hits, code):
    """在命中英文词的那些用例里, 找出该语种共用的片段。返回 (片段, 覆盖率)。

    判据不是"最长", 而是"最能区分": 该片段在命中句里出现得多、在无关句里出现得少。
    只按最长取, 德语 window 会锁成 'öffnen'(打开) —— 覆盖率也高, 但它不是术语。
    """
    meta = LANG_META.get(code)
    if not meta or code in ('zh-CN', 'zh-HK'):
        return None, 0.0
    script = meta[2]
    texts = [(r.get('cmd') or r.get('en') or '') for r in hits]
    texts = [t for t in texts if (t or '').strip()]
    if len(texts) < 3:
        return None, 0.0
    total = len(texts)
    cnt = Counter()
    for t in texts:
        for c in _chunks(t, script):
            cnt[c] += 1
    # 反证集: 不含该英文词的用例
    hit_ids = {id(r) for r in hits}
    other = [r for r in rows_by_code if id(r) not in hit_ids]
    n_other = max(len(other), 1)
    other_cnt = Counter()
    for t in [(r.get('cmd') or r.get('en') or '') for r in other]:
        for c in _chunks(t, script):
            other_cnt[c] += 1
    best, best_score = None, None
    cands = []
    for c, n in cnt.items():
        cov = n / total
        if cov < 0.7:
            continue
        c = _trim(c)
        if _is_verb(c):                    # 动词不是术语
            continue
        if len(c) < 3 or (script not in ('han', 'thai') and len(c) < 4 and ' ' not in c):
            continue
        fp = other_cnt.get(c, 0) / n_other
        if fp > 0.35 or cov - fp < 0.4:     # 只在命中句里突出, 才算术语
            continue
        cands.append((c, cov, fp))
    if not cands:
        return None, 0.0
    best, bcov, bfp = max(cands, key=lambda x: (round(x[1] - x[2], 3), len(x[0])))
    # 阿语/希伯来: 术语常被拆成两个词(درجة / الحرارة), 覆盖接近时取更长的词组
    if script in ('arabic', 'hebrew'):
        near = [x for x in cands if (x[1] - x[2]) >= (bcov - bfp) * 0.9]
        best, bcov, bfp = max(near, key=lambda x: len(x[0].split()))
    return best, round(bcov - bfp, 2)


def build(min_hits=3):
    base = load_json_file(apath(BASE))
    files = {}
    for p in lang_files():
        files[lang_code_of(p)] = load_json_file(p)

    out = []
    for en, zh in CANDIDATES:
        hits = [r for r in base if en in (r.get('en') or '').lower()]
        if len(hits) < min_hits:
            continue
        ids = {r.get('id') for r in hits}
        tr = {c: {'t': v, 'cov': 1.0, 'src': 'manual'}
              for c, v in MANUAL.get(en, {}).items()}
        for code, rows in files.items():
            if code in ('en-GB', 'zh-CN', 'zh-HK') or code in tr:
                continue
            sub = [r for r in rows if r.get('id') in ids and not r.get('pending')]
            if len(sub) < min_hits:
                continue
            got, cov = _derive(rows, sub, code)
            if got:
                tr[code] = {'t': got, 'cov': cov}
        if not tr or (len(tr) < 5 and en not in MANUAL):   # 证据太少, 锁了反而误导
            continue
        out.append({'en': en, 'zh': zh, 'n': len(hits), 'tr': tr})

    data = {'updated': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
            'note': '由 glossary.py --build 从现有语料反推; 人工修订后以本文件为准',
            'terms': out}
    save(data)
    print('已写 %s: %d 个术语' % (GLOSSARY, len(out)))
    for t in out:
        sample = ', '.join('%s=%s' % (k, v['t']) for k, v in list(t['tr'].items())[:4])
        print('  %-16s 命中%2d条  %s …' % (t['en'], t['n'], sample))
    thin = [t['en'] for t in out if len(t['tr']) < 10]
    if thin:
        print('  [提示] 这些术语只有不足 10 个语种能反推出稳定说法: %s' % ', '.join(thin))
    return 0


# ---------------------------------------------------------------- 查询与校验

def for_text(text, code, data=None):
    """这条英文用到了哪些术语 -> [(en, 该语种应出现的片段)]。"""
    t = (text or '').lower()
    out = []
    for term in terms_of(data):
        if term['en'] in t:
            got = (term.get('tr') or {}).get(code)
            if got:
                out.append((term['en'], got['t']))
    return out


def check(src, got, code, data=None):
    """译文有没有沿用术语。返回缺失的 [(en, 期望片段)]。"""
    return [(en, want) for en, want in for_text(src, code, data)
            if not matches(want, got)]


def _norm(s):
    """归一化: 大小写、连字符、标点、阿语/希伯来语的粘着前缀。"""
    t = (s or '').lower().replace('-', ' ').replace('_', ' ')
    t = re.sub(r'[.,!?;:()\[\]"“”\'’]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    out = []
    for w in t.split(' '):
        if re.match(r'^[\u0600-\u06ff]', w):        # 阿语: 去掉定冠词 ال
            w = re.sub(r'^ال', '', w)
        elif re.match(r'^[\u0590-\u05ff]', w):      # 希伯来语: 去掉 ה/ב/ל/מ/ש 前缀
            w = re.sub(r'^[הבלמשׁ]', '', w) if len(w) > 4 else w
        out.append(w)
    return ' '.join(w for w in out if w)


def matches(want, got):
    """术语算不算"沿用了"。术语是名词片段, 会被变格/加冠词/连字符改写,
    所以按"核心词是否出现"判断, 而不是整串严格相等。"""
    w, g = _norm(want), _norm(got)
    if not w:
        return True
    if w in g:
        return True
    gwords = g.split(' ')
    for tok in w.split(' '):
        if len(tok) >= 4 and tok in g:
            return True                             # 拉丁/阿语: 核心词出现即可
        if len(tok) >= 4 and any(gw.startswith(tok[:max(5, len(tok) - 2)])
                                 for gw in gwords):
            return True                             # 希伯来语组合式(טמפרטורת/טמפרטורה)
        if len(tok) >= 4 and any(gw.startswith(tok[:-1]) for gw in gwords):
            return True                             # 复数/变格(ruta -> rutorna, vidro -> vidros)
    return False


def hint(src, code, data=None):
    """给翻译模型的术语提示(只挑这条句子真用到的)。"""
    hits = for_text(src, code, data)
    if not hits:
        return ''
    return '; '.join('%s = %s' % (en, want) for en, want in hits)


# ---------------------------------------------------------------- 审计

def audit(verbose=True):
    data = load()
    if not terms_of(data):
        print('术语表为空, 先跑 python glossary.py --build')
        return 0
    base = load_json_file(apath(BASE))
    en_of = {r.get('id'): (r.get('en') or '') for r in base}
    tot = 0
    for p in lang_files():
        code = lang_code_of(p)
        if code in ('en-GB', 'zh-CN', 'zh-HK'):
            continue
        rows = load_json_file(p)
        bad = []
        for r in rows:
            if r.get('pending'):
                continue
            src = en_of.get(r.get('id'))
            if not src:
                continue
            miss = check(src, r.get('cmd') or '', code, data)
            if miss:
                bad.append((r.get('id'), miss[0][1], (r.get('cmd') or '')[:40]))
        tot += len(bad)
        if bad and verbose:
            print('%-8s %d 条没沿用术语, 如 %r' % (code, len(bad), bad[:3]))
    print('术语不一致合计: %d 条（%s）' % (tot, '仅提示, 不阻断运行' if tot else '干净'))
    return tot


def show():
    data = load()
    terms = terms_of(data)
    if not terms:
        print('术语表为空, 先跑 python glossary.py --build')
        return 0
    print('更新于 %s, 共 %d 个术语' % (data.get('updated', '?'), len(terms)))
    for t in terms:
        print('\n%s  (中文: %s, 语料命中 %d 条)' % (t['en'], t['zh'], t.get('n', 0)))
        for code, v in sorted(t['tr'].items()):
            print('    %-8s %-28s 覆盖 %.0f%%' % (code, v['t'], v['cov'] * 100))
    return 0


def main():
    ap = argparse.ArgumentParser(description='术语表: 反推 / 审计 / 查看')
    ap.add_argument('--build', action='store_true', help='从现有语料反推术语表')
    ap.add_argument('--audit', action='store_true', help='查现有译文是否沿用术语')
    ap.add_argument('--show', action='store_true', help='打印当前术语表')
    ap.add_argument('--min-hits', type=int, default=3, help='英文命中多少条才收录(默认 3)')
    a = ap.parse_args()
    if a.build:
        return build(a.min_hits)
    if a.audit:
        return 0 if audit() == 0 else 0
    return show()


if __name__ == '__main__':
    sys.exit(main())
