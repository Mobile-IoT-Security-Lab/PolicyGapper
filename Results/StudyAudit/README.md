# Study data for replication

Extract `PolicyGapper-results-replication-data-1.1.0-pre.1.zip` at the repository root. The study CSVs are placed in this directory and the two heatmap matrices in `Results/Heatmaps/`. A package key identifies the same app across extracts.

| Extract | Source and counting rule |
|---|---|
| `sampling_slots.csv` | Each nonempty package cell in column E of `MultiPrompt_FinalPrompt_Results` starts a sampling entry. The app category comes from column C. There are ten entries in each of 33 categories and 328 distinct packages. |
| `candidate_rows.csv` | For each entry, select a sharing status in J or collection status in N equal to TP after trimming whitespace and ignoring case. One row can contribute once to each activity. The original codes and the omission labels in I/M are retained. The workbook uses a TP code for these large-scale records. The manuscript describes them as candidates requiring human review. |
| `validation_counts.csv` | `MultiPrompt_Statistical_Results` records outcomes for sharing in H/K/N and collection in S/V/Y for runs 1/2/3. Counts are by package, activity and run. The historical-list flag is derived from the originally released 33-package list. |
| `manual_subtotals.csv` | Per-package subtotals in D/F of the TOTALE rows in `PPP Manual Analysis`. One blank collection subtotal is retained. The numeric subtotals sum to 108 sharing and 247 collection omissions, matching J42:J44. |
| `pilot_counts.csv` | First-run outcome codes from the seven indicated pilot worksheets. The sharing column is H. The collection column is S for the PDF configurations and M for text configurations. Trim whitespace, uppercase codes, and include every case starting at row 3. |
| `pilot_resources.csv` | Table 2 timing and cost by model and input. The source columns identify measurements and original pilot estimates. |
| `pilot_timings.csv` | Individual execution times in seconds from the one-app pilot timing log. Compute the mean for each model and round to one decimal place. The Gemini text time and Gemini costs come from the estimates in `pilot_resources.csv`. |

## Tables

Run `python3 Results/StudyAudit/rebuild.py` from the repository root with NumPy installed. Tables 1 and 2 use the pilot outcome counts. Table 3 pools sharing and collection within each run. Table 4 uses the mean and sample standard deviation of the three run-level scores. Accuracy uses the set of logged cases in each run. Table 5 counts candidates with a specific data type across both activities. The separate manual subtotals provide the reference tally for comparison with TP + FN.

For the appendix figures, follow the [heatmap instructions](../Heatmaps/README.md).
