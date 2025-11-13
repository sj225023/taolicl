from collections import deque
from math import sqrt


class BollingerBands:
    def __init__(self, window: int, num_std: float):
        self.window = window
        self.num_std = num_std
        self.q = deque()
        self.s = 0.0
        self.sq = 0.0

    def update(self, x: float):
        self.q.append(x)
        self.s += x
        self.sq += x * x
        if len(self.q) > self.window:
            y = self.q.popleft()
            self.s -= y
            self.sq -= y * y
        n = len(self.q)
        if n == 0:
            return None
        m = self.s / n
        v = self.sq / n - m * m
        if v < 0:
            v = 0.0
        d = sqrt(v)
        u = m + self.num_std * d
        l = m - self.num_std * d
        return m, u, l

