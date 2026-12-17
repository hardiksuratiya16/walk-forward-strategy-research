"""Strategy 8 (volatility squeeze breakout) with a fixed size of `qty` contracts instead of a fixed $ risk:
the original's $500 risk rounds to zero contracts on a full-size NQ or GC contract. Rules are otherwise identical."""
import importlib.util
from pathlib import Path
_p = Path(__file__).resolve().parents[2] / "strategies/photos/a12_volatility_squeeze_breakout.py"
_spec = importlib.util.spec_from_file_location("a12_orig", _p); _m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)


class SqueezeBreakout1Lot(_m.SqueezeBreakout):
    params = {**_m.SqueezeBreakout.params, "qty": 1}

    def on_bar(self, i):
        d, b, p = self.d, self.broker, self.p
        if not b.flat:
            if b.bars_in_trade() + 1 >= p["max_hold"]:
                b.close("max_hold")
            return
        if b.orders or not d["squeeze"][i]:
            return
        hi, lo = d["rng_hi"][i], d["rng_lo"][i]
        if hi != hi or lo != lo or hi <= lo:
            return
        b.buy(kind="stop", price=hi, sl=lo, tp_r=p["rr"], qty=p["qty"], valid_bars=4, tag="breakout_long")
        b.sell(kind="stop", price=lo, sl=hi, tp_r=p["rr"], qty=p["qty"], valid_bars=4, tag="breakout_short")


STRATEGY = SqueezeBreakout1Lot
