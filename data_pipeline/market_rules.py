"""
Bộ rule luận giải nhận định thị trường (rules v1).

Nguyên tắc:
  1. Mỗi chỉ số mỗi ngày chỉ có MỘT trạng thái (7 trạng thái, xét rule theo thứ tự,
     khớp rule nào trước thì dừng) và MỘT hành động (5 mức cố định).
  2. Hành động gốc lấy từ trạng thái; các điều chỉnh chỉ được HẠ tối đa 1 bậc.
  3. "Lý do" chỉ chứa tín hiệu cùng chiều với trạng thái, tín hiệu ngược chiều
     luôn nằm ở "Rủi ro".
  4. Một kết luận (verdict) dùng lại nguyên văn ở mọi tab.
  5. Mốc giá dùng chung một nguồn: vùng S/R gần nhất và mốc CHoCH của SMC.

  6. (v3) Khung quyết định: I. trend có xác nhận không (giá, động lượng, nến đảo chiều,
     độ rộng kiểm chứng), II. điểm đảo chiều (% mã trên MA20 ≥80 / ≤20 là cảnh báo sớm,
     nến đảo chiều hoặc phân kỳ A/D là xác nhận; đỉnh xác nhận trong xu hướng tăng hạ hành
     động 1 bậc), III. dòng tiền ngành theo RRG để chọn cổ phiếu, IV. tỷ trọng gợi ý.

Mọi ngưỡng nằm trong CONFIG để chỉnh mà không phải sửa logic.
"""

RULES_VERSION = "rules v3"

CONFIG = {
    # Động lượng
    "roc10_pos": 1.5, "roc10_neg": -1.5,
    "roc20_pos": 2.0, "roc20_neg": -2.0,
    # Quá mua / quá bán
    "rsi_overbought": 70, "rsi_oversold": 30,
    # Sức mạnh xu hướng (ADX)
    "adx_weak": 20, "adx_strong": 25, "adx_very_flat": 15,
    # Dòng tiền
    "cmf_in": 0.05, "cmf_out": -0.05,
    "vol_spike_pct": 20,          # KL so với TB20 (%)
    "session_move_pct": 1.0,      # % thay đổi phiên để tính phiên phân phối / cầu chủ động
    # Độ rộng (A/D)
    "ad_broad_up": 2.0, "ad_lean_up": 1.2, "ad_lean_down": 0.8, "ad_broad_down": 0.5,
    # Ngành (% số ngành tăng)
    "sector_up_pct": 70, "sector_down_pct": 30,
    # TAS
    "tas_strong": 34,
    # Biến động (ATR / giá, %)
    "atr_low_pct": 1.5, "atr_high_pct": 3.0,
    # Độ tin cậy (% nhóm cùng chiều)
    "conf_high": 75, "conf_mid": 50,
    # v2 — quá mua / quá bán ngắn hạn (RSI5)
    "rsi5_overbought": 75, "rsi5_oversold": 25,
    # v2 — động lượng độ rộng: TB 5 phiên của (tăng − giảm) / (tăng + giảm) × 100
    "bmom_broad": 20, "bmom_lean": 5,
    # v2 — xu hướng dài hạn đi ngang: giá cách MA200 < x% và MA200 thay đổi < y% trong 20 phiên
    "sideway_ma200_pct": 3.0, "ma200_flat_pct": 1.0,
    # v2 — độ rộng nội bộ: % mã trên MA20 cao nhưng trên MA50 thấp = đà tăng ngắn hạn
    "internal_short_pct": 70, "internal_mid_pct": 50,
    # v2 — nhóm dẫn dắt: chênh lệch % 20 phiên tối thiểu để gọi là dẫn dắt
    "leader_gap": 1.5,
    # v3 — điểm đảo chiều: % mã trên MA20 ở vùng cực
    "ma20_hot": 80, "ma20_cold": 20,
    # v3 — phân kỳ: so 3 phiên gần nhất với 7 phiên trước đó; chênh RSI tối thiểu
    "div_lookback": 10, "div_recent": 3, "rsi_div_gap": 2.0,
    # v3 — độ rộng xác nhận trend: % mã trên MA20 ≥ x là lan tỏa, < y là chỉ vài cổ phiếu kéo
    "breadth_confirm_pct": 60, "breadth_narrow_pct": 50,
    # v3 — RRG: làm mượt EMA, cửa sổ RS-Ratio, độ trễ RS-Momentum, ngưỡng "cải thiện rõ"
    "rrg_smooth": 5, "rrg_window": 20, "rrg_mom": 5, "rrg_near": 99.0,
    "pick_sectors": 3, "pick_per_sector": 3,
    # v3 — tỷ trọng cổ phiếu gợi ý (% NAV) theo hành động, bước điều chỉnh
    "alloc_base": {"Đứng ngoài": 10, "Giảm tỷ trọng": 30, "Thăm dò tỷ trọng nhỏ": 40,
                   "Nắm giữ": 70, "Tăng tỷ trọng": 90},
    "alloc_step": 10,
}

# ── Từ điển cố định ────────────────────────────────────────────────
ACTIONS = [  # từ thấp đến cao
    "Đứng ngoài",
    "Giảm tỷ trọng",
    "Thăm dò tỷ trọng nhỏ",
    "Nắm giữ",
    "Tăng tỷ trọng",
]

# regime key → (nhãn, bias, hành động gốc, kịch bản chính)
REGIMES = {
    "strong_up":   ("Tăng mạnh", 1, "Tăng tỷ trọng", "positive"),
    "strong_down": ("Giảm mạnh", -1, "Đứng ngoài", "negative"),
    "sideway":     ("Đi ngang", 0, "Thăm dò tỷ trọng nhỏ", "neutral"),
    "up":          ("Tăng", 1, "Nắm giữ", "positive"),
    "pullback":    ("Điều chỉnh trong xu hướng tăng", 1, "Nắm giữ", "neutral"),
    "rebound":     ("Hồi phục kỹ thuật", 1, "Thăm dò tỷ trọng nhỏ", "neutral"),
    "down":        ("Giảm", -1, "Giảm tỷ trọng", "negative"),
}

SCENARIO_LABEL = {"positive": "Tích cực", "neutral": "Trung tính", "negative": "Tiêu cực"}
DIR_MARK = {1: "+", 0: "0", -1: "−"}
EMOJI = {1: "🟢", 0: "🟡", -1: "🔴"}

FOOTER = (f"\n\n---\n*Nhận định sinh tự động theo bộ rule cố định ({RULES_VERSION}) từ dữ liệu kỹ thuật. "
          "Không phải khuyến nghị đầu tư.*")


# ── Tiện ích ───────────────────────────────────────────────────────
def _p(x):
    return f"{x:,.2f}" if x is not None else "N/A"


def _pc(x):
    return f"{x:.1f}%" if x is not None else "N/A"


def _pct(x, digits=2):
    return f"{x:+.{digits}f}%"


def _ma(snap, name):
    v = snap["ma"].get(name) or 0
    return v if v > 0 else None


def _long_ma(snap):
    """MA200, thiếu thì dùng MA100."""
    if _ma(snap, "MA200"):
        return "MA200", _ma(snap, "MA200")
    if _ma(snap, "MA100"):
        return "MA100", _ma(snap, "MA100")
    return None, None


# ── Xu hướng theo 3 khung (có trạng thái chuyển tiếp) ───────────────
HORIZON_MAS = (("Ngắn hạn", ("MA5", "MA10")), ("Trung hạn", ("MA20", "MA50")), ("Dài hạn", ("MA200",)))


def _ma_any(snap, name):
    if name == "MA5":
        v = snap.get("ma5") or 0
        return v if v > 0 else None
    return _ma(snap, name)


def trend_horizons(snap):
    """Trạng thái từng khung: Tăng / Giảm / Chuyển tăng / Chuyển giảm / Hỗn hợp / Sideway (dài hạn).
    "Chuyển" = giá vừa cắt MA ngắn nhất của khung trong 5 phiên gần nhất."""
    c = CONFIG
    close, cp = snap["close"], snap.get("close_prev5")
    prev = snap.get("ma_prev5") or {}
    out = {}
    for key, names in HORIZON_MAS:
        if key == "Dài hạn" and not _ma(snap, "MA200") and _ma(snap, "MA100"):
            names = ("MA100",)
        pairs = [(n, _ma_any(snap, n)) for n in names if _ma_any(snap, n)]
        if not pairs:
            out[key] = (None, names)
            continue
        now = [close >= v for _, v in pairs]
        was = [cp >= prev[n] for n, _ in pairs] if cp and all(n in prev for n, _ in pairs) else None
        if key == "Dài hạn":
            ma200 = pairs[0][1]
            p20 = snap.get("ma200_prev20")
            if (abs(close - ma200) / ma200 * 100 < c["sideway_ma200_pct"] and p20
                    and abs(ma200 / p20 - 1) * 100 < c["ma200_flat_pct"]):
                out[key] = ("Sideway", names)
                continue
        if all(now):
            st = "Chuyển tăng" if was is not None and not was[0] else "Tăng"
        elif not any(now):
            st = "Chuyển giảm" if was is not None and was[0] else "Giảm"
        elif was is not None and now[0] and not was[0]:
            st = "Chuyển tăng"
        elif was is not None and not now[0] and was[0]:
            st = "Chuyển giảm"
        else:
            st = "Hỗn hợp"
        out[key] = (st, names)
    return out


def _horizon_text(hz):
    return "; ".join(f"{k.lower()} {(v[0] or 'không đủ dữ liệu').lower()}" for k, v in hz.items())


# ── Độ rộng mở rộng (lịch sử A/D) ───────────────────────────────────
def breadth_history_stats(ad_history):
    if not ad_history or len(ad_history) < 5:
        return None
    def ratio(r):
        t = r["advance"] + r["decline"]
        return (r["advance"] - r["decline"]) / t * 100 if t else 0.0
    last5 = ad_history[-5:]
    last10 = ad_history[-10:]
    mom = sum(ratio(r) for r in last5) / len(last5)
    persistence = sum(1 for r in last10 if r["advance"] > r["decline"]) / len(last10) * 100
    sign = 1 if ad_history[-1]["net"] > 0 else (-1 if ad_history[-1]["net"] < 0 else 0)
    streak = 0
    for r in reversed(ad_history):
        if sign and (1 if r["net"] > 0 else (-1 if r["net"] < 0 else 0)) == sign:
            streak += 1
        else:
            break
    return {"momentum": mom, "persistence": persistence, "n": len(last10), "streak": streak, "streak_dir": sign}


# ── Nhóm dẫn dắt ────────────────────────────────────────────────────
LEADER_LABEL = {"VN30": "vốn hóa lớn (VN30)", "VN100": "VN100", "VNMIDCAP": "vốn hóa trung bình (VNMIDCAP)"}


