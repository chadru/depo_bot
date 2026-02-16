# Deposition Analysis Bot - Workflow Guide

This guide walks you through using the deposition analysis system step by step.

---

## Prerequisites

1. **Python 3.9+** installed
2. **Required Python packages:**
   ```bash
   pip install pdfplumber tiktoken
   ```
3. **Claude API access** (via Claude.ai, API, or Claude Code)

---

## Step 1: Prepare Your Input

### 1.1 Create Case Folder Structure

**IMPORTANT:** Each case gets its own folder to keep analyses separate.

Create the folder structure:
```
depo_bot/
└── cases/
    └── {plaintiff}_v_{defendant}/     # e.g., smith_v_jones
        ├── input/                      # Original deposition PDFs
        └── output/                     # All analysis reports
```

**Naming Convention:** `{plaintiff}_v_{defendant}` (lowercase, underscores)

Example:
```bash
mkdir -p cases/smith_v_jones/input
mkdir -p cases/smith_v_jones/output
```

### 1.2 Add the Deposition PDF

Place your deposition PDF file in the case's `input/` folder:
```
cases/smith_v_jones/
└── input/
    └── smith_deposition.pdf
```

### 1.3 Run the PDF Chunker

From the repository root, run:

```bash
python3 scripts/pdf_chunker.py cases/smith_v_jones/input/smith_deposition.pdf \
    --output-dir cases/smith_v_jones/output/chunks
```

**Options:**
- `--chunk-size 4000` - Adjust token count per chunk (default: 4000)
- `--output-dir` - Output location (use case folder)
- `--overlap 5` - Lines of overlap between chunks (default: 5)

**Output:** Numbered chunk files in case's `output/chunks/`:
```
cases/smith_v_jones/output/chunks/
├── smith_deposition_chunk_001.txt
├── smith_deposition_chunk_002.txt
├── smith_deposition_chunk_003.txt
└── ...
```

### 1.4 Fill Out Case Context

1. Copy `templates/case_context_template.md` to your case `output/` folder
2. Fill out all sections:
   - Case information
   - Your position (plaintiff/defense)
   - Key issues in dispute
   - Claims and defenses
   - Witness background
3. Save as `cases/smith_v_jones/output/case_context.md`

### 1.5 (Optional) Prepare Prior Documents

If you have documents to cross-reference:
1. Copy `templates/prior_docs_template.md` to your case `output/` folder
2. Add relevant excerpts from prior statements, documents, etc.
3. Save as `cases/smith_v_jones/output/prior_docs.md`

---

## Step 2: Run Analysis Agents

