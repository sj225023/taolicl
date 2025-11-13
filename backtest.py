from typing import List, Dict, Any

from arbitrage.strategy import SpreadBollingerStrategy, Position, Signal


class Backtester:
    def __init__(self, window: int, num_std: float, size_usd: float, fee_rate: float = 0.0006, slippage_bp: float = 1.0):
        self.strategy = SpreadBollingerStrategy(window, num_std)
        self.size_usd = size_usd
        self.paxg_qty = 0.0
        self.xau_qty = 0.0
        self.equity = 0.0
        self.equity_series = []
        self.fee_rate = fee_rate
        self.slippage_bp = slippage_bp
        self.fee_accum = 0.0

    def step(self, paxg: float, xau: float):
        sig, spread, bands = self.strategy.on_tick(paxg, xau)
        if sig == Signal.ENTER_SHORT:
            paxg_fill = paxg * (1 + self.slippage_bp / 10000.0)
            xau_fill = xau * (1 - self.slippage_bp / 10000.0)
            self.paxg_qty = -(self.size_usd / paxg_fill)
            self.xau_qty = self.size_usd / xau_fill
            self.fee_accum += self.size_usd * self.fee_rate * 2
            self.strategy.set_position(Position.SHORT_PAXG_LONG_XAU)
        elif sig == Signal.ENTER_LONG:
            paxg_fill = paxg * (1 - self.slippage_bp / 10000.0)
            xau_fill = xau * (1 + self.slippage_bp / 10000.0)
            self.paxg_qty = self.size_usd / paxg_fill
            self.xau_qty = -(self.size_usd / xau_fill)
            self.fee_accum += self.size_usd * self.fee_rate * 2
            self.strategy.set_position(Position.LONG_PAXG_SHORT_XAU)
        elif sig == Signal.EXIT:
            notional_paxg = abs(self.paxg_qty * paxg)
            notional_xau = abs(self.xau_qty * xau)
            self.fee_accum += (notional_paxg + notional_xau) * self.fee_rate
            self.paxg_qty = 0.0
            self.xau_qty = 0.0
            self.strategy.set_position(Position.FLAT)
        pnl = self.paxg_qty * paxg + self.xau_qty * xau - self.fee_accum
        self.equity = pnl
        self.equity_series.append(self.equity)
        return {
            "signal": sig.name,
            "spread": spread,
            "bands": bands,
            "equity": self.equity,
            "paxg_qty": self.paxg_qty,
            "xau_qty": self.xau_qty,
            "fees": self.fee_accum,
        }

    def run(self, paxg_series: List[float], xau_series: List[float]):
        out: List[Dict[str, Any]] = []
        for p, x in zip(paxg_series, xau_series):
            out.append(self.step(p, x))
        return out

    def metrics(self):
        if not self.equity_series:
            return {}
        eq = self.equity_series
        rets = []
        for i in range(1, len(eq)):
            prev = eq[i - 1]
            cur = eq[i]
            rets.append(cur - prev)
        if not rets:
            return {"final_equity": eq[-1], "sharpe": 0.0, "max_dd": 0.0}
        mean_ret = sum(rets) / len(rets)
        var = 0.0
        for r in rets:
            var += (r - mean_ret) * (r - mean_ret)
        var /= len(rets)
        std = var ** 0.5
        sharpe = (mean_ret / std) if std > 0 else 0.0
        peak = eq[0]
        max_dd = 0.0
        for v in eq:
            if v > peak:
                peak = v
            dd = peak - v
            if dd > max_dd:
                max_dd = dd
        return {"final_equity": eq[-1], "sharpe": sharpe, "max_dd": max_dd}