def _corr(a, b):
    """Tương quan lợi suất ngày của hai chuỗi giá đóng cửa cùng độ dài."""
    n = min(len(a), len(b))
    if n < 6:
        return None
    ra = [a[-n:][i] / a[-n:][i - 1] - 1 for i in range(1, n)]
    rb = [b[-n:][i] / b[-n:][i - 1] - 1 for i in range(1, n)]
    ma_, mb_ = sum(ra) / len(ra), sum(rb) / len(rb)
    cov = sum((x - ma_) * (y - mb_) for x, y in zip(ra, rb))
    va = sum((x - ma_) ** 2 for x in ra) ** 0.5
    vb = sum((y - mb_) ** 2 for y in rb) ** 0.5
    return cov / (va * vb) if va and vb else None


def leader_analysis(snap):
    rows = []
    mkt = snap.get("market_index_hist") or snap.get("close_hist")
    for L in snap.get("leaders") or []:
        rows.append({**L, "corr": _corr(L.get("close_hist") or [], mkt or [])})
    if len(rows) < 2:
        return rows, None
    srt = sorted(rows, key=lambda x: x["return_20d"], reverse=True)
    lead = srt[0] if srt[0]["return_20d"] - srt[-1]["return_20d"] >= CONFIG["leader_gap"] else None
    return rows, lead


