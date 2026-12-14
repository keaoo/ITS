# -*- coding: utf-8 -*-
"""新增用例的唯一入口 —— 一次写入全部 20 个语种文件, 保证结构同步。

为什么必须走脚本:
  20 个 commands_*.json 是平行数组, 运行时按 index / id 配对。
  手改单个文件(或只在一个文件里插一条)会让其他语种的 sig/expect 整体错位,
  不报错, 只静默产出假 FAIL。

用法:
  python add_case.py --en "Open the sunroof" --zh "打开天窗"
  python add_case.py --en "Set fan to 3" --zh "风扇调到3档" --sig ctrl.ac.fan_level --expect "eq 3" --kind hvac
  python add_case.py ... --dry              # 只打印, 不落盘

规则:
  - 追加到末尾(20 个文件同一位置), 绝不中间插入
  - id 自动分配 c193 起, 跨语种一致
  - zh 可选: 锚点已是 id, 但填了会做重名校验, 也方便人工核对
  - 非英文语种写成 pending(待译): cmd 留空 + pending=true, 不会被朗读, 需人工补译文
  - 英文语种(en-GB / en-US)直接可用, 不需要翻译
"""
import argparse
import glob
import json
import os
import shutil
import sys
import time

APP = os.path.dirname(os.path.abspath(__file__))
# 注意: 不要在 import 时 chdir —— GUI 会 import 本模块, chdir 会改变宿主进程的 cwd,
# 把界面上所有相对路径带偏。一律用 APP 拼绝对路径。

BASE = 'commands_overseas.json'
# 英文语种: 加进来即可用, 不需要译文
EN_LANGS = {'en-GB', 'en-US'}


def apath(name):
    return os.path.join(APP, name)


def lang_files():
    return [f for f in sorted(glob.glob(apath('commands_*.json'))) if '.bak' not in f]


def lang_code_of(path):
    name = os.path.basename(path)
    if name == BASE:
        return 'en-GB'
    return name[len('commands_'):-len('.json')]


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def save(p, data):
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def next_id(rows):
    mx, width = 0, 3
    for r in rows:
        i = str(r.get('id') or '')
        if len(i) > 1 and i[0] == 'c' and i[1:].isdigit():
            mx = max(mx, int(i[1:]))
            width = max(width, len(i) - 1)
    return 'c%0*d' % (width, mx + 1)


def parse_expect(s):
    """接受 JSON 数组 或 空白分隔的简写: 'eq 1' / 'dabs -2' / 'range 3 30'."""
    s = (s or '').strip()
    if not s:
        return None
    if s.startswith('['):
        return json.loads(s)
    out = []
    for tok in s.replace(',', ' ').split():
        try:
            out.append(int(tok))
            continue
        except ValueError:
            pass
        try:
            out.append(float(tok))
        except ValueError:
            out.append(tok)
    return out