Run the following 5 agents **in parallel** (they don't depend on each other):

### Input for Each Agent

Provide each agent with:
1. The agent's system prompt (from `agents/` folder)
2. Your completed `cases/smith_v_jones/output/case_context.md`
3. All deposition chunks in `cases/smith_v_jones/output/chunks/`
4. (Optional) `cases/smith_v_jones/output/prior_docs.md`

### Agent Execution

**Option A: Using Claude.ai (Web Interface)**

1. Start a new conversation
2. Copy the agent prompt as the system message or first message
3. Paste your case context
4. Paste deposition chunks (may need multiple messages for large depositions)
5. Ask Claude to perform the analysis

**Option B: Using Claude API**

```python
import anthropic
import glob

client = anthropic.Anthropic()

# Load files
with open("agents/02_impeachment_specialist.md") as f:
    system_prompt = f.read()

CASE_OUTPUT_DIR = "cases/smith_v_jones/output"

with open(f"{CASE_OUTPUT_DIR}/case_context.md") as f:
    case_context = f.read()

# Load all chunks
chunks = []
for chunk_file in sorted(glob.glob(f"{CASE_OUTPUT_DIR}/chunks/*.txt")):
    with open(chunk_file) as f:
        chunks.append(f.read())

# Create message
message = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=8000,
    system=system_prompt,
    messages=[
        {
            "role": "user",
            "content": f"""
# Case Context
{case_context}

# Deposition Transcript
{"".join(chunks)}

Please perform your analysis and generate the report.
"""
        }
    ]
)

print(message.content[0].text)
```

**Option C: Using Claude Code**

```bash
# In Claude Code, you can reference the files directly
claude "Using the system prompt in agents/02_impeachment_specialist.md,
analyze the deposition in cases/smith_v_jones/output/chunks/ with the context in cases/smith_v_jones/output/case_context.md"
```

### Run These 5 Agents (Parallel)

| Agent | Input | Output File |
|-------|-------|-------------|
| Impeachment Specialist | chunks + context | `impeachment_report.md` |
| Fact Analyst | chunks + context | `fact_analysis.md` |
| Legal Researcher | chunks + context | `legal_analysis.md` |
| Credibility Analyst | chunks + context | `credibility_report.md` |
| Cross-Examination Strategist | chunks + context | `cross_exam_plan.md` |

Save each output to `cases/smith_v_jones/output/`.

---

## Step 3: Run Synthesis Agent

After all 5 parallel agents complete:

### Input for Senior Litigation Attorney

Provide:
1. The senior attorney system prompt (`agents/01_senior_litigation_attorney.md`)
2. Your `cases/smith_v_jones/output/case_context.md`
3. All 5 agent reports:
   - `cases/smith_v_jones/output/impeachment_report.md`
   - `cases/smith_v_jones/output/fact_analysis.md`
   - `cases/smith_v_jones/output/legal_analysis.md`
   - `cases/smith_v_jones/output/credibility_report.md`
   - `cases/smith_v_jones/output/cross_exam_plan.md`

### Example Prompt

```
Using the system prompt in agents/01_senior_litigation_attorney.md,
synthesize the following analysis reports and generate a strategic memo:

[Case Context]
{paste cases/smith_v_jones/output/case_context.md}

[Impeachment Report]
{paste cases/smith_v_jones/output/impeachment_report.md}

[Fact Analysis]
{paste cases/smith_v_jones/output/fact_analysis.md}

[Legal Analysis]
{paste cases/smith_v_jones/output/legal_analysis.md}

[Credibility Report]
{paste cases/smith_v_jones/output/credibility_report.md}

[Cross-Examination Plan]
{paste cases/smith_v_jones/output/cross_exam_plan.md}
```

### Output

Save the strategic memo as `cases/smith_v_jones/output/strategic_memo.md`

---

## Step 4: Generate Executive Summary (Word Document)

After the strategic memo is complete, generate a Word document summary:

```bash
python3 scripts/generate_summary_docx.py cases/smith_v_jones
```

**Requirements:**
```bash
pip install python-docx
```

**Output:** `cases/smith_v_jones/output/smith_v_jones_Executive_Summary.docx`

The Word document includes:
- Executive summary
- Priority attack vectors with impact ratings
- Key admissions table (quotes with citations)
- Case themes for trial
- Recommended motions in limine
- Links to detailed reports

---

## Step 5: Review Results

### Start with the Strategic Memo

The `cases/smith_v_jones/output/strategic_memo.md` provides:
- Executive summary of key findings
- Prioritized attack vectors
- Recommended hearing strategy
- Case themes for argument

### Drill Into Details

Reference individual reports for:
- **Specific citations:** All reports include page:line references
- **Question sequences:** See `cross_exam_plan.md`
- **Impeachment setups:** See `impeachment_report.md`
- **Timeline details:** See `fact_analysis.md`
- **Evidentiary issues:** See `legal_analysis.md`

---

## Output File Structure

After a complete analysis:

```
cases/
└── smith_v_jones/
    ├── input/
    │   └── smith_deposition.pdf         # Original PDF
    └── output/
        ├── chunks/                       # PDF chunks (from Step 1)
        │   ├── smith_deposition_chunk_001.txt
        │   └── ...
        ├── case_context.md               # Case metadata
        ├── impeachment_report.md         # From Impeachment Specialist
        ├── fact_analysis.md              # From Fact Analyst
        ├── legal_analysis.md             # From Legal Researcher
        ├── credibility_report.md         # From Credibility Analyst
        ├── cross_exam_plan.md            # From Cross-Exam Strategist
        ├── strategic_memo.md             # From Senior Attorney (synthesis)
        └── smith_v_jones_Executive_Summary.docx  # Word doc (final)
```

---

## Tips for Best Results

### Chunking
- Default 4000 tokens works well for most depositions
- For complex testimony, try smaller chunks (3000) for more detailed analysis
- The overlap ensures context isn't lost between chunks

### Case Context
- The more detail you provide, the better the analysis
- Always specify your side (plaintiff/defense)
- List specific issues you want addressed

### Prior Documents
- Include exact quotes whenever possible
- Note page/line numbers from prior depositions
- The impeachment specialist heavily relies on this

### Large Depositions
- For depositions over 100 pages, consider running agents on sections
- Then run a consolidation pass

### Iteration
- If an agent misses something, you can ask follow-up questions
- Point to specific page:line numbers for clarification

---

## Workflow Diagram

```
┌─────────────────┐
│  Deposition PDF │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Create Case Folder Structure   │
│  cases/{plaintiff}_v_{defendant}│
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────┐
│  PDF Chunker    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│ Depo Chunks     │ ◄───│ Case Context    │
└────────┬────────┘     └─────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────┐
│                    PARALLEL ANALYSIS                        │
│  ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐   │
│  │Impeachment│ │   Fact    │ │   Legal   │ │Credibility│   │
│  │ Specialist│ │  Analyst  │ │ Researcher│ │  Analyst  │   │
│  └─────┬─────┘ └─────┬─────┘ └─────┬─────┘ └─────┬─────┘   │
│        │             │             │             │          │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Cross-Exam Strategist                  │   │
│  └──────────────────────┬──────────────────────────────┘   │
└─────────────────────────┼───────────────────────────────────┘
                          │
                          ▼
              ┌─────────────────────┐
              │  All 5 Agent        │
              │  Reports            │
              └──────────┬──────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │  Senior Litigation  │
              │  Attorney           │
              └──────────┬──────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │  Strategic Memo     │
              │  (Markdown)         │
              └──────────┬──────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │  DOCX Generator     │
              │  generate_summary_  │
              │  docx.py            │
              └──────────┬──────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │  Executive Summary  │
              │  (Word Document)    │
              └─────────────────────┘
```

---

## Troubleshooting

### PDF Chunker Issues

**"pdfplumber not installed"**
```bash
pip install pdfplumber
```

**"tiktoken not installed"**
```bash
pip install tiktoken
```

**Poor text extraction**
- Some PDFs have complex formatting; try a different PDF tool
- Scanned depositions need OCR first

### Analysis Quality Issues

**Missing citations**
- Remind the agent to cite page:line for every point
- Check that chunks include the citation format `[Page:Line]`

**Generic analysis**
- Provide more specific case context
- Ask follow-up questions pointing to specific testimony

**Contradictory findings**
- This is expected; the Senior Attorney synthesizes conflicting analyses
- Review individual reports for full context
