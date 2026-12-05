# 刻のカケラ: 戦闘・移動・時代の切り替えの効果音を作る（2026-12-05、楓さん「効果音にもこだわりたい」）
#   録音の手触りが要るもの（打撃・布・足音）は Kenney の CC0 素材（Art/CC0/kenney_audio/、出典は docs/クレジット.md）を使い、
#   風切り・刻銃・砕ける光・時代の切り替えは数式で作って重ねる（自作）
#
#   出力: Art/Audio/SFX/*.wav（48kHz、16bit、モノ）
#     SFX_Swing1 / 2 / 3     … 剣の振り（横薙ぎ・斬り上げ・振り下ろし）。帯域を動かすノイズの風切り + 刃の細い鳴り + 布の擦れ
#     SFX_SwordHit / Heavy   … 剣が当たる（肉と鎧の打撃 + 刃の「しゃっ」+ 低い「どん」）。Heavy は 3 段目
#     SFX_TimeGun            … 現代の刻銃（時計の「カチ」で始まり、乾いた破裂と、ばねのような短い鳴りで消える）
#     SFX_Dodge              … 回避（低い風切り + 布）
#     SFX_Hurt               … カエデが打たれる（鈍い打撃。声は入れない）
#     SFX_Shatter            … 敵が光の欠片に分かれる（ガラスの割れ + 上から降るきらめき + 低い吸い込み）
#     SFX_EraShift           … 時代が移る（遠い鐘の和音が逆回しでふくらみ、着いた瞬間に澄んだ一打と秒針の音）
#     SFX_Step_<時代>_1..3   … 足音（過去 = 石畳、現代 = コンクリート、未来 = 金属の床、廃墟 = 土と草）
# 使い方（リポジトリ直下で）: python tools/audio/make_combat_sfx.py
import os
import subprocess
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
K = os.path.join(ROOT, "Art", "CC0", "kenney_audio")
OUT = os.path.join(ROOT, "Art", "Audio", "SFX")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20261205)


def load(rel):
    """Kenney の ogg を 48kHz モノの float にする（ffmpeg）"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(K, rel), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         check=True, capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    i = np.argmax(np.abs(x) > 0.01 * np.max(np.abs(x)))   # 頭の無音を詰める
    return x[max(0, i - 48):]


def imp(name):
    return load("impact-sounds/Audio/%s.ogg" % name)


def rpg(name):
    return load("rpg-audio/Audio/%s.ogg" % name)


def ui(name):
    return load("interface-sounds/Audio/%s.ogg" % name)


def t(sec):
    return np.arange(int(sec * SR)) / SR


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, btype="low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, btype="high", fs=SR, output="sos"), x)


def mix(length, *layers):
    """(音, 始まりの秒, 大きさ) を重ねる"""
    out = np.zeros(int(length * SR))
    for x, start, g in layers:
        s = int(start * SR)
        n = min(len(x), len(out) - s)
        if n > 0:
            out[s:s + n] += x[:n] * g
    return out


def pitch(x, ratio):
    """再生の速さを変えて音の高さを変える（短い効果音用）"""
    idx = np.arange(0, len(x) - 1, ratio)
    return np.interp(idx, np.arange(len(x)), x)


def fade(x, a=0.002, r=0.03):
    n_a, n_r = int(a * SR), int(r * SR)
    y = x.copy()
    if n_a:
        y[:n_a] *= np.linspace(0, 1, n_a)
    if n_r:
        y[-n_r:] *= np.linspace(1, 0, n_r)
    return y


def save(name, x, peak_db=-1.0):
    x = fade(x)
    x = x / (np.max(np.abs(x)) + 1e-9) * 10 ** (peak_db / 20)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    print("%-22s %.2fs" % (name, len(x) / SR))


def whoosh(dur, f0, f1, peak_at=0.55, q=0.35, seed=0):
    """風切り: ホワイトノイズを、中心の高さを f0 → f1 → f0 へ動かす帯域で通す（短く区切って少しずつ）"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    noise = r.standard_normal(n)
    out = np.zeros(n)
    hop = 256
    env_t = np.linspace(0, 1, n)
    centre = np.where(env_t < peak_at, f0 + (f1 - f0) * (env_t / peak_at) ** 1.5, f1 + (f0 - f1) * ((env_t - peak_at) / (1 - peak_at)))
    win = np.hanning(hop * 2)
    for s in range(0, n - hop * 2, hop):
        c = centre[s + hop]
        seg = bp(noise[max(0, s - 2048):s + hop * 2], c * (1 - q), c * (1 + q))[-hop * 2:]
        out[s:s + hop * 2] += seg * win
    env = np.where(env_t < peak_at, (env_t / peak_at) ** 2.2, np.exp(-(env_t - peak_at) / (1 - peak_at) * 4.0))
    return out * env


