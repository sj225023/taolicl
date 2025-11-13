from dataclasses import dataclass
from typing import Optional


@dataclass
class PositionState:
    paxg_qty: float = 0.0
    xau_qty: float = 0.0


class PaperTrader:
    def __init__(self):
        self.state = PositionState()

    def enter_short(self, size_usd: float, paxg_price: float, xau_price: float):
        paxg_qty = size_usd / paxg_price
        xau_qty = size_usd / xau_price
        self.state.paxg_qty = -paxg_qty
        self.state.xau_qty = xau_qty

    def enter_long(self, size_usd: float, paxg_price: float, xau_price: float):
        paxg_qty = size_usd / paxg_price
        xau_qty = size_usd / xau_price
        self.state.paxg_qty = paxg_qty
        self.state.xau_qty = -xau_qty

    def exit(self):
        self.state = PositionState()


class RealTrader:
    def __init__(self, bybit_exec, mt5_exec, xau_lot_factor: float = 100.0, xau_lot_step: float = 0.01, dry_run: bool = True):
        self.state = PositionState()
        self.bybit = bybit_exec
        self.mt5 = mt5_exec
        self.xau_lot_factor = xau_lot_factor
        self.xau_lot_step = xau_lot_step
        self.dry_run = dry_run

    def _xau_lots(self, size_usd: float, xau_price: float) -> float:
        return size_usd / xau_price / self.xau_lot_factor

    def enter_short(self, size_usd: float, paxg_price: float, xau_price: float):
        paxg_qty = size_usd / paxg_price
        xau_lots = self._xau_lots(size_usd, xau_price)
        if self.xau_lot_step > 0:
            xau_lots = (int(xau_lots / self.xau_lot_step)) * self.xau_lot_step
        if self.dry_run is False:
            self.bybit.market_order("Sell", paxg_qty)
            self.mt5.market_order("Buy", xau_lots)
        self.state.paxg_qty = -paxg_qty
        self.state.xau_qty = xau_lots

    def enter_long(self, size_usd: float, paxg_price: float, xau_price: float):
        paxg_qty = size_usd / paxg_price
        xau_lots = self._xau_lots(size_usd, xau_price)
        if self.xau_lot_step > 0:
            xau_lots = (int(xau_lots / self.xau_lot_step)) * self.xau_lot_step
        if self.dry_run is False:
            self.bybit.market_order("Buy", paxg_qty)
            self.mt5.market_order("Sell", xau_lots)
        self.state.paxg_qty = paxg_qty
        self.state.xau_qty = -xau_lots

    def exit(self):
        if self.dry_run is False:
            if self.state.paxg_qty < 0:
                self.bybit.market_order("Buy", -self.state.paxg_qty)
            elif self.state.paxg_qty > 0:
                self.bybit.market_order("Sell", self.state.paxg_qty)
            if self.state.xau_qty > 0:
                self.mt5.market_order("Sell", self.state.xau_qty)
            elif self.state.xau_qty < 0:
                self.mt5.market_order("Buy", -self.state.xau_qty)
        self.state = PositionState()
