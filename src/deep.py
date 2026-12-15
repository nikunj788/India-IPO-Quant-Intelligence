"""Exploratory sequence models. No random row splits."""

import numpy as np
import pandas as pd
import torch
from torch import nn


class Sequence(nn.Module):
    def __init__(self, kind, channels, static):
        super().__init__()
        self.kind = kind
        if kind in ("CNN", "CNN-LSTM"):
            self.conv = nn.Sequential(
                nn.Conv1d(channels, 64, 3, padding=1),
                nn.ReLU(),
                nn.Conv1d(64, 128, 5, padding=2),
                nn.ReLU(),
            )
            self.norm = nn.LayerNorm(128)
            channels = 128
        if kind in ("LSTM", "CNN-LSTM"):
            self.lstm = nn.LSTM(channels, 32, batch_first=True)
            channels = 32
        self.fusion = nn.Linear(static, channels)
        if kind == "TFT":
            self.gates = nn.Linear(channels, channels)
            self.rnn = nn.LSTM(channels, 32, batch_first=True)
            self.context = nn.Linear(static, 32)
            self.attention = nn.MultiheadAttention(32, 4, batch_first=True)
            self.residual = nn.Sequential(nn.Linear(32, 64), nn.GLU(), nn.Dropout(0.3))
            self.norm = nn.LayerNorm(32)
            channels = 32
        self.head = nn.Sequential(
            nn.Dropout(0.3), nn.Linear(channels, 128), nn.ReLU(), nn.Linear(128, 3)
        )

    def forward(self, x, s):
        if hasattr(self, "conv"):
            x = self.norm(self.conv(x.transpose(1, 2)).transpose(1, 2))
        if hasattr(self, "lstm"):
            x = self.lstm(x)[0]
        if self.kind == "TFT":
            h = (
                self.rnn(x * torch.softmax(self.gates(x), dim=-1))[0]
                + self.context(s)[:, None, :]
            )
            a = self.attention(h[:, -1:], h, h, need_weights=False)[0]
            y = self.norm(h[:, -1] + self.residual(a[:, 0]))
        else:
            y = (x.mean(dim=1) if self.kind == "CNN" else x[:, -1]) + self.fusion(s)
        return self.head(y).sort(dim=1).values


def windows(market, events, quotes, d):
    # Calendar-day channels include weekends, with separate observation masks.
    price = market[["nifty_1", "sensex_1", "vix_1"]]
    ev = events.set_index(["id", "date"])[["total", "qib", "nii", "retail"]]
    days = (
        (d.cut.to_numpy(dtype="datetime64[D]")[:, None] + np.arange(-13, 1))
        .astype("datetime64[ns]")
        .ravel()
    )
    key = pd.MultiIndex.from_arrays([np.repeat(d.id.to_numpy(), 14), days])
    x = price.reindex(days).to_numpy()
    demand = np.log1p(ev.reindex(key).to_numpy(dtype=float))
    premium = np.full(len(days), np.nan)
    if len(quotes):
        q = (
            quotes[quotes.available <= quotes.observed]
            .drop_duplicates(["id", "observed"], keep="last")
            .set_index(["id", "observed"])
        )
        premium = q.premium.reindex(key).to_numpy() / np.repeat(
            d.band_high.to_numpy(), 14
        )
    data = np.column_stack(
        [x, demand, premium, np.sin(pd.DatetimeIndex(days).day_of_week * 2 * np.pi / 7)]
    )
    return np.c_[np.nan_to_num(data), np.isfinite(data)].reshape(len(d), 14, -1)


def fit_sequence(kind, x, s, y, n_train, epochs=10):
    torch.manual_seed(17)
    torch.set_num_threads(2)
    model = Sequence(kind, x.shape[2], s.shape[1])
    opt = torch.optim.AdamW(model.parameters(), lr=0.003)
    mu, scale = y.mean(), max(1.0, y.std())
    X, S, Y = [
        torch.as_tensor(v, dtype=torch.float32) for v in (x, s, (y - mu) / scale)
    ]
    losses = []
    for _ in range(epochs):
        model.train()
        total = 0
        for idx in torch.randperm(n_train).split(64):
            err = Y[idx, None] - model(X[idx], S[idx])
            q = torch.tensor([0.1, 0.5, 0.9])
            loss = torch.maximum(q * err, (q - 1) * err).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += loss.item() * len(idx)
        losses.append(total / n_train)
    model.eval()
    with torch.no_grad():
        pred = model(X[n_train:], S[n_train:]).numpy() * scale + mu
    return pred, losses