# ── Bước 1: quy từng nhóm tín hiệu về trạng thái + chiều ────────────
def classify_factors(snap):
    c = CONFIG
    close = snap["close"]
    f = {}

    # Cấu trúc MA
    horizons = {}
    for key, names in (("Ngắn hạn", ("MA10", "MA20")), ("Trung hạn", ("MA50",)), ("Dài hạn", ("MA100", "MA200"))):
        vals = [_ma(snap, n) for n in names if _ma(snap, n)]
        if not vals:
            horizons[key] = None
        elif all(close >= v for v in vals):
            horizons[key] = 1
        elif all(close < v for v in vals):
            horizons[key] = -1
        else:
            horizons[key] = 0
    key_mas = [(n, _ma(snap, n)) for n in ("MA20", "MA50") if _ma(snap, n)]
    ln, lv = _long_ma(snap)
    if lv:
        key_mas.append((ln, lv))
    above = sum(1 for _, v in key_mas if close >= v)
    if key_mas and above == len(key_mas):
        ma_dir = 1
    elif key_mas and above == 0:
        ma_dir = -1
    else:
        ma_dir = 0
    hz_word = {1: "tăng", -1: "giảm", 0: "hỗn hợp", None: "không đủ dữ liệu"}
    ma_detail = ", ".join(f"{'trên' if close >= v else 'dưới'} {n} ({_p(v)})" for n, v in key_mas)
    def _join(names):
        return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " và " + names[-1]
    ab = [n for n, v in key_mas if close >= v]
    be = [n for n, v in key_mas if close < v]
    ma_short = ", ".join(x for x in (f"trên {_join(ab)}" if ab else "", f"dưới {_join(be)}" if be else "") if x)
    hz3 = trend_horizons(snap)
    f["ma"] = {
        "short": f"giá {ma_short}" if key_mas else "không đủ dữ liệu MA",
        "group": "Cấu trúc MA",
        "dir": ma_dir,
        "state": _horizon_text(hz3).capitalize(),
        "hz3": hz3,
        "fact": f"Giá {ma_detail}" if key_mas else "Không đủ dữ liệu MA",
        "horizons": horizons,
    }

    # Động lượng
    r10, r20 = snap["roc10"], snap["roc20"]
    if r10 > c["roc10_pos"] and r20 > c["roc20_pos"]:
        m_dir, m_state = 1, "Tích cực"
    elif r10 < c["roc10_neg"] and r20 < c["roc20_neg"]:
        m_dir, m_state = -1, "Tiêu cực"
    else:
        m_dir, m_state = 0, "Trung tính"
    f["momentum"] = {
        "group": "Động lượng", "dir": m_dir, "state": m_state,
        "short": f"động lượng {m_state.lower()} (ROC20 {_pct(r20)})",
        "fact": f"ROC10 {_pct(r10)}, ROC20 {_pct(r20)}: động lượng {m_state.lower()}",
    }

    # Dòng tiền
    cmf, vd, chg = snap["cmf"], snap["vol_diff"], snap["change_pc"]
    if cmf > c["cmf_in"]:
        fl_dir, fl_state = 1, "Vào"
    elif cmf < c["cmf_out"]:
        fl_dir, fl_state = -1, "Ra"
    else:
        fl_dir, fl_state = 0, "Trung tính"
    distribution = chg < -c["session_move_pct"] and vd > c["vol_spike_pct"]
    demand = chg > c["session_move_pct"] and vd > c["vol_spike_pct"]
    if fl_dir == 1 and demand:
        fl_state = "Vào mạnh"
    elif fl_dir == -1 and distribution:
        fl_state = "Ra mạnh"
    session_note = ""
    if distribution:
        session_note = f"; phiên phân phối (giảm {abs(chg):.2f}% với KL {_pct(vd, 0)} so với TB20)"
    elif demand:
        session_note = f"; phiên cầu chủ động (tăng {chg:.2f}% với KL {_pct(vd, 0)} so với TB20)"
    f["flow"] = {
        "group": "Dòng tiền", "dir": fl_dir, "state": fl_state,
        "short": f"dòng tiền {fl_state.lower()} (CMF {cmf:+.3f})",
        "fact": f"CMF {cmf:+.3f}: dòng tiền {fl_state.lower()}{session_note}",
        "distribution": distribution, "demand": demand,
    }

    # Độ rộng
    b = snap.get("breadth")
    if b and (b.get("n_up", 0) + b.get("n_down", 0)) > 0:
        ratio = b["n_up"] / max(b["n_down"], 1)
        if ratio >= c["ad_broad_up"]:
            br_dir, br_state = 1, "Lan tỏa tăng"
        elif ratio >= c["ad_lean_up"]:
            br_dir, br_state = 1, "Nghiêng tăng"
        elif ratio > c["ad_lean_down"]:
            br_dir, br_state = 0, "Phân hóa"
        elif ratio >= c["ad_broad_down"]:
            br_dir, br_state = -1, "Nghiêng giảm"
        else:
            br_dir, br_state = -1, "Lan tỏa giảm"
        fact = f"A/D {ratio:.2f} ({b['n_up']} tăng / {b['n_down']} giảm)"
        short = f"độ rộng {br_state.lower()} (A/D {ratio:.2f})"
        hist = breadth_history_stats(snap.get("ad_history"))
        if hist:
            m = hist["momentum"]
            if m >= c["bmom_broad"]:
                br_dir, br_state = 1, "Lan tỏa tăng"
            elif m >= c["bmom_lean"]:
                br_dir, br_state = 1, "Nghiêng tăng"
            elif m > -c["bmom_lean"]:
                br_dir, br_state = 0, "Phân hóa"
            elif m > -c["bmom_broad"]:
                br_dir, br_state = -1, "Nghiêng giảm"
            else:
                br_dir, br_state = -1, "Lan tỏa giảm"
            sd = {1: "tăng", -1: "giảm", 0: "cân bằng"}[hist["streak_dir"]]
            fact += (f"; động lượng độ rộng {m:+.0f}, độ bền {hist['persistence']:.0f}% "
                     f"({hist['n']} phiên), chuỗi {hist['streak']} phiên {sd}")
            short = f"độ rộng {br_state.lower()} (động lượng {m:+.0f})"
        ext = snap.get("breadth_ext")
        if ext:
            fact += f"; {ext['new_high']} mã lập đỉnh / {ext['new_low']} mã lập đáy 52 tuần"
        f["breadth"] = {
            "group": "Độ rộng", "dir": br_dir, "state": br_state, "ratio": ratio,
            "short": short, "fact": f"{fact}: {br_state.lower()}", "hist": hist, "ext": ext,
        }
    else:
        f["breadth"] = {"group": "Độ rộng", "dir": 0, "state": "Không đủ dữ liệu", "ratio": None,
                        "fact": "Không đủ dữ liệu độ rộng", "missing": True}

    # Ngành
    sp = [(n, v) for n, v in (snap.get("sector_perf") or []) if n != "Khác"]
    if sp:
        n_up = sum(1 for _, v in sp if v > 0)
        share = n_up / len(sp) * 100
        if share >= c["sector_up_pct"]:
            s_dir, s_state = 1, "Đồng thuận tăng"
        elif share <= c["sector_down_pct"]:
            s_dir, s_state = -1, "Đồng thuận giảm"
        else:
            s_dir, s_state = 0, "Phân hóa"
        srt = sorted(sp, key=lambda x: x[1], reverse=True)
        k = min(3, len(srt) // 2)
        lead = ", ".join(f"{n} ({_pct(v)})" for n, v in srt[:k]) if k else ""
        lag = ", ".join(f"{n} ({_pct(v)})" for n, v in srt[::-1][:k]) if k else ""
        f["sector"] = {
            "group": "Ngành", "dir": s_dir, "state": s_state,
            "short": f"nhóm ngành {s_state.lower()} ({n_up}/{len(sp)} ngành tăng)",
            "fact": f"{n_up}/{len(sp)} ngành tăng: {s_state.lower()}",
            "lead": lead, "lag": lag,
        }
    else:
        f["sector"] = {"group": "Ngành", "dir": 0, "state": "Không đủ dữ liệu",
                       "fact": "Không đủ dữ liệu ngành", "missing": True}

    # Cấu trúc SMC
    smc = snap.get("smc") or {}
    t = smc.get("trend")
    if t in (1, -1):
        ev = smc.get("last_event") or {}
        ev_txt = ""
        if ev.get("txt"):
            ev_txt = f", sự kiện gần nhất {ev['txt']} {'tăng' if ev.get('dir') == 'bull' else 'giảm'} tại {_p(ev.get('y'))}"
        f["smc"] = {
            "group": "Cấu trúc SMC", "dir": t, "state": "Tăng" if t == 1 else "Giảm",
            "short": f"cấu trúc SMC {'tăng' if t == 1 else 'giảm'}",
            "fact": f"Cấu trúc SMC {'tăng' if t == 1 else 'giảm'}{ev_txt}",
        }
    else:
        f["smc"] = {"group": "Cấu trúc SMC", "dir": 0, "state": "Không đủ dữ liệu",
                    "fact": "Không đủ dữ liệu SMC", "missing": True}

    # Cảnh báo (không có chiều)
    rsi, kh, kl = snap["rsi14"], snap["keltner_h"], snap["keltner_l"]
    ob_reasons, os_reasons = [], []
    if rsi > c["rsi_overbought"]:
        ob_reasons.append(f"RSI14 {rsi:.1f}")
    rsi5 = snap.get("rsi5") or 0
    if rsi5 > c["rsi5_overbought"]:
        ob_reasons.append(f"RSI5 {rsi5:.1f}")
    if 0 < rsi5 < c["rsi5_oversold"]:
        os_reasons.append(f"RSI5 {rsi5:.1f}")
    if kh and close > kh:
        ob_reasons.append(f"giá trên Keltner trên ({_p(kh)})")
    if 0 < rsi < c["rsi_oversold"]:
        os_reasons.append(f"RSI14 {rsi:.1f}")
    if kl and close < kl:
        os_reasons.append(f"giá dưới Keltner dưới ({_p(kl)})")
    f["overbought"] = ob_reasons
    f["oversold"] = os_reasons

    # Sức mạnh xu hướng
    adx = snap["adx"]
    if adx < c["adx_weak"]:
        adx_state = "yếu hoặc đi ngang"
    elif adx < c["adx_strong"]:
        adx_state = "đang hình thành"
    else:
        adx_state = "mạnh"
    f["adx_state"] = adx_state

    # Biến động
    atr_pct = snap["atr"] / close * 100 if close > 0 else 0
    if atr_pct < c["atr_low_pct"]:
        vol_state = "thấp"
    elif atr_pct <= c["atr_high_pct"]:
        vol_state = "bình thường"
    else:
        vol_state = "cao"
    f["atr_pct"] = atr_pct
    f["volatility_state"] = vol_state
    return f


DIRECTIONAL = ("ma", "momentum", "flow", "breadth", "sector", "smc")


# ── Bước 2: xác định trạng thái ────────────────────────────────────
def determine_regime(snap, f):
    c = CONFIG
    close, tas, adx = snap["close"], snap["tas_score"], snap["adx"]
    ma20, ma50 = _ma(snap, "MA20"), _ma(snap, "MA50")
    _, long_v = _long_ma(snap)
    smc_dir = f["smc"]["dir"]
    ratio = f["breadth"].get("ratio")

    def above(v):
        return v is not None and close >= v

    def below(v):
        return v is not None and close < v

    if (tas >= c["tas_strong"] and above(ma20) and above(ma50) and above(long_v)
            and smc_dir == 1 and ratio is not None and ratio >= c["ad_lean_up"]):
        return "strong_up", 1
    if (tas <= -c["tas_strong"] and below(ma20) and below(ma50) and below(long_v)
            and smc_dir == -1 and ratio is not None and ratio <= c["ad_lean_down"]):
        return "strong_down", 2
    if (adx < c["adx_weak"] and -(c["tas_strong"] - 1) <= tas <= (c["tas_strong"] - 1)
            and f["ma"]["dir"] == 0):
        return "sideway", 3
    ref = long_v if long_v is not None else ma50
    if above(ma50) and above(long_v) and tas > 0:
        return "up", 4
    if above(ref):
        return "pullback", 5
    if tas > 0:
        return "rebound", 6
    return "down", 7


# ── Bước 3: mốc giá ────────────────────────────────────────────────
def key_levels(snap):
    close = snap["close"]
    zones = snap.get("sr_zones") or []
    sup = sorted([z["level"] for z in zones if z["level"] < close], reverse=True)
    res = sorted([z["level"] for z in zones if z["level"] > close])
    # bổ sung MA làm mốc khi thiếu vùng S/R
    ma_vals = [v for v in (snap["ma"].get(n) for n in ("MA20", "MA50", "MA100", "MA200")) if v and v > 0]
    if not sup:
        sup = sorted([v for v in ma_vals if v < close], reverse=True)
    if not res:
        res = sorted([v for v in ma_vals if v > close])
    return sup, res


def invalidation_level(snap, bias, sup, res):
    """Ngưỡng vô hiệu nhận định: ưu tiên mốc CHoCH của SMC, sau đó S/R, cuối cùng MA50."""
    close = snap["close"]
    choch = (snap.get("smc") or {}).get("choch_level")
    ma50 = _ma(snap, "MA50")
    if bias > 0:
        if choch is not None and choch < close:
            return choch, "mốc CHoCH"
        if sup:
            return sup[0], "hỗ trợ gần nhất"
        if ma50 and ma50 < close:
            return ma50, "MA50"
    elif bias < 0:
        if choch is not None and choch > close:
            return choch, "mốc CHoCH"
        if res:
            return res[0], "kháng cự gần nhất"
        if ma50 and ma50 > close:
            return ma50, "MA50"
    return None, None


# ── v3: Trend có xác nhận không? Điểm đảo chiều. Dòng tiền ngành (RRG). Tỷ trọng ──
REVERSAL_CANDLES = ("Hammer", "Shooting Star", "Bullish Engulfing", "Bearish Engulfing",
                    "Morning Star", "Evening Star")


def reversal_candles(snap):
    """Mẫu nến đảo chiều của phiên gần nhất: trả về (danh sách tên nến tăng, danh sách tên nến giảm)."""
    bull, bear = [], []
    for p in snap.get("candles") or []:
        name = p.get("name", "")
        if not any(name.startswith(n) for n in REVERSAL_CANDLES):
            continue
        clean = name.replace("🔨", "").replace("⭐", "").replace("🌅", "").replace("🌆", "").strip()
        (bull if p.get("type") == "bullish" else bear if p.get("type") == "bearish" else []).append(clean)
    return bull, bear


def _div(prices, osc, lookback, recent, gap):
    """Phân kỳ giữa giá và một chuỗi dao động/độ rộng cùng độ dài.
    Đáy: giá tạo đáy thấp hơn nhưng chuỗi kia tạo đáy cao hơn (dương). Đỉnh: ngược lại (âm)."""
    n = min(len(prices), len(osc))
    if n < lookback:
        return None
    p, o = prices[-lookback:], osc[-lookback:]
    early, late = range(0, lookback - recent), range(lookback - recent, lookback)
    i_lo_e, i_lo_l = min(early, key=lambda i: p[i]), min(late, key=lambda i: p[i])
    i_hi_e, i_hi_l = max(early, key=lambda i: p[i]), max(late, key=lambda i: p[i])
    if p[i_lo_l] < p[i_lo_e] and min(o[i] for i in late) > min(o[i] for i in early) + gap:
        return "bull"
    if p[i_hi_l] > p[i_hi_e] and max(o[i] for i in late) < max(o[i] for i in early) - gap:
        return "bear"
    return None


def momentum_check(snap, bias):
    """Động lượng của xu hướng hiện tại mạnh lên hay suy yếu: phân kỳ RSI14, MACD histogram 3 phiên, ROC10 so với 5 phiên trước."""
    c = CONFIG
    facts = []
    rsi_div = _div(snap.get("close_hist") or [], snap.get("rsi14_hist") or [],
                   c["div_lookback"], c["div_recent"], c["rsi_div_gap"])
    h = [x for x in (snap.get("macd_hist") or []) if x is not None]
    macd_dir = 0
    if len(h) >= 3:
        if h[-1] < h[-2] < h[-3]:
            macd_dir = -1
        elif h[-1] > h[-2] > h[-3]:
            macd_dir = 1
    r10, r10p = snap.get("roc10"), snap.get("roc10_prev5")
    roc_dir = 0 if r10p is None else (1 if r10 > r10p else (-1 if r10 < r10p else 0))
    if rsi_div == "bear":
        facts.append("phân kỳ âm RSI14 (giá lên đỉnh mới, RSI thấp hơn đỉnh trước)")
    elif rsi_div == "bull":
        facts.append("phân kỳ dương RSI14 (giá xuống đáy mới, RSI cao hơn đáy trước)")
    if macd_dir:
        facts.append(f"MACD histogram {'tăng' if macd_dir > 0 else 'giảm'} 3 phiên liên tiếp")
    if r10p is not None and roc_dir:
        facts.append(f"ROC10 {_pct(r10)} so với {_pct(r10p)} 5 phiên trước")
    up = bias >= 0
    weak = (rsi_div == ("bear" if up else "bull")) or (macd_dir == (-1 if up else 1) and roc_dir == (-1 if up else 1))
    strong = (not weak and macd_dir == (1 if up else -1) and roc_dir == (1 if up else -1))
    state = "Suy yếu" if weak else ("Mạnh lên" if strong else "Ổn định")
    return {"state": state, "against": weak, "with": strong, "rsi_div": rsi_div, "facts": facts}


def _sector_share(snap):
    sp = [v for n, v in (snap.get("sector_perf") or []) if n != "Khác"]
    return sum(1 for v in sp if v > 0) / len(sp) * 100 if sp else None


def _pct_ma20(snap):
    ext = snap.get("breadth_ext") or {}
    if ext.get("pct_above_ma20") is not None:
        return ext["pct_above_ma20"]
    h = snap.get("ma20_history") or []
    return h[-1]["pct"] if h else None


def breadth_confirmation(snap, f, bias):
    """Độ rộng có xác nhận xu hướng không: lan tỏa nhiều nhóm, tập trung vài nhóm hay chỉ vài cổ phiếu kéo."""
    c = CONFIG
    pct20 = _pct_ma20(snap)
    hist = f["breadth"].get("hist") or {}
    bmom = hist.get("momentum")
    share = _sector_share(snap)
    facts = []
    if pct20 is not None:
        facts.append(f"{pct20:.1f}% mã trên MA20")
    if bmom is not None:
        facts.append(f"động lượng độ rộng {bmom:+.0f}")
    if share is not None:
        facts.append(f"{share:.0f}% số ngành tăng trong phiên")
    if pct20 is None and bmom is None and share is None:
        return {"confirm": None, "state": "Không đủ dữ liệu độ rộng", "facts": []}
    if bias == 0:
        return {"confirm": None, "state": "Chưa có xu hướng để kiểm chứng", "facts": facts}
    s = bias  # chiều cần xác nhận
    hot = c["breadth_confirm_pct"] if s > 0 else 100 - c["breadth_confirm_pct"]
    broad = ((pct20 is None or (pct20 >= hot if s > 0 else pct20 <= hot))
             and (bmom is None or bmom * s >= c["bmom_lean"])
             and (share is None or (share >= 50 if s > 0 else share <= 50)))
    narrow = ((pct20 is not None and (pct20 < c["breadth_narrow_pct"] if s > 0 else pct20 > c["breadth_narrow_pct"]))
              or (bmom is not None and bmom * s < 0))
    if broad:
        state, confirm = ("Lan tỏa nhiều nhóm" if s > 0 else "Bán lan tỏa nhiều nhóm"), "Có"
    elif narrow:
        state, confirm = (("Chỉ một số cổ phiếu kéo chỉ số" if s > 0 else "Giảm chỉ tập trung ở một số cổ phiếu lớn"),
                          "Không")
    else:
        state, confirm = "Tập trung vào một số nhóm", "Một phần"
    return {"confirm": confirm, "state": state, "facts": facts}


def trend_assessment(snap, f, bias):
    """I. Thị trường có trend không, trend có được xác nhận không → xác suất xu hướng tiếp diễn."""
    mom = momentum_check(snap, bias)
    bull_c, bear_c = reversal_candles(snap)
    against_c = bear_c if bias > 0 else (bull_c if bias < 0 else [])
    conf = breadth_confirmation(snap, f, bias)
    if bias == 0:
        lean = []
        if mom["rsi_div"] == "bull" or bull_c:
            lean.append("nghiêng tăng")
        if mom["rsi_div"] == "bear" or bear_c:
            lean.append("nghiêng giảm")
        return {"has_trend": False, "prob": None, "momentum": mom, "against_candles": [], "candles": bull_c + bear_c,
                "confirm": conf, "score": 0, "lean": lean[0] if len(lean) == 1 else None}
    score = (1 if mom["with"] else (-1 if mom["against"] else 0)) - (1 if against_c else 0)
    score += {"Có": 1, "Không": -1}.get(conf["confirm"], 0)
    prob = "Cao" if score >= 2 else ("Thấp" if score <= -1 else "Trung bình")
    return {"has_trend": True, "prob": prob, "momentum": mom, "against_candles": against_c,
            "candles": bull_c + bear_c, "confirm": conf, "score": score}


def _aligned(series_by_date, dates):
    vals = [series_by_date.get(d) for d in dates]
    return vals if all(v is not None for v in vals) else None


def reversal_check(snap, bias):
    """II. Điểm đảo chiều: % mã trên MA20 ở vùng cực (≥80 / ≤20) là cảnh báo sớm;
    nến đảo chiều hoặc phân kỳ A/D (hay % trên MA20) với chỉ số là xác nhận."""
    c = CONFIG
    pct20 = _pct_ma20(snap)
    hist = snap.get("ma20_history") or []
    recent = [h["pct"] for h in hist[-c["div_recent"] - 2:]] + ([pct20] if pct20 is not None else [])
    if not recent:
        return {"kind": None, "status": None, "facts": [], "pct20": None}
    kind = None
    if max(recent) >= c["ma20_hot"]:
        kind = "top"
    elif min(recent) <= c["ma20_cold"]:
        kind = "bottom"
    if kind is None:
        return {"kind": None, "status": None, "facts": [], "pct20": pct20}
    zone_val = max(recent) if kind == "top" else min(recent)
    facts = [f"% mã trên MA20 {'chạm' if pct20 != zone_val else 'ở'} {zone_val:.1f}% "
             f"({'≥' if kind == 'top' else '≤'} {c['ma20_hot'] if kind == 'top' else c['ma20_cold']})"]
    confirms = []
    bull_c, bear_c = reversal_candles(snap)
    if kind == "top" and bear_c:
        confirms.append("nến đảo chiều giảm " + ", ".join(bear_c))
    if kind == "bottom" and bull_c:
        confirms.append("nến đảo chiều tăng " + ", ".join(bull_c))
    # phân kỳ A/D tích lũy với chỉ số (căn theo ngày)
    idx = snap.get("close_by_date") or {}
    adh = snap.get("ad_history") or []
    want = "bear" if kind == "top" else "bull"
    if adh and idx:
        dates = [r["date"] for r in adh if r["date"] in idx][-c["div_lookback"]:]
        if len(dates) >= c["div_lookback"]:
            cum = {r["date"]: r["cumulative"] for r in adh}
            if _div(_aligned(idx, dates), _aligned(cum, dates), c["div_lookback"], c["div_recent"], 0) == want:
                confirms.append("phân kỳ " + ("âm" if kind == "top" else "dương") + " giữa đường A/D và chỉ số "
                                + ("(chỉ số lên đỉnh mới nhưng số mã tăng ít dần)" if kind == "top"
                                   else "(chỉ số xuống đáy mới nhưng một số cổ phiếu đã ngừng rơi)"))
    if hist and idx and not any(x.startswith("phân kỳ") for x in confirms):
        dates = [h["date"] for h in hist if h["date"] in idx][-c["div_lookback"]:]
        if len(dates) >= c["div_lookback"]:
            pm = {h["date"]: h["pct"] for h in hist}
            if _div(_aligned(idx, dates), _aligned(pm, dates), c["div_lookback"], c["div_recent"], 2) == want:
                confirms.append("phân kỳ " + ("âm" if kind == "top" else "dương") + " giữa % mã trên MA20 và chỉ số")
    status = "Xác nhận" if confirms else "Cảnh báo sớm"
    if kind == "top":
        if bias == 0:
            act = "Độ rộng quá mua trong vùng đi ngang: chốt bớt ở cận trên, không mua đuổi"
        elif bias > 0:
            act = ("Chốt bớt khoảng 1/3 vị thế để thoát sớm, phần còn lại giữ tới khi từng mã có tín hiệu cắt riêng"
                   if confirms else "Không mua đuổi, chuẩn bị chốt bớt nếu xuất hiện nến đảo chiều hoặc phân kỳ A/D")
        else:
            act = "Đỉnh của nhịp hồi: dùng nhịp hồi để ra bớt hàng"
    else:
        if bias < 0:
            act = ("Nhịp hồi trong xu hướng giảm có thể bắt đầu: tận dụng để ra bớt hàng, chỉ đánh ngắn tỷ trọng nhỏ"
                   if confirms else "Không bán đuổi ở vùng quá bán độ rộng, chờ nhịp hồi để hạ tỷ trọng")
        elif bias == 0:
            act = "Độ rộng quá bán trong vùng đi ngang: có thể mua thăm dò ở cận dưới"
        else:
            act = "Độ rộng quá bán trong xu hướng tăng: nhịp điều chỉnh có thể sắp kết thúc"
    return {"kind": kind, "status": status, "facts": facts + confirms, "confirms": confirms,
            "action": act, "pct20": pct20}


def _ema(xs, n):
    k, out = 2 / (n + 1), []
    for x in xs:
        out.append(x if not out else out[-1] + k * (x - out[-1]))
    return out


RRG_STANCE = {
    "Leading": "Giữ dài, đang dẫn dắt",
    "Improving_hi": "Cải thiện rõ: mua dần, có thể giữ dài",
    "Improving_lo": "Còn nền thấp: chỉ đánh ngắn",
    "Weakening": "Suy yếu: chốt dần, không mua mới",
    "Lagging": "Tránh",
}
RRG_LABEL = {"Leading": "Dẫn dắt", "Improving": "Cải thiện", "Weakening": "Suy yếu", "Lagging": "Tụt hậu"}


def _quadrant(ratio, mom):
    if ratio >= 100:
        return "Leading" if mom >= 100 else "Weakening"
    return "Improving" if mom >= 100 else "Lagging"


def build_sector_series(close_by_sym, sector_of, min_stocks=3, n=70):
    """Chỉ số ngành đồng tỷ trọng (gốc 100) từ lợi suất ngày của các mã trong ngành.
    Trả về {'dates': [...], 'sectors': {tên: [giá trị]}, 'market': [giá trị]} hoặc None."""
    if not close_by_sym:
        return None
    count = {}
    for m in close_by_sym.values():
        for d in m:
            count[d] = count.get(d, 0) + 1
    need = 0.5 * len(close_by_sym)
    dates = sorted(d for d, k in count.items() if k >= need)[-n:]
    if len(dates) < 30:
        return None
    groups = {}
    for sym, sec in sector_of.items():
        if sec and sec not in ('Khác', 'Tất cả HOSE') and sym in close_by_sym:
            groups.setdefault(sec, []).append(sym)

    def _index(syms):
        level, out = 100.0, [100.0]
        for i in range(1, len(dates)):
            rets = []
            for s in syms:
                a, b = close_by_sym[s].get(dates[i - 1]), close_by_sym[s].get(dates[i])
                if a and b:
                    rets.append(b / a - 1)
            level *= 1 + (sum(rets) / len(rets) if rets else 0.0)
            out.append(round(level, 4))
        return out

    sectors = {sec: _index(syms) for sec, syms in groups.items() if len(syms) >= min_stocks}
    return {'dates': dates, 'sectors': sectors, 'market': _index(list(close_by_sym))}



def rrg_analysis(snap):
    """Xấp xỉ RRG cho từng ngành so với chỉ số chung:
    RS = ngành / chỉ số, làm mượt EMA; RS-Ratio = 100 × RS / TB(RS, N); RS-Momentum = 100 × RS-Ratio / RS-Ratio k phiên trước."""
    c = CONFIG
    ss = snap.get("sector_series")
    if not ss or not ss.get("sectors"):
        return []
    dates = ss["dates"]
    bench = _aligned(snap.get("close_by_date") or {}, dates) if snap.get("symbol") == "VNINDEX" else None
    bench = bench or ss["market"]
    w, k = c["rrg_window"], c["rrg_mom"]
    out = []
    for name, series in ss["sectors"].items():
        rs = _ema([s / b * 100 for s, b in zip(series, bench) if b], c["rrg_smooth"])
        if len(rs) < w + 2 * k:
            continue
        ratio = [100 * rs[i] / (sum(rs[i - w + 1:i + 1]) / w) for i in range(w - 1, len(rs))]
        mom = [100 * ratio[i] / ratio[i - k] for i in range(k, len(ratio))]
        r_now, m_now = ratio[-1], mom[-1]
        q = _quadrant(r_now, m_now)
        q_prev = _quadrant(ratio[-1 - k], mom[-1 - k]) if len(mom) > k else q
        stance_key = q if q != "Improving" else ("Improving_hi" if r_now >= c["rrg_near"] else "Improving_lo")
        out.append({"sector": name, "rs_ratio": round(r_now, 2), "rs_mom": round(m_now, 2),
                    "quadrant": q, "prev_quadrant": q_prev, "stance": RRG_STANCE[stance_key],
                    "ret_20d": round(series[-1] / series[-21] * 100 - 100, 2) if len(series) > 20 else None})
    order = {"Improving": 0, "Leading": 1, "Weakening": 2, "Lagging": 3}
    out.sort(key=lambda x: (order[x["quadrant"]], -x["rs_mom"]))
    return out


def stock_picks(snap, rrg):
    """Cổ phiếu ưu tiên trong các ngành Cải thiện / Dẫn dắt: trên MA20, hệ swing đang BUY, xếp theo % tăng 20 phiên."""
    c = CONFIG
    rs = snap.get("raw_stocks") or {}
    picks = []
    for r in [x for x in rrg if x["quadrant"] in ("Improving", "Leading")][:c["pick_sectors"]]:
        cands = [(s, d) for s, d in rs.items()
                 if d.get("sector") == r["sector"] and d.get("is_above_sma20") and d.get("swing_trend") == "BUY"]
        cands.sort(key=lambda x: x[1].get("ret_20d") if x[1].get("ret_20d") is not None else -999, reverse=True)
        picks.append({"sector": r["sector"], "stance": r["stance"],
                      "stocks": [{"ticker": s, "ret_20d": d.get("ret_20d")} for s, d in cands[:c["pick_per_sector"]]]})
    return picks


def allocation(v, trend, rev):
    """Tỷ trọng cổ phiếu gợi ý (% NAV): mức gốc theo hành động, trừ theo xác nhận trend và cảnh báo đảo chiều."""
    c = CONFIG
    base = c["alloc_base"][v["action"]]
    adj = []
    if v["bias"] > 0:
        if trend["confirm"]["confirm"] == "Không":
            adj.append((-c["alloc_step"], "độ rộng không xác nhận xu hướng tăng"))
        if trend["prob"] == "Thấp":
            adj.append((-c["alloc_step"], "xác suất xu hướng tăng tiếp diễn thấp"))
        if rev["kind"] == "top" and rev["status"] == "Cảnh báo sớm":
            adj.append((-c["alloc_step"], "cảnh báo sớm đỉnh độ rộng"))
    pct = max(0, min(100, base + sum(a for a, _ in adj)))
    return {"pct": pct, "base": base, "adjust": adj}


# ── Bước 4: tổng hợp kết luận ──────────────────────────────────────
def build_verdict(snap):
    c = CONFIG
    f = classify_factors(snap)
    key, rule_no = determine_regime(snap, f)
    label, bias, base_action, main_scenario = REGIMES[key]

    # Hành động: chỉ được hạ, tối đa 1 bậc
    idx = ACTIONS.index(base_action)
    downgrade_reasons = []
    if bias >= 0:
        if f["flow"]["distribution"]:
            downgrade_reasons.append("có phiên phân phối")
        elif snap["cmf"] < c["cmf_out"]:
            downgrade_reasons.append(f"dòng tiền ra (CMF {snap['cmf']:+.3f})")
        ratio = f["breadth"].get("ratio")
        if ratio is not None and ratio < c["ad_broad_down"]:
            downgrade_reasons.append(f"độ rộng lan tỏa giảm (A/D {ratio:.2f})")
    trend = trend_assessment(snap, f, bias)
    rev = reversal_check(snap, bias)
    if bias > 0 and rev["kind"] == "top" and rev["status"] == "Xác nhận":
        downgrade_reasons.append("tín hiệu đảo chiều đỉnh đã xác nhận (" + "; ".join(rev["confirms"]) + ")")
    if downgrade_reasons and idx > 0:
        idx -= 1
    action = ACTIONS[idx]

    # Lý do / rủi ro
    reasons, risks = [], []
    for k in DIRECTIONAL:
        fac = f[k]
        if fac.get("missing"):
            continue
        if bias == 0:
            (reasons if fac["dir"] == 0 else risks).append(fac)
        elif fac["dir"] == bias:
            reasons.append(fac)
        elif fac["dir"] == -bias:
            risks.append(fac)

    # Tín hiệu bổ sung (v2): đỉnh/đáy 52 tuần, độ rộng nội bộ — chỉ thêm vào lý do/rủi ro, không đổi trạng thái
    def _extra(fact, d):
        item = {"fact": fact, "short": fact[:1].lower() + fact[1:], "dir": d, "extra": True}
        if bias != 0 and d == bias:
            reasons.append(item)
        elif bias != 0 and d == -bias:
            risks.append(item)
        elif bias == 0 and d != 0:
            risks.append(item)

    ext = f["breadth"].get("ext")
    if ext and ext["new_high"] != ext["new_low"]:
        more_high = ext["new_high"] > ext["new_low"]
        _extra(f"Số mã lập {'đỉnh' if more_high else 'đáy'} 52 tuần ({max(ext['new_high'], ext['new_low'])}) "
               f"nhiều hơn số mã lập {'đáy' if more_high else 'đỉnh'} ({min(ext['new_high'], ext['new_low'])})",
               1 if more_high else -1)
    ib = snap.get("vn30_breadth")
    if ib and ib.get("pct_above_ma20") is not None and ib.get("pct_above_ma50") is not None:
        if ib["pct_above_ma20"] >= c["internal_short_pct"] and ib["pct_above_ma50"] < c["internal_mid_pct"]:
            _extra(f"Đà tăng chủ yếu ngắn hạn: {ib['pct_above_ma20']:.1f}% mã VN30 trên MA20 nhưng chỉ "
                   f"{ib['pct_above_ma50']:.1f}% trên MA50", -1)
        elif ib["pct_above_ma20"] >= c["internal_short_pct"] and ib["pct_above_ma50"] >= c["internal_short_pct"]:
            _extra(f"Độ rộng VN30 vững: {ib['pct_above_ma20']:.1f}% mã trên MA20, {ib['pct_above_ma50']:.1f}% trên MA50", 1)
        elif ib["pct_above_ma20"] <= 100 - c["internal_short_pct"]:
            _extra(f"Độ rộng VN30 yếu: chỉ {ib['pct_above_ma20']:.1f}% mã trên MA20", -1)

    # Tín hiệu v3: động lượng, nến đảo chiều, độ rộng xác nhận, điểm đảo chiều
    mom = trend["momentum"]
    if bias != 0 and mom["against"]:
        _extra("Động lượng " + ("tăng" if bias > 0 else "giảm") + " suy yếu: " + ", ".join(mom["facts"]), -bias)
    if trend["against_candles"]:
        _extra("Nến đảo chiều " + ("giảm" if bias > 0 else "tăng") + ": " + ", ".join(trend["against_candles"]), -bias)
    cf = trend["confirm"]
    if cf["confirm"] == "Có":
        _extra(f"Độ rộng xác nhận xu hướng ({cf['state'].lower()}: {', '.join(cf['facts'])})", bias)
    elif cf["confirm"] == "Không":
        _extra(f"Độ rộng không xác nhận xu hướng ({cf['state'].lower()}: {', '.join(cf['facts'])})", -bias)
    if rev["kind"]:
        rd = -1 if rev["kind"] == "top" else 1
        if bias == 0 or rd == -bias:
            _extra(f"{rev['status']} đảo chiều {'đỉnh' if rev['kind'] == 'top' else 'đáy'}: {'; '.join(rev['facts'])}", rd)

    # Độ tin cậy
    if bias == 0:
        confidence = "Cao" if snap["adx"] < c["adx_very_flat"] else "Trung bình"
        conf_score = 8 if confidence == "Cao" else 6
    else:
        nonneutral = [f[k] for k in DIRECTIONAL if not f[k].get("missing") and f[k]["dir"] != 0]
        agree = sum(1 for x in nonneutral if x["dir"] == bias)
        share = agree / len(nonneutral) * 100 if nonneutral else 0
        confidence = "Cao" if share >= c["conf_high"] else ("Trung bình" if share >= c["conf_mid"] else "Thấp")
        conf_score = max(1, round(share / 10))

    leaders, lead = leader_analysis(snap)

    sup, res = key_levels(snap)
    inv, inv_src = invalidation_level(snap, bias, sup, res)

    v3 = {"trend": trend, "reversal": rev}
    rrg = rrg_analysis(snap)
    v3["rrg"] = rrg
    v3["picks"] = stock_picks(snap, rrg)
    v3["allocation"] = allocation({"action": action, "bias": bias}, trend, rev)

    return {
        **v3,
        "regime_key": key, "regime": label, "rule_no": rule_no, "bias": bias,
        "base_action": base_action, "action": action, "downgrade_reasons": downgrade_reasons,
        "confidence": confidence, "conf_score": conf_score, "main_scenario": main_scenario,
        "leaders": leaders, "lead": lead,
        "factors": f, "reasons": reasons, "risks": risks,
        "support": sup, "resistance": res, "invalidation": inv, "invalidation_src": inv_src,
    }


# ── Câu hành động ──────────────────────────────────────────────────
def action_sentence(v):
    s = _p(v["support"][0]) if v["support"] else None
    r = _p(v["resistance"][0]) if v["resistance"] else None
    inv = _p(v["invalidation"]) if v["invalidation"] is not None else None
    a = v["action"]
    parts = []
    if a == "Tăng tỷ trọng":
        parts.append(f"Tăng tỷ trọng ở các nhịp điều chỉnh về hỗ trợ {s}" if s else "Tăng tỷ trọng ở các nhịp điều chỉnh")
    elif a == "Nắm giữ":
        parts.append(f"Nắm giữ vị thế hiện có, chỉ mua thêm khi giá giữ được hỗ trợ {s}" if s else "Nắm giữ vị thế hiện có, chưa mua thêm")
    elif a == "Thăm dò tỷ trọng nhỏ":
        p = f"Chỉ mua thăm dò tỷ trọng nhỏ quanh hỗ trợ {s}" if s else "Chỉ mua thăm dò tỷ trọng nhỏ"
        if r:
            p += f", chỉ nâng tỷ trọng khi đóng cửa vượt kháng cự {r}"
        parts.append(p)
    elif a == "Giảm tỷ trọng":
        parts.append(f"Giảm tỷ trọng khi giá hồi lên kháng cự {r}, chưa mua mới" if r else "Giảm tỷ trọng, chưa mua mới")
    else:
        parts.append("Đứng ngoài, chưa bắt đáy")
    if v["bias"] == 0 and v["support"] and v["resistance"]:
        parts.append(f"trạng thái đi ngang kết thúc khi đóng cửa ngoài vùng {s} – {r}")
    elif inv:
        if v["bias"] > 0:
            parts.append(f"hạ một bậc hành động nếu đóng cửa dưới {inv} ({v['invalidation_src']})")
        else:
            parts.append(f"chỉ xem xét lại khi đóng cửa trên {inv} ({v['invalidation_src']})")
    sent = "; ".join(parts) + "."
    f = v["factors"]
    if v["bias"] >= 0 and f["overbought"]:
        sent += f" Không mua đuổi vì đang quá mua ({', '.join(f['overbought'])})."
    if v["bias"] < 0 and f["oversold"]:
        sent += f" Theo dõi tín hiệu tạo đáy vì đang quá bán ({', '.join(f['oversold'])})."
    if v["bias"] >= 0 and v.get("lead") and v["lead"]["return_20d"] > 0 and v["action"] != "Đứng ngoài":
        L = v["lead"]
        sent += (f" Ưu tiên cổ phiếu nhóm {LEADER_LABEL.get(L['symbol'], L['symbol'])}, "
                 f"nhóm đang dẫn dắt với {_pct(L['return_20d'])} trong 20 phiên.")
    return sent


def summary_sentence(snap, v):
    """Một câu nhận định tổng quan: trạng thái → lý do chính → điểm cần lưu ý → hành động."""
    f = v["factors"]
    if v["bias"] == 0:
        why = f"chưa có xu hướng rõ (ADX {snap['adx']:.1f}, TAS {snap['tas_score']:+d})"
    elif v["reasons"]:
        why = ", ".join(x["short"] for x in v["reasons"][:2])
    else:
        why = f"TAS {snap['tas_score']:+d}, {f['ma']['short']}"
    watch = None
    if v["downgrade_reasons"]:
        watch = ", ".join(v["downgrade_reasons"])
    elif v["bias"] >= 0 and f["overbought"]:
        watch = "đang quá mua (" + ", ".join(f["overbought"]) + ")"
    elif v["bias"] < 0 and f["oversold"]:
        watch = "đang quá bán (" + ", ".join(f["oversold"]) + "), có thể có nhịp hồi ngắn"
    elif v["risks"]:
        watch = v["risks"][0]["short"]
    ret = ""
    if snap.get("return_5d") is not None and snap.get("return_20d") is not None:
        ret = f", 5 phiên {_pct(snap['return_5d'])}, 20 phiên {_pct(snap['return_20d'])}"
    out = (f"{snap['symbol']} đang ở trạng thái **{v['regime']}** (độ tin cậy {v['confidence']}{ret}): {why}")
    if watch:
        out += f"; cần lưu ý {watch}"
    out += f". Xu hướng: {_horizon_text(f['ma']['hz3'])}"
    out += f". Hành động: **{v['action']}**, tỷ trọng cổ phiếu gợi ý **{v['allocation']['pct']}%**"
    if v["bias"] >= 0 and v.get("lead") and v["lead"]["return_20d"] > 0 and v["action"] != "Đứng ngoài":
        out += f", ưu tiên nhóm {LEADER_LABEL.get(v['lead']['symbol'], v['lead']['symbol'])}"
    if v["bias"] == 0 and v["support"] and v["resistance"]:
        out += f", chờ đóng cửa ra khỏi vùng {_p(v['support'][0])} – {_p(v['resistance'][0])}"
    elif v["invalidation"] is not None:
        side = "dưới" if v["bias"] > 0 else "trên"
        out += f", nhận định đổi nếu đóng cửa {side} {_p(v['invalidation'])}"
    return out + "."


def verdict_line(v):
    return f"{EMOJI[v['bias']]} **{v['regime']}** → **{v['action']}** (độ tin cậy {v['confidence']})"


# ── Khối nhận định 5 mục ───────────────────────────────────────────
def build_assessment_md(snap, v):
    f = v["factors"]
    out = []
    out.append(f"**Trạng thái:** {EMOJI[v['bias']]} **{v['regime']}** "
               f"(TAS {snap['tas_score']:+d}/100, ADX {snap['adx']:.1f} — xu hướng {f['adx_state']}, "
               f"độ tin cậy **{v['confidence']}**)")
    out.append("")
    out.append("**Tín hiệu:**\n")
    out.append("| Nhóm | Trạng thái | Chiều | Số liệu |")
    out.append("|---|---|---|---|")
    for k in DIRECTIONAL:
        fac = f[k]
        out.append(f"| {fac['group']} | {fac['state']} | {DIR_MARK[fac['dir']]} | {fac['fact']} |")
    out.append("")

    out.append("**Lý do:**")
    if v["bias"] == 0:
        out.append(f"- ADX {snap['adx']:.1f} < {CONFIG['adx_weak']} và TAS {snap['tas_score']:+d} nằm giữa "
                   f"−{CONFIG['tas_strong'] - 1} và +{CONFIG['tas_strong'] - 1}: chưa có xu hướng rõ")
    if v["reasons"]:
        for fac in v["reasons"]:
            out.append(f"- {fac['fact']}")
    elif v["bias"] != 0:
        out.append(f"- Trạng thái xác định chủ yếu từ vị trí giá so với MA dài hạn và TAS {snap['tas_score']:+d}")
    out.append("")

    out.append("**Rủi ro:**")
    if v["bias"] == 0:
        risk_lines = [f"- Nghiêng {'tăng' if fac['dir'] > 0 else 'giảm'}: {fac['fact']}" for fac in v["risks"]]
    else:
        risk_lines = [f"- {fac['fact']}" for fac in v["risks"]]
    if v["bias"] >= 0 and f["overbought"]:
        risk_lines.append(f"- Quá mua: {', '.join(f['overbought'])}")
    if v["bias"] == 0 and f["oversold"]:
        risk_lines.append(f"- Quá bán: {', '.join(f['oversold'])}")
    if v["bias"] < 0 and f["oversold"]:
        risk_lines.append(f"- Quá bán ({', '.join(f['oversold'])}) có thể tạo nhịp hồi kỹ thuật ngắn")
    if f["volatility_state"] == "cao":
        risk_lines.append(f"- Biến động cao: ATR {f['atr_pct']:.2f}% giá mỗi phiên")
    if v["bias"] == 0 and v["support"] and v["resistance"]:
        risk_lines.append(f"- Trạng thái đi ngang kết thúc nếu đóng cửa ngoài vùng {_p(v['support'][0])} – {_p(v['resistance'][0])}")
    elif v["invalidation"] is not None:
        if v["bias"] > 0:
            risk_lines.append(f"- Nhận định mất hiệu lực nếu đóng cửa dưới {_p(v['invalidation'])} ({v['invalidation_src']})")
        else:
            risk_lines.append(f"- Nhận định mất hiệu lực nếu đóng cửa trên {_p(v['invalidation'])} ({v['invalidation_src']})")
    out.extend(risk_lines or ["- Không có tín hiệu ngược chiều đáng kể"])
    out.append("")

    act = f"**Hành động:** ➡️ **{v['action']}**"
    if v["action"] != v["base_action"]:
        act += f" (hạ một bậc từ {v['base_action']} vì {', '.join(v['downgrade_reasons'])})"
    out.append(act + f". {action_sentence(v)}")
    return "\n".join(out)


def build_general_md(snap, v, market_stats_md="", breadth_md=""):
    chg = snap["close"] - snap["prev_close"]
    chg_pc = snap["change_pc"]
    word = "tăng" if chg > 0 else ("giảm" if chg < 0 else "đứng giá")
    em = "🟢" if chg > 0 else ("🔴" if chg < 0 else "🟡")
    vd = snap["vol_diff"]
    vol_word = f"cao hơn {vd:.2f}%" if vd >= 0 else f"thấp hơn {abs(vd):.2f}%"
    md = [
        f"{EMOJI[v['bias']]} **Nhận định tổng quan:** {summary_sentence(snap, v)}",
        "",
        "### 1. Diễn biến phiên giao dịch",
        f"{em} **{snap['symbol']}** đóng cửa tại **{_p(snap['close'])}** điểm, **{word} {abs(chg):,.2f} điểm "
        f"({_pct(chg_pc)})** so với phiên trước ({_p(snap['prev_close'])}). "
        f"Biên độ phiên {_p(snap['low'])} – {_p(snap['high'])}.",
        "",
        f"Khối lượng: **{snap['volume'] / 1_000_000:,.2f} triệu CP**, {vol_word} so với TB 20 phiên."
        + (f" Thay đổi 5 phiên **{_pct(snap['return_5d'])}**, 20 phiên **{_pct(snap['return_20d'])}**."
           if snap.get("return_5d") is not None and snap.get("return_20d") is not None else ""),
        "",
        "### 2. Nhận định tổng hợp",
        build_assessment_md(snap, v),
    ]
    md += ["", "### 3. Khung quyết định: Trend, Đảo chiều, Dòng tiền, Tỷ trọng", decision_section_md(snap, v)]
    f = v["factors"]
    if market_stats_md or f["sector"].get("lead"):
        md += ["", "### 4. Thống kê Cổ phiếu & Nhóm ngành"]
        if f["sector"].get("lead"):
            md.append(f"**Ngành mạnh nhất:** {f['sector']['lead']}  \n**Ngành yếu nhất:** {f['sector']['lag']}")
            md.append("")
        if market_stats_md:
            md.append(market_stats_md)
    br = breadth_section_md(snap, v)
    if breadth_md or br:
        md += ["", "### 5. Độ rộng thị trường"] + ([br, ""] if br else []) + ([breadth_md] if breadth_md else [])
    ld = leaders_section_md(snap, v)
    if ld:
        md += ["", "### 6. Nhóm dẫn dắt", ld]
    return "\n".join(md) + FOOTER


def decision_section_md(snap, v):
    """Khung quyết định v3: I. Trend, II. Điểm đảo chiều, III. Dòng tiền ngành và cổ phiếu, IV. Tỷ trọng."""
    f, t, rev, al = v["factors"], v["trend"], v["reversal"], v["allocation"]
    bias, mom, cf = v["bias"], v["trend"]["momentum"], v["trend"]["confirm"]
    word = {1: "tăng", -1: "giảm"}.get(bias)
    out = ["**I. Thị trường có trend không, trend có được xác nhận không?**"]
    out.append(f"- **Giá và xu hướng:** {EMOJI[bias]} {v['regime']} ({_horizon_text(f['ma']['hz3'])}).")
    out.append(f"- **Động lượng:** {mom['state']}" + (f" ({', '.join(mom['facts'])})." if mom["facts"] else "."))
    out.append("- **Nến đảo chiều phiên gần nhất:** " + (", ".join(t["candles"]) if t["candles"] else "không có") + ".")
    out.append(f"- **Độ rộng kiểm chứng:** {cf['state']}" + (f" ({', '.join(cf['facts'])})" if cf["facts"] else "")
               + (f", xác nhận xu hướng: **{cf['confirm']}**." if cf["confirm"] else "."))
    if not t["has_trend"]:
        concl = "Chưa có xu hướng rõ: giữ tỷ trọng thấp, giao dịch ngắn theo vùng giá"
        if t.get("lean"):
            concl += f" (tín hiệu đang {t['lean']})"
    else:
        concl = f"Xác suất xu hướng {word} tiếp diễn: **{t['prob']}**. "
        if bias > 0:
            concl += ("Trend tăng được xác nhận: nắm giữ nhiều cổ phiếu, chọn mã theo dòng tiền ngành"
                      if cf["confirm"] == "Có" and t["prob"] != "Thấp"
                      else "Trend tăng chưa được xác nhận đầy đủ: giữ cổ phiếu mạnh, chưa nâng tỷ trọng")
        else:
            concl += ("Trend giảm được xác nhận: giảm bớt tỷ trọng, không bắt đáy"
                      if cf["confirm"] == "Có" and t["prob"] != "Thấp"
                      else "Trend giảm nhưng chưa lan tỏa đầy đủ: hạ tỷ trọng dần, ưu tiên bán ở nhịp hồi")
    out += [f"- **Kết luận:** {concl}.", ""]

    out.append("**II. Điểm đảo chiều**")
    c = CONFIG
    if rev["kind"]:
        out.append(f"- **{rev['status']} đảo chiều {'đỉnh' if rev['kind'] == 'top' else 'đáy'}:** {'; '.join(rev['facts'])}.")
        if rev["status"] == "Cảnh báo sớm":
            out.append("- Chưa có xác nhận bằng nến đảo chiều hoặc phân kỳ A/D với chỉ số.")
        out.append(f"- **Hành động:** {rev['action']}.")
    elif rev.get("pct20") is not None:
        out.append(f"- Chưa có tín hiệu: {rev['pct20']:.1f}% mã trên MA20, nằm giữa {c['ma20_cold']}% và {c['ma20_hot']}%.")
    else:
        out.append("- Chưa đủ dữ liệu % mã trên MA20.")
    out.append("")

    rrg = v["rrg"]
    out.append("**III. Dòng tiền ngành (RRG) và cổ phiếu ưu tiên**")
    if rrg:
        bench = "VNINDEX" if snap.get("symbol") == "VNINDEX" else "toàn thị trường (đồng tỷ trọng)"
        out += ["", f"| Ngành | Góc RRG | RS-Ratio | RS-Momentum | 20 phiên | Chiến lược |", "|---|---|---|---|---|---|"]
        for r in rrg:
            q = RRG_LABEL[r["quadrant"]]
            if r["prev_quadrant"] != r["quadrant"]:
                q += f" (từ {RRG_LABEL[r['prev_quadrant']]})"
            ret = _pct(r["ret_20d"]) if r["ret_20d"] is not None else "N/A"
            out.append(f"| {r['sector']} | {q} | {r['rs_ratio']:.2f} | {r['rs_mom']:.2f} | {ret} | {r['stance']} |")
        out.append("")
        out.append(f"*RRG so với {bench}: RS-Ratio > 100 là mạnh hơn chỉ số, RS-Momentum > 100 là sức mạnh tương đối "
                   "đang tăng. Ưu tiên nhóm Cải thiện (tiền bắt đầu vào), sau đó nhóm Dẫn dắt.*")
        picks = [p for p in v["picks"] if p["stocks"]]
        if picks:
            title = ("Cổ phiếu ưu tiên" if v["action"] not in ("Đứng ngoài", "Giảm tỷ trọng")
                     else "Danh sách theo dõi (chưa mua khi hành động chung là " + v["action"] + ")")
            out.append("")
            out.append(f"**{title}** (trên MA20, hệ swing đang BUY):")
            for p in picks:
                stocks = ", ".join(s["ticker"] + (f" ({_pct(s['ret_20d'])})" if s["ret_20d"] is not None else "")
                                   for s in p["stocks"])
                out.append(f"- {p['sector']} ({p['stance'][:1].lower() + p['stance'][1:]}): {stocks}")
        elif any(r["quadrant"] in ("Improving", "Leading") for r in rrg):
            out.append("")
            out.append("Chưa có cổ phiếu nào trong nhóm Cải thiện / Dẫn dắt đạt đủ điều kiện (trên MA20, hệ swing BUY).")
    else:
        out.append("- Chưa đủ dữ liệu lịch sử giá theo ngành để dựng RRG.")
    out.append("")

    out.append(f"**IV. Tỷ trọng cổ phiếu gợi ý: {al['pct']}% NAV**")
    note = f"- Mức gốc {al['base']}% theo hành động **{v['action']}**"
    if al["adjust"]:
        note += "; " + "; ".join(f"{a:+d}% vì {why}" for a, why in al["adjust"])
    out.append(note + ".")
    long_s = [r["sector"] for r in rrg if r["stance"].startswith(("Giữ dài", "Cải thiện rõ"))][:3]
    short_s = [r["sector"] for r in rrg if r["stance"].startswith("Còn nền thấp")][:3]
    if al["pct"] > 10 and (long_s or short_s):
        parts = []
        if long_s:
            parts.append("phần giữ dài đặt vào " + ", ".join(long_s))
        if short_s:
            parts.append("phần đánh ngắn (không quá 1/3 tỷ trọng) ở " + ", ".join(short_s))
        line = "; ".join(parts)
        out.append("- " + line[:1].upper() + line[1:] + ".")
    if bias < 0 and rev["kind"] == "bottom":
        out.append("- Nếu nhịp hồi xảy ra, chỉ dùng tối đa 10% NAV đánh ngắn và tận dụng nhịp hồi để hạ tỷ trọng.")
    out.append("- Vị thế còn lại giữ tới khi từng mã có tín hiệu cắt lỗ / chốt lời riêng.")
    return "\n".join(out)


def breadth_section_md(snap, v):
    f = v["factors"]["breadth"]
    rows = []
    hist = f.get("hist")
    if hist:
        sd = {1: "tăng", -1: "giảm", 0: "cân bằng"}[hist["streak_dir"]]
        rows.append(f"| Động lượng độ rộng (TB 5 phiên) | **{hist['momentum']:+.0f}** | {f['state']} |")
        rows.append(f"| Độ bền (số phiên A/D > 1 trong {hist['n']} phiên) | **{hist['persistence']:.0f}%** | "
                    f"Chuỗi {hist['streak']} phiên {sd} |")
    ext = f.get("ext")
    if ext:
        rows.append(f"| Mã lập đỉnh / đáy 52 tuần | **{ext['new_high']} / {ext['new_low']}** | {ext['total']} mã |")
        rows.append(f"| % mã trên MA20 / MA50 / MA200 | **{_pc(ext['pct_above_ma20'])} / {_pc(ext['pct_above_ma50'])} / "
                    f"{_pc(ext['pct_above_ma200'])}** | Toàn rổ {snap['symbol']} |")
    ib = snap.get("vn30_breadth")
    if ib and snap["symbol"] != "VN30":
        rows.append(f"| VN30: % mã trên MA20 / MA50 / MA200 | **{_pc(ib['pct_above_ma20'])} / {_pc(ib['pct_above_ma50'])} / "
                    f"{_pc(ib['pct_above_ma200'])}** | {ib['total']} mã |")
    if not rows:
        return ""
    return "\n".join(["| Chỉ báo | Giá trị | Ghi chú |", "|---|---|---|", *rows])


def leaders_section_md(snap, v):
    rows = v.get("leaders") or []
    if len(rows) < 2:
        return ""
    out = ["| Chỉ số | 20 phiên | KL so với TB20 | Tương quan 20 phiên với VNINDEX |", "|---|---|---|---|"]
    for r in sorted(rows, key=lambda x: x["return_20d"], reverse=True):
        corr = f"{r['corr']:.2f}" if r.get("corr") is not None else "N/A"
        out.append(f"| **{r['symbol']}** | {_pct(r['return_20d'])} | {_pct(r['vol_diff'])} | {corr} |")
    L = v.get("lead")
    out.append("")
    if L and L["return_20d"] > 0:
        out.append(f"Nhóm dẫn dắt: **{LEADER_LABEL.get(L['symbol'], L['symbol'])}**, mạnh hơn nhóm yếu nhất từ "
                   f"{CONFIG['leader_gap']} điểm % trở lên trong 20 phiên.")
    elif L:
        out.append(f"Các nhóm đều giảm trong 20 phiên; nhóm chống chịu tốt nhất là "
                   f"**{LEADER_LABEL.get(L['symbol'], L['symbol'])}** ({_pct(L['return_20d'])}).")
    else:
        out.append(f"Chưa có nhóm dẫn dắt rõ: chênh lệch 20 phiên giữa các nhóm dưới {CONFIG['leader_gap']} điểm %.")
    weak_vol = [r for r in rows if r["vol_diff"] < -CONFIG["vol_spike_pct"] + 5]
    for r in weak_vol:
        out.append(f"KL nhóm {r['symbol']} thấp hơn TB20 {abs(r['vol_diff']):.1f}%: dòng tiền chưa vào nhóm này.")
    return "\n".join(out)


def build_volume_md(snap, v):
    f = v["factors"]
    close, vwap = snap["close"], snap["vwap"]
    obv_chg = snap.get("obv_change_10")
    if obv_chg is None:
        obv_note = "Không đủ dữ liệu"
    elif obv_chg > 0:
        obv_note = "Tăng trong 10 phiên: khối lượng ngày tăng áp đảo"
    elif obv_chg < 0:
        obv_note = "Giảm trong 10 phiên: khối lượng ngày giảm áp đảo"
    else:
        obv_note = "Đi ngang trong 10 phiên"
    vwap_note = ("Giá trên VWAP: bên mua chiếm ưu thế" if vwap and close > vwap
                 else ("Giá dưới VWAP: bên bán chiếm ưu thế" if vwap else "Không đủ dữ liệu"))
    vd = snap["vol_diff"]
    if vd > CONFIG["vol_spike_pct"]:
        vol_note = "đột biến"
    elif vd < -CONFIG["vol_spike_pct"]:
        vol_note = "thấp, dòng tiền thận trọng"
    else:
        vol_note = "bình thường"
    fl = f["flow"]
    md = [
        "### 1. Thống kê Chỉ báo Khối lượng",
        "| Chỉ báo | Giá trị | Nhận định |",
        "|---|---|---|",
        f"| **CMF** | `{snap['cmf']:+.4f}` | Dòng tiền {fl['state'].lower()} |",
        f"| **VWAP (14 phiên)** | `{_p(vwap)}` | {vwap_note} |",
        f"| **OBV** | `{snap['obv']:,.0f}` | {obv_note} |",
        f"| **KL phiên** | `{snap['volume'] / 1_000_000:,.2f} triệu CP` | {_pct(vd)} so với TB20: {vol_note} |",
        "",
        "### 2. Nhận định Dòng tiền",
        f"**Trạng thái dòng tiền:** {EMOJI[fl['dir']]} **{fl['state']}** — {fl['fact']}.",
        "",
    ]
    if fl["distribution"]:
        md.append("⚠️ Phiên giảm kèm khối lượng lớn là dấu hiệu phân phối; hành động chung đã được hạ một bậc nếu đang ở trạng thái tăng hoặc đi ngang.")
        md.append("")
    md.append(f"**Nhận định chung:** {verdict_line(v)}. {action_sentence(v)}")
    return "\n".join(md) + FOOTER


def build_trend_md(snap, v):
    f = v["factors"]
    close = snap["close"]
    rows = []
    for n in ("MA5", "MA10", "MA20", "MA50", "MA100", "MA200"):
        val = _ma_any(snap, n)
        if val:
            d = (close - val) / val * 100
            rows.append(f"| **{n}** | `{_p(val)}` | {_pct(d)} | {'Hỗ trợ' if d >= 0 else 'Kháng cự'} |")
    kh, kl = snap["keltner_h"], snap["keltner_l"]
    if kh and close > kh:
        kpos = "Trên Keltner trên: quá mua ngắn hạn"
    elif kl and close < kl:
        kpos = "Dưới Keltner dưới: quá bán ngắn hạn, áp lực bán còn mạnh"
    else:
        kpos = "Trong kênh Keltner"
    hz3 = f["ma"]["hz3"]
    md = [
        "### 1. Thống kê Xu hướng & Động lượng",
        "| MA | Giá trị | Khoảng cách | Vai trò |",
        "|---|---|---|---|",
        *rows,
        "",
        "| Chỉ báo | Giá trị | Nhận định |",
        "|---|---|---|",
        f"| **ADX** | `{snap['adx']:.2f}` | Xu hướng {f['adx_state']} |",
        f"| **ATR** | `{snap['atr']:.2f}` ({f['atr_pct']:.2f}% giá) | Biến động {f['volatility_state']} |",
        f"| **ROC10 / ROC20** | `{_pct(snap['roc10'])}` / `{_pct(snap['roc20'])}` | Động lượng {f['momentum']['state'].lower()} |",
        f"| **RSI5 / RSI14** | `{(snap.get('rsi5') or 0):.1f}` / `{snap['rsi14']:.1f}` | "
        + ("Quá mua ngắn hạn" if (snap.get('rsi5') or 0) > CONFIG['rsi5_overbought']
           else ("Quá bán ngắn hạn" if 0 < (snap.get('rsi5') or 0) < CONFIG['rsi5_oversold'] else "Trung tính")) + " |",
        f"| **Keltner** | `{_p(kl)} – {_p(kh)}` | {kpos} |",
        "",
        "### 2. Xu hướng theo khung thời gian",
        *[f"- **{k}** ({', '.join(names)}): {st or 'Không đủ dữ liệu'}" for k, (st, names) in hz3.items()],
        "",
        "**Ngưỡng giá then chốt:**",
    ]
    if v["support"]:
        md.append(f"- Hỗ trợ: {', '.join(_p(x) for x in v['support'][:2])}")
    if v["resistance"]:
        md.append(f"- Kháng cự: {', '.join(_p(x) for x in v['resistance'][:2])}")
    if v["invalidation"] is not None:
        md.append(f"- Ngưỡng vô hiệu nhận định: {_p(v['invalidation'])} ({v['invalidation_src']})")
    md += ["", f"**Nhận định chung:** {verdict_line(v)}. {action_sentence(v)}"]
    return "\n".join(md) + FOOTER


def scenario_levels(snap, v):
    """Vùng dao động gần (đóng cửa ± 1 ATR, kẹp theo S/R gần) và hỗ trợ / kháng cự xa."""
    close, atr = snap["close"], snap["atr"] or 0
    sup, res = v["support"], v["resistance"]
    lo = sup[0] if sup and close - sup[0] <= atr else close - atr
    hi = res[0] if res and res[0] - close <= atr else close + atr
    far_s = next((x for x in sup if x < lo), None)
    far_r = next((x for x in res if x > hi), None)
    return lo, hi, far_s, far_r


def build_scenario_md(snap, v, volatility_value=None):
    lo, hi, far_s, far_r = scenario_levels(snap, v)
    idx = ACTIONS.index(v["action"])
    up_action = ACTIONS[min(idx + 1, len(ACTIONS) - 1)]
    down_action = ACTIONS[max(idx - 1, 0)]
    main = v["main_scenario"]
    fail = {
        "positive": f"đóng cửa dưới {_p(lo)} kèm KL trên TB20",
        "neutral": f"đóng cửa ngoài vùng {_p(lo)} – {_p(hi)} kèm KL trên TB20 và độ rộng đổi chiều",
        "negative": f"đóng cửa trên {_p(hi)} kèm KL trên TB20 và A/D ≥ {CONFIG['ad_lean_up']}",
    }

    def title(n, key, extra=""):
        tag = " — Kịch bản chính" if key == main else ""
        return f"### {n}. Kịch bản {SCENARIO_LABEL[key].upper()}{extra}{tag}"

    md = [
        f"**Kịch bản chính:** {SCENARIO_LABEL[main]} (theo trạng thái {v['regime']}). "
        f"**Độ tin cậy:** {v['confidence']} ({v['conf_score']}/10). **Tầm nhìn:** 5–15 phiên.",
        "",
        f"**Điều kiện thất bại của kịch bản chính:** {fail[main]}.",
        "",
        title(1, "positive"),
        f"- **Điều kiện kích hoạt:** đóng cửa vượt {_p(hi)} với KL trên TB20 và A/D ≥ {CONFIG['ad_lean_up']}.",
        f"- **Mục tiêu:** kháng cự xa {_p(far_r)}." if far_r else "- **Mục tiêu:** chưa có kháng cự xa trong vùng 52 tuần.",
        f"- **Hành động khi xảy ra:** " + (f"nâng lên {up_action}." if up_action != v["action"] else f"giữ {v['action']}."),
        "",
        title(2, "neutral", f" (dao động {_p(lo)} – {_p(hi)})"),
        f"- **Điều kiện kích hoạt:** giá đóng cửa trong vùng {_p(lo)} – {_p(hi)}, ADX dưới {CONFIG['adx_strong']}.",
        f"- **Hành động khi xảy ra:** giữ {v['action']}.",
        "",
        title(3, "negative"),
        f"- **Điều kiện kích hoạt:** đóng cửa dưới {_p(lo)} với KL trên TB20 và A/D ≤ {CONFIG['ad_lean_down']}.",
        f"- **Mục tiêu:** hỗ trợ xa {_p(far_s)}." if far_s else "- **Mục tiêu:** chưa có hỗ trợ xa trong vùng 52 tuần.",
        f"- **Hành động khi xảy ra:** " + (f"hạ xuống {down_action}." if down_action != v["action"] else f"giữ {v['action']}."),
        "",
        "### Dẫn chứng",
        f"- **TAS:** {snap['tas_score']:+d}/100 ({snap.get('tas_label', '')}).",
        f"- **Xu hướng:** {_horizon_text(v['factors']['ma']['hz3'])}.",
        f"- **Sức mạnh xu hướng:** ADX {snap['adx']:.1f}, xu hướng {v['factors']['adx_state']}.",
        f"- **Biến động:** ATR {_p(snap['atr'])} điểm ({v['factors']['atr_pct']:.2f}% giá/phiên, {v['factors']['volatility_state']})"
        + (f"; biên độ 20 phiên {volatility_value:.2f}% giá." if volatility_value is not None else "."),
        f"- **Độ rộng:** {v['factors']['breadth']['fact']}.",
    ]
    if far_s or far_r:
        c = snap["close"]
        parts = []
        if far_s:
            parts.append(f"tới hỗ trợ xa {_p(far_s)} là {(c - far_s) / c * 100:.1f}%")
        if far_r:
            parts.append(f"tới kháng cự xa {_p(far_r)} là {(far_r - c) / c * 100:.1f}%")
        md.append(f"- **Khoảng đệm:** {', '.join(parts)}.")
    return "\n".join(md) + FOOTER


def build_smc_strategy_md(snap, v):
    """Thay mục 5 của luận giải SMC để hành động khớp với nhận định chung."""
    smc = snap.get("smc") or {}
    lines = ["### 5. Luận giải & Chiến lược Hành động",
             f"**Nhận định chung:** {verdict_line(v)}. {action_sentence(v)}", ""]
    bull = (smc.get("bull_obs") or [None])[0]
    bear = (smc.get("bear_obs") or [None])[0]
    if v["bias"] >= 0 and bull:
        lines.append(f"- **Vùng canh mua theo SMC:** Bullish OB `{_p(bull['btm'])} – {_p(bull['top'])}` "
                     f"(mid-line `{_p(bull['avg'])}`).")
    if v["bias"] <= 0 and bear:
        lines.append(f"- **Vùng hạ tỷ trọng theo SMC:** Bearish OB `{_p(bear['btm'])} – {_p(bear['top'])}` "
                     f"(mid-line `{_p(bear['avg'])}`).")
    t = smc.get("trend")
    if t in (1, -1) and v["bias"] != 0 and t != v["bias"]:
        lines.append(f"- ⚠️ Cấu trúc SMC đang **{'tăng' if t == 1 else 'giảm'}**, ngược với nhận định chung: "
                     "xem là rủi ro, không đổi hành động.")
    choch = smc.get("choch_level")
    if choch is not None:
        lines.append(f"- **Mốc CHoCH:** `{_p(choch)}` — đóng cửa {'dưới' if t == 1 else 'trên'} mốc này "
                     f"là đảo chiều cấu trúc sang {'giảm' if t == 1 else 'tăng'}.")
    return "\n".join(lines)


def replace_smc_strategy(interpretation_md, snap, v):
    if not interpretation_md:
        return interpretation_md
    head = interpretation_md.split("\n### 5.")[0]
    return head + "\n\n" + build_smc_strategy_md(snap, v)


def build_commentary(snap, market_stats_md="", breadth_md="", volatility_value=None):
    """Điểm vào duy nhất: trả về verdict và markdown cho mọi tab."""
    v = build_verdict(snap)
    return {
        "verdict": {
            "regime": v["regime"], "regime_key": v["regime_key"], "rule_no": v["rule_no"],
            "action": v["action"], "base_action": v["base_action"], "confidence": v["confidence"],
            "main_scenario": SCENARIO_LABEL[v["main_scenario"]],
            "invalidation": v["invalidation"], "version": RULES_VERSION,
            "summary": summary_sentence(snap, v),
            "confidence_score": v["conf_score"],
            "horizons": {k: st for k, (st, _) in v["factors"]["ma"]["hz3"].items()},
            "allocation_pct": v["allocation"]["pct"],
            "trend_probability": v["trend"]["prob"],
            "trend_confirmed": v["trend"]["confirm"]["confirm"],
            "momentum": v["trend"]["momentum"]["state"],
            "reversal": {"kind": v["reversal"]["kind"], "status": v["reversal"]["status"]},
            "sector_rrg": v["rrg"],
            "stock_picks": v["picks"],
        },
        "general_markdown": build_general_md(snap, v, market_stats_md, breadth_md),
        "scenario_markdown": build_scenario_md(snap, v, volatility_value),
        "volume_markdown": build_volume_md(snap, v),
        "trend_markdown": build_trend_md(snap, v),
        "_v": v,
    }
