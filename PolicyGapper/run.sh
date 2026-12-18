#!/usr/bin/env bash
set -euo pipefail
export GEMINI_API_KEY=${GEMINI_API_KEY:-"default-key"}
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

# Bash disables errexit inside a function used in an OR list. Propagate each
# error explicitly so later stages cannot consume stale files from an older run.
process_package() {
    local package=$1 activity group stem label
    local -a reports

    node ./google-play-scraper/ScraperDSS.js "$package" || return 1
    python3 ./Utils/ScraperPPP.py "$package" || return 1

    for activity in Collection Share; do
        python3 "./LLMPreAnalysisScripts/PreAnalysis$activity.py" "$package" || return 1
    done

    for activity in Collection Share; do
        reports=()
        for group in DeviceData PersonalInfo UserGeneratedData; do
            stem="${package}_${activity}${group}"
            python3 "./LLMAnalysisScripts/3Group/$activity/$activity$group.py" "$package" || return 1
            python3 "./Utils/adjustFiles$activity.py" "$stem" || return 1
            reports+=("$stem.json")
        done
        python3 "./Utils/mergeResults$activity.py" "${reports[@]}" || return 1
    done

    for activity in Collection Share; do
        python3 "./LLMPostAnalysisScipts/PostAnalysis$activity.py" "$package" || return 1
        label=$(printf '%s' "$activity" | tr '[:lower:]' '[:upper:]')
        python3 "./Utils/adjustFiles$activity.py" "${package}_${label}_VALIDATED" || return 1
    done
}

if [[ ! -d ./input ]]; then
    echo "Missing input directory" >&2
    exit 1
fi

for categoryFile in ./input/*.txt; do
    if [[ ! -f "$categoryFile" ]]; then
        echo "No .txt files found in input."
        break
    fi

    echo "Starting pipeline for $categoryFile"
    file_start=$(date +%s.%N)
    while IFS= read -r package || [[ -n "$package" ]]; do
        package=${package%$'\r'}
        [[ -n "$package" ]] || continue
        echo "Processing package: $package"
        process_package "$package" </dev/null || {
            echo "Pipeline failed for $package, skipping this package." >&2
            continue
        }
        echo "Pipeline completed for: $package"
    done < "$categoryFile"

    file_end=$(date +%s.%N)
    elapsed=$(echo "$file_end - $file_start" | bc -l)
    printf "Total time for file %s: %.2f seconds\n" "$categoryFile" "$elapsed"
done
