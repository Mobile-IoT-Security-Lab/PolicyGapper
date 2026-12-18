# Appendix A prompts

The three templates below expand into ten independent calls in the paper’s selected configuration. The Python [renderer](__init__.py) supplies the activity, scope and examples. The analyzer and post-processor share the [collection](constraints/collection.txt) and [sharing](constraints/sharing.txt) rules.

| Appendix A stage | Template | Calls per app | Output |
| --- | --- | ---: | --- |
| Pre-processing | [preProccesing.txt](preProccesing.txt) | 2 | Verbatim PDF passages in document order, or an empty response |
| Analyzer | [mainAnalysis.txt](mainAnalysis.txt) | 6 | Candidate omissions with `data_type`, `policy_reference` and `lang` |
| Post-processing | [postProcessing.txt](postProcessing.txt) | 2 | Retained and excluded candidates with reasons and suggested corrections for retained candidates |

For each activity, the analyzer checks device data (10 types), personal information (17) and user-generated data (11). The scripts pass the extracted text and DSS JSON as separate text parts. The analyzer checks the specific `data` field in `collectedData` or `sharedData`.

The merge keeps the first copy of each identical three-field record. Post-processing checks semantic consistency, removes duplicates by the pair `(data_type, policy_reference)`, applies exemptions and returns both arrays. Different passages for one type remain distinct. A difference in `lang` alone does not create another candidate.

## Inspect the prompts offline

Run this from the repository root to print exactly what the scripts send before the app-specific inputs.

```sh
python3 -B - <<'PY'
from PolicyGapper.prompts import analysis_prompt, post_prompt, pre_prompt

for activity in ("Collection", "Share"):
    print(pre_prompt(activity))
    for group in ("DeviceData", "PersonalInfo", "UserGeneratedData"):
        print(analysis_prompt(activity, group))
    print(post_prompt(activity))
PY
```

## Relationship to the study

These executable templates expand the abbreviated listings in Appendix A using the original scripts and the paper’s definitions of collection and sharing. The technical/performance example applies to device data. On-device processing and end-to-end encryption are collection checks. A transfer to another app on the same device can still count as sharing.

The wording differs from the historical prompts. Archived predictions belong to their original runs. A new run can produce different candidates.
