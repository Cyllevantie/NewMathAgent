# English Writing Synthetic Examples (Bad vs O-Award Deductive BLUF)

All examples are synthetic and illustrate rule application only — never copy verbatim.

## 1. Paper Title
- **Bad (CUMCM-translated / acronym soup):** `A Comprehensive Study of Shared E-Bike Safety Optimization Using GA, LSTM and NSGA-II`
- **Good (O-Award tension + named framework):** `Balancing Helmets and Ridership: A Zonal Risk–Mobility Framework for Shared E-Bikes`

## 2. Thematic `model_chapters` vs Fragmented `Task 1..8`
- **Bad (generic boilerplate & fragmented micro-sections — fails `check_skeleton` and overflows TOC):**
  ```latex
  \section{Model Development}
  \subsection{Task 1: Name}
  \subsubsection{Problem Decomposition and Data Provenance}
  \subsubsection{Model Selection and Formulation}
  \subsubsection{Solution, Verification, and Results}
  ```
- **Good (2–4 thematic chapters matching `outline.model_chapters`, covering 100% of prompt tasks):**
  ```latex
  % Chapter 1 (covers_tasks: ["Q1", "Q2"])
  \section{Model I: Zonal Injury-Risk and Ridership Elasticity Framework}
  \subsection{Empirical Motivation and Corridors Data}
  \subsection{Coupled Risk–Demand Formulation}
  \subsection{Historical Ground-Truth Validation and Key Risk Corridors}

  % Chapter 2 (covers_tasks: ["Q3", "Q4"])
  \section{Model II: Targeted Subsidy vs. Mandate Policy Optimizer}
  \subsection{Equity-Constrained Allocation Objective}
  \subsection{Scenario Trade-Offs and Prioritized Rollout}
  ```

## 3. Summary Opening (BLUF Hook + Named Framework vs `"For Task 1..."` Laundry List)
- **Bad (CUMCM laundry list + cliché):** `With the rapid development of cities, shared e-bikes are popular. For Task 1, we use a regression model and get good accuracy. For Task 2, we build an optimization model and reduce cost.`
- **Good (Deductive BLUF):** `Citywide helmet mandates cut head injuries but deter short commuter trips, raising a sharp policy trade-off: where does safety gain outweigh lost mobility? We introduce the \textbf{Zonal Risk--Mobility (ZRM) Framework}, uniting empirical crash-elasticity inference with equity-constrained subsidy optimization. Our model reveals that targeting just the \textbf{top 18\% highest-risk corridors} captures \textbf{74.2\%} of preventable head injuries while limiting ridership loss to \textbf{2.1\%} (less than one-fourth the drop under blanket fines).`

## 4. Intuition Before Math & Ground-Truth Cross-Check
- **Bad (formula dump):** `We define the objective function as $\min C = \sum c_i x_i$, where $C$ is cost, $c_i$ is unit cost, $x_i$ is quantity. The result is 13,993.`
- **Good (intuition → equation → plain meaning → ground-truth scale):** `Intuitively, crowding damage rises slowly until transit sidewalks saturate, after which congestion escalates nonlinearly. Capturing this saturation knee yields \cref{eq:crowd}, where the quadratic penalty activates strictly above daily capacity $K$. Solving under summer inflows yields an optimal cap of \textbf{13,993 visitors/day}—closely matching the municipality's empirical infrastructure bottleneck and equivalent to roughly \textbf{five large cruise ships}.`

## 5. Practitioner Limitation Triad (No Apologies)
- **Bad:** `Our model is accurate and robust. Due to time constraints, we did not consider weather.`
- **Good:** `\textbf{Weather shocks:} Our demand curve assumes nominal fair-weather commuting. \textit{When it matters:} During severe storms, predicted ridership overestimates observed trips by roughly 9\%, overstating short-term subsidy uptake. \textit{Mitigation:} Indexing monthly payouts to precipitation-adjusted baseline volume bounds budget drift.`

## 6. Visual Executive Memo (Zero Formulas)
- **Bad:** `\section*{Memo / Letter to the Decision Maker}` containing `$$ \min C = \sum c_i x_i $$` and missing `\DocumentStart`.
- **Good:**
  ```latex
  \clearpage
  \DocumentStart{memo1}
  \section*{Memorandum: Targeted Corridor Helmet Subsidy Rollout}
  \addcontentsline{toc}{section}{Memorandum: Targeted Corridor Helmet Subsidy Rollout}
  \begin{memoframe}{Office of Mobility Planning}{Team \#\TeamNumber}{February 9, 2027}{Cut Serious E-Bike Injuries by 11\% Without Suppressing Commuter Ridership}
  \textbf{Bottom Line.} We recommend funding targeted helmet subsidies across the city's 14 highest-risk corridors rather than enacting a blanket fine. Our analysis shows this focused rollout delivers three-quarters of the safety gain of a citywide mandate while preserving nearly 98\% of daily commuter trips.

  Assign the Mobility Coordinator to track biweekly helmet compliance; expand subsidies to Tier-2 corridors once adoption exceeds 65\% for four consecutive weeks, and pause expansion if corridor ridership falls by more than 8\%.

  \noindent Sincerely, Team \#\TeamNumber
  \end{memoframe}
  \DocumentEnd{memo1}
  ```

## 7. Strict English References (No Chinese GB/T `[J]`/`[M]`)
- **Bad (hard FAIL `WRITE-E12`):** `Zhang S. Vehicle routing optimization[J]. Transport Research, 2023, 12(3): 10-22.`
- **Good (IEEE-style):** `S. Zhang and L. Wang, "Vehicle routing under time-varying demand," \emph{Transportation Research Part B}, vol.~172, pp.~10--29, 2023.`
