/*
 * Keyball39 JIS keymap configuration
 * Based on the "via" keymap config.
 */

#pragma once

#ifdef RGBLIGHT_ENABLE
#    define RGBLIGHT_EFFECT_STATIC_GRADIENT
#endif

// タップ/ホールド判定の遅延（ms）
#define TAP_CODE_DELAY 5

// トラックボール → マウス変換
#define POINTING_DEVICE_AUTO_MOUSE_ENABLE
#define AUTO_MOUSE_DEFAULT_LAYER 1