# Appendix heatmaps

Extract the replication-data ZIP at the repository root to place `sharing.csv` and `collection.csv` in this directory. Each cell counts candidate omissions for a Google Play app category and a Data Safety category. The colour shows that count as a fraction of all candidates for that app category and activity. The Total column gives the denominator. The figures use the same colour scale.

With NumPy and Matplotlib installed, run the following command from the repository root:

```sh
python3 Results/Heatmaps/plot_heatmaps.py figures
```

The output is `figures/Figure4.pdf` for sharing and `figures/Figure5.pdf` for collection. To regenerate the matrices from the candidate records first, follow the [study data guide](../StudyAudit/README.md).
