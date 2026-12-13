/*
 * Keyball39 — JIS keymap with US→JIS auto-conversion + toggle
 * Based on the "via" keymap (English US layout).
 *
 * 機能:
 *  - 変換/無変換/¥/かな など JIS 固有キーを追加
 *  - process_record_user で「US 配列のキー」を「JIS 配列のキー」に自動変換
 *  - トグルキー（一番右下のキー）で US モード ↔ JIS モード を切り替え
 *    → JIS 版 Windows でも US 版 Linux でも使える
 */

#include QMK_KEYBOARD_H

#include "quantum.h"

// --- カスタムキーコード定義 ---
enum user_keycodes {
    KC_JSTOG = SAFE_RANGE,   // US↔JIS トグルキー
};

// --- レイヤー定義 ---
enum layers {
    _BASE = 0,   // Layer 0
    _L1   = 1,   // Layer 1
    _L2   = 2,   // Layer 2
    _L3   = 3,   // Layer 3
};

// --- JIS モード状態（トグルで切り替え / 初期値 ON = JIS 配列として動作） ---
static bool jis_mode = true;

// clang-format off
const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
  // keymap for JIS (based on via / US layout)
  [0] = LAYOUT_universal(
    KC_Q     , KC_W     , KC_E     , KC_R       , KC_T     ,                           KC_Y     , KC_U     , KC_I     , KC_O     , KC_P     ,
    KC_A     , KC_S     , KC_D     , KC_F       , KC_G     ,                           KC_H     , KC_J     , KC_K     , KC_L     , KC_SCLN  ,
    KC_Z     , KC_X     , KC_C     , KC_V       , KC_B     ,                           KC_N     , KC_M     , KC_COMM  , KC_DOT   , KC_SLSH  ,
    KC_LGUI  , KC_LALT  , KC_LCTL  , MO(1)      , MO(2)    , KC_SPC   ,     KC_ENT   , KC_LSFT  , _______  , _______  , _______  , KC_JSTOG
  ),

  // Layer 1: numbers & symbols（US 記号をそのまま、JIS モードで自動変換される）
  [1] = LAYOUT_universal(
    KC_1     , KC_2     , KC_3     , KC_4     , KC_5     ,                            KC_6     , KC_7     , KC_8     , KC_9     , KC_0     ,
    S(KC_1)  ,S(KC_2)   ,S(KC_3)   ,S(KC_4)   ,S(KC_5)   ,                           S(KC_6)   ,S(KC_7)   ,S(KC_8)   ,S(KC_9)   ,S(KC_0)   ,
    KC_NO    , KC_NO    , KC_GRV   , KC_MINS  , KC_EQL   ,                            KC_QUOT  , KC_LBRC  , KC_RBRC  , KC_NO    , KC_NUHS  ,
    _______  , _______  , _______  , _______  , _______  , _______  ,      _______  , _______  , _______  , _______  , _______  , _______
  ),

  // Layer 2: F-keys & mouse
  [2] = LAYOUT_universal(
    KC_F1    , KC_F2    , KC_F3    , KC_F4          , KC_F5        ,                            KC_F6   , KC_F7    , KC_F8    , KC_F9    , KC_F10  ,
    KC_LNG1  , KC_LNG2  , KC_BSPC  , KC_ESC         , KC_TAB       ,                            KC_BTN4 , KC_BTN1  , KC_BTN2  , SCRL_MO  , KC_F11  ,
    _______  , _______  , KC_DEL   , LCTL(KC_MINS)  , LCTL(KC_KP_PLUS),                            KC_LEFT , KC_DOWN  , KC_UP    , KC_RGHT  , _______ ,
    _______  , _______  , _______  , _______        , _______      , _______  ,      _______  , _______ , _______  , _______  , _______  , _______
  ),

  // Layer 3: RGB & settings
  [3] = LAYOUT_universal(
    _______  , _______  , _______   , _______  , _______ ,                            _______  , _______  , _______ , _______ , _______ ,
    _______  , _______  , _______   , _______  , _______ ,                            _______  , _______  , _______ , _______ , _______ ,
    _______  , _______  , _______   , _______  , _______ ,                            _______  , _______  , _______ , _______ , _______ ,
    _______  , _______  , _______   , _______  , _______ , _______  ,    _______    , _______  , _______  , _______ , _______ , _______
  )

};
// clang-format on

// =====================================================================
// process_record_user: トグル検出 + US→JIS 自動変換
// =====================================================================
//
// 目的:
//   OS が「JIS 配列」のとき、この keymap は US 配列のキーコードで書かれて
//   いるため、そのままでは別の記号が出てしまう。
//   JIS 配列では Shift を押したときの文字が US と大きく違う。
//
//   例:                 US 配列      JIS 配列
//     Shift + '          "            *
//     Shift + ;          :            +
//     Shift + =          +            ~
//     Shift + 6          ^            &
//     ' (単独)           '            :
//
//   そこで JIS モード ON のときは、押されたキー(と Shift の状態)から
//   「JIS 配列で同じ文字を出すキー」に置き換えて送り直す。
//
// 変換表は keymap_japanese.h (JP_*) から導出。

