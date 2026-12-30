# Black-Scholes Option Pricer

**Live Demo:** [Launch the interactive Black-Scholes Option Pricer](https://maliniepricer.streamlit.app)

## Project Overview

A Python-based financial modelling tool designed to price European options, analyse risk sensitivities and calculate implied volatility using the Black-Scholes model.

This personal project was developed to deepen my understanding of financial derivatives, quantitative finance and Python programming.

## Application Preview

![Black-Scholes Option Pricer](black_scholes_preview.png)

*Interactive option pricing, Greeks, implied volatility and sensitivity analysis.*

## Key Features

- European Call and Put option pricing
- Calculation of Greeks: Delta, Gamma, Vega, Theta and Rho
- Implied volatility estimation using the bisection method
- Put-Call parity verification
- Interactive graphical user interface using Tkinter
- Graphical sensitivity analysis of spot price, volatility, maturity and interest rates
- Numerical validation and input error handling

## Model Assumptions

- European-style options
- Non-dividend-paying underlying asset
- Constant volatility and risk-free interest rate
- Lognormal distribution of underlying asset prices
- Frictionless financial markets

## Technologies

- Python 3
- Tkinter
- Mathematical and numerical methods

## How to Run

Launch the graphical interface:

```bash
python3 black_scholes_final.py
```

Run the numerical tests:

```bash
python3 black_scholes_final.py --test
```

## Project Limitations

This educational tool relies on the theoretical assumptions of the Black-Scholes model and does not incorporate live market data, dividends or American-style exercise features.

## Author

Malinie Le Malécot
