# Deposition Analysis Bot

A multi-agent LLM system for exhaustive deposition analysis. Works for plaintiff or defense. Powered by Claude.

## What It Does

Drop a deposition PDF, tell it which side you're on, and get:

- **Strategic Memo** - Top attack vectors, case themes, hearing strategy
- **Impeachment Report** - Every contradiction with ready-to-use question sequences
- **Fact Analysis** - Timeline, entity map, gap analysis
- **Legal Analysis** - Evidentiary issues, motions in limine, case law application
- **Cross-Exam Plan** - Leading questions, "nowhere to go" traps, topics to avoid
- **Credibility Report** - Hedging patterns, memory gaps, bias indicators
- **Executive Summary (.docx)** - For your boss

## Quick Start

```bash
# Setup
cd depo_bot
python -m venv venv
source venv/Scripts/activate  # Windows
pip install -r requirements.txt

# Chunk a deposition
python scripts/pdf_chunker.py input/deposition.pdf

# Run analysis (via Claude Code or API)
# See workflow.md for detailed instructions
```

## Project Structure

```
depo_bot/
├── agents/                          # Agent system prompts
│   ├── 00_context_extractor.md      # Auto-extracts case info from depo
│   ├── 01_senior_litigation_attorney.md
│   ├── 02_impeachment_specialist.md
│   ├── 03_fact_analyst.md
│   ├── 04_legal_researcher.md
│   ├── 05_cross_examination_strategist.md
│   └── 06_credibility_analyst.md
├── templates/
│   ├── case_context_template.md     # Per-case input template
│   └── prior_docs_template.md       # Optional: prior statements/docs
├── scripts/
│   ├── pdf_chunker.py               # Split PDF into ~4000 token chunks
│   └── generate_summary_docx.py     # Generate Word summary
├── input/                           # Drop depositions here
├── output/                          # Analysis results
├── workflow.md                      # Step-by-step instructions
└── requirements.txt
```

## Agent Pipeline

```
                    ┌─────────────────┐
                    │  Deposition PDF │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │  PDF Chunker    │
                    └────────┬────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ▼                   ▼                   ▼
    ┌─────────┐        ┌─────────┐        ┌─────────┐
    │Impeach- │        │  Fact   │        │  Legal  │
    │  ment   │        │ Analyst │        │Researcher│
    └────┬────┘        └────┬────┘        └────┬────┘
         │                   │                   │
         │    ┌─────────┐    │    ┌─────────┐    │
         │    │Cross-Ex │    │    │Credib-  │    │
         │    │Strategist│   │    │ility    │    │
         │    └────┬────┘    │    └────┬────┘    │
         │         │         │         │         │
         └─────────┴─────────┴─────────┴─────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │ Senior Attorney │
                    │   (Synthesis)   │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │ Strategic Memo  │
                    │  + All Reports  │
                    └─────────────────┘
```

## Sample Output

Example output from a deposition analysis (anonymized):

**Attack Vector Found:**
> Expert appraised multiple comparable properties but applied adjustments to only one, with no documented methodology explaining the differential treatment.

**Key Admission Identified:**
> "I didn't measure that -- that difference." [51:8-9]
>
> *Witness unable to quantify the basis for their core opinion*

**Case Law Applied:**
> The system identifies applicable case law and maps witness testimony to legal standards, flagging where admissions undermine the opposing expert's methodology or conclusions.

## Requirements

- Python 3.8+
- pdfplumber
- tiktoken
- python-docx
- Claude API access (or Claude Code CLI)

## Usage Tips

1. **Be specific about your side** - The agents tailor analysis for plaintiff or defense
2. **Include prior statements** - The impeachment agent is much more powerful with documents to cross-reference
3. **Use the context extractor** - It auto-populates case info from the deposition
4. **Run agents in parallel** - The 5 specialist agents don't depend on each other
5. **Iterate** - Ask follow-up questions pointing to specific page:line citations

## Jurisdiction Support

The legal researcher agent applies jurisdiction-specific law. Currently includes detailed support for:
- Colorado eminent domain (special benefits doctrine)
- Federal Rules of Evidence

Add your jurisdiction's key cases to the case context for better analysis.

## License

MIT License. See [LICENSE](LICENSE) for details.

**Disclaimer:** This tool is not legal advice. Always verify analysis with qualified counsel.
