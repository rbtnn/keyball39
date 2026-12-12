# Keyball39 JIS keymap — Docker build environment
#
# 公式の QMK ファームウェア (0.22.14) と Yowkees/keyball のキーボード定義を取得し、
# このリポジトリの keymap/ を上書きしてビルドする。
#
# NOTE: bind mount が不安定な環境でも動くよう、COPY のみで完結させている。
FROM ghcr.io/qmk/qmk_cli:latest
WORKDIR /usr/src

# --- QMK 本体 (Keyball CI と同じバージョンに固定) ---
RUN git clone --recursive --branch 0.22.14 https://github.com/qmk/qmk_firmware.git __qmk__
RUN qmk setup --home __qmk__ --yes

# 依存関係は qmk CLI が実際に使う Python (uv tool venv) に入れる
RUN /opt/uv/tools/qmk/bin/python3 -m pip install -q -r __qmk__/requirements.txt

# QMK 0.22.14 は Python 3.12+ で削除された ast.Num を使っており、
# 同梱の Python 3.14 では動かないため ast.Constant に置き換える
RUN sed -i \
      -e 's/isinstance(node, ast\.Num)/isinstance(node, ast.Constant)/' \
      -e 's/return node\.n$/return node.value/' \
      __qmk__/lib/python/qmk/math.py \
 && grep -n 'ast.Constant\|node.value' __qmk__/lib/python/qmk/math.py

# --- Keyball のキーボード定義 (公式リポジトリから取得) ---
RUN git clone --depth 1 https://github.com/Yowkees/keyball.git /usr/src/keyball-upstream \
 && cp -r /usr/src/keyball-upstream/qmk_firmware/keyboards/keyball __qmk__/keyboards/ \
 && rm -rf /usr/src/keyball-upstream

# --- このリポジトリのカスタムキーマップを重ねる ---
COPY keymap/jis /usr/src/__qmk__/keyboards/keyball/keyball39/keymaps/jis

# ビルドスクリプト
COPY build.sh /usr/src/app/build.sh
RUN chmod +x /usr/src/app/build.sh && mkdir -p /usr/src/app/tmp