typedef struct {
    uint16_t base;       // US 配列のベースキーコード
    uint16_t normal;     // JIS 配列で「常態」の同じ文字を出すキー
    bool     normal_sh;  // normal 側で Shift が必要か
    uint16_t shifted;    // JIS 配列で「Shift 時」の同じ文字を出すキー
    bool     shifted_sh; // shifted 側で Shift が必要か
} us_to_jis_t;

#define NO_CONV 0

static const us_to_jis_t us_to_jis_table[] = {
    // baseキー   常態キー        常態S    Shiftキー      ShiftS
    {KC_GRV,      KC_LBRC,        true,    KC_EQL,        true },   // ` ~ (JIS の ~ は Shift+^)
    {KC_2,        KC_2,           false,   KC_LBRC,       false},   // 2 @
    {KC_6,        KC_6,           false,   KC_EQL,        false},   // 6 ^
    {KC_7,        KC_7,           false,   KC_6,          true },   // 7 &
    {KC_8,        KC_8,           false,   KC_QUOT,       true },   // 8 *
    {KC_9,        KC_9,           false,   KC_8,          true },   // 9 (
    {KC_0,        KC_0,           false,   KC_9,          true },   // 0 )
    {KC_MINS,     KC_MINS,        false,   KC_INT1,       true },   // - _
    {KC_EQL,      KC_MINS,        true,    KC_SCLN,       true },   // = +
    {KC_LBRC,     KC_RBRC,        false,   KC_RBRC,       true },   // [ {
    {KC_RBRC,     KC_NUHS,        false,   KC_NUHS,       true },   // ] }
    {KC_BSLS,     KC_INT1,        false,   KC_INT3,       true },   // \ |
    {KC_NUHS,     KC_INT1,        false,   KC_INT3,       true },   // NUHS は US では backslash
    {KC_SCLN,     KC_SCLN,        false,   KC_QUOT,       false},   // ; :
    {KC_QUOT,     KC_7,           true,    KC_2,          true },   // ' "
    {KC_COMM,     KC_COMM,        false,   KC_COMM,       true },   // , <
    {KC_DOT,      KC_DOT,         false,   KC_DOT,        true },   // . >
    {KC_SLSH,     KC_SLSH,        false,   KC_SLSH,       true },   // / ?
};


// ---------------------------------------------------------------------
// JIS モード変換
// ---------------------------------------------------------------------
// 物理 Shift をそのまま OS に送ると、JIS 配列では記号が変わる
// (例: Shift+; は '*'、Shift+' は '*'、Shift+= は '~')。
// そこで JIS モード中は Shift キー自体を横取りし (tracking_shift)、
// 「必要な文字を出すのに必要なモディファイア」だけを合成して送る。
//
// これにより、US 配列の keymap どおりの文字が JIS 配列 OS でも出る。

// JIS モードで物理 Shift が押されているか (左右別に管理)
static bool jis_shift_left  = false;
static bool jis_shift_right = false;

#define jis_shift_held() (jis_shift_left || jis_shift_right)

// ---------------------------------------------------------------------
// 押した瞬間に OS へ送ったキーコードを記録する。
// 離した瞬間は「記録した値」を使って必ず同じキーを離す。
// これがないと、Shift を先に離した場合などに
// 「押したキーと離すキーが食い違い」、キーが押しっぱなしになる
// (OS 側でリピートされ "::::::" が延々と入力される)。
// ---------------------------------------------------------------------
typedef struct {
    bool     valid;
    uint16_t keycode;
    bool     shift;
    uint8_t  mods;
} jis_pending_t;

static jis_pending_t jis_pending[MATRIX_ROWS][MATRIX_COLS];

// 指定キーコードを、Shift の有無 + 追加モディファイア (mods) 付きで送る。
//   mods は MOD_BIT(KC_LCTL) 等のビットマスク (Shift は含めない)
static void jis_send_mod(uint16_t kc, bool with_shift, uint8_t mods, bool pressed) {
    uint16_t code = (uint16_t)((kc & 0xFF) | ((uint16_t)mods << 8));
    if (with_shift) code |= QK_LSFT;
    if (pressed) {
        register_code16(code);
    } else {
        unregister_code16(code);
    }
}

