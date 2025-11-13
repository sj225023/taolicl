from enum import Enum
from typing import Optional, Tuple

from arbitrage.bands import BollingerBands


class Position(Enum):
    FLAT = 0
    SHORT_PAXG_LONG_XAU = 1
    LONG_PAXG_SHORT_XAU = 2


class Signal(Enum):
    NONE = 0
    ENTER_SHORT = 1
    ENTER_LONG = 2
    EXIT = 3


class SpreadBollingerStrategy:
    def __init__(self, window: int = 120, num_std: float = 2.0):
        self.bbands = BollingerBands(window, num_std)
        self.prev_spread: Optional[float] = None
        self.prev_mid: Optional[float] = None
        self.prev_upper: Optional[float] = None
        self.prev_lower: Optional[float] = None
        self.position = Position.FLAT

    def on_tick(self, paxg_price: float, xau_price: float) -> Tuple[Signal, float, Optional[Tuple[float, float, float]]]:
        spread = paxg_price - xau_price
        bands = self.bbands.update(spread)
        if bands is None:
            self.prev_spread = spread
            return Signal.NONE, spread, None
        mid, upper, lower = bands
        sig = Signal.NONE
        if self.prev_spread is not None and self.prev_upper is not None and self.prev_lower is not None and self.prev_mid is not None:
            if self.position == Position.FLAT:
                if self.prev_spread <= self.prev_upper and spread > upper:
                    sig = Signal.ENTER_SHORT
                elif self.prev_spread >= self.prev_lower and spread < lower:
                    sig = Signal.ENTER_LONG
            elif self.position == Position.SHORT_PAXG_LONG_XAU:
                if self.prev_spread >= self.prev_mid and spread <= mid:
                    sig = Signal.EXIT
            elif self.position == Position.LONG_PAXG_SHORT_XAU:
                if self.prev_spread <= self.prev_mid and spread >= mid:
                    sig = Signal.EXIT
        self.prev_spread = spread
        self.prev_mid = mid
        self.prev_upper = upper
        self.prev_lower = lower
        return sig, spread, (mid, upper, lower)

    def set_position(self, position: Position):
        self.position = position