def ring(dur, freqs, tau, amp=1.0):
    """刃の細い鳴り（減衰する正弦の和。わずかにうなる）"""
    tt = t(dur)
    y = np.zeros_like(tt)
    for i, f in enumerate(freqs):
        y += np.sin(2 * np.pi * f * tt + i) * np.exp(-tt / (tau / (1 + 0.4 * i))) / (1 + i)
        y += 0.5 * np.sin(2 * np.pi * (f * 1.003) * tt) * np.exp(-tt / (tau / (1 + 0.4 * i))) / (1 + i)
    return y * amp


def thump(dur, f_hi, f_lo, tau):
    """低い「どん」: 高さが下がる正弦"""
    tt = t(dur)
    f = f_lo + (f_hi - f_lo) * np.exp(-tt / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / tau)


# ---- 剣の振り ----
cloth = [rpg("cloth%d" % i) for i in (1, 2, 3, 4)]
for i, (dur, f0, f1, pk, blade, cl) in enumerate([(0.34, 500, 2600, 0.5, 3400, 0), (0.32, 700, 3000, 0.45, 3900, 1), (0.46, 300, 1900, 0.6, 2700, 2)], start=1):
    w = whoosh(dur, f0, f1, pk, seed=i)
    sh = hp(ring(0.35, [blade, blade * 1.51, blade * 2.13], 0.06), 1500) * np.r_[np.zeros(int(pk * dur * SR * 0.7)), np.ones(int(0.35 * SR))][:int(0.35 * SR)]
    body = lp(whoosh(dur, f0 * 0.4, f1 * 0.35, pk, q=0.5, seed=10 + i), 900)   # 重さ（低い風）
    save("SFX_Swing%d" % i, mix(dur + 0.25, (w, 0, 1.0), (body, 0, 0.7 if i == 3 else 0.45), (sh, dur * pk * 0.6, 0.08), (hp(cloth[cl], 300), 0.0, 0.35)))

# ---- 剣が当たる ----
punch = [imp("impactPunch_heavy_%03d" % i) for i in range(5)]
plate = [imp("impactPlate_light_%03d" % i) for i in range(5)]
slice_ = rpg("knifeSlice")
save("SFX_SwordHit", mix(0.6, (punch[1], 0, 1.0), (hp(slice_, 1200), 0.0, 0.55), (plate[2], 0.004, 0.35), (thump(0.25, 140, 55, 0.07), 0, 0.8),
                          (hp(ring(0.5, [2900, 4420], 0.09), 2000), 0.01, 0.10)))
save("SFX_SwordHitHeavy", mix(0.9, (punch[3], 0, 1.0), (punch[0], 0.012, 0.5), (hp(rpg("knifeSlice2"), 1000), 0.0, 0.6), (imp("impactPlate_heavy_001"), 0.006, 0.45),
                               (thump(0.5, 120, 38, 0.14), 0, 1.1), (hp(ring(0.8, [2300, 3480, 5010], 0.16), 1800), 0.015, 0.12)))

# ---- 現代の刻銃: 時計の「カチ」→ 乾いた破裂 → ばねの鳴り ----
tt = t(0.7)
crack = hp(rng.standard_normal(len(tt)), 900) * np.exp(-tt / 0.018)
boom = lp(rng.standard_normal(len(tt)), 700) * np.exp(-tt / 0.07) * 1.6
spring = ring(0.7, [1180, 1760], 0.12) * 0.6
save("SFX_TimeGun", mix(0.75, (ui("tick_002"), 0, 0.7), (crack, 0.018, 1.0), (boom, 0.018, 0.9), (thump(0.3, 160, 60, 0.06), 0.018, 0.9),
                         (spring, 0.03, 0.18), (hp(imp("impactMetal_light_003"), 1500), 0.02, 0.25)))