// トグル: 一番右下のキー（KC_JSTOG）で JIS モード <-> US モード 切替
bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    bool pressed = record->event.pressed;
    uint8_t row = record->event.key.row;
    uint8_t col = record->event.key.col;

    // --- トグル ---
    if (keycode == KC_JSTOG) {
        if (pressed) {
            jis_mode       = !jis_mode;
            jis_shift_left = false;
            jis_shift_right = false;
        }
        return false;
    }

    if (!jis_mode) return true;   // US モードは素通し

    // --- JIS モード: 物理 Shift を横取りする (左右別に追跡) ---
    if (keycode == KC_LSFT || keycode == KC_RSFT) {
        if (keycode == KC_LSFT) {
            jis_shift_left = pressed;
        } else {
            jis_shift_right = pressed;
        }
        // OS には送らない。必要なときだけ記号キー側で合成する。
        return false;
    }

    // --- JIS モード: 記号キーの変換 ---
    //
    // keycode は次の 3 種類がありうる:
    //   (a) 素のキーコード      : KC_GRV, KC_EQL, ...   (0x0004-0x00FF)
    //   (b) モディファイア付き  : S(KC_2), LCTL(KC_MINS), ...  (QK_MODS: 0x0100-0x1FFF)
    //   (c) その他 (レイヤー等) : MO(1), LT(), KC_TRNS, ...  -> 触らない
    //
    // (a)(b) は「ベースキー」を取り出して変換し、モディファイアを付け直す。
    uint16_t base    = keycode;
    uint8_t  mods    = 0;
    bool     synth_s = false;

    if (IS_QK_MODS(keycode)) {
        mods = QK_MODS_GET_MODS(keycode);
        base = QK_MODS_GET_BASIC_KEYCODE(keycode);
        if (mods & MOD_BIT(KC_LSFT)) synth_s = true;
    }

    // 変換対象は素の文字/記号キーだけ。それ以外は QMK に任せる。
    if (base < KC_A) return true;

    // ---------------------------------------------------------------
    // リリース: 押したときに記録したキーコードをそのまま離す
    // ---------------------------------------------------------------
    if (!pressed) {
        jis_pending_t *p = &jis_pending[row][col];
        if (p->valid) {
            // 記録済みなら、必ず「押したときと同じキー」を離す
            jis_send_mod(p->keycode, p->shift, p->mods, false);
            p->valid = false;
            return false;
        }
        // 記録がない (JIS モード切替前に押した等) 場合は通常処理
        return true;
    }

    // ---------------------------------------------------------------
    // プレス: 変換先を決めて送り、その内容を記録する
    // ---------------------------------------------------------------
    bool shift_now = synth_s || jis_shift_held();

    uint16_t dst       = 0;
    bool     dst_shift = false;
    bool     found     = false;
    for (uint8_t i = 0; i < sizeof(us_to_jis_table) / sizeof(us_to_jis_table[0]); i++) {
        const us_to_jis_t *e = &us_to_jis_table[i];
        if (e->base != base) continue;
        dst       = shift_now ? e->shifted : e->normal;
        dst_shift = shift_now ? e->shifted_sh : e->normal_sh;
        found     = true;
        break;
    }

    uint8_t keep = mods & (MOD_BIT(KC_LCTL) | MOD_BIT(KC_RCTL) |
                           MOD_BIT(KC_LALT) | MOD_BIT(KC_RALT) |
                           MOD_BIT(KC_LGUI) | MOD_BIT(KC_RGUI));

    if (found) {
        jis_send_mod(dst, dst_shift, keep, true);
        jis_pending[row][col] = (jis_pending_t){true, dst, dst_shift, keep};
        return false;
    }

    // 変換対象外。
    // 物理 Shift を押しながらの「普通の文字キー」だけは Shift を合成する。
    if (jis_shift_held() && !IS_QK_MODS(keycode)) {
        bool is_plain = (keycode >= KC_A && keycode <= KC_RGUI);
        if (is_plain) {
            jis_send_mod(base, true, 0, true);
            jis_pending[row][col] = (jis_pending_t){true, base, true, 0};
            return false;
        }
    }

    return true;
}

layer_state_t layer_state_set_user(layer_state_t state) {
    // Layer 3 のときスクロールモード自動有効化
    keyball_set_scroll_mode(get_highest_layer(state) == 3);
    return state;
}

// 起動時に EEPROM の動的キーマップ設定を消去する。
// 以前 REMAP/VIA で保存したキーマップが残っていると、ファームの
// keymaps[] が使われず「hex と実際の動作が違う」ことがあるため。
void keyboard_post_init_user(void) {
    eeconfig_init();
}

#ifdef OLED_ENABLE

#    include "lib/oledkit/oledkit.h"