def add_case(en, zh, sig=None, expect=None, kind=None, dry=False):
    en, zh = (en or '').strip(), (zh or '').strip()
    if not en:
        raise SystemExit('缺少 --en')
    if sig and expect is None:
        raise SystemExit('给了 --sig 就必须给 --expect，否则这条硬闭环没有判据')
    if expect is not None and not sig:
        raise SystemExit('给了 --expect 就必须给 --sig')

    files = lang_files()
    base = load(apath(BASE))

    # 1) 前置校验: 错位时不许追加(追加 = 继续固化错位)。
    #    判据按 id 而不是行数: 基准里可能多出「用户选了不同步」的单语种用例,
    #    那种情况下其他文件少几条是合法的; 真正不能容忍的是
    #      · 某语种有基准里没有的 id(只存在于单语种 = 已分叉)
    #      · 公共 id 的顺序不一致(中间插删导致错位)
    #      · 公共 id 的 zh 不一致(中文分叉)
    b_by_id = {r.get('id'): r for r in base if r.get('id')}
    b_ids = [r.get('id') for r in base if r.get('id')]
    for p in files:
        rows = load(p)
        r_ids = [r.get('id') for r in rows if r.get('id')]
        extra = [i for i in r_ids if i not in b_by_id]
        if extra:
            raise SystemExit('拒绝写入: %s 有基准里没有的 id %r —— 先跑 check_consistency.py 修平'
                             % (p, extra[:5]))
        common_r = [i for i in r_ids if i in b_by_id]
        common_b = [i for i in b_ids if i in set(r_ids)]
        if common_r != common_b:
            raise SystemExit('拒绝写入: %s 的 id 顺序与基准不一致（已错位），先修平' % p)
        bad = [i for i in common_r
               if (next(r for r in rows if r.get('id') == i).get('zh') or '')
               != (b_by_id[i].get('zh') or '')]
        if bad:
            raise SystemExit('拒绝写入: %s 的 zh 与基准不一致(如 %r)，先修平' % (p, bad[:3]))

    # 2) 去重（zh 可空：锚点现在是 id，不再依赖 zh 对齐）
    if zh and any((r.get('zh') or '') == zh for r in base):
        dup = next(i for i, r in enumerate(base) if (r.get('zh') or '') == zh)
        raise SystemExit('已存在同中文用例: 第 %d 条 id=%s  en=%r'
                         % (dup + 1, base[dup].get('id'), base[dup].get('en')))
    if any((r.get('en') or '').strip().lower() == en.lower() for r in base):
        dup = next(i for i, r in enumerate(base) if (r.get('en') or '').strip().lower() == en.lower())
        raise SystemExit('已存在同英文用例: 第 %d 条 id=%s' % (dup + 1, base[dup].get('id')))

    cid = next_id(base)
    master = {'id': cid, 'en': en, 'zh': zh}
    if sig:
        master['sig'] = sig
        master['expect'] = expect
    if kind:
        master['kind'] = kind

    plan = []
    for p in files:
        code = lang_code_of(p)
        row = dict(master)
        if code in EN_LANGS:
            row['cmd'] = en          # 英文语种: 加进来就能跑
        elif code == 'zh-CN' and zh:
            # 简体中文: 已经有中文就直接可用。en 也写中文 —— 本项目约定「非基准文件的 en
            # 就是译文」(见 de-DE 等 18 个文件), 这里必须跟着一致, 否则同一列两种语言。
            row['en'] = zh
            row['cmd'] = zh
        else:
            row['cmd'] = ''          # 待译: 留空, 不会被朗读(见 verify_live_speak.load_items)
            row['pending'] = True
        plan.append((p, code, row))

    print('新用例 id=%s' % cid)
    print('  英文 %s' % en)
    print('  中文 %s' % (zh or '（未填，不影响同步，只是列表里没有中文注释）'))
    print('  硬闭环 %s' % ('%s %s' % (sig, expect) if sig else '（无，只做软判定）'))
    print('  写入 %d 个语种文件（追加到末尾，第 %d 条）' % (len(plan), len(base) + 1))
    ready = [c for _p, c, r in plan if not r.get('pending')]
    pend = [c for _p, c, r in plan if r.get('pending')]
    print('  可直接跑: %s' % ', '.join(ready))
    print('  待译(%d): %s' % (len(pend), ', '.join(pend)))

    if dry:
        print('\n[试跑] 未写入。去掉 --dry 生效。')
        return cid

    bak = os.path.join(APP, '_bak_加case_%s' % time.strftime('%Y%m%d_%H%M%S'))
    os.makedirs(bak, exist_ok=True)
    for p in files:
        shutil.copy(p, os.path.join(bak, os.path.basename(p)))

    for p, code, row in plan:
        rows = load(p)
        rows.append(row)
        save(p, rows)

    print('\n已写入。备份: %s' % os.path.basename(bak))
    print('下一步: %s' % ('直接跑测（英文语种）' if not pend else
                          '补 %d 个语种的译文，或先用英/中文跑通再推广' % len(pend)))
    return cid


def set_zh_bulk(mapping, dry=False):
    """把 {id: 中文} 写进全部 20 个语种文件。

    为什么必须一次写全: zh 在 20 个文件里各存一份, 只改"当前语种"那个文件
    (GUI 的「自动翻译中文」原来就是这么干的) -> 其余 19 份还是空的,
    check_consistency 的 zh 逐行比对立刻报 19 个语种错位。
    """
    mapping = {str(k): (v or '').strip() for k, v in (mapping or {}).items() if k}
    if not mapping:
        return 0
    hit = 0
    for p in lang_files():
        is_zhcn = os.path.basename(p) == 'commands_zh-CN.json'
        rows = load(p)
        changed = False
        for r in rows:
            if not isinstance(r, dict):
                continue
            z = mapping.get(str(r.get('id')))
            if z is not None and (r.get('zh') or '') != z:
                r['zh'] = z
                changed = True
                hit += 1
            # 简体中文那边"译文"就是 zh 本身: 一旦有中文, 这条就不用再等翻译了
            if is_zhcn and z:
                if (r.get('en') or '') != z:      # 约定: 非基准文件的 en = 译文
                    r['en'] = z
                    changed = True
                if r.get('pending') and not (r.get('cmd') or '').strip():
                    r['cmd'] = z
                    r.pop('pending', None)
                    changed = True
        if changed and not dry:
            save(p, rows)
    return hit


