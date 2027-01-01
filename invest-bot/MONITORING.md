# invest-bot: 30-дневный мониторинг

Обновлено: 2027-01-02 00:38 MSK

> Это sandbox-бот на MOEX. Не инвестиционная рекомендация и не доказательство доходности.

| Дата (MSK) | Equity, ₽ | P&L за день, ₽ | Накопленный P&L, ₽ | Позиции | Входов за день | Ошибка |
|---|---:|---:|---:|---:|---:|---|
| 2026-11-20 | 99,956.98 | -43.02 | -43.02 | 0 | 0 | — |
| 2026-11-23 | 99,983.92 | +26.94 | -16.08 | 0 | 1 | ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response')) |
| 2026-11-24 | 99,917.56 | -66.36 | -82.44 | 0 | 2 | ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response')) |
| 2026-11-25 | 99,917.56 | +0.00 | -82.44 | 0 | 0 | — |
| 2026-11-26 | 99,884.26 | -33.30 | -115.74 | 0 | 2 | — |
| 2026-11-27 | 99,895.30 | +11.04 | -104.70 | 0 | 1 | — |
| 2026-11-28 | 99,895.30 | +0.00 | -104.70 | 0 | 0 | — |
| 2026-11-30 | 99,880.86 | -14.44 | -119.14 | 0 | 2 | — |
| 2026-12-02 | 99,861.14 | -19.72 | -138.86 | 0 | 1 | — |
| 2026-12-03 | 99,861.14 | +0.00 | -138.86 | 0 | 0 | — |
| 2026-12-04 | 99,826.42 | -34.72 | -173.58 | 0 | 0 | — |
| 2026-12-05 | 99,826.42 | +0.00 | -173.58 | 0 | 0 | — |
| 2026-12-07 | 99,865.98 | +39.56 | -134.02 | 1 | 1 | negative position detected; entries halted: SBER -20 |
| 2026-12-08 | 99,820.58 | -45.40 | -179.42 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-09 | 99,765.58 | -55.00 | -234.42 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-11 | 99,691.38 | -74.20 | -308.62 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-12 | 99,696.38 | +5.00 | -303.62 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-15 | 99,627.98 | -68.40 | -372.02 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-16 | 99,578.38 | -49.60 | -421.62 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-17 | 99,612.78 | +34.40 | -387.22 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-18 | 99,639.18 | +26.40 | -360.82 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-21 | 99,593.38 | -45.80 | -406.62 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-22 | 99,476.18 | -117.20 | -523.82 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-23 | 99,395.58 | -80.60 | -604.42 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-24 | 99,328.38 | -67.20 | -671.62 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-25 | 99,258.58 | -69.80 | -741.42 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-28 | 99,216.18 | -42.40 | -783.82 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-29 | 99,153.98 | -62.20 | -846.02 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-30 | 99,112.98 | -41.00 | -887.02 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2026-12-31 | 99,084.58 | -28.40 | -915.42 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2027-01-01 | 99,049.58 | -35.00 | -950.42 | 1 | 0 | negative position detected; entries halted: SBER -20 |
| 2027-01-02 | 99,049.58 | +0.00 | -950.42 | 1 | 0 | negative position detected; entries halted: SBER -20 |

## Итог

- Наблюдений (дней): **32**
- До цели (30 наблюдений): **0**
- Equity: **100,000.00 → 99,049.58 ₽**
- Доходность: **-0.950%**
- Максимальная просадка: **0.950%**
- Входов за день (сумма последних снимков): **10**
- Снимков с ошибкой: **22**
- Режим: **sandbox**

## Как читать

- Входы и P&L считаются по последнему снимку каждого дня; пропуски не интерполируются.
- Sandbox не доказывает прибыльность: это проверка инфраструктуры и дисциплины.
- Для решения о prod нужно минимум 30 торговых дней без сбоев и положительный P&L после комиссий.