// =====================================================================
// OLED 表示 (128x32 / 4 行 x 21 文字)
//
//   1 行目: 2026/12/13 13:55   (ビルド日時 yyyy/mm/dd hh:mm, 行いっぱい)
//   2 行目: R3 C0  K1D         (最後に処理したキーの行・列・キーコード)
//   3 行目: Layer 2            (現在のレイヤー番号)
//   4 行目: JIS / US           (US<->JIS 変換モード)
//
// 表示は上記のみ。トラックボール情報などは出さない。
// =====================================================================

#ifndef BUILD_VER
#    define BUILD_VER "dev"
#endif

// 0-15 を 1 文字 (0-9,a-f) にする
static char hex1(uint8_t v) {
    v &= 0x0F;
    return (v < 10) ? (char)('0' + v) : (char)('a' + v - 10);
}

// 1 行を組み立てて描く。残りは空白で埋めて前回の残像を消す。
static void oled_line(uint8_t line, const char *s) {
    oled_set_cursor(0, line);
    uint8_t n = 0;
    for (; s[n] != '\0' && n < 21; n++) oled_write_char(s[n], false);
    for (; n < 21; n++) oled_write_char(' ', false);
}

void oledkit_render_info_user(void) {
    oled_clear();

    char buf[22];

    // レイアウト (21 文字 x 4 行):
    //   ラベルは先頭 2 スペースの後に置き、値を 7 桁目に揃える。
    //
    //     "  Date 2026/12/12"
    //     "  Time 14:29"
    //     "  Key  R3 C0 K1D"
    //     "  Lay  2   Mode JIS"

    // ---- 1 行目: 日付 ----
    //   BUILD_VER は "yyyy/mm/dd_hh:mm" 形式 (空白は '_' に置換済み)
    {
        uint8_t n = 0;
        buf[n++] = ' '; buf[n++] = ' ';                 // 左余白
        const char *lab = "Date";
        for (uint8_t i = 0; lab[i]; i++) buf[n++] = lab[i];
        buf[n++] = ' ';                                  // 区切り

        // 日付部分のみ (yyyy/mm/dd = 10 文字)
        const char *v = BUILD_VER;
        for (uint8_t i = 0; v[i] && v[i] != '_' && n < 21; i++) {
            buf[n++] = (v[i] == '_') ? ' ' : v[i];
        }
        buf[n] = '\0';
        oled_line(0, buf);
    }

    // ---- 2 行目: 時刻 ----
    {
        uint8_t n = 0;
        buf[n++] = ' '; buf[n++] = ' ';
        const char *lab = "Time";
        for (uint8_t i = 0; lab[i]; i++) buf[n++] = lab[i];
        buf[n++] = ' ';

        // '_' 以降の時刻部分 (hh:mm = 5 文字)
        const char *v = BUILD_VER;
        while (*v && *v != '_') v++;
        if (*v == '_') v++;
        for (uint8_t i = 0; v[i] && n < 21; i++) {
            buf[n++] = (v[i] == '_') ? ' ' : v[i];
        }
        buf[n] = '\0';
        oled_line(1, buf);
    }

    // ---- 3 行目: 行列・キーコード ----
    //   "  Key  R3 C0 K1D"
    //   Key は 3 文字なので 2 スペースで値を 7 桁目に合わせる
    {
        uint8_t n = 0;
        buf[n++] = ' '; buf[n++] = ' ';
        const char *lab = "Key";
        for (uint8_t i = 0; lab[i]; i++) buf[n++] = lab[i];
        buf[n++] = ' '; buf[n++] = ' ';

        buf[n++] = 'R'; buf[n++] = hex1(keyball.last_pos.row);
        buf[n++] = ' ';
        buf[n++] = 'C'; buf[n++] = hex1(keyball.last_pos.col);
        buf[n++] = ' ';
        buf[n++] = 'K'; buf[n++] = hex1(keyball.last_kc >> 4);
        buf[n++] = hex1(keyball.last_kc);
        buf[n]   = '\0';
        oled_line(2, buf);
    }

    // ---- 4 行目: レイヤー + モード ----
    //   "  Lay  2   Mode JIS"
    {
        uint8_t n = 0;
        buf[n++] = ' '; buf[n++] = ' ';
        const char *lab = "Lay";
        for (uint8_t i = 0; lab[i]; i++) buf[n++] = lab[i];
        buf[n++] = ' '; buf[n++] = ' ';

        buf[n++] = (char)('0' + get_highest_layer(layer_state));
        buf[n++] = ' '; buf[n++] = ' '; buf[n++] = ' ';   // 区切り

        const char *mlab = "Mode";
        for (uint8_t i = 0; mlab[i]; i++) buf[n++] = mlab[i];
        buf[n++] = ' ';
        const char *m = jis_mode ? "JIS" : "US ";
        buf[n++] = m[0]; buf[n++] = m[1]; buf[n++] = m[2];
        buf[n]   = '\0';
        oled_line(3, buf);
    }
}
#endif
