# Evaluation Results Table - Draft

Temporary draft for review. This file is not final documentation.

## Layout

- Column 1: the experiment name. It spans all rows of that experiment's block.
- Row 1: every evaluator that ran, side by side, each one spanning its three level columns.
- Row 2: the three levels of each evaluator (two labels + Errors), under that evaluator.
- Row 3: the counts for each level, in the same column order.
- Row 4: the bar chart, spanning all level columns.

## Table

<table>
  <tr>
    <th rowspan="4">Dummy Experiment</th>
    <th colspan="3">Correctness</th>
    <th colspan="3">Conciseness</th>
  </tr>
  <tr>
    <th>Correct</th>
    <th>Incorrect</th>
    <th>Errors</th>
    <th>Concise</th>
    <th>Verbose</th>
    <th>Errors</th>
  </tr>
  <tr>
    <td align="center">81</td>
    <td align="center">7</td>
    <td align="center">12</td>
    <td align="center">1</td>
    <td align="center">81</td>
    <td align="center">18</td>
  </tr>
  <tr>
    <td colspan="6" align="center">
      <img src="../evals/results/Information_Retrieval/Information_Retrieval/visualizations/Information_Retrieval_bar_chart.png" alt="Evaluation bar chart">
    </td>
  </tr>
</table>

## Notes

- `Dummy Experiment` is a placeholder and will become the real experiment name (e.g. `Information Retrieval`).
- Counts come from `evals/results/Information_Retrieval/Information_Retrieval/Information_Retrieval.json` (5 chunks, 100 samples total).
- The chart is the single aggregate image at
  `evals/results/Information_Retrieval/Information_Retrieval/visualizations/Information_Retrieval_bar_chart.png`, shown once per experiment and
  spanning every evaluator's level columns.

## Data source

| Evaluator   | Level 1    | Level 2     | Errors |
| ----------- | ---------- | ----------- | ------ |
| Correctness | Correct 81 | Incorrect 7 | 12     |
| Conciseness | Concise 1  | Verbose 81  | 18     |
