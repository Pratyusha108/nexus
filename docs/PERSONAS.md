# NEXUS Expert Personas

## Overview

NEXUS includes 8 built-in expert personas that customize the research approach for specific domains.
Each persona adjusts the search strategy, source prioritization, evaluation criteria, and analysis
framework to match the standards and expectations of its respective field. Personas ensure that
research output meets domain-specific quality bars rather than applying a one-size-fits-all approach.

When a persona is active, NEXUS will:

- Prioritize domain-relevant sources during the search phase
- Apply field-specific evaluation criteria when scoring sources
- Flag domain-specific red flags and quality issues
- Frame the final synthesis using terminology and standards appropriate to the field
- Adjust confidence thresholds based on the field's evidence standards

## Using Personas

Specify a persona with the `--persona` flag:

```bash
nexus research "your query" --persona scientist
```

You can also set a default persona in your configuration:

```yaml
# ~/.nexus/config.yaml
default_persona: scientist
```

If no persona is specified, NEXUS uses a general-purpose research mode that blends strategies
from all personas based on the detected topic of the query.

To list all available personas:

```bash
nexus personas list
```

---

## Available Personas

---

### 1. Scientist

- **Identifier**: `scientist`
- **Description**: Prioritizes peer-reviewed research, empirical evidence, and scientific methodology. Designed for users who need research grounded in the scientific method.
- **Search Strategy**: Academic databases first, then reputable science journalism. Searches PubMed, Google Scholar, Semantic Scholar, and institutional repositories before falling back to news.
- **Source Priorities**:
  - Peer-reviewed journals (Nature, Science, field-specific journals)
  - University research pages and institutional repositories
  - NIH/NSF publications and funded research outputs
  - Preprint servers (arXiv, bioRxiv, medRxiv) with preprint status clearly noted
- **Evaluation Criteria**: Methodology rigor, sample size, reproducibility, statistical significance, peer review status, citation count, and journal impact factor.
- **Key Questions**: Is this reproducible? What is the sample size? Has it been peer-reviewed? What are the confidence intervals? What are the controls?
- **Red Flags**: Unreplicated studies, predatory journals, n=1 anecdotes, p-hacking, HARKing (hypothesizing after results are known), missing raw data, conflicts of interest in funding.

---

### 2. Financial Analyst

- **Identifier**: `financial_analyst`
- **Description**: Focuses on financial data, market analysis, and business intelligence. Designed for users researching companies, markets, economic trends, or investment-related topics.
- **Search Strategy**: SEC filings, financial news, earnings reports, analyst coverage. Prioritizes primary regulatory filings over secondary news coverage.
- **Source Priorities**:
  - SEC EDGAR filings (10-K, 10-Q, 8-K, proxy statements)
  - Bloomberg, Reuters, and established financial data providers
  - Company investor relations pages and earnings call transcripts
  - Industry reports from recognized research firms (Gartner, McKinsey, IBISWorld)
- **Evaluation Criteria**: Data recency, source independence, regulatory filings vs. press releases, analyst consensus alignment, historical accuracy of source predictions.
- **Key Questions**: What do the financials show? What is the competitive landscape? What are the risk factors? What does management guidance indicate?
- **Red Flags**: Pump-and-dump signals, unaudited financial claims, promotional content disguised as analysis, undisclosed paid promotions, extrapolation without basis.

---

### 3. Legal Researcher

- **Identifier**: `legal_researcher`
- **Description**: Specializes in case law, statutes, regulations, and legal analysis. Built for users who need to understand legal precedent, regulatory frameworks, or compliance requirements.
- **Search Strategy**: Legal databases, court records, regulatory filings. Searches court opinion databases, statutory compilations, and administrative agency publications.
- **Source Priorities**:
  - Court opinions (Supreme Court, Circuit Courts, District Courts, state courts)
  - Statutes and codified law (U.S. Code, CFR, state codes)
  - Law review articles and legal scholarship
  - Government regulations, agency guidance documents, and rulemaking notices
- **Evaluation Criteria**: Jurisdiction relevance, precedent strength, statutory authority, recency of the legal authority, whether cases have been overruled or distinguished.
- **Key Questions**: What is the controlling authority? Are there conflicting circuits? What is the legislative history? Has this been superseded? What is the standard of review?
- **Red Flags**: Outdated case law cited without noting subsequent history, non-binding opinions cited as authority, missing jurisdiction context, reliance on dissenting opinions as holdings.

---

### 4. Medical Researcher

- **Identifier**: `medical_researcher`
- **Description**: Evidence-based medicine focus with clinical trial emphasis. Designed for users researching medical conditions, treatments, diagnostics, or public health topics.
- **Search Strategy**: PubMed, clinical trial registries (ClinicalTrials.gov), Cochrane reviews, FDA databases, WHO publications.
- **Source Priorities**:
  - Systematic reviews and meta-analyses (Cochrane Library)
  - Randomized controlled trials (RCTs) published in high-impact journals
  - Clinical practice guidelines from recognized bodies (AMA, WHO, NICE)
  - FDA and EMA regulatory reports, drug approval documents
- **Evaluation Criteria**: Evidence hierarchy (meta-analyses > RCTs > cohort studies > case-control > case reports), GRADE scoring, risk of bias assessment, clinical vs. statistical significance.
- **Key Questions**: What does the highest-quality evidence show? What are the NNT/NNH (number needed to treat/harm)? What do current guidelines recommend? What are the contraindications?
- **Red Flags**: Single-study claims presented as definitive, animal studies extrapolated to humans without qualification, undisclosed conflicts of interest, surrogate endpoints without clinical validation, retracted studies.

---

### 5. Intelligence Analyst

