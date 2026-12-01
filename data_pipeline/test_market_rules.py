"""Kiểm tra nhanh bộ rule nhận định: python data_pipeline/test_market_rules.py"""
import itertools
import market_rules as mr


def snap(close=100, ma=(98, 97, 95, 93, 90), tas=40, adx=28, cmf=0.1, roc=(3, 5),
         rsi=60, n_up=20, n_down=8, smc_trend=1, vol_diff=0, change_pc=0.5):
    names = ("MA10", "MA20", "MA50", "MA100", "MA200")
    return {
        "symbol": "TEST", "close": close, "prev_close": close / (1 + change_pc / 100),
        "change_pc": change_pc, "high": close * 1.01, "low": close * 0.99,
        "volume": 5e8, "vol_diff": vol_diff, "ma": dict(zip(names, ma)),
        "roc10": roc[0], "roc20": roc[1], "rsi14": rsi, "adx": adx, "atr": close * 0.02,
        "keltner_h": close * 1.03, "keltner_l": close * 0.97, "cmf": cmf, "vwap": close * 0.99,
        "obv": 1e9, "obv_change_10": 1e7, "tas_score": tas, "tas_label": "",
        "smc": {"trend": smc_trend, "choch_level": close * 0.94, "last_event": None},
        "breadth": {"n_up": n_up, "n_down": n_down}, "sector_perf": [("A", 1.0), ("B", 0.5), ("C", -0.2)],
        "sr_zones": [{"level": close * 0.97}, {"level": close * 1.04}, {"level": close * 0.92}],
    }


def test_strong_up():
    v = mr.build_verdict(snap())
    assert v["regime_key"] == "strong_up" and v["action"] == "Tăng tỷ trọng"


def test_strong_down():
    v = mr.build_verdict(snap(ma=(102, 103, 105, 107, 110), tas=-50, cmf=-0.1, roc=(-3, -5),
                              n_up=5, n_down=20, smc_trend=-1))
    assert v["regime_key"] == "strong_down" and v["action"] == "Đứng ngoài"


def test_downgrade_only_one_level():
    v = mr.build_verdict(snap(cmf=-0.2, n_up=2, n_down=20))
    assert mr.ACTIONS.index(v["base_action"]) - mr.ACTIONS.index(v["action"]) == 1


def test_grid_consistency():
    """Mọi tổ hợp: luôn có đúng 1 trạng thái, hành động chung xuất hiện ở mọi tab,
    lý do và rủi ro không chứa cùng một tín hiệu."""
    grid = itertools.product(
        [(98, 97, 95, 93, 90), (102, 103, 105, 107, 110), (99, 101, 97, 104, 106), (101, 99, 103, 97, 95)],
        [-60, -10, 0, 10, 60], [12, 22, 30], [-0.1, 0, 0.1], [(-3, -5), (0, 0), (3, 5)],
        [(20, 5), (12, 12), (3, 20)], [1, -1])
    for ma, tas, adx, cmf, roc, (u, d), t in grid:
        s = snap(ma=ma, tas=tas, adx=adx, cmf=cmf, roc=roc, n_up=u, n_down=d, smc_trend=t)
        out = mr.build_commentary(s)
        v = out["_v"]
        assert v["regime_key"] in mr.REGIMES
        assert v["action"] in mr.ACTIONS
        for k in ("general_markdown", "volume_markdown", "trend_markdown"):
            assert f"**{v['action']}**" in out[k], (k, v["regime"])
        assert not set(id(x) for x in v["reasons"]) & set(id(x) for x in v["risks"])
        if v["bias"]:
            assert all(x["dir"] == v["bias"] for x in v["reasons"])
            assert all(x["dir"] == -v["bias"] for x in v["risks"])
        assert mr.ACTIONS.index(v["base_action"]) - mr.ACTIONS.index(v["action"]) in (0, 1)


