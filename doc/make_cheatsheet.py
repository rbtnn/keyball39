#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Keyball39 JIS キーマップ チートシート生成器

keymaps/jis/keymap.c の内容を、物理配置図 + 各レイヤー + US/JIS 対応表 +
トラブルシューティングとして図解する。

出力: /workspace/keyball/doc/ 以下に PNG (ページ毎) と PDF (結合)。
"""

import os
from PIL import Image, ImageDraw, ImageFont

REG = "/root/.fonts/NotoSansCJKjp-Regular.otf"
BOLD = "/root/.fonts/NotoSansCJKjp-Bold.otf"
OUT = "/workspace/keyball/doc"

W, H = 1760, 1220          # 1 ページのキャンバス
UNIT = 104.0               # 1 キー = 1 ユニット
KEY = 92                   # キー正方形の一辺(px)
MX, MY = 110, 178          # 図の左マージン / 上オフセット

# ----------------------------------------------------------------------------
# 物理配置 (via.json の KLE 座標から算出。y は上段=0 に正規化)
# ----------------------------------------------------------------------------
POS = {
    # 左手 上段(数字段は無いので Q 段)
    "L00": (0.00, 0.60), "L01": (1.00, 0.25), "L02": (2.00, 0.00),
    "L03": (3.00, 0.12), "L04": (4.00, 0.25),
    # 左手 中段
    "L10": (0.00, 1.60), "L11": (1.00, 1.25), "L12": (2.00, 1.00),
    "L13": (3.00, 1.12), "L14": (4.00, 1.25),
    # 左手 下段
    "L20": (0.00, 2.60), "L21": (1.00, 2.25), "L22": (2.00, 2.00),
    "L23": (3.00, 2.12), "L24": (4.00, 2.25),
    # 左手 最下段 + 親指 (親指は回転している)
    "L30": (0.00, 3.60), "L31": (1.00, 3.25), "L32": (2.00, 3.00),
    "L33": (3.15, 3.50), "L34": (5.35, 3.73), "L35": (6.40, 4.16),
    # 左手 中段
    "R04": (8.75, 0.25), "R03": (9.75, 0.12), "R02": (10.75, 0.00),
    "R01": (11.75, 0.25), "R00": (12.75, 0.60),
    # 右手 中段
    "R14": (8.75, 1.25), "R13": (9.75, 1.12), "R12": (10.75, 1.00),
    "R11": (11.75, 1.25), "R10": (12.75, 1.60),
    # 右手 下段
    "R24": (8.75, 2.25), "R23": (9.75, 2.12), "R22": (10.75, 2.00),
    "R21": (11.75, 2.25), "R20": (12.75, 2.60),
    # 右手 最下段 + 親指 (親指は回転している)
    "R35": (10.15, 3.24), "R34": (11.15, 3.26), "R33": (9.60, 3.50),
    "R32": (10.75, 3.00), "R31": (11.75, 3.25), "R30": (12.75, 3.60),
}

# 親指キーの回転角度 (via.json の KLE より。時計回りが正)
ROT = {
    "L34": 10, "L35": 20,
    "R34": -10, "R35": -20,
}

# ボールの無い側は親指キーが隙間なく並ぶ (via.json は左ボール配置のため、
# 右ボール構成では左手側を詰める / 左ボール構成では右手側を詰める)
LEFT_THUMB_TIGHT = {
    "L33": (3.15, 3.50), "L34": (4.15, 3.50), "L35": (5.25, 3.50),
}
# 左ボール構成: 左親指は隙間が空き(ボール)、右親指は詰まって並ぶ
LEFT_THUMB_SPREAD_LB = {
    "L30": (0.00, 3.60), "L31": (1.00, 3.25), "L32": (2.00, 3.00),
    "L33": (3.15, 3.50), "L34": (5.35, 3.73), "L35": (6.40, 4.16),
}
RIGHT_THUMB_TIGHT = {
    "R35": (7.85, 3.50), "R34": (8.85, 3.50), "R33": (9.85, 3.50),
    "R32": (10.85, 3.50), "R31": (11.85, 3.50), "R30": (12.85, 3.50),
}


def pos_for(kid, ball_side):
    """ボール構成に応じた物理座標を返す"""
    if ball_side == "right" and kid in LEFT_THUMB_TIGHT:
        return LEFT_THUMB_TIGHT[kid]
    if ball_side == "left":
        if kid in LEFT_THUMB_SPREAD_LB:
            return LEFT_THUMB_SPREAD_LB[kid]
        if kid in RIGHT_THUMB_TIGHT:
            return RIGHT_THUMB_TIGHT[kid]
    return POS[kid]


# ボール側で物理的に存在しない可能性があるキー (右ボール構成)
RIGHT_BALL_DEAD = {"R31", "R32", "R33"}
LEFT_BALL_DEAD = {"L31", "L32", "L33"}


def matrix_of(kid):
    side, r, c = kid[0], int(kid[1]), int(kid[2])
    return (r, c) if side == "L" else (r + 4, c)


# ----------------------------------------------------------------------------
# 各レイヤーのキーコード (keymaps/jis/keymap.c より)
# ----------------------------------------------------------------------------
LAYER0 = {
    "L00": "KC_Q", "L01": "KC_W", "L02": "KC_E", "L03": "KC_R", "L04": "KC_T",
    "L10": "KC_A", "L11": "KC_S", "L12": "KC_D", "L13": "KC_F", "L14": "KC_G",
    "L20": "KC_Z", "L21": "KC_X", "L22": "KC_C", "L23": "KC_V", "L24": "KC_B",
    "L30": "KC_LCTL", "L31": "KC_LGUI", "L32": "KC_LALT",
    "L33": "LSFT_T(KC_LNG2)", "L34": "LT(1,KC_SPC)", "L35": "LT(3,KC_LNG1)",
    "R04": "KC_Y", "R03": "KC_U", "R02": "KC_I", "R01": "KC_O", "R00": "KC_P",
    "R14": "KC_H", "R13": "KC_J", "R12": "KC_K", "R11": "KC_L", "R10": "KC_MINS",
    "R24": "KC_N", "R23": "KC_M", "R22": "KC_COMM", "R21": "KC_DOT",
    "R20": "KC_SLSH",
    "R35": "KC_BSPC", "R34": "LT(2,KC_ENT)", "R33": "LSFT_T(KC_LNG2)",
    "R32": "KC_RALT", "R31": "KC_RGUI", "R30": "KC_JSTOG",
}

LAYER1 = {
    "L00": "KC_F1", "L01": "KC_F2", "L02": "KC_F3", "L03": "KC_F4",
    "L04": "KC_RBRC",
    "L10": "KC_F5", "L11": "KC_EXLM", "L12": "S(KC_6)", "L13": "S(KC_INT3)",
    "L14": "S(KC_8)",
    "L20": "S(KC_EQL)", "L21": "S(KC_LBRC)", "L22": "S(KC_7)", "L23": "S(KC_2)",
    "L24": "S(KC_RBRC)",
    "L30": "KC_INT1", "L31": "KC_EQL", "L32": "S(KC_3)",
    "L33": "_______", "L34": "_______", "L35": "_______",
    "R04": "KC_F6", "R03": "KC_F7", "R02": "KC_F8", "R01": "KC_F9",
    "R00": "KC_F10",
    "R14": "S(KC_INT1)", "R13": "KC_BTN1", "R12": "KC_PGUP", "R11": "KC_BTN2",
    "R10": "KC_SCLN",
    "R24": "KC_LBRC", "R23": "KC_DLR", "R22": "KC_PGDN", "R21": "KC_BTN3",
    "R20": "KC_F11",
    "R35": "TO(2)", "R34": "TO(0)", "R33": "_______", "R32": "KC_RALT",
    "R31": "KC_RGUI", "R30": "KC_F12",
}

LAYER2 = {
    "L00": "KC_TAB", "L01": "KC_7", "L02": "KC_8", "L03": "KC_9",
    "L04": "KC_MINS",
    "L10": "S(KC_QUOT)", "L11": "KC_4", "L12": "KC_5", "L13": "KC_6",
    "L14": "S(KC_SCLN)",
    "L20": "KC_SLSH", "L21": "KC_1", "L22": "KC_2", "L23": "KC_3",
    "L24": "S(KC_MINS)",
    "L30": "KC_ESC", "L31": "KC_0", "L32": "KC_DOT", "L33": "KC_DEL",
    "L34": "KC_ENT", "L35": "KC_BSPC",
    "R04": "KC_NUHS", "R03": "_______", "R02": "KC_BTN3", "R01": "_______",
    "R00": "KC_BSPC",
    "R14": "S(KC_9)", "R13": "KC_BTN1", "R12": "KC_UP", "R11": "KC_BTN2",
    "R10": "KC_QUOT",
    "R24": "S(KC_NUHS)", "R23": "KC_LEFT", "R22": "KC_DOWN", "R21": "KC_RGHT",
    "R20": "_______",
    "R35": "_______", "R34": "_______", "R33": "_______", "R32": "_______",
    "R31": "_______", "R30": "_______",
}

LAYER3 = {
    "L00": "RGB_TOG", "L01": "AML_TO", "L02": "AML_I50", "L03": "AML_D50",
    "L04": "_______",
    "L10": "RGB_MOD", "L11": "RGB_HUI", "L12": "RGB_SAI", "L13": "RGB_VAI",
    "L14": "SCRL_DVI",
    "L20": "RGB_RMOD", "L21": "RGB_HUD", "L22": "RGB_SAD", "L23": "RGB_VAD",
    "L24": "SCRL_DVD",
    "L30": "QK_BOOT", "L31": "KBC_RST", "L32": "_______", "L33": "_______",
    "L34": "_______", "L35": "_______",
    "R04": "_______", "R03": "_______", "R02": "SSNP_HOR", "R01": "SSNP_VRT",
    "R00": "SSNP_FRE",
    "R14": "_______", "R13": "_______", "R12": "_______", "R11": "_______",
    "R10": "_______",
    "R24": "CPI_D1K", "R23": "CPI_D100", "R22": "CPI_I100", "R21": "CPI_I1K",
    "R20": "KBC_SAVE",
    "R35": "_______", "R34": "_______", "R33": "_______", "R32": "_______",
    "R31": "KBC_RST", "R30": "QK_BOOT",
}

LAYERS = [
    (0, "Layer 0 — ベース (US 配列)", LAYER0),
    (1, "Layer 1 — 記号 + マウス (Space 長押し)", LAYER1),
    (2, "Layer 2 — 数字 + 矢印 (Enter 長押し)", LAYER2),
    (3, "Layer 3 — RGB / 設定 (かな 長押し)", LAYER3),
]

# ----------------------------------------------------------------------------
# キーコード → 表示ラベル
# ----------------------------------------------------------------------------
BASE = {
    "KC_MINS": "-", "KC_EQL": "=", "KC_LBRC": "[", "KC_RBRC": "]",
    "KC_BSLS": "\\", "KC_NUHS": "]", "KC_SCLN": ";", "KC_QUOT": "'",
    "KC_COMM": ",", "KC_DOT": ".", "KC_SLSH": "/", "KC_GRV": "`",
    "KC_EXLM": "!", "KC_AT": "@", "KC_HASH": "#", "KC_DLR": "$",
    "KC_PERC": "%", "KC_CIRC": "^", "KC_AMPR": "&", "KC_ASTR": "*",
    "KC_LPRN": "(", "KC_RPRN": ")", "KC_UNDS": "_", "KC_PLUS": "+",
    "KC_LCBR": "{", "KC_RCBR": "}", "KC_PIPE": "|", "KC_TILD": "~",
    "KC_COLN": ":", "KC_DQUO": '"',
    "KC_SPC": "Space", "KC_ENT": "Enter", "KC_ESC": "Esc", "KC_BSPC": "BSpc",
    "KC_TAB": "Tab", "KC_DEL": "Del",
    "KC_LCTL": "Ctrl", "KC_LSFT": "Shift", "KC_LALT": "Alt", "KC_LGUI": "Win",
    "KC_RCTL": "Ctrl", "KC_RSFT": "Shift", "KC_RALT": "Alt", "KC_RGUI": "Win",
    "KC_UP": "↑", "KC_DOWN": "↓", "KC_LEFT": "←", "KC_RGHT": "→",
    "KC_PGUP": "PgUp", "KC_PGDN": "PgDn",
    "KC_BTN1": "M1", "KC_BTN2": "M2", "KC_BTN3": "M3",
    "KC_INT1": "\\", "KC_INT3": "¥", "KC_LNG1": "かな", "KC_LNG2": "英数",
    "KC_NO": "", "XXXXXXX": "", "_______": "", "KC_TRNS": "",
    "RGB_TOG": "RGB\nON/OFF", "RGB_MOD": "RGB\nMode+", "RGB_RMOD": "RGB\nMode-",
    "RGB_HUI": "Hue+", "RGB_HUD": "Hue-", "RGB_SAI": "Sat+", "RGB_SAD": "Sat-",
    "RGB_VAI": "Val+", "RGB_VAD": "Val-",
    "AML_TO": "Auto\nMouse", "AML_I50": "AM\n+50ms", "AML_D50": "AM\n-50ms",
    "SSNP_HOR": "Snipe\nHor", "SSNP_VRT": "Snipe\nVrt", "SSNP_FRE": "Snipe\nFree",
    "SCRL_DVI": "Scroll\nDiv+", "SCRL_DVD": "Scroll\nDiv-",
    "CPI_D1K": "CPI\n-1000", "CPI_D100": "CPI\n-100", "CPI_I100": "CPI\n+100",
    "CPI_I1K": "CPI\n+1000",
    "KBC_SAVE": "EEPROM\nSave", "KBC_RST": "EEPROM\nReset",
    "QK_BOOT": "Boot\nloader",
    "KC_JSTOG": "US⇔JIS",
}
for _i in range(1, 25):
    BASE["KC_%d" % _i] = "F%d" % _i
for _c in "QWERTYUIOPASDFGHJKLZXCVBNM":
    BASE["KC_" + _c] = _c
for _d in "1234567890":
    BASE["KC_" + _d] = _d


# ----------------------------------------------------------------------------
# キーコード → US 配列での出力文字 (通常, Shift 押下時)
#   keymap.c の記号は「US 配列のキーコード」。US 配列の OS ではこの表の文字が出る。
# ----------------------------------------------------------------------------
US_OUT = {
    "KC_1": ("1", "!"), "KC_2": ("2", "@"), "KC_3": ("3", "#"),
    "KC_4": ("4", "$"), "KC_5": ("5", "%"), "KC_6": ("6", "^"),
    "KC_7": ("7", "&"), "KC_8": ("8", "*"), "KC_9": ("9", "("),
    "KC_0": ("0", ")"),
    "KC_MINS": ("-", "_"), "KC_EQL": ("=", "+"),
    "KC_LBRC": ("[", "{"), "KC_RBRC": ("]", "}"),
    "KC_BSLS": ("\\", "|"), "KC_NUHS": ("\\", "|"),
    "KC_SCLN": (";", ":"), "KC_QUOT": ("'", '"'),
    "KC_COMM": (",", "<"), "KC_DOT": (".", ">"), "KC_SLSH": ("/", "?"),
    "KC_GRV": ("`", "~"),
    "KC_EXLM": ("!", "!"), "KC_AT": ("@", "@"), "KC_HASH": ("#", "#"),
    "KC_DLR": ("$", "$"), "KC_PERC": ("%", "%"), "KC_CIRC": ("^", "^"),
    "KC_AMPR": ("&", "&"), "KC_ASTR": ("*", "*"), "KC_LPRN": ("(", "("),
    "KC_RPRN": (")", ")"), "KC_UNDS": ("_", "_"), "KC_PLUS": ("+", "+"),
    "KC_LCBR": ("{", "{"), "KC_RCBR": ("}", "}"), "KC_PIPE": ("|", "|"),
    "KC_TILD": ("~", "~"), "KC_COLN": (":", ":"), "KC_DQUO": ('"', '"'),
    # JIS 専用キー (US 配列の OS では何も出ないが、この keymap で使用している)
    "KC_INT1": ("\\", "_"), "KC_INT3": ("¥", "|"),
    "KC_LNG1": ("かな", ""), "KC_LNG2": ("英数", ""),
}

# Shift 押下時に別の文字になるキー (US 配列)
SHIFT_LABEL = {
    "KC_1": "!", "KC_2": "@", "KC_3": "#", "KC_4": "$",
    "KC_5": "%", "KC_6": "^", "KC_7": "&", "KC_8": "*",
    "KC_9": "(", "KC_0": ")",
    "KC_MINS": "_", "KC_EQL": "+", "KC_LBRC": "{", "KC_RBRC": "}",
    "KC_BSLS": "|", "KC_NUHS": "|", "KC_SCLN": ":", "KC_QUOT": '"',
    "KC_COMM": "<", "KC_DOT": ">", "KC_SLSH": "?", "KC_GRV": "~",
    "KC_INT1": "_", "KC_INT3": "|",
}


def shift_char(kc):
    """そのキーを Shift と同時に押したときに出る文字 (無ければ '')"""
    kc = kc.strip()
    # すでに Shift を含むキーコード (S(...)) やレイヤーキーは Shift で変化しない
    if kc.startswith("S(") or kc.startswith(("LT(", "TO(", "MO(", "LSFT_T(")):
        return ""
    return SHIFT_LABEL.get(kc, "")


def label(kc):
    """キーコード文字列 → 表示用ラベル (US 配列での出力文字)"""
    kc = kc.strip()
    if kc.startswith("LT("):
        layer, k2 = kc[3:-1].split(",", 1)
        return "%s\n(MO%s)" % (label(k2).replace("\n", ""), layer.strip())
    if kc.startswith("TO("):
        return "→ L%s" % kc[3:-1].strip()
    if kc.startswith("MO("):
        return "(MO%s)" % kc[3:-1].strip()
    if kc.startswith("LSFT_T("):
        return "Shift /\n%s" % label(kc[7:-1]).replace("\n", "")
    if kc.startswith("S("):
        inner = kc[2:-1].strip()
        if inner in US_OUT:
            return US_OUT[inner][1]
        return BASE.get(kc, "Shift+" + label(inner).replace("\n", ""))
    if kc in US_OUT:
        return US_OUT[kc][0]
    return BASE.get(kc, kc.replace("KC_", ""))


def category(kc):
    if kc in ("_______", "KC_TRNS", "KC_NO", "XXXXXXX"):
        return "trans"
    if kc == "KC_JSTOG":
        return "toggle"
    if kc.startswith(("LT(", "TO(", "MO(", "LSFT_T(")):
        return "layer"
    if kc in ("KC_LCTL", "KC_LGUI", "KC_LALT", "KC_RALT", "KC_RGUI",
              "KC_LSFT", "KC_RSFT", "KC_RCTL"):
        return "mod"
    return "normal"


# ----------------------------------------------------------------------------
# 記号キー対応表: (QMK キーコード, US 通常, US Shift, JIS 通常, JIS Shift)
#   JIS 側は「参考」。日本語配列の OS で同じキーコードを送った場合の出力。
# ----------------------------------------------------------------------------
SYMBOL_TABLE = [
    ("KC_GRV",  "`",  "~",  "半角/全角", "—"),
    ("KC_1",    "1",  "!",  "1",  "!"),
    ("KC_2",    "2",  "@",  "2",  '"'),
    ("KC_3",    "3",  "#",  "3",  "#"),
    ("KC_4",    "4",  "$",  "4",  "$"),
    ("KC_5",    "5",  "%",  "5",  "%"),
    ("KC_6",    "6",  "^",  "6",  "&"),
    ("KC_7",    "7",  "&",  "7",  "'"),
    ("KC_8",    "8",  "*",  "8",  "("),
    ("KC_9",    "9",  "(",  "9",  ")"),
    ("KC_0",    "0",  ")",  "0",  "—"),
    ("KC_MINS", "-",  "_",  "-",  "="),
    ("KC_EQL",  "=",  "+",  "^",  "~"),
    ("KC_LBRC", "[",  "{",  "@",  "`"),
    ("KC_RBRC", "]",  "}",  "[",  "{"),
    ("KC_NUHS", "\\", "|",  "]",  "}"),
    ("KC_SCLN", ";",  ":",  ";",  "+"),
    ("KC_QUOT", "'",  '"',  ":",  "*"),
    ("KC_COMM", ",",  "<",  ",",  "<"),
    ("KC_DOT",  ".",  ">",  ".",  ">"),
    ("KC_SLSH", "/",  "?",  "/",  "?"),
    ("KC_INT1", "\\", "_",  "\\", "_"),
    ("KC_INT3", "¥",  "|",  "¥",  "|"),
    ("KC_LNG1", "—",  "—",  "かな", "—"),
    ("KC_LNG2", "—",  "—",  "英数", "—"),
]


# ----------------------------------------------------------------------------
# 描画ヘルパ
# ----------------------------------------------------------------------------
def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else REG, size)


F_TITLE = font(46, True)
F_SUB = font(24)
F_LAYER = font(38, True)
F_KEY = font(26)
F_KEY_S = font(19)
F_TINY = font(15)
F_LEG = font(21)
F_NOTE = font(23)
F_NOTEB = font(25, True)


def text_size(draw, txt, f):
    b = draw.multiline_textbbox((0, 0), txt, font=f, spacing=4)
    return b[2] - b[0], b[3] - b[1]


def fit_font(draw, txt, maxw, maxh, start=26, minsz=11):
    sz = start
    while sz > minsz:
        f = font(sz)
        w, h = text_size(draw, txt, f)
        if w <= maxw and h <= maxh:
            return f
        sz -= 1
    return font(minsz)


def draw_center(draw, cx, cy, txt, f, fill=(20, 20, 20)):
    draw.multiline_text((cx, cy), txt, font=f, fill=fill,
                        align="center", spacing=4, anchor="mm")


FILL = {
    "normal": (252, 252, 252),
    "mod": (206, 226, 248),
    "layer": (255, 226, 178),
    "trans": (232, 232, 232),
    "toggle": (198, 240, 200),
}
EDGE = {
    "normal": (120, 120, 120),
    "mod": (60, 110, 175),
    "layer": (190, 120, 20),
    "trans": (170, 170, 170),
    "toggle": (30, 140, 60),
}


def draw_key(draw, kid, kc, ball_side="right"):
    """1 キーを描く。親指キーは ROT の角度だけ回転させる。"""
    ux, uy = pos_for(kid, ball_side)
    cx = MX + (ux + 0.5) * UNIT
    cy = MY + (uy + 0.5) * UNIT
    ang = ROT.get(kid, 0) if kid in (
        ("L34", "L35") if ball_side == "left" else ("R34", "R35")) else 0
    cat = category(kc)

    # 回転を含むキー矩形を一旦別画像に描いてから回転貼り付けする
    pad = KEY + 80
    tile = Image.new("RGBA", (pad, pad), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    h = KEY / 2
    td.rounded_rectangle([pad / 2 - h, pad / 2 - h, pad / 2 + h, pad / 2 + h],
                         radius=12, fill=FILL[cat], outline=EDGE[cat], width=3)

    lbl = label(kc)
    sub = shift_char(kc)
    if lbl:
        if sub:
            f = fit_font(td, lbl, KEY - 14, KEY - 40, start=26, minsz=11)
            draw_center(td, pad / 2, pad / 2 - 4, lbl, f)
        else:
            f = fit_font(td, lbl, KEY - 14, KEY - 30, start=26, minsz=11)
            draw_center(td, pad / 2, pad / 2 + 4, lbl, f)
    if sub:
        # 右下の赤文字 = Shift を押したときに出る文字
        f2 = fit_font(td, sub, KEY - 30, 30, start=24, minsz=11)
        draw_center(td, pad / 2 + h - 22, pad / 2 + h - 21, sub, f2,
                    fill=(185, 50, 35))
    # マトリクス位置を左上に小さく
    mr, mc = matrix_of(kid)
    td.text((pad / 2 - h + 7, pad / 2 - h + 5), "%d,%d" % (mr, mc),
            font=F_TINY, fill=(150, 150, 150))
    # キーID を左下に小さく
    td.text((pad / 2 - h + 7, pad / 2 + h - 22), kid, font=F_TINY,
            fill=(170, 170, 170))

    if ang:
        tile = tile.rotate(ang, resample=Image.BICUBIC, center=(pad / 2, pad / 2))
    draw._image.paste(tile, (int(cx - pad / 2), int(cy - pad / 2)), tile)


def draw_layer(draw, keys, dead, ball_side="right"):
    """1 レイヤー分の物理配置図を描く (dead のキーは基板に無いので描かない)"""
    # トラックボール (ボール側の親指キーの位置に重なる)
    if ball_side == "right":
        bcx = MX + 14.05 * UNIT
        bcy = MY + 3.75 * UNIT
    else:
        bcx = MX - 0.55 * UNIT
        bcy = MY + 3.75 * UNIT
    br = 1.00 * UNIT
    draw.ellipse([bcx - br, bcy - br, bcx + br, bcy + br],
                 fill=(236, 239, 244), outline=(160, 170, 185), width=5)

    for kid, kc in keys.items():
        if kid in dead:
            continue
        draw_key(draw, kid, kc, ball_side)

    # ボールのラベル
    draw_center(draw, bcx, bcy, "トラック\nボール", font(21), fill=(110, 120, 135))


def new_page(height=None):
    img = Image.new("RGB", (W, height or H), (255, 255, 255))
    return img, ImageDraw.Draw(img)


def header(draw, title, sub=None):
    draw.rectangle([0, 0, W, 8], fill=(40, 70, 120))
    draw.text((MX, 34), title, font=F_TITLE, fill=(25, 40, 70))
    if sub:
        draw.text((MX + 4, 96), sub, font=F_SUB, fill=(90, 90, 90))


def legend(draw, x, y):
    items = [
        ("normal", "通常キー"),
        ("mod", "修飾キー (Ctrl/Shift/Alt/Win)"),
        ("layer", "レイヤーキー (長押しで切替)"),
        ("toggle", "US⇔JIS トグル (押すたび切替)"),
        ("trans", "透過 (下位レイヤーが有効)"),
    ]
    draw.text((x, y - 34), "凡例", font=F_NOTEB, fill=(40, 40, 40))
    yy = y
    for cat, txt in items:
        draw.rounded_rectangle([x, yy, x + 40, yy + 30], radius=7,
                               fill=FILL[cat], outline=EDGE[cat], width=3)
        draw.text((x + 54, yy + 3), txt, font=F_LEG, fill=(40, 40, 40))
        yy += 42
    # トラックボール
    draw.ellipse([x, yy + 1, x + 40, yy + 29], fill=(236, 239, 244),
                 outline=(160, 170, 185), width=3)
    draw.text((x + 54, yy + 3), "トラックボール (ボール側)", font=F_LEG,
              fill=(90, 98, 110))
    yy += 42
    # Shift 押下時の文字
    draw.rounded_rectangle([x, yy, x + 40, yy + 30], radius=7,
                           fill=(252, 252, 252), outline=(120, 120, 120), width=3)
    draw.text((x + 22, yy + 3), "!", font=font(20, True), fill=(185, 50, 35),
              anchor="ma")
    draw.text((x + 54, yy + 3), "右下の赤文字 = Shift 押下時の文字", font=F_LEG,
              fill=(40, 40, 40))


def wrap(draw, text, f, maxw):
    lines = []
    for para in text.split("\n"):
        if not para:
            lines.append("")
            continue
        cur = ""
        for ch in para:
            if text_size(draw, cur + ch, f)[0] > maxw:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        lines.append(cur)
    return lines


def notes_block(draw, x, y, w, title, body, color=(40, 40, 40)):
    draw.text((x, y), title, font=F_NOTEB, fill=color)
    yy = y + 36
    for ln in wrap(draw, body, F_NOTE, w):
        draw.text((x, yy), ln, font=F_NOTE, fill=(55, 55, 55))
        yy += 32
    return yy


# ----------------------------------------------------------------------------
# ページ生成
# ----------------------------------------------------------------------------
def page_layer(idx, dead, ball_side, page_no, total):
    num, title, keys = LAYERS[idx]
    img, draw = new_page()
    header(draw, "Keyball39 キーマップ チートシート (US 配列)",
           "%s    (%d/%d ページ)" % (title, page_no, total))

    draw_layer(draw, keys, dead, ball_side)

    # 凡例 + 補足
    legend(draw, 1290, 850)
    notes_block(
        draw, MX, 800, 1100, "このレイヤーの入り方",
        "Space を長押し → Layer 1 / Enter を長押し → Layer 2 / "
        "かな を長押し → Layer 3\n"
        "Layer 1 の TO(2)/TO(0) は押すとそのレイヤーへ移動。",
    )
    if idx == 0:
        notes_block(
            draw, MX, 900, 1100, "※ ボール側の最下段は 3 キーだけ",
            "Keyball39 は片面ボール構成だと、ボール側の最下段が "
            "「2 キー + 1 キー」の 3 キーになります。\n"
            "本資料は「%s」構成を想定。\n"
            "・ボールの位置にはキーはありません (keymap 上は存在するが基板に無い)。\n"
            "・反対側の最下段は 6 キーです (左ボールなら左、右ボールなら右)。"
            % ("右ボール (右最下段 = R35 / R34 / R30 の 3 キー)"
               if ball_side == "right"
               else "左ボール (左最下段 = L35 / L34 / L30 の 3 キー)"),
            color=(190, 40, 40),
        )
    draw.text((MX, H - 46),
              "matrix 表記 (行,列) は keyball39.h の LAYOUT 上の位置 / "
              "各キー右下の赤文字 = Shift を押したときに出る文字",
              font=F_TINY, fill=(140, 140, 140))
    return img


def page_symbols(page_no, total):
    img, draw = new_page()
    header(draw, "記号キーと Shift 文字の対応表 (US 配列)",
           "QMK キーコードと、Shift を押したときに出る文字。"
           "JIS 列は日本語配列の OS での参考値    (%d/%d)"
           % (page_no, total))

    x0, y0 = MX, 150
    widths = [300, 150, 150, 250, 220]
    heads = ["QMK キーコード", "通常", "Shift", "参考: JIS 通常", "参考: JIS Shift"]
    total_w = sum(widths)

    draw.rectangle([x0, y0, x0 + total_w, y0 + 44], fill=(40, 70, 120))
    cx = x0
    for t, w in zip(heads, widths):
        draw.text((cx + 14, y0 + 9), t, font=F_NOTEB, fill=(255, 255, 255))
        cx += w

    yy = y0 + 54
    for i, row in enumerate(SYMBOL_TABLE):
        if i % 2 == 0:
            draw.rectangle([x0, yy - 4, x0 + total_w, yy + 30], fill=(244, 247, 252))
        cx = x0
        for j, (v, w) in enumerate(zip(row, widths)):
            if j == 0:
                f, col = font(22), (40, 40, 40)
            elif j == 1:
                f, col = font(24, True), (20, 20, 20)
            elif j == 2:
                f, col = font(24, True), (185, 50, 35)
            elif j == 3:
                f, col = font(21), (120, 120, 120)
            else:
                f, col = font(21), (120, 120, 120)
            draw.text((cx + 14, yy), str(v), font=f, fill=col)
            cx += w
        yy += 34

    y = yy + 14
    notes_block(
        draw, MX, y, 1520, "読み方",
        "・「通常」= 単独で押したときに出る文字 / 「Shift」= Shift と同時に押したときに出る文字"
        "(各レイヤー図の右下の赤文字と同じ)。\n"
        "・OS の配列が「日本語(JIS)」の場合は参考列の文字。例: US の KC_LBRC → JIS では「@」。",
        color=(40, 90, 150),
    )
    return img


def page_notes_a(page_no, total, ball_side):
    img, draw = new_page()
    header(draw, "トラブルシューティング / 注意点 (1/2)",
           "「想定通りのキーが入力されない」ときに確認する項目    (%d/%d)"
           % (page_no, total))

    y = 200
    y = notes_block(
        draw, MX, y, 1560, "① 記号がずれる → まず OS の配列設定を確認",
        "本 keymap の記号は「US 配列のキーコード」で書かれています。"
        "実際に出る文字は OS 側の配列設定で決まります。\n"
        "・OS が「英語(US)」のとき: 記号対応表の「通常 / Shift」列の文字が出ます。\n"
        "・OS が「日本語(JIS)」のとき: 「参考: JIS」の列の文字が出ます。"
        "例えば US の KC_LBRC を押すと JIS では「@」になります。\n"
        "→ キーキャップの刻印と出る文字が合わないときは、OS の配列 "
        "(英語 / 日本語) を確認してください。",
    )
    y += 20
    y = notes_block(
        draw, MX, y, 1560, "② ボール側の最下段は 3 キーだけ",
        "keymap 自体は 42 キー (LAYOUT_universal) で書かれていますが、"
        "Keyball39 は片面ボール構成だとボール側の最下段が 3 キーになります。\n"
        "・右ボール: 右最下段 = R35 / R34 / R30 の 3 キー (R31 / R32 / R33 は基板に無い)\n"
        "・左ボール: 左最下段 = L35 / L34 / L30 の 3 キー (L31 / L32 / L33 は基板に無い)\n"
        "→ 「右 (または左) の Win / Alt / Shift が効かない」ならこれが原因。"
        "ボールのある位置にはキーはありません。",
        color=(190, 40, 40),
    )
    y += 20
    y = notes_block(
        draw, MX, y, 1560, "③ トラックボールを触った直後に別のキーが入力される",
        "jis/config.h に POINTING_DEVICE_AUTO_MOUSE_ENABLE と "
        "AUTO_MOUSE_DEFAULT_LAYER 1 が定義されています。\n"
        "→ トラックボールを動かすと自動的に Layer 1 が有効になり、"
        "その直後のキー入力は Layer 1 (記号 / マウスボタン) になります。"
        "しばらく待つか、ボールを動かさずに打てば Layer 0 に戻ります。\n"
        "意図しないなら config.h の AUTO_MOUSE_DEFAULT_LAYER を 0 にするか、"
        "POINTING_DEVICE_AUTO_MOUSE_ENABLE を外してください。",
    )
    return img


def page_notes_b(page_no, total, ball_side):
    img, draw = new_page()
    header(draw, "トラブルシューティング / 注意点 (2/2)",
           "「想定通りのキーが入力されない」ときに確認する項目    (%d/%d)"
           % (page_no, total))

    y = 200
    y = notes_block(
        draw, MX, y, 1560, "④ Shift を押したときの文字は、各図の右下の赤文字",
        "各レイヤー図のキー右下に出ている小さな赤文字が、"
        "そのキーを Shift と同時に押したときに出る文字です。\n"
        "例: 「6」の右下に「^」/ 「-」の右下に「_」/ 「[」の右下に「{」/ "
        "「;」の右下に「:」。\n"
        "英字は Shift で大文字になります (a → A)。"
        "すでに Shift を含むキーコード (S(KC_6) など) は赤文字を出していません。",
    )
    y += 20
    y = notes_block(
        draw, MX, y, 1560, "⑤ かな / 英数 が効かない",
        "keymap では KC_LNG1 (かな) と KC_LNG2 (英数) を使用しています。"
        "これは OS 依存で、US 配列の Windows では何も出ません (無効)。\n"
        "JIS 配列で使う場合は正準キーコードを試してください: "
        "かな = KC_INT2 (JP_KANA) / 英数 = KC_CAPS (JP_EISU) / "
        "変換 = KC_INT4 (JP_HENK) / 無変換 = KC_INT5 (JP_MHEN) / ¥ = KC_INT3 (JP_YEN)。",
        color=(190, 120, 20),
    )
    y += 20
    y = notes_block(
        draw, MX, y, 1560, "⑥ 右下 R30 は US⇔JIS トグル / 初期値 ON (この keymap 固有)",
        "本 keymap (keymaps/jis) は公式の via keymap に US⇔JIS トグルを追加したものです。\n"
        "・初期状態は ON (JIS モード)。R30 を押すたびに US ⇔ JIS が切り替わります。\n"
        "・現在のモードは OLED (マスター側) の 4 行目の右端に「JIS」/「US」で表示されます。\n"
        "・ON のとき、S(KC_MINS) / S(KC_EQL) / S(KC_QUOT) の 3 キーだけが "
        "JIS の記号 (_ / = / |) に変換されます (Layer 1/2 は元から JIS の記号)。",
        color=(40, 90, 150),
    )
    y += 20
    y = notes_block(
        draw, MX, y, 1560, "⑦ Layer 3 ではトラックボールがスクロールになる",
        "keymap.c の layer_state_set_user が Layer 3 で "
        "keyball_set_scroll_mode(true) を呼びます (仕様)。",
    )
    return img


def page_index(page_no, total):
    img, draw = new_page(1560)
    header(draw, "物理キー ⇔ マトリクス ⇔ 各レイヤー 対応表",
           "キー配置のデバッグ用    (%d/%d)" % (page_no, total))

    cols = [
        ("キーID", 90), ("matrix", 120), ("物理位置", 220),
        ("Layer0", 250), ("Layer1", 240), ("Layer2", 230), ("Layer3", 240),
    ]
    x0, y0 = MX, 180
    yy = y0
    cx = x0
    draw.rectangle([x0, yy, x0 + sum(w for _, w in cols), yy + 40],
                   fill=(40, 70, 120))
    for t, w in cols:
        draw.text((cx + 10, yy + 6), t, font=F_NOTEB, fill=(255, 255, 255))
        cx += w
    yy += 46

    order = ["L00", "L01", "L02", "L03", "L04",
             "L10", "L11", "L12", "L13", "L14",
             "L20", "L21", "L22", "L23", "L24",
             "L30", "L31", "L32", "L33", "L34", "L35",
             "R04", "R03", "R02", "R01", "R00",
             "R14", "R13", "R12", "R11", "R10",
             "R24", "R23", "R22", "R21", "R20",
             "R35", "R34", "R33", "R32", "R31", "R30"]
    posname = {}
    for kid in order:
        ux, uy = POS[kid]
        side = "左" if kid[0] == "L" else "右"
        row = int(kid[1]); col = int(kid[2])
        posname[kid] = "%s %d列 %d段" % (side, col + 1, row + 1)

    for i, kid in enumerate(order):
        vals = [kid, "%d,%d" % matrix_of(kid), posname[kid],
                label(LAYER0[kid]).replace("\n", " "),
                label(LAYER1[kid]).replace("\n", " "),
                label(LAYER2[kid]).replace("\n", " "),
                label(LAYER3[kid]).replace("\n", " ")]
        if i % 2 == 0:
            draw.rectangle([x0, yy - 3, x0 + sum(w for _, w in cols), yy + 28],
                           fill=(244, 247, 252))
        cx = x0
        for v, (t, w) in zip(vals, cols):
            f = font(20, t == "キーID")
            draw.text((cx + 10, yy), str(v), font=f, fill=(35, 35, 35))
            cx += w
        yy += 31

    draw.text((MX, 1520),
              "Layer3 の「—」は透過 (下位レイヤーが有効)。matrix は keyball39.h の "
              "LAYOUT_universal 上の (行,列)。", font=F_TINY, fill=(140, 140, 140))
    return img


# ----------------------------------------------------------------------------
def build(ball_side):
    dead = RIGHT_BALL_DEAD if ball_side == "right" else LEFT_BALL_DEAD
    pages = []
    total = 9
    pages.append(page_layer(0, dead, ball_side, 1, total))
    pages.append(page_layer(1, dead, ball_side, 2, total))
    pages.append(page_layer(2, dead, ball_side, 3, total))
    pages.append(page_layer(3, dead, ball_side, 4, total))
    pages.append(page_symbols(5, total))
    pages.append(page_notes_a(6, total, ball_side))
    pages.append(page_notes_b(7, total, ball_side))
    pages.append(page_index(8, total))

    # 表紙
    cover, draw = new_page()
    draw.rectangle([0, 0, W, 8], fill=(40, 70, 120))
    draw.text((MX, 120), "Keyball39 キーマップ チートシート", font=font(66, True),
              fill=(25, 40, 70))
    draw.text((MX, 210), "US 配列 キー配置資料", font=font(46, True),
              fill=(40, 90, 150))
    draw.text((MX, 300),
              "QMK 0.22.14 / keymap: keyball/keyball39:jis   /   "
              "%s構成を想定" % ("右ボール" if ball_side == "right" else "左ボール"),
              font=F_SUB, fill=(90, 90, 90))
    y = 400
    y = notes_block(draw, MX, y, 1500, "この資料の内容",
                    "1. Layer 0〜3 の物理配置とキー割り当て (4 ページ)\n"
                    "2. 記号キーと Shift 文字の対応表 (US 配列)\n"
                    "3. 「想定通りに入力されない」ときの確認項目\n"
                    "4. 物理キー ⇔ matrix ⇔ 全レイヤー の対応表")
    y += 20
    y = notes_block(draw, MX, y, 1500, "すぐに確認すべき 3 点",
                    "・各キー右下の赤文字 = Shift を押したときに出る文字。\n"
                    "・ボール側の最下段は 3 キーだけ (右ボール: R35 / R34 / R30)。\n"
                    "・US⇔JIS トグルは初期値 ON (JIS モード)。"
                    "現在のモードは OLED の 4 行目右端に「JIS」/「US」で表示。",
                    color=(190, 40, 40))
    draw.text((MX, H - 60), "生成: make_cheatsheet.py  /  元: "
              "keyball/keyball39/keymaps/jis/keymap.c", font=F_TINY,
              fill=(150, 150, 150))
    pages.insert(0, cover)

    suffix = "us_rightball" if ball_side == "right" else "us_leftball"
    os.makedirs(OUT, exist_ok=True)
    for i, p in enumerate(pages, 1):
        p.save(os.path.join(OUT, "keyball39_%s_cheatsheet_p%d.png"
                            % (suffix, i)))
    pdf = os.path.join(OUT, "keyball39_%s_cheatsheet.pdf" % suffix)
    pages[0].save(pdf, save_all=True, append_images=pages[1:],
                  resolution=150.0)
    print("wrote", pdf, "and %d PNGs" % len(pages))


if __name__ == "__main__":
    build("right")
    build("left")