# ---- 回避 ----
save("SFX_Dodge", mix(0.5, (lp(whoosh(0.36, 250, 1300, 0.35, q=0.5, seed=21), 3000), 0, 1.0), (hp(cloth[3], 250), 0.0, 0.6),
                       (imp("footstep_concrete_002") * 0.5, 0.30, 0.5)))

# ---- 打たれる ----
save("SFX_Hurt", mix(0.5, (imp("impactSoft_heavy_002") if os.path.exists(os.path.join(K, "impact-sounds/Audio/impactSoft_heavy_002.ogg")) else punch[2], 0, 1.0),
                      (thump(0.35, 110, 45, 0.09), 0, 1.0), (lp(punch[4], 1500), 0.005, 0.6)))

# ---- 光の欠片に分かれる ----
tt = t(1.6)
sparkle = np.zeros(len(tt))
for k in range(70):   # 上から降るきらめき（だんだん低く、まばらに）
    s = rng.uniform(0.05, 1.2) ** 1.3
    f = rng.uniform(2600, 7200) * (1 - 0.35 * s / 1.2)
    n0 = int(s * SR)
    seg = t(0.25)
    g = np.sin(2 * np.pi * f * seg) * np.exp(-seg / rng.uniform(0.03, 0.09)) * rng.uniform(0.2, 1.0) * np.minimum(1, seg / 0.004)   # 立ち上がりを 4ms で（プチッと鳴らさない）
    sparkle[n0:n0 + len(seg)] += g[:len(sparkle) - n0]
suck = lp(rng.standard_normal(len(tt)), 400) * np.minimum(1, tt / 0.05) * np.exp(-tt / 0.35)
save("SFX_Shatter", mix(1.7, (imp("impactGlass_heavy_002"), 0, 0.9), (imp("impactGlass_medium_004"), 0.03, 0.6), (sparkle, 0.02, 0.22),
                         (suck, 0, 0.55), (thump(0.4, 90, 40, 0.12), 0, 0.5)))

# ---- 時代が移る: 逆回しの鐘の和音がふくらみ（0〜0.55 秒）、澄んだ一打と秒針 ----
tt = t(1.4)
chord = np.zeros(len(tt))
for f, a in ((392.0, 1.0), (587.3, 0.7), (783.99, 0.55), (1174.7, 0.3), (196.0, 0.45)):
    chord += a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.5)
rev = chord[:int(0.55 * SR)][::-1] * np.linspace(0.1, 1, int(0.55 * SR)) ** 2
shimmer = hp(rng.standard_normal(int(0.55 * SR)), 5000) * np.linspace(0, 1, int(0.55 * SR)) ** 3 * 0.15
strike = ring(1.3, [1568.0, 2349.3, 3136.0], 0.35)
save("SFX_EraShift", mix(1.9, (rev, 0, 0.8), (shimmer, 0, 1.0), (strike, 0.55, 0.45), (ui("tick_001"), 0.56, 0.5), (ui("tick_004"), 1.06, 0.35),
                          (thump(0.5, 70, 35, 0.2), 0.55, 0.6)))

# ---- 足音（時代ごとに 3 つ）----
steps = {
    "Past": [hp(rpg("footstep0%d" % i), 120) for i in (1, 4, 7)],                                       # 石畳（革の靴）
    "Present": [hp(imp("footstep_concrete_%03d" % i), 100) for i in (0, 1, 3)],                       # コンクリート
    "Future": [mix(0.4, (hp(imp("footstep_concrete_%03d" % i), 160), 0, 1.0), (hp(imp("impactMetal_light_%03d" % i), 1800), 0.003, 0.10)) for i in (2, 3, 4)],   # 金属の床
    "Ruins": [mix(0.45, (imp("footstep_grass_%03d" % i), 0, 1.0), (lp(imp("footstep_snow_%03d" % i), 2500), 0.005, 0.35)) for i in (0, 2, 4)],               # 土と草、砂利
}
for era, xs in steps.items():
    for j, x in enumerate(xs, start=1):
        save("SFX_Step_%s_%d" % (era, j), x[:int(0.45 * SR)], peak_db=-4.0)