def test_v2_horizon_transition():
    s = snap(close=100, ma=(99, 98, 102, 105, 110))
    s.update(ma5=99.5, close_prev5=97, ma_prev5={"MA5": 98, "MA10": 98.5, "MA20": 101, "MA50": 104, "MA200": 109})
    hz = mr.trend_horizons(s)
    assert hz["Ngắn hạn"][0] == "Chuyển tăng" and hz["Trung hạn"][0] == "Chuyển tăng" and hz["Dài hạn"][0] == "Giảm"


def test_v2_breadth_history_and_leaders():
    hist = [{"advance": 300, "decline": 100, "net": 200} for _ in range(10)]
    st = mr.breadth_history_stats(hist)
    assert st["momentum"] == 50 and st["persistence"] == 100 and st["streak"] == 10
    s = snap()
    s.update(ad_history=hist, close_hist=[100 + i for i in range(21)],
             leaders=[{"symbol": "VN30", "return_20d": 4.0, "vol_diff": 5, "close_hist": [100 + i for i in range(21)]},
                      {"symbol": "VNMIDCAP", "return_20d": 0.5, "vol_diff": -19, "close_hist": [100 + i * 0.5 for i in range(21)]}],
             breadth_ext={"total": 400, "pct_above_ma20": 60, "pct_above_ma50": 50, "pct_above_ma200": 40,
                          "new_high": 3, "new_low": 8},
             vn30_breadth={"total": 30, "pct_above_ma20": 86.7, "pct_above_ma50": 43.3, "pct_above_ma200": 50})
    out = mr.build_commentary(s)
    v = out["_v"]
    assert v["lead"]["symbol"] == "VN30"
    assert "ưu tiên nhóm vốn hóa lớn (VN30)" in out["verdict"]["summary"]
    assert any("đáy 52 tuần" in x["fact"] for x in v["risks"])
    assert any("chủ yếu ngắn hạn" in x["fact"] for x in v["risks"])
    assert all(x["dir"] == v["bias"] for x in v["reasons"])
    assert "Điều kiện thất bại" in out["scenario_markdown"]


# ── v3 ─────────────────────────────────────────────────────────────
def _dates(n):
    return [f"2026-10-{i + 1:02d}" for i in range(n)]


def test_v3_momentum_weakening_bear_divergence():
    s = snap()
    # giá lên đỉnh mới ở 3 phiên cuối nhưng RSI thấp hơn đỉnh trước
    s.update(close_hist=[100, 101, 103, 105, 104, 102, 101, 102, 103, 104, 106],
             rsi14_hist=[60, 63, 68, 72, 70, 64, 60, 61, 63, 64, 65],
             macd_hist=[1.0, 0.8, 0.6, 0.4, 0.2], roc10_prev5=5)
    m = mr.momentum_check(s, 1)
    assert m["rsi_div"] == "bear" and m["state"] == "Suy yếu"
    v = mr.build_verdict(s)
    assert any("suy yếu" in x["fact"] for x in v["risks"])


def test_v3_breadth_confirmation():
    s = snap()
    s.update(breadth_ext={"total": 400, "pct_above_ma20": 72, "pct_above_ma50": 60, "pct_above_ma200": 50,
                          "new_high": 10, "new_low": 2},
             ad_history=[{"advance": 300, "decline": 100, "net": 200, "date": d} for d in _dates(10)])
    v = mr.build_verdict(s)
    assert v["trend"]["confirm"]["confirm"] == "Có" and v["trend"]["prob"] in ("Cao", "Trung bình")
    s["breadth_ext"]["pct_above_ma20"] = 35  # chỉ số tăng nhưng phần lớn cổ phiếu dưới MA20
    v = mr.build_verdict(s)
    assert v["trend"]["confirm"]["confirm"] == "Không"
    assert v["allocation"]["pct"] < mr.CONFIG["alloc_base"][v["action"]]


