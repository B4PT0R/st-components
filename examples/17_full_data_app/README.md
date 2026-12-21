# 17 - Full Data App

A realistic multipage data-science application built with st-components.

```bash
streamlit run examples/17_full_data_app/app.py
```

## Structure

```
17_full_data_app/
├── app.py              # Entry point: Router(chrome=AppChrome), Pages, shared state, context
├── shared.py           # AppSettings, DisplayContext, AppSidebar, AppFooter, AppChrome
├── components.py       # Reusable data viz components (StatCard, StatsRow, Section)
└── views/
    ├── signal_page.py        # FFT + rolling average
    ├── distribution_page.py  # Histogram + descriptive stats
    └── regression_page.py    # Least-squares fit + R²
```

## Features demonstrated

| Feature | Where |
|---|---|
| **Multipage routing** | `app.py` — Router / Page with file-backed sources |
| **Shared layout** | `AppChrome` places the sidebar and footer around the active page |
| **Shared state** | The sidebar updates `AppSettings.seed` and `AppSettings.n_samples` for all pages |
| **Context** | Each page reads `DisplayContext` to determine chart height and whether to show statistics |
| **Typed props** | `StatCard`, `StatsRow` and `Section` declare the fields they accept |
| **Local state** | `sync_state` connects each slider to a field on the active page |
| **Memoization** | `use_memo` caches each page's computation using local and shared inputs |
| **Batch updates** | Regression resets both sliders with `set_state(true_slope=1.5, noise=0.5)` |

## What to try

1. Change **Random seed** in the sidebar and watch the signal change.
2. Open **Distribution**. The histogram uses the same seed and sample size.
3. Open **Regression** and change the slope. **Reset to defaults** resets the local sliders while leaving the shared settings alone.
