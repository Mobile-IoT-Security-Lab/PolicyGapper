# PolicyGapper

PolicyGapper compares an Android app’s privacy policy with its Google Play Data Safety section. Given a package name, it produces separate reports for collection and sharing. Each candidate omission links to a passage in the policy for human review.

![The four stages of PolicyGapper, from a Google Play package name to separate collection and sharing reports](methodology.png)

*Figure 3 from the paper. The analyzer merges candidate declarations for each activity before post-processing.*

## Workflow

1. **Scraping.** Retrieve the Data Safety declarations as JSON and render the linked privacy policy as a PDF.
2. **Preprocessing.** Extract the policy passages that describe collection and sharing using a dedicated prompt for each activity.
3. **Analysis.** Compare those passages with the Data Safety declarations. Three prompt groups per activity cover the Google Play data types. The analyzer merges the group outputs into one report per activity.
4. **Post-processing.** Check the supporting passages, remove duplicates and apply the disclosure exceptions. The reports record which candidates the model retained or excluded.

## Run the pipeline

Install Docker with Compose. Put one Google Play package name per line in [packages.txt](PolicyGapper/input/packages.txt) and set `GEMINI_API_KEY` in your shell. From the repository root, run:

```sh
docker compose build dss-validator
docker compose run --rm -e GEMINI_API_KEY dss-validator bash ./run.sh
```

The scraper writes to `DSS/` and `PPP/`. The final reports are written to:

- `AnalysisResults/AnalysisResultsCollection/<package>_COLLECTION_VALIDATED.json`
- `AnalysisResults/AnalysisResultsShare/<package>_SHARE_VALIDATED.json`

## Study data and results

The repository contains the pipeline, prompts, study inputs and replication scripts. The [Zenodo results record](https://doi.org/10.5281/zenodo.19628492) lists published versions. The [original deposit](https://doi.org/10.5281/zenodo.19628493) contains the historical pipeline outputs.

The preliminary release prepared for upload has two archives:

| Archive | Contents |
| --- | --- |
| `PolicyGapper-results-1.1.0-pre.1.zip` | Per-app pipeline outputs and the final candidate records used for the paper. |
| `PolicyGapper-results-replication-data-1.1.0-pre.1.zip` | Deidentified study extracts, pilot resource data, and the collection and sharing matrices for Tables 1–5 and Figures 4–5. |

To reproduce the paper from the replication-data ZIP, extract it at the repository root so its CSVs sit alongside the scripts. With NumPy and Matplotlib installed, run:

```sh
python3 Results/StudyAudit/rebuild.py
python3 Results/Heatmaps/plot_heatmaps.py figures
```

The first command reports the study counts, scores and bootstrap intervals and rebuilds both matrices. The second writes `figures/Figure4.pdf` (sharing) and `figures/Figure5.pdf` (collection). The pilot timing and cost entries for Table 2 are documented in the [study data guide](Results/StudyAudit/README.md).

### App lists

| Revised list | Packages | Purpose |
| --- | ---: | --- |
| [Small](Dataset/set_small.txt) | 10 | Pilot for prompt and model selection |
| [Medium](Dataset/set_medium.txt) | 56 | Revised validation sample |
| [Large](Dataset/set_large.txt) | 330 | Large-scale sample across 33 Google Play categories |

These lists are pairwise disjoint. The historical study used 330 category entries representing 328 distinct apps. The study used the same 56 validation apps in three runs. For each run, the archived worksheet records scores for 25 apps from the validation list and 10 from the separate pilot list. The [historical lists](https://github.com/Mobile-IoT-Security-Lab/PolicyGapper/tree/76a2f37/Dataset), [Data Safety JSONs](Dataset/DSS) and [policy PDFs](Dataset/PPP) are available for comparison.

## Licenses

The public code, replication scripts and study records created by the authors are covered by the [MIT License](LICENSE). Pipeline outputs reused from the original Zenodo deposit retain the [Apache License 2.0](LICENSES/Apache-2.0.txt), including archived evidence quoted in the final candidate records. Rights in quoted privacy policies remain with their respective holders.

## Cite the paper

[PolicyGapper: Automated Detection of Inconsistencies Between Google Play Data Safety Sections and Privacy Policies Using LLMs](https://arxiv.org/abs/2604.16128)

```bibtex
@misc{ferrari2026policygapperautomateddetectioninconsistencies,
      title={PolicyGapper: Automated Detection of Inconsistencies Between Google Play Data Safety Sections and Privacy Policies Using LLMs},
      author={Luca Ferrari and Billel Habbati and Meriem Guerar and Mariano Ceccato and Luca Verderame},
      year={2026},
      eprint={2604.16128},
      archivePrefix={arXiv},
      primaryClass={cs.CR},
      url={https://arxiv.org/abs/2604.16128},
}
```
