#!/usr/bin/env python3
"""
Generate Executive Summary DOCX from analysis reports.
Reads strategic memo and creates a clean Word document summary.

Usage:
    python generate_summary_docx.py <case_folder> [--output <filename>]

Example:
    python generate_summary_docx.py ../cases/smith_v_jones
"""

import os
import sys
import re
import argparse
from pathlib import Path

try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
except ImportError:
    print("Error: python-docx not installed. Run: pip install python-docx")
    sys.exit(1)


def read_markdown_file(filepath):
    """Read markdown file and return contents."""
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    return None


def extract_case_info(strategic_memo):
    """Extract case information from strategic memo."""
    info = {
        'case_name': 'Unknown Case',
        'case_number': '',
        'witness': 'Unknown Witness',
        'depo_date': '',
        'property': '',
        'client': '',
        'valuation': ''
    }

    # Extract case name
    match = re.search(r'\*\*RE:\*\*\s*([^(]+)', strategic_memo)
    if match:
        info['case_name'] = match.group(1).strip()

    # Extract case number
    match = re.search(r'\(Case No\.\s*([^)]+)\)', strategic_memo)
    if match:
        info['case_number'] = match.group(1).strip()

    # Extract witness
    match = re.search(r'\*\*WITNESS:\*\*\s*(.+?)(?:\n|$)', strategic_memo)
    if match:
        info['witness'] = match.group(1).strip()

    # Extract property
    match = re.search(r'\*\*PROPERTY:\*\*\s*(.+?)(?:\n|$)', strategic_memo)
    if match:
        info['property'] = match.group(1).strip()

    # Extract client
    match = re.search(r'\*\*WE REPRESENT:\*\*\s*(.+?)(?:\n|$)', strategic_memo)
    if match:
        info['client'] = match.group(1).strip()

    return info