def test_v3_reversal_top_confirmed_downgrades():
    s = snap()
    s.update(breadth_ext={"total": 400, "pct_above_ma20": 84, "pct_above_ma50": 70, "pct_above_ma200": 60,
                          "new_high": 20, "new_low": 1},
             candles=[{"name": "Bearish Engulfing", "type": "bearish"}])
    v = mr.build_verdict(s)
    assert v["reversal"]["kind"] == "top" and v["reversal"]["status"] == "Xác nhận"
    assert v["action"] == "Nắm giữ"  # Tăng tỷ trọng hạ một bậc
    s["candles"] = []
    v = mr.build_verdict(s)
    assert v["reversal"]["status"] == "Cảnh báo sớm" and v["action"] == "Tăng tỷ trọng"


def test_v3_reversal_bottom_ad_divergence():
    s = snap(ma=(102, 103, 105, 107, 110), tas=-50, cmf=-0.1, roc=(-3, -5), n_up=5, n_down=20, smc_trend=-1)
    d = _dates(10)
    idx = [110, 108, 106, 104, 103, 104, 105, 102, 101, 100]  # chỉ số xuống đáy mới ở 3 phiên cuối
    cum = [0, -50, -100, -150, -200, -180, -150, -140, -130, -120]  # A/D tích lũy không còn tạo đáy mới
    s.update(close_by_date=dict(zip(d, idx)),
             ad_history=[{"date": x, "advance": 100, "decline": 200, "net": -100, "cumulative": c}
                         for x, c in zip(d, cum)],
             breadth_ext={"total": 400, "pct_above_ma20": 12, "pct_above_ma50": 15, "pct_above_ma200": 20,
                          "new_high": 1, "new_low": 50})
    v = mr.build_verdict(s)
    r = v["reversal"]
    assert r["kind"] == "bottom" and r["status"] == "Xác nhận" and "ra bớt hàng" in r["action"]
    assert v["action"] == "Đứng ngoài"  # tín hiệu đáy không nâng hành động


def test_v3_rrg_quadrants_and_picks():
    n = 60
    d = _dates(31) + [f"2026-11-{i + 1:02d}" for i in range(n - 31)]
    market = [100.0] * n
    up = [100 * 1.004 ** i for i in range(n)]                     # mạnh dần đều → Dẫn dắt
    turn = [100 * 0.995 ** i if i < 56 else 100 * 0.995 ** 56 * 1.004 ** (i - 56) for i in range(n)]  # vừa quay lên
    down = [100 * 0.996 ** i for i in range(n)]                    # yếu dần đều → Tụt hậu
    s = snap()
    s.update(symbol="TEST", sector_series={"dates": d, "market": market,
                                           "sectors": {"Mạnh": up, "Quay đầu": turn, "Yếu": down}},
             raw_stocks={"AAA": {"sector": "Quay đầu", "is_above_sma20": True, "swing_trend": "BUY", "ret_20d": 8},
                         "BBB": {"sector": "Quay đầu", "is_above_sma20": False, "swing_trend": "BUY", "ret_20d": 9},
                         "CCC": {"sector": "Mạnh", "is_above_sma20": True, "swing_trend": "BUY", "ret_20d": 5}})
    rrg = {r["sector"]: r for r in mr.rrg_analysis(s)}
    assert rrg["Quay đầu"]["quadrant"] == "Improving"
    assert rrg["Yếu"]["quadrant"] in ("Lagging", "Improving") and rrg["Yếu"]["rs_ratio"] < 100
    out = mr.build_commentary(s)
    v = out["_v"]
    assert v["rrg"][0]["sector"] == "Quay đầu"  # nhóm Cải thiện xếp đầu
    assert [x["ticker"] for x in v["picks"][0]["stocks"]] == ["AAA"]
    assert "Tỷ trọng cổ phiếu gợi ý" in out["general_markdown"]


def test_v3_build_sector_series():
    d = _dates(31) + ["2026-11-01", "2026-11-02"]
    cbs = {s: {x: 10 + i * k for i, x in enumerate(d)} for s, k in (("A", 0.1), ("B", 0.2), ("C", 0.1), ("D", -0.05))}
    out = mr.build_sector_series(cbs, {"A": "X", "B": "X", "C": "X", "D": "Khác"})
    assert list(out["sectors"]) == ["X"] and len(out["dates"]) == 33 and out["sectors"]["X"][-1] > 100


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
