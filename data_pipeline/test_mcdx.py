import numpy as np
import pandas as pd
import mcdx


def test_uptrend_has_banker():
    close = pd.Series(np.linspace(10, 30, 120))
    snap = mcdx.mcdx_snapshot(close)
    assert snap['mcdx_banker'] == 20.0
    assert snap['mcdx_ok'] is True
    assert len(snap['mcdx_hist']) == mcdx.MCDX_HIST_LEN


def test_downtrend_no_banker():
    close = pd.Series(np.linspace(30, 10, 120))
    snap = mcdx.mcdx_snapshot(close)
    assert snap['mcdx_banker'] == 0.0
    assert snap['mcdx_ok'] is False
    assert snap['mcdx_retail'] == 20.0


def test_range_and_short_series():
    rng = np.random.default_rng(1)
    close = pd.Series(20 + rng.normal(0, 0.5, 300).cumsum())
    df = mcdx.compute_mcdx_series(close).dropna()
    for col in ('banker', 'hot', 'retail'):
        assert df[col].between(0, 20).all()
    assert mcdx.mcdx_snapshot(close.iloc[:40]) is None


def test_buy_rule():
    assert mcdx.mcdx_buy_ok(8, 6) is True
    assert mcdx.mcdx_buy_ok(8, 9) is False
    assert mcdx.mcdx_buy_ok(3, 1) is False
