"""SmartMCDX — dòng tiền Tạo lập (Banker) / Đầu cơ (Hot Money) / Nhỏ lẻ (Retail).

Port công thức MCDX mã nguồn mở phổ biến trên TradingView (thang 0-20):

    rsi_function(sens, period, base) = clamp(sens * (RSI(close, period) - base), 0, 20)
    Banker    = rsi_function(1.5, 50, 50)     # cột đỏ
    Hot Money = rsi_function(0.7, 40, 30)     # cột vàng
    Retail    = 20 - max(Banker, Hot Money)   # phần xanh còn lại
    Banker MA = SMA(Banker, 10)

RSI dùng Wilder RMA giống ta.rsi của Pine Script.

Tiêu chuẩn MCDX cho tín hiệu MUA (MCDX_BUY_RULE): dòng tiền tạo lập hiện diện
(Banker >= MCDX_BANKER_MIN) và không suy yếu (Banker >= Banker MA).
Mọi ngưỡng nằm ở khối cấu hình dưới đây.
"""
import numpy as np
import pandas as pd

# ── Cấu hình ─────────────────────────────────────────────────────
MCDX_SCALE = 20.0
BANKER_SENS, BANKER_PERIOD, BANKER_BASE = 1.5, 50, 50
HOT_SENS, HOT_PERIOD, HOT_BASE = 0.7, 40, 30
BANKER_MA_LEN = 10
MCDX_BANKER_MIN = 5.0        # Banker tối thiểu để coi là có dòng tiền tạo lập
MCDX_BANKER_STRONG = 10.0    # Banker >= 10: tạo lập chiếm ưu thế (>= 50% cột)
MCDX_HIST_LEN = 20           # số phiên lưu lại để vẽ mini histogram


def _rsi_wilder(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    up = delta.clip(lower=0)
    down = (-delta).clip(lower=0)
    alpha = 1.0 / period
    avg_up = up.ewm(alpha=alpha, adjust=False, min_periods=period).mean()
    avg_down = down.ewm(alpha=alpha, adjust=False, min_periods=period).mean()
    rs = avg_up / avg_down.replace(0, np.nan)
    rsi = 100 - 100 / (1 + rs)
    rsi = rsi.where(avg_down != 0, 100.0)  # không có phiên giảm -> RSI = 100
    return rsi


def _clamp_rsi(close, sens, period, base):
    return (sens * (_rsi_wilder(close, period) - base)).clip(lower=0, upper=MCDX_SCALE)


def compute_mcdx_series(close) -> pd.DataFrame:
    """Trả về DataFrame banker/hot/retail/banker_ma cùng index với close."""
    close = pd.Series(close, dtype=float).reset_index(drop=True)
    banker = _clamp_rsi(close, BANKER_SENS, BANKER_PERIOD, BANKER_BASE)
    hot = _clamp_rsi(close, HOT_SENS, HOT_PERIOD, HOT_BASE)
    retail = MCDX_SCALE - pd.concat([banker, hot], axis=1).max(axis=1)
    banker_ma = banker.rolling(BANKER_MA_LEN).mean()
    return pd.DataFrame({'banker': banker, 'hot': hot, 'retail': retail, 'banker_ma': banker_ma})


def mcdx_status(banker, banker_ma, banker_prev):
    """Nhãn trạng thái dòng tiền tạo lập (tiếng Việt, rule-based)."""
    rising = banker_ma is not None and banker >= banker_ma
    if banker >= MCDX_BANKER_STRONG:
        return 'Tạo lập chiếm ưu thế' if rising else 'Tạo lập mạnh nhưng chững lại'
    if banker >= MCDX_BANKER_MIN:
        return 'Tạo lập đang vào' if rising else 'Tạo lập suy yếu'
    if banker > 0:
        return 'Tạo lập chớm xuất hiện' if banker > (banker_prev or 0) else 'Tạo lập yếu'
    return 'Chưa có dòng tiền tạo lập'


def mcdx_buy_ok(banker, banker_ma):
    """Tiêu chuẩn MCDX kết hợp vào tín hiệu MUA."""
    if banker is None or banker_ma is None:
        return False
    return bool(banker >= MCDX_BANKER_MIN and banker >= banker_ma)


def mcdx_snapshot(close):
    """Giá trị phiên cuối + lịch sử ngắn. None nếu không đủ dữ liệu."""
    close = pd.Series(close, dtype=float)
    if len(close) < BANKER_PERIOD + BANKER_MA_LEN:
        return None
    df = compute_mcdx_series(close)
    last = df.iloc[-1]
    if pd.isna(last['banker']) or pd.isna(last['banker_ma']):
        return None
    banker = float(last['banker'])
    banker_ma = float(last['banker_ma'])
    banker_prev = float(df['banker'].iloc[-2]) if pd.notna(df['banker'].iloc[-2]) else 0.0
    hist = df.iloc[-MCDX_HIST_LEN:]
    return {
        'mcdx_banker': round(banker, 1),
        'mcdx_hot': round(float(last['hot']), 1),
        'mcdx_retail': round(float(last['retail']), 1),
        'mcdx_banker_ma': round(banker_ma, 1),
        'mcdx_banker_up': bool(banker >= banker_prev),
        'mcdx_status': mcdx_status(banker, banker_ma, banker_prev),
        'mcdx_ok': mcdx_buy_ok(banker, banker_ma),
        # [banker, hot] mỗi phiên, để vẽ mini histogram trên thẻ tín hiệu
        'mcdx_hist': [[round(float(b), 1), round(float(h), 1)]
                      for b, h in zip(hist['banker'].fillna(0), hist['hot'].fillna(0))],
    }
