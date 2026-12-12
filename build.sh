#!/bin/bash
# Keyball39 JIS keymap build script (Docker コンテナ内で実行)
#
# Dockerfile が以下を済ませている:
#   1. QMK 0.22.14 を clone
#   2. Yowkees/keyball のキーボード定義を取得
#   3. このリポジトリの keymap/jis を keymaps/jis に上書き
# ここではコンパイルと成果物のコピーだけを行う。
set -e

QMK_HOME_DIR="/usr/src/__qmk__"
OUT_DIR="/usr/src/app/tmp"

KEYBOARD="keyball/keyball39"
KEYMAP="jis"

# ビルド日時 (OLED に表示する)。yyyy/mm/dd hh:mm だが、make の都合で空白を _ に。
BUILD_VER="$(date +%Y/%m/%d_%H:%M)"
export BUILD_VER

# QMK が旧版だと警告を出すので、キーボードとキーマップを引数で明示する
qmk compile -j 4 -kb "$KEYBOARD" -km "$KEYMAP"

# 生成物を tmp/ へ
mkdir -p "$OUT_DIR"
HEX=""
for cand in \
  "$QMK_HOME_DIR/keyball_keyball39_jis.hex" \
  "$QMK_HOME_DIR/.build/keyball_keyball39_jis.hex" \
  "$QMK_HOME_DIR/keyball39_jis.hex"; do
  if [ -f "$cand" ]; then HEX="$cand"; break; fi
done
if [ -z "$HEX" ]; then
  HEX="$(find "$QMK_HOME_DIR" -maxdepth 2 -name '*keyball39*jis*.hex' | head -1)"
fi
if [ -z "$HEX" ]; then
  echo "ERROR: .hex が見つかりません" >&2
  exit 1
fi

cp "$HEX" "$OUT_DIR/keyball39.hex"

echo "=== Build complete ==="
echo "Firmware: $OUT_DIR/keyball39.hex"
ls -l "$OUT_DIR/keyball39.hex"