def extract_executive_summary(strategic_memo):
    """Extract executive summary section."""
    match = re.search(r'## 1\. EXECUTIVE SUMMARY\s*\n(.*?)(?=\n## 2\.|\n---)',
                      strategic_memo, re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


def extract_attack_vectors(strategic_memo):
    """Extract priority attack vectors."""
    vectors = []

    # Find attack vector sections
    pattern = r'#### Attack Vector #(\d+):\s*(.+?)\n\*\*Impact:\*\*\s*(\w+).*?\n\*\*Theme:\*\*\s*"([^"]+)".*?\n\n\*\*The Problem:\*\*\s*(.+?)(?=\n\n\*\*Key Citations|\n---|\n####)'

    for match in re.finditer(pattern, strategic_memo, re.DOTALL):
        vectors.append({
            'number': match.group(1),
            'title': match.group(2).strip(),
            'impact': match.group(3).strip(),
            'theme': match.group(4).strip(),
            'problem': match.group(5).strip()
        })

    return vectors[:6]  # Top 6 attack vectors


def extract_key_admissions(strategic_memo):
    """Extract key admissions table."""
    admissions = []

    # Find admissions in the table
    pattern = r'\|\s*(\d+)\s*\|\s*"([^"]+)"\s*\|\s*([^\|]+)\s*\|'

    for match in re.finditer(pattern, strategic_memo):
        admissions.append({
            'quote': match.group(2).strip(),
            'citation': match.group(3).strip()
        })

    return admissions[:10]  # Top 10 admissions


def extract_themes(strategic_memo):
    """Extract case themes."""
    themes = []

    pattern = r'### Theme (\d+):\s*"([^"]+)"\s*\n\*\*Elevator Pitch:\*\*\s*(.+?)(?=\n\n\*\*Visual|\n---|\n###)'

    for match in re.finditer(pattern, strategic_memo, re.DOTALL):
        themes.append({
            'number': match.group(1),
            'name': match.group(2).strip(),
            'pitch': match.group(3).strip()
        })

    return themes


def extract_motions(strategic_memo):
    """Extract recommended motions."""
    motions = []

    pattern = r'\|\s*(\d+)\s*\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|\s*(\w+)\s*\|\s*(\w+[-\w]*)\s*\|'

    for match in re.finditer(pattern, strategic_memo):
        if 'Exclude' in match.group(2) or 'Shreck' in match.group(2):
            motions.append({
                'title': match.group(2).strip(),
                'basis': match.group(3).strip(),
                'priority': match.group(4).strip()
            })

    return motions[:5]


def generate_summary_docx(case_folder, output_file=None):
    """Generate executive summary DOCX from case analysis."""

    output_dir = os.path.join(case_folder, 'output')

    # Read strategic memo
    strategic_memo_path = os.path.join(output_dir, 'strategic_memo.md')
    strategic_memo = read_markdown_file(strategic_memo_path)

    if not strategic_memo:
        print(f"Error: Could not find strategic_memo.md in {output_dir}")
        return None

    # Extract information
    case_info = extract_case_info(strategic_memo)
    exec_summary = extract_executive_summary(strategic_memo)
    attack_vectors = extract_attack_vectors(strategic_memo)
    admissions = extract_key_admissions(strategic_memo)
    themes = extract_themes(strategic_memo)
    motions = extract_motions(strategic_memo)

    # Create document
    doc = Document()

    # Title
    title = doc.add_heading('Deposition Analysis Summary', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Subtitle with case info
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    run = subtitle.add_run(f'{case_info["witness"]}\n')
    run.bold = True
    run.font.size = Pt(14)

    if case_info.get('depo_date'):
        run = subtitle.add_run(f'{case_info["depo_date"]}\n\n')
    else:
        subtitle.add_run('\n')

    run = subtitle.add_run(f'{case_info["case_name"]}\n')
    run.bold = True

    if case_info.get('case_number'):
        run = subtitle.add_run(f'Case No. {case_info["case_number"]}\n')

    if case_info.get('client'):
        subtitle.add_run('\n')
        run = subtitle.add_run(f'Prepared for: {case_info["client"]}')
        run.italic = True

    doc.add_paragraph()

    # Executive Summary
    doc.add_heading('Executive Summary', level=1)

    # Clean and add executive summary
    exec_summary_clean = re.sub(r'\*\*([^*]+)\*\*', r'\1', exec_summary)
    exec_summary_clean = re.sub(r'\*([^*]+)\*', r'\1', exec_summary_clean)
    doc.add_paragraph(exec_summary_clean)

    # Priority Attack Vectors
    doc.add_heading('Priority Attack Vectors', level=1)

    for av in attack_vectors:
        h = doc.add_heading(f'{av["number"]}. {av["title"]}', level=2)

        p = doc.add_paragraph()
        run = p.add_run(f'Impact: {av["impact"]}')
        run.bold = True
        if av["impact"] in ['CRITICAL', 'HIGH']:
            run.font.color.rgb = RGBColor(192, 0, 0)

        p = doc.add_paragraph()
        run = p.add_run(f'Theme: "{av["theme"]}"')
        run.italic = True

        problem_clean = re.sub(r'\*\*([^*]+)\*\*', r'\1', av["problem"])
        problem_clean = re.sub(r'\[[\d:]+\]', '', problem_clean)  # Remove citations for summary
        doc.add_paragraph(problem_clean[:500] + '...' if len(problem_clean) > 500 else problem_clean)

    # Key Admissions
    doc.add_heading('Key Admissions for Trial', level=1)

    if admissions:
        table = doc.add_table(rows=1, cols=2)
        table.style = 'Table Grid'
        header_cells = table.rows[0].cells
        header_cells[0].text = 'Quote'
        header_cells[1].text = 'Citation'
        for cell in header_cells:
            cell.paragraphs[0].runs[0].bold = True

        for adm in admissions:
            row = table.add_row().cells
            row[0].text = f'"{adm["quote"]}"'
            row[1].text = adm["citation"]

    doc.add_paragraph()

    # Case Themes
    doc.add_heading('Case Themes for Trial', level=1)

    for theme in themes:
        p = doc.add_paragraph()
        run = p.add_run(f'Theme {theme["number"]}: "{theme["name"]}"\n')
        run.bold = True
        pitch_clean = re.sub(r'\*\*([^*]+)\*\*', r'\1', theme["pitch"])
        p.add_run(pitch_clean)

    # Recommended Motions
    doc.add_heading('Recommended Motions in Limine', level=1)

    for i, motion in enumerate(motions, 1):
        p = doc.add_paragraph()
        run = p.add_run(f'MIL #{i}: {motion["title"]}\n')
        run.bold = True
        p.add_run(f'Basis: {motion["basis"]}\n')
        p.add_run(f'Priority: {motion["priority"]}')

    # Footer
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("-" * 40 + "\n")
    run = p.add_run("Detailed reports available:\n")
    run.italic = True

    reports = [
        "strategic_memo.md",
        "impeachment_report.md",
        "fact_analysis.md",
        "legal_analysis.md",
        "cross_exam_plan.md",
        "credibility_report.md"
    ]
    for r in reports:
        run = p.add_run(f"• {r}\n")
        run.font.size = Pt(9)

    # Determine output filename
    if output_file is None:
        case_name = os.path.basename(case_folder)
        output_file = os.path.join(output_dir, f'{case_name}_Executive_Summary.docx')

    # Save document
    doc.save(output_file)
    print(f"Summary saved to: {output_file}")

    return output_file


def main():
    parser = argparse.ArgumentParser(description='Generate Executive Summary DOCX')
    parser.add_argument('case_folder', help='Path to case folder')
    parser.add_argument('--output', '-o', help='Output filename (optional)')

    args = parser.parse_args()

    if not os.path.isdir(args.case_folder):
        print(f"Error: {args.case_folder} is not a valid directory")
        sys.exit(1)

    generate_summary_docx(args.case_folder, args.output)


if __name__ == "__main__":
    main()
