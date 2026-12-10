# PolicyGapper: A Multi-Prompt LLM-Based App Privacy Compliance Analysis

<a id="fig-architecture"></a>
![PolicyGapper Workflow](methodology.png)
<br>
*Figure 1: PolicyGapper Workflow*



This repository proposes a **novel methodology for automated privacy compliance analysis** of mobile applications based on **multi-prompt Large Language Model (LLM) cooperation**.  
The framework applies to  **Android**  application packages and operates **without requiring source code or additional information**.

The system is composed of **five cooperating modules**, orchestrated according to the workflow shown in [Figure 1](#fig-architecture).


Paper:
 <a href="https://arxiv.org/abs/2604.16128">PolicyGapper: Automated Detection of Inconsistencies Between Google Play Data Safety Sections and Privacy Policies Using LLMs</a>

```yml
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
---

## 🧩 Overview

The methodology automatically compares the **privacy declarations on public app stores** (e.g., Google Play “Data Safety” section) with the **actual data collection and sharing practices described in the app’s Privacy Policy**.  
By integrating multiple specialized LLM prompts and structured pre/post-processing pipelines, the approach aims to detect **omitted declarations** in the store metadata.

---

## Experimental datasets

| List | Apps | Purpose |
|---|---:|---|
| [`set_small.txt`](Dataset/set_small.txt) | 10 | Pilot for prompt and model selection |
| [`set_medium.txt`](Dataset/set_medium.txt) | 33 | Held-out manual validation, one app per category |
| [`set_large.txt`](Dataset/set_large.txt) | 330 | Separate large-scale analysis across the same 33 categories |

The revised lists are pairwise disjoint. They retain the 10 pilot apps and 25 of the original validation apps. Each package has a Data Safety JSON in `Dataset/DSS` and a privacy policy PDF in `Dataset/PPP`. The PDFs were created between October 2025 and January 2026.

The manifest records each package's split, category, developer, group, install band, policy URL, and PDF date. Categories and install bands reflect Google Play metadata checked in December 2026. Games are counted as one category. The archived SHAREit pair is included in Tools, with its previously reported install band. [Split manifest](Dataset/splits.tsv) · [SHAREit policy](https://www.ushareit.com/terms/?target=privacy) · [SHAREit install band](https://hongkai.org/papers/mobisys26_Fragile_Deliveries.pdf#page=12)

Groups use developer accounts and names, identified parent companies, normalized policy URLs, and text matches between archived PDFs. For near-duplicates, the check uses five-word sequences with Jaccard similarity of at least 0.76, or containment of at least 0.91 with at least 180 shared sequences. Each identified group appears in a single split.

The selection uses archived pairs with a reported install band of at least 50,000. It targets 10 apps per category in the large-scale list, prioritizes retaining original validation and large-scale entries, and ranks ties by a fixed hash of the package name. The large-scale list retains 255 original apps. Shopping has 6 apps, Comics and Libraries & Demo each have 8, Medical and Sports each have 9, and the other categories have 10 or 11.

The originally released lists are available at commit `76a2f37`. The revised splits require new annotations and runs before reporting updated metrics. [Original paper, §6.1](https://arxiv.org/html/2604.16128v1#S6.SS1)

---

## 📋 Requirements

- Docker
---

<div align="center">

## 📦 Package Attributes

<p>
    <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.11%2B-yellow.svg" alt="Python Version"></a>
    <img src="https://img.shields.io/badge/AI-Powered-blue.svg" alt="AI Powered">
</p>
<p>
    <img src="https://img.shields.io/badge/Linux-Supported-green.svg" alt="Linux Supported">
    <img src="https://img.shields.io/badge/macOS-Supported-green.svg" alt="macOS Supported">
    <img src="https://img.shields.io/badge/Windows-Supported-green.svg" alt="Windows Supported">
</p>

</div>

---


## 👨‍💻 How To Use

### Pre-Build

Insert your API KEY in 'docker-compose.yml'

```yml
services:
  dss-validator:
    build: .
    image: dss-validator:ubuntu25
    environment:
      - GEMINI_API_KEY=INSERT_YOUR_GEMINI_API_KEY_HERE
    volumes:
      - ./PolicyGapper/input:/app/PolicyGapper/input
      - ./AnalysisResults:/app/PolicyGapper/AnalysisResults
      - ./DSS:/app/DSS
      - ./PPP:/app/PPP
```
### Build

```bash
docker compose up --build 
```

## Pre-Run
Insert PACKAGE_NAME you want analyze

```bash
echo "PACKAGE_NAME_APP" > PolicyGapper/input/packages.txt
```


### Run

```bash
docker compose run --rm dss-validator bash -c "bash ./run.sh "

```
The results are in ```./AnalysisResults``` folder.

---

## ⚙️ Architecture

### 1. Scraper Module
Collects all publicly available information required for later analysis.

#### 1.1 Data Safety Extractor
- Extracts metadata from the **Google Play Store page** of an application using its package name.  
- Focuses on parsing the **Data Safety section**.  
- Outputs a structured **JSON** file containing all declared data types.  
- Implementation uses the open-source [`google-play-scraper`](https://github.com/facundoolano/google-play-scraper) library.

#### 1.2 Privacy Policy Extractor
- Uses the privacy policy URL extracted from Google Play.  
- Launches a headless browser with a custom `User-Agent`.  
- Waits 3 seconds for JavaScript content to load, removes cookie banners, and exports the rendered page as a **PDF** file.

---

### 2. LLM Pre-Processing Module
Processes the downloaded privacy policy to extract only relevant statements.

- Separates statements regarding **data collection** and **data sharing**.  
- Uses two dedicated prompts:  
  - `Sharing Statement Analysis Prompt`  
  - `Collection Statement Analysis Prompt`

**Rationale:**
1. Reduces input size and minimizes LLM hallucinations.  
2. Cleans and normalizes the extracted text from PDFs for better downstream analysis.

---

### 3. LLM Analyzer Module
Core analytical module that compares:
- The relevant privacy policy statements, and  
- The parsed Google Play Data Safety declarations.

**Goal:** Identify *omitted* or *inconsistent* disclosures regarding data collection and sharing.

#### Analysis structure
- Considers all **39 data types** and **14 categories** defined in the official Google Play documentation.  
- Uses **six specialized prompts** (three for collection, three for sharing):
  1. *User Data* (e.g., Personal Info, Contacts, Files)
  2. *Technical Data* (e.g., Device IDs, Performance Metrics)
  3. *Location Data*

**Output:**  
Six JSON files representing potential omissions — three for collection and three for sharing.

---

### 4. Merge Results Module
Aggregates the raw results from the analyzer into unified outputs.

- Produces a single JSON file for **collection** omissions.  
- Produces a single JSON file for **sharing** omissions.  
- Ensures that all candidate omissions are validated under consistent documentation constraints.

---

### 5. LLM Post-Processing Module
Performs final validation of the candidate omissions.

**Output format:**
```
{
    "omitted_declarations": [
        {
            "data_type": "Name",
            "policy_reference": "Exact excerpt from the privacy policy",
            "lang": "en"
        }
    ],
    "exclude_declaration": [
        {
            "data_type": "email",
            "policy_reference": "Exact excerpt from the privacy policy",
            "reason_of_removal": "Data collected outside the app",
            "justification": "The policy states this data is collected at ..... This does not need to be declared in the app's Data Safety section.",
            "lang": "en"
        }
    ],
}
```

#### Processing stages
1. **Semantic Coherence Check:**  
   Ensures that each `data_type` is logically supported by the quoted privacy policy excerpt.  
   Incoherent pairs are labeled as *false positives* (FPs) and removed.

2. **Documentation Constraint Check:**  
   Verifies compliance with official Google Play disclosure rules.  
   Excludes legitimate non-disclosure cases such as:
   - On-device processing or anonymized data.  
   - End-to-end encrypted data.  
   - WebView-specific collection.  
   - Transfers not considered “sharing” (e.g., service providers, legal obligations, user consent).

---

## 📦 Output Summary

| Stage | Output File | Description |
|--------|--------------|-------------|
| Scraper | `DSS/{pkgName}.json` | Google Play extracted info |
| Scraper | `PPP/{pkgName}.pdf` | Rendered Privacy Policy page |
| Pre-Processing | `AnalysisResults/PreAnalysisResultsCollection/{pkgName}.json` | Extracted collection statements |
| Pre-Processing | `AnalysisResults/PreAnalysisResultsShare/{pkgName}.json` | Extracted sharing statements |
| Analyzer | `AnalysisResults/AnalysisResultsCollection/{pkgName}_{CollectionDeviceData/CollectionPersonalInfo/CollectionUserGeneratedData}.json` | Category-based potential omissions |
| Analyzer | `AnalysisResults/AnalysisResultsShare/{pkgName}_{ShareDeviceData/SharePersonalInfo/ShareUserGeneratedData}.json` | Category-based potential omissions |
| Merge | `AnalysisResults/AnalysisResultsCollection/{pkgName}.json` | Merged candidate omissions (collection) |
| Merge | `AnalysisResults/AnalysisResultsShare/{pkgName}.json` | Merged candidate omissions (sharing) |
| Post-Processing | `AnalysisResults/AnalysisResultsShare/{pkgName}_COLLECTION_VALIDATED.json` | Confirmed omissions after validation |
| Post-Processing | `AnalysisResults/AnalysisResultsShare/{pkgName}_SHARE_VALIDATED.json` | Confirmed omissions after validation |

---

## 🧠 Key Advantages

- **No source code required:** works purely from public information.  
- **Language-agnostic:** supports multilingual privacy policies.  
- **Modular:** each module can operate independently or in orchestration.  
- **LLM-guided reasoning:** multiple prompts improve precision and reduce hallucination risk.  
- **Compliance-driven filtering:** adheres to Google Play’s official requirements.

---
