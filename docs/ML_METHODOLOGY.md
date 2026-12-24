# ML methodology

No model is trained or evaluated yet. Forecasting will use chronological splits and rolling-origin backtests on material/day demand, with a 13-week horizon.

Compare seasonal naive with ETS and intermittent-demand methods where appropriate. Report MAE, RMSE, WAPE and bias with explicit zero-demand handling. Introduce intervals only when evaluated. Keep latent supplier parameters restricted to offline evaluation.
