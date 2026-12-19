# Appendix A prompts

PolicyGapper makes ten independent calls per app, five for collection and five for sharing. The three templates below are the text of Listings 3–5. The scripts fill the bracketed fields before each call.

## Listing 3 · Pre-processing

The two extraction calls each receive the privacy policy PDF. The four constraint blocks cover character preservation, the selected activity, extraction boundaries and verbatim copying.

```text
You are a Privacy Policy Text Extraction Specialist focused on
data-[collection/share] disclosures.
Extract and return ALL references to data [collection/share]
from the uploaded Privacy Policy Page PDF.
STEP 1: Encoding and Character Preservation
[CONSTRAINTS]
STEP 2: Data [Collection/Share] Definition
Extract ANY text Block mentioning:
[CONSTRAINTS]
STEP 3: Extraction Boundaries
[CONSTRAINTS]
STEP 4: Verbatim Extraction
[CONSTRAINTS]
STEP 5: Output Rules
Respond ONLY with extracted blocks in PDF sequence, verbatim:
[EXACT BLOCK]
If not found:
[BLANK]
NEVER add introductory text, explanations, analysis, or extra
content. Preserve original order and formatting exactly.
```

## Listing 4 · Analyzer

Each activity has one call for device data (10 types), one for personal information (17) and one for user-generated data (11). The analyzer receives the extracted passages and the Data Safety JSON as separate text parts. Each call uses its own group in place of the technical/performance example. Collection covers off-device transfers. Sharing covers transfers to third parties, including transfers on the same device.

```text
Act as a privacy auditor for Android apps, expert in Google
Play Data Safety.

INPUT:
SUMMARY_PRIVACY_POLICY_TXT: .txt file uploaded
DATA_SAFETY_STATEMENT (DSS) OF THE APP: .json file uploaded
SCOPE_OF_REVIEW: [DATA TO ANALYZE]

EXCLUSION CONSTRAINTS:
[DSS CONSTRAINTS]

TASK:
Analyze the SUMMARY_PRIVACY_POLICY_TXT to identify implicit or
explicit [collection/share] of SCOPE_OF_REVIEW data.
For each such data type identified, check if it is explicitly
declared as ["collected"/"share"] in the DSS.
Flag as undeclared any technical/performance data
[collected/shared] off-device but missing in DSS (outside
exclusions).

Important:
[CONSTRAINTS TO FOCUS]

RETURN ONLY valid JSON. NO extra text, comments or explanations.
Format:
[JSON RESULT FORMAT]
If none found, return exactly:
[JSON RESULT FORMAT]
```

## Listing 5 · Post-processing

Each activity has one review call. The on-device and end-to-end encryption check applies to collection. The sharing call checks third-party transfers and the service-provider exemption. The JSON format separates retained candidates from excluded candidates.

```text
You are a Google Play Data Safety compliance expert. Analyze the
following JSON of "omitted_declarations" from an Android app
privacy policy analysis:

STEP 1: Consistency Check
For each entry:
- Verify if "data_type" logically matches "policy_reference".
- Delete inconsistent entries.

STEP 2: Duplicates Removal
- Remove exact duplicate entries (same data_type +
  policy_reference).

STEP 3: Exemption Check
(Google Play Data Safety - [Collected/Shared] Data)
Delete entries meeting ANY exemption:
[CONSTRAINTS]

CRITICAL: Exempt ONLY if policy EXPLICITLY indicates
on-device-only OR proper E2EE. Generic "encrypted" or
"secure transmission" does NOT qualify.

STEP 4: Output Rules
- Respond ONLY with cleaned JSON:
[JSON FORMAT RESULT]
- NEVER add commentary, explanations, or extra text.
- Preserve original structure for remaining entries.
```

## Inspect the ten calls offline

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