def sync_rows(sel):
    """把若干行(通常来自基准表)按 id 补同步到全部语种文件。返回新追加的行数。

    什么时候用: GUI 里新增时选了"不同步" -> 用例只存在于英文表;
    后来又想要全语种 -> 选中右键「同步选中到全部语种」, 走到这里。
    规则与 add_case 一致: 已有该 id 的文件跳过; 追加到末尾;
    英文语种直接可用, zh-CN 有 zh 就绪, 其余写 pending(待译)。
    """
    n = 0
    for p in lang_files():
        code = lang_code_of(p)
        data = load(p)
        have = {r.get('id') for r in data if isinstance(r, dict)}
        changed = False
        for src in sel:
            cid = (src or {}).get('id')
            if not cid or cid in have:
                continue
            en = (src.get('en') or '').strip()
            zh = (src.get('zh') or '').strip()
            row = {"id": cid, "en": en, "zh": zh}
            if code in EN_LANGS:
                row['cmd'] = en              # 英文语种直接可用
            elif code == 'zh-CN' and zh:
                row['en'] = zh               # 约定: 非基准文件的 en = 译文
                row['cmd'] = zh
            else:
                row['cmd'] = ''
                row['pending'] = True
            for k in ('sig', 'expect', 'kind'):
                if src.get(k) is not None:
                    row[k] = src[k]
            data.append(row)
            changed = True
            n += 1
        if changed:
            save(p, data)
    return n


def delete_rows(ids, dry=False):
    """按 id 从全部语种文件删除(对应 GUI 英文表里的「同步删除」)。

    返回 {语种: 删掉条数}。只按 id 匹配, 不会误删"文本碰巧相同"的其他条。
    写盘前把原文件备份到 _bak_del_YYYYMMDD/ (当天同名备份已存在则不覆盖,
    保留最早那份, 避免连续误操作把好数据也盖掉)。
    """
    want = {str(i) for i in ids if i}
    if not want:
        return {}
    bak = apath('_bak_del_%s' % time.strftime('%Y%m%d'))
    out = {}
    for p in lang_files():
        data = load(p)
        keep = [r for r in data
                if not (isinstance(r, dict) and str(r.get('id')) in want)]
        k = len(data) - len(keep)
        if not k:
            continue
        out[lang_code_of(p)] = k
        if dry:
            continue
        os.makedirs(bak, exist_ok=True)
        dst = os.path.join(bak, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copyfile(p, dst)
        save(p, keep)
    return out


def missing_zh(rows=None):
    """列出还没有中文的条目 [(id, en)]，跨语种只需要看基准表。"""
    rows = rows if rows is not None else load(apath(BASE))
    return [(r.get('id'), (r.get('en') or '').strip())
            for r in rows if not (r.get('zh') or '').strip()]


def main():
    ap = argparse.ArgumentParser(description='新增/删除用例并同步到全部语种')
    ap.add_argument('--en', help='英文用例文本（基准）')
    ap.add_argument('--zh', default='', help='中文（可选；填了会做重名校验，便于人工核对）')
    ap.add_argument('--sig', help='车控信号名，如 ctrl.ac.power_status')
    ap.add_argument('--expect', help='判据: "eq 1" / "dabs -2" / "range 3 30" / JSON 数组')
    ap.add_argument('--kind', help='分类，如 hvac/window/seat')
    ap.add_argument('--del-id', help='按 id 从全部语种删除, 多个用逗号分隔, 如 c194,c195')
    ap.add_argument('--dry', action='store_true', help='只打印不落盘')
    a = ap.parse_args()
    if a.del_id:
        ids = [x.strip() for x in a.del_id.replace('，', ',').split(',') if x.strip()]
        res = delete_rows(ids, a.dry)
        if not res:
            print('没有匹配的 id: %r' % ids)
            return 1
        for code, k in sorted(res.items()):
            print('  %-8s -%d 条' % (code, k))
        print('%s: %d 个语种, 共 %d 条 (备份 _bak_del_%s/)'
              % ('试跑' if a.dry else '已删除', len(res), sum(res.values()),
                 time.strftime('%Y%m%d')))
        return 0
    if not a.en:
        ap.error('要么给 --en 新增, 要么给 --del-id 删除')
    add_case(a.en, a.zh, a.sig, parse_expect(a.expect), a.kind, a.dry)


if __name__ == '__main__':
    sys.exit(main())
