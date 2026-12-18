# PolicyGapper

PolicyGapper compares an Android app’s privacy policy with its Google Play Data Safety section. It flags collection and sharing practices that the policy describes but the store listing may omit. Each flag includes a policy excerpt for human review.

![PolicyGapper workflow from a Google Play package name to separate collection and sharing reports](methodology.png)

## How the pipeline works

1. **Retrieve the documents.** The scraper reads the app’s Data Safety declarations as JSON and saves the linked privacy policy as a PDF.
2. **Extract policy passages.** Two prompts ask Gemini to identify passages about data collection and data sharing separately.
3. **Compare the declarations.** For each activity, three prompts check device data, personal information and user-generated data against the store listing. The pipeline merges the findings for each activity.
4. **Review potential omissions.** A final prompt checks the supporting text and disclosure exceptions. It separates the candidates that need human review from those it excludes.

The [Appendix A prompt guide](PolicyGapper/prompts/README.md) shows how to print all ten prompts offline. The templates expand the paper’s abbreviated instructions. The original prompt strings are available in [the earlier pipeline](https://github.com/Mobile-IoT-Security-Lab/PolicyGapper/tree/9902fc32804605982ba7574e2859a876a765f327/PolicyGapper).

## Run the pipeline

Install Docker with Compose and export `GEMINI_API_KEY` in your shell. Create `PolicyGapper/input/packages.txt` with one Google Play package name per line. The [runner](PolicyGapper/run.sh) reads every `.txt` file in [the input directory](PolicyGapper/input).

Run these commands from the repository root.

```sh
docker compose build dss-validator
docker compose run --rm -e GEMINI_API_KEY dss-validator bash ./run.sh
```

The runner reads the policy URL from each package's own DSS file. If the URL is missing or a step exits with an error, the runner logs the package and continues with the next one. Use the completion messages to distinguish successful runs from files left by earlier attempts.

The PDF scraper hides only recognized, fixed cookie notices when printing. It makes no consent choices. Check the PDF if a banner remains visible or obscures policy text.

## Inspect a run

The scraper saves the store declarations in `DSS/` and the policy PDFs in `PPP/`. For each package, open the two final reports.

| Activity | Report |
| --- | --- |
| Collection | `AnalysisResults/AnalysisResultsCollection/<package>_COLLECTION_VALIDATED.json` |
| Sharing | `AnalysisResults/AnalysisResultsShare/<package>_SHARE_VALIDATED.json` |

Review the `policy_reference` for each entry in `omitted_declarations`. The `excluded_declarations` list records why the model set other candidates aside.

## Offline regression tests

Run `python3 -m unittest discover -s tests -v` from the repository root with Node.js, Bash and `bc` available. The tests use local fixtures for Google Play and Gemini. Install Playwright and its Chromium browser for the rendering tests, and `pypdfium2` for the optional PDF text check.
