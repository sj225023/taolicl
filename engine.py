import time
from typing import Optional

from arbitrage.strategy import SpreadBollingerStrategy, Position, Signal


class Engine:
    def __init__(self, feed, trader, window: int, num_std: float, size_usd: float, interval_sec: float, verbose: bool = False, max_position_usd: float = None, min_zscore: float = 0.0):
        self.feed = feed
        self.trader = trader
        self.strategy = SpreadBollingerStrategy(window, num_std)
        self.size_usd = size_usd
        self.interval_sec = interval_sec
        self.verbose = verbose
        self.max_position_usd = max_position_usd
        self.min_zscore = min_zscore

    def run(self, max_ticks: Optional[int] = None):
        t = 0
        while True:
            paxg = self.feed.get_paxg()
            xau = self.feed.get_xau()
            sig, spread, bands = self.strategy.on_tick(paxg, xau)
            if self.verbose and bands:
                m, u, l = bands
                print(f"spread={spread:.5f} mid={m:.5f} up={u:.5f} low={l:.5f} pos_paxg={self.trader.state.paxg_qty:.6f} pos_xau={self.trader.state.xau_qty:.6f}")
            if sig == Signal.ENTER_SHORT:
                if bands:
                    m, u, l = bands
                    z = (spread - m) / ((u - m) / self.strategy.bbands.num_std) if (u - m) > 0 else 0.0
                    if abs(z) < self.min_zscore:
                        time.sleep(self.interval_sec)
                        t += 1
                        if max_ticks is not None and t >= max_ticks:
                            break
                        continue
                if self.max_position_usd is None or (self.trader.state.paxg_qty == 0.0 and self.trader.state.xau_qty == 0.0):
                    self.trader.enter_short(self.size_usd, paxg, xau)
                    if self.verbose:
                        print("enter_short")
                self.strategy.set_position(Position.SHORT_PAXG_LONG_XAU)
            elif sig == Signal.ENTER_LONG:
                if bands:
                    m, u, l = bands
                    z = (spread - m) / ((u - m) / self.strategy.bbands.num_std) if (u - m) > 0 else 0.0
                    if abs(z) < self.min_zscore:
                        time.sleep(self.interval_sec)
                        t += 1
                        if max_ticks is not None and t >= max_ticks:
                            break
                        continue
                if self.max_position_usd is None or (self.trader.state.paxg_qty == 0.0 and self.trader.state.xau_qty == 0.0):
                    self.trader.enter_long(self.size_usd, paxg, xau)
                    if self.verbose:
                        print("enter_long")
                self.strategy.set_position(Position.LONG_PAXG_SHORT_XAU)
            elif sig == Signal.EXIT:
                self.trader.exit()
                if self.verbose:
                    print("exit")
                self.strategy.set_position(Position.FLAT)
            time.sleep(self.interval_sec)
            t += 1
            if max_ticks is not None and t >= max_ticks:
                break