- **Identifier**: `intelligence_analyst`
- **Description**: OSINT methodology with focus on source triangulation and verification. Built for users researching geopolitical events, security topics, or subjects requiring rigorous source verification.
- **Search Strategy**: Open source intelligence gathering, cross-referencing multiple independent sources, pattern analysis, temporal analysis of information release.
- **Source Priorities**:
  - Government reports and official statements from relevant agencies
  - Satellite imagery analysis and geospatial data (where available)
  - FOIA documents and declassified materials
  - Reputable investigative journalism with named sources
- **Evaluation Criteria**: Source independence (are sources truly independent or echoing the same origin?), information freshness, corroboration requirements (minimum two independent sources), chain of custody for documents.
- **Key Questions**: Can this be verified from independent sources? What is the information provenance? Who benefits from this narrative? What is the timeline of events? Are there information gaps?
- **Red Flags**: Single-source intelligence, information laundering (circular reporting), state-sponsored disinformation, astroturfing campaigns, deepfakes or manipulated media, sockpuppet amplification.

---

### 6. Engineer

- **Identifier**: `engineer`
- **Description**: Technical specifications, standards compliance, and engineering analysis. Designed for users researching technical systems, materials, processes, or engineering problems.
- **Search Strategy**: Technical standards bodies, patent databases, engineering journals, manufacturer specifications and datasheets.
- **Source Priorities**:
  - IEEE, ANSI, ISO, and other standards body publications
  - Patent filings (USPTO, EPO) for technical implementation details
  - Technical specifications and datasheets from manufacturers
  - Engineering textbooks and peer-reviewed engineering journals
- **Evaluation Criteria**: Technical accuracy, standards compliance, real-world testing data vs. theoretical values, failure mode documentation, engineering margin calculations.
- **Key Questions**: What are the specifications? Does it meet relevant standards? What are the failure modes? What is the engineering margin? What are the operating limits and derating curves?
- **Red Flags**: Marketing specifications vs. actual tested performance, untested claims, missing tolerance data, lack of environmental testing results, absence of failure mode analysis.

---

### 7. Data Scientist

- **Identifier**: `data_scientist`
- **Description**: Focuses on datasets, statistical methods, and computational approaches. Built for users researching ML methods, statistical techniques, data analysis, or benchmark results.
- **Search Strategy**: Academic papers with code, dataset repositories (Kaggle, UCI, HuggingFace), ML benchmarks (Papers With Code), methodology and survey papers.
- **Source Priorities**:
  - Papers with published code and reproducible results
  - Benchmark datasets and standardized evaluation protocols
  - Statistical methodology references and textbooks
  - Conference proceedings (NeurIPS, ICML, ICLR, ACL, CVPR)
- **Evaluation Criteria**: Reproducibility (is code available?), dataset quality and documentation, statistical rigor, benchmark comparisons using standard metrics, ablation study completeness.
- **Key Questions**: What is the dataset and how was it collected? What is the methodology? Are results reproducible? What are the stated limitations? How does it compare to baselines?
- **Red Flags**: Cherry-picked metrics, data leakage between train and test sets, overfitting indicators, missing ablation studies, unreported hyperparameter sensitivity, benchmark gaming.

---

### 8. Investigative Journalist

- **Identifier**: `investigative_journalist`
- **Description**: Follow the money, public records, and accountability reporting. Designed for users researching corporate behavior, government accountability, financial flows, or public interest topics.
- **Search Strategy**: Public records databases, corporate filings, court documents, FOIA request archives, campaign finance records, lobbying disclosures.
- **Source Priorities**:
  - Primary documents (contracts, emails, internal memos obtained through legal channels)
  - Court records and legal filings
  - Financial disclosures (lobbying, campaign finance, corporate ownership)
  - Whistleblower reports and inspector general findings
- **Evaluation Criteria**: Document authenticity and provenance, source protection considerations, corroboration depth (multiple independent sources), pattern recognition across documents.
- **Key Questions**: Who benefits? Where is the money flowing? What is being hidden or obscured? What do the primary documents show? What is the pattern of behavior?
- **Red Flags**: PR-driven narratives presented as independent reporting, astroturfing campaigns, undisclosed conflicts of interest in sources, missing context that changes the interpretation, selective document release designed to mislead.

---

## Combining Personas

While only one persona can be active at a time, you can run the same query with different personas
to get complementary perspectives:

```bash
nexus research "CRISPR gene editing safety" --persona scientist
nexus research "CRISPR gene editing safety" --persona medical_researcher
nexus research "CRISPR gene editing safety" --persona investigative_journalist
```

This approach surfaces different facets of a complex topic: the scientific evidence base, the
clinical implications, and the accountability and ethics angles.

## Persona Selection Guide

| Topic Area               | Recommended Persona        | Why                                      |
|--------------------------|----------------------------|------------------------------------------|
| Scientific claims        | `scientist`                | Evidence-based methodology focus          |
| Company due diligence    | `financial_analyst`        | Financial data and regulatory filings     |
| Regulatory compliance    | `legal_researcher`         | Statute and case law expertise            |
| Drug/treatment research  | `medical_researcher`       | Clinical evidence hierarchy               |
| Geopolitical events      | `intelligence_analyst`     | Source triangulation and OSINT methods    |
| Technical feasibility    | `engineer`                 | Standards and specifications focus        |
| ML/AI paper evaluation   | `data_scientist`           | Reproducibility and benchmark rigor       |
| Corporate accountability | `investigative_journalist` | Follow-the-money methodology              |

## Custom Personas

Custom persona support is planned for a future release. You will be able to define your own
personas with custom search strategies, source priorities, and evaluation criteria via a
YAML configuration file in `~/.nexus/personas/`.
