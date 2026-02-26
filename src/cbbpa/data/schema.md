# Modeling table schema (game-level)

**Unit of observation:** one completed game (D1)

## Core columns

| column | type | pre-game | notes |
|---|---|---|---|
| season | int | Y | e.g., 2024 |
| date | date | Y | game date |
| home_team | str | Y | GitHub internal label |
| away_team | str | Y | GitHub internal label |
| neutral_site | bool | Y | from source |
| home_score | int | N | outcome |
| away_score | int | N | outcome |
| home_win | 0/1 | N | target |
| margin | int | N | home_score-away_score |

## Pre-game team quality priors (Torvik-style)
These are treated as "available pre-game" for 2025-26 evaluation by using **prior season** efficiencies.

| column | type | pre-game |
|---|---|---|
| home_adj_oe_prior | float | Y |
| home_adj_de_prior | float | Y |
| home_tempo_prior | float | Y |
| away_adj_oe_prior | float | Y |
| away_adj_de_prior | float | Y |
| away_tempo_prior | float | Y |

## Leakage guardrails
- No feature computed using future games after `date`
- Train/test split is **time-based**
- Target `home_win` uses only `home_score` and `away_score` (post-game)
