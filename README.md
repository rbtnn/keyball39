# keyball39

Keyball39 (右ボール / 39キー) 用の QMK キーマップとビルド環境。

- ベース: QMK Firmware **0.22.14**
- キーボード定義: [Yowkees/keyball](https://github.com/Yowkees/keyball)
- 対象: **Keyball39 (ProMicro / ATmega32u4, Caterina bootloader)**

---

## 特徴

- **US 配列ベース**のキーマップ（QWERTY）
- **US⇔JIS 変換トグル**付き
  - JIS 配列の Windows でも、US 配列どおりの記号が入力できる
  - 右下のキーで切り替え、現在のモードは OLED に表示
- **OLED 表示**: ビルド日時 / 行列・キーコード / レイヤー番号 / US-JIS
- **VIA 無効**（後述。EEPROM の動的キーマップに上書きされないようにするため）
- **トラックボール**: Layer 3 で自動的にスクロールモード

---

## ビルド

Docker があれば、どの環境でも同じファームウェアが作れる。

```bash
cd keyball39

# 1. イメージをビルド（QMK 0.22.14 と keyball 定義を取得）
docker build -t keyball39-build .

# 2. コンパイルして .hex を取り出す
docker run --name kb keyball39-build bash /usr/src/app/build.sh
docker cp kb:/usr/src/app/tmp/keyball39.hex ./keyball39.hex
docker rm kb
```

または Docker Compose で:

```bash
docker compose up --build
```

生成物は `keyball39.hex` です。

---

## 書き込み

1. [QMK Toolbox](https://qmk.fm/toolbox) を起動
2. `keyball39.hex` をドロップ
3. キーボードのリセットボタンを素早く2回押す（Caterina ブートローダ）
4. Flash

> **注意**: 左右 **両方** の ProMicro に同じファームウェアを書き込むこと。

---

## キーマップ

物理的な並びは左右で次のとおり。`L/R` は左右、数字は物理位置（左→右・上→下）。

```
左手                                     右手
L00 L01 L02 L03 L04                      R04 R03 R02 R01 R00
L10 L11 L12 L13 L14                      R14 R13 R12 R11 R10
L20 L21 L22 L23 L24                      R24 R23 R22 R21 R20
L30 L31 L32 L33 L34 L35          [ボール]  R35 R34 ※R30
```

※ 右ボール構成のため、右手最下段は **R35 / R34 / R30 の3キー**（R31/R32/R33 は基板に無い）。

### Layer 0 — ベース

```
Q     W     E     R     T          Y     U     I     O     P
A     S     D     F     G          H     J     K     L     ;
Z     X     C     V     B          N     M     ,     .     /
Win   Alt   Ctrl  MO(1) MO(2) SPC  ENT   Shift -     -     US⇔JIS
```

| 物理位置 | キー | 備考 |
|---|---|---|
| L30 | `Win` | |
| L31 | `Alt` | |
| L32 | `Ctrl` | |
| L33 | `MO(1)` | 押している間 Layer 1 |
| L34 | `MO(2)` | 押している間 Layer 2 |
| L35 | `Space` | |
| R35 | `Enter` | |
| R34 | `Shift` | 物理 Shift（JIS モードではファームが制御） |
| R30 | `US⇔JIS` | 押すたびに変換モードを切替 |

### Layer 1 — 数字・記号（`MO(1)` を押している間）

```
1  2  3  4  5        6  7  8  9  0
!  @  #  $  %        ^  &  *  (  )
-  -  `  -  =        '  [  ]  -  \
（最下段は Layer 0 のまま）
```

> **Shift すると**: `1!` `2@` `3#` `4$` `5%` `6^` `7&` `8*` `9(` `0)`、
> `` `~ `` `- _` `= +` `' "` `[ {` `] }` `\ |` が出ます。

### Layer 2 — ファンクション・マウス（`MO(2)` を押している間）

```
F1  F2  F3  F4  F5       F6  F7  F8  F9  F10
かな 英数 BSpc ESC Tab    Btn4 Btn1 Btn2 スクロール F11
-   -   Del Ctrl+- Ctrl+(テンキー+)  ← ↓ ↑ →
（最下段は Layer 0 のまま）
```

- `Ctrl+-` / `Ctrl+テンキー+` は **メモ帳のフォント拡大縮小・Excel の行追加**などに使える
- `KC_KP_PLUS`（テンキーの `+`）を使うことで **US/JIS どちらの配列でも同じ動作**

### Layer 3 — RGB・設定

現状はすべて透過（`_______`）です。Layer 3 に入ると
トラックボールが自動的にスクロールモードになります
（`layer_state_set_user()` が `keyball_set_scroll_mode(true)` を呼ぶ）。

---

## US⇔JIS 変換について

### なぜ必要か

このキーマップは **US 配列のキーコード**で書かれています。ところが
**Windows のキーボードレイアウトが「日本語 (106/109)」** だと、同じキーコードでも
違う文字が出ます。

| 操作 | US 配列 | JIS 配列 |
|---|---|---|
| `Shift + 2` | `@` | `"` |
| `Shift + 6` | `^` | `&` |
| `Shift + ;` | `:` | `+` |
| `Shift + '` | `"` | `*` |
| `Shift + =` | `+` | `~` |
| `Shift + -` | `_` | `=` |
| `` ` `` | `` ` `` | （半角/全角） |
| `[` | `[` | `@` |

### 仕組み

右下の `US⇔JIS` キー（`KC_JSTOG`）で **JIS モード** を ON/OFF します。

| モード | OLED | 動作 |
|---|---|---|
| US | `US` | 変換なし。**OS が英語 (101/102) のとき** |
| JIS | `JIS` | US 配列の記号を JIS 配列用に変換。**OS が日本語 (106/109) のとき** |

**OS の配列と OLED の表示を一致させてください。** 食い違うと文字化けします。

### 変換の実装

`process_record_user()` が以下の処理を行います。

1. **物理 Shift を横取り**する（OS には送らず、状態だけ記録）
2. 記号キーが押されたら、**JIS 配列で同じ文字を出すキー** に置き換えて送る
3. `S(KC_2)` のような Shift 付きキーコードや、`LCTL(KC_MINS)` のような
   モディファイア付きキーコードも分解して変換する

変換テーブルは `keymap.c` の `us_to_jis_table[]` にあります。

### 主な変換例

| US のキー | 出したい文字 | JIS での送信 |
|---|---|---|
| `` ` `` | `` ` `` | `Shift + [` |
| `Shift + `` ` `` | `~` | `Shift + ^` |
| `Shift + 2` | `@` | `[` |
| `Shift + 6` | `^` | `^` |
| `Shift + 7` | `&` | `Shift + 6` |
| `Shift + 8` | `*` | `Shift + :` |
| `Shift + ;` | `:` | `:` |
| `Shift + '` | `"` | `Shift + 2` |
| `=` | `=` | `Shift + -` |
| `Shift + =` | `+` | `Shift + ;` |
| `[` | `[` | `]` |
| `]` | `]` | `\` |
| `\` | `\` | `\`（JIS の `\` キー） |

---

## OLED 表示

128x32 の OLED に 4 行表示します。

```
2026/12/12 14:29      ← ビルド日時 (yyyy/mm/dd hh:mm)
R3 C0  Ke3            ← 最後に処理したキーの 行/列/キーコード
Layer 0               ← 現在のレイヤー番号
JIS                   ← US⇔JIS 変換モード
```

ビルド日時は `build.sh` がコンパイル時に埋め込みます。

---

## VIA を無効にしている理由

`keymap/jis/rules.mk` で `VIA_ENABLE = no` にしています。

VIA が有効だと、**EEPROM に保存された「動的キーマップ」がファームの
`keymaps[]` より優先**されます。以前 REMAP や VIA でキーマップを変更していると、
**ファームを焼き直しても古い内容が使われ続けます**（実際にこの症状で
「hex の中身と実機の動作が違う」という問題が起きました）。

VIA を無効化することで、常にファームの `keymaps[]` が使われます。

また `keyboard_post_init_user()` で `eeconfig_init()` を呼び、
起動時に EEPROM の動的キーマップ設定を消去しています。

> **VIA を使いたい場合**は `VIA_ENABLE = yes` に戻し、
> `keyboard_post_init_user()` を削除してください。その場合は
> REMAP/VIA 側でも同じ配置に設定し直す必要があります。

---

## ディレクトリ構成

```
.
├── Dockerfile          ビルド環境（QMK と keyball を取得して keymap を重ねる）
├── build.sh            コンパイルスクリプト（コンテナ内で実行）
├── compose.yml         Docker Compose 定義
├── keymap/
│   └── jis/            カスタムキーマップ（このリポジトリの本体）
│       ├── keymap.c    キーマップ本体 + US⇔JIS 変換 + OLED 表示
│       ├── config.h    タップ遅延・オートマウス設定
│       └── rules.mk    RGBLIGHT/OLED 有効、VIA 無効
├── doc/
│   └── make_cheatsheet.py   キーマップ資料（チートシート）生成スクリプト
├── README.md
└── LICENSE
```

## キーマップ資料の生成（任意）

```bash
pip install pillow
python3 doc/make_cheatsheet.py
```

`doc/` 以下に PDF と PNG が生成されます（右ボール / 左ボール両方）。

---

## ライセンス

[keymap/jis/keymap.c](keymap/jis/keymap.c) は
[Yowkees/keyball](https://github.com/Yowkees/keyball) の `keymaps/via/keymap.c`
（GPL-2.0）をベースにしています。本リポジトリも **GPL-2.0** で公開します。

詳細は [LICENSE](LICENSE) を参照。
