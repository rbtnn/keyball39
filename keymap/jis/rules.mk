RGBLIGHT_ENABLE = yes

OLED_ENABLE = yes

# VIA を無効化。VIA の動的キーマップ (EEPROM) が優先されると
# ファームの keymaps[] が使われず、以前 REMAP/VIA で保存した内容が
# 残ってしまうため。no にすると必ずファームの keymaps[] が使われる。
VIA_ENABLE = no
# --- OLED にビルドバージョンを表示する (一時的) ---
# build.sh が BUILD_VER=B1220-1148 のように環境変数を export して渡す。
# make 側の変数として取り込むため、値が空なら "dev" にする。
ifeq ($(strip $(BUILD_VER)),)
  BUILD_VER = dev
endif
OPT_DEFS += -DBUILD_VER=\"$(BUILD_VER)\"
