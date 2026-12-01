#!/usr/bin/env python3
# gen_pinyin.py —— 生成 pinyin -> 候选（常用词 + 常用字）
#
# 词频来自 jieba 词典（常见词优先），单字按词频统计排序（常用字优先）。
# 输出 pinyin.json，供浏览器屏幕键盘的中文输入使用。
import json
import sys

from pypinyin import lazy_pinyin
from pypinyin.phrases_dict import phrases_dict

TONE = str.maketrans({
    "ā": "a", "á": "a", "ǎ": "a", "à": "a",
    "ē": "e", "é": "e", "ě": "e", "è": "e",
    "ī": "i", "í": "i", "ǐ": "i", "ì": "i",
    "ō": "o", "ó": "o", "ǒ": "o", "ò": "o",
    "ū": "u", "ú": "u", "ǔ": "u", "ù": "u",
    "ǖ": "v", "ǘ": "v", "ǚ": "v", "ǜ": "v", "ü": "v",
    "ń": "n", "ň": "n", "ǹ": "n", "ḿ": "m",
})


def norm(py):
    return (py or "").translate(TONE).lower()


def gb_ok(s):
    try:
        s.encode("gb2312")
        return True
    except Exception:
        return False


# ---------- 1) 单字：GB2312 一二级汉字 ----------
chars = []
for hi in range(0xB0, 0xF8):
    for lo in range(0xA1, 0xFF):
        try:
            ch = bytes([hi, lo]).decode("gb2312")
        except Exception:
            continue
        if len(ch) == 1:
            chars.append(ch)

char_py = {}
for ch in chars:
    try:
        py = norm(lazy_pinyin(ch)[0])
    except Exception:
        continue
    if py.isascii() and py.isalpha():
        char_py[ch] = py

# ---------- 2) 词：jieba 词频 ----------
freq = {}
try:
    import jieba
    jieba.initialize()
    freq = dict(jieba.dt.FREQ)
except Exception as e:
    print("jieba unavailable:", e)

cands = {}
char_weight = {}
for w, f in freq.items():
    if not (2 <= len(w) <= 4):
        continue
    if not gb_ok(w):
        continue
    if f <= 0:
        continue
    cands[w] = f

# 成语/熟语补充（pypinyin 自带，读音已校正）
for w in phrases_dict:
    if 2 <= len(w) <= 4 and gb_ok(w) and w not in cands:
        cands[w] = 1

# 只保留高频词，控制体积
words = sorted(cands.items(), key=lambda kv: -kv[1])[:35000]

word_map = {}
used = set()
char_weight = {}
for w, f in words:
    try:
        pys = [norm(p) for p in lazy_pinyin(w)]
    except Exception:
        continue
    if len(pys) != len(w) or not all(p.isascii() and p.isalpha() for p in pys):
        continue
    key = "".join(pys)
    if len(key) < 2 or len(key) > 16:
        continue
    if w not in used:
        word_map.setdefault(key, [])
        if len(word_map[key]) < 5:
            word_map[key].append(w)
        used.add(w)
    # 单字权重：词的频率越高，里面的字越常用
    for ch in w:
        char_weight[ch] = char_weight.get(ch, 0) + f

# ---------- 3) 字：同一读音按常用度排序 ----------
chars_by_py = {}
for ch, py in char_py.items():
    chars_by_py.setdefault(py, []).append(ch)
for py, cs in chars_by_py.items():
    cs.sort(key=lambda c: (-char_weight.get(c, 0), c))

# ---------- 4) 合并：词在前，字在后 ----------
merged = {}
for k, ws in word_map.items():
    merged[k] = list(ws)
for py, cs in chars_by_py.items():
    merged.setdefault(py, []).extend(cs[:30])

out = {}
for k, v in merged.items():
    uniq = list(dict.fromkeys(v))[:40]
    out[k] = "|".join(uniq)

path = sys.argv[1] if len(sys.argv) > 1 else "pinyin.json"
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
blob = json.dumps(out, ensure_ascii=False).encode()
print("chars:", len(chars), "words:", len(used), "keys:", len(out),
      "bytes:", len(blob))
