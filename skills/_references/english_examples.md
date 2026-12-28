# English Writing Synthetic Examples (Bad vs Good)

All examples are synthetic and must NOT be copied verbatim into papers; they demonstrate rule application only.

## 1. Paper Title
- Bad: `A Comprehensive Study of Helmet Policy Optimization Using GA, LSTM and NSGA-II` (generic opening + acronym stack + >14 words without sharp insight).
- Good: `Where Helmet Laws Help: A Zonal Safety Model for Shared E-Bikes` (object + insight + model family, single colon).

## 2. Task section & recipe subsections (design_optimization vs prediction)
- Bad model template (fails `check_skeleton` as generic headings):
  ```latex
  \section{Model Development}
  \subsection{Task 1: Name}
  \subsubsection{Problem Decomposition and Data Provenance}
  \subsubsection{Model Selection and Formulation}
  \subsubsection{Solution, Verification, and Results}
  ```
- Good Task 1 (design_optimization recipe — matches `outline.tasks[0]`):
  ```latex
  \section{Task 1: A Zonal Safety–Mobility Model for Helmet Policy Design}
  \subsection{Problem Statement and Policy Variables}
  \subsection{Safety and Mobility Evaluation Criteria}
  \subsection{Zonal Constrained Optimization Model}
  \subsection{Feasibility and Cost Trade-offs}
  \subsection{Policy Scenario Results and Recommendation}
  ```
  (Recipe steps appear in order with concrete domain words.)
- Good Task 2 (prediction recipe — matches `outline.tasks[1]` in its own file):
  ```latex
  \section{Task 2: A Gradient-Boosted Risk Predictor for High-Injury Zones}
  \subsection{Prediction Target and Time-Split Protocol}
  \subsection{Model Structure and Logistic Baseline}
  \subsection{Out-of-Sample Error and Subgroup Analysis}
  ```

## 3. Summary opening & quantitative claims
- Bad: `With the rapid development of cities, shared e-bikes are popular. We build an optimization model and a prediction model, and get good results.`
- Good (synthetic): `Mandatory helmet rules cut head injuries but can deter short trips; we ask where the safety gain outweighs lost mobility. For Task 1, a zonal mixed-integer model lowers serious-injury risk by \textbf{11.4\%} while cutting trip demand by only 2.1\% relative to mandatory citywide fines.`

## 4. Evaluation with honest limitations
- Bad: `Our model is simple, fast and accurate. The main limitation is due to time constraints.`
- Good (synthetic): `On held-out boroughs, the coupled model reduces RMSE by 18.3\% over the linear baseline. It neglects weather-driven demand shocks: during storm alerts, predicted trips overestimate observed rides by roughly 9\%, which overstates policy reach. Conditioning demand on hourly weather covariates is a direct extension.`

## 5. Deliverable document (memo excerpt, zero formulas)
- Bad: `\section*{Memo / Letter to the Decision Maker}` with `$$ \min C = \sum c_i x_i $$` and no `\DocumentStart`.
- Good skeleton:
  ```latex
  \clearpage
  \DocumentStart{memo1}
  \section*{Memorandum: Phased Helmet Subsidy Rollout}
  \begin{flushleft}
  To: Office of Mobility Planning\\
  From: Team \#\TeamNumber\\
  Date: February 9, 2027\\
  Subject: Targeted helmet subsidies in high-risk corridors
  \end{flushleft}

  We recommend a targeted subsidy for high-risk corridors rather than a uniform citywide fine, because our model finds an 11.4\% injury reduction at half the trip suppression. Assign the fleet coordinator to track daily helmet adoption; expand the program if corridor compliance exceeds 65\% for two consecutive weeks, and suspend expansion where ridership drops by more than 8\%.
  \DocumentEnd{memo1}
  ```

## 6. English references (no GB/T tags)
- Bad: `Zhang S. Vehicle routing optimization[J]. Transport Research, 2023, 12(3): 10-22.`
- Good IEEE-like: `S. Zhang and L. Wang, "Vehicle routing under time-varying demand," \emph{Transportation Research Part B}, vol.~172, pp.~10--29, 2023.`
