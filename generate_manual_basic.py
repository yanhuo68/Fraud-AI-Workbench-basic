from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def create_manual():
    doc = Document()

    # --- Header ---
    section = doc.sections[0]
    header = section.header
    header_para = header.paragraphs[0]
    header_para.text = "Sentinel Fraud Analytics AI Workbench - Product Manual"
    header_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    # --- Cover Page ---
    for _ in range(10):
        doc.add_paragraph()
    
    title = doc.add_heading("🛡️ SENTINEL FRAUD AI", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    subtitle = doc.add_paragraph("Fraud Analytics & AI-Driven Investigation Workbench")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph()
    version = doc.add_paragraph("Standard Edition | Version 1.0.2")
    version.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_page_break()

    # --- TOC ---
    doc.add_heading("Table of Contents", level=1)
    doc.add_paragraph("[Table of Contents - Automatically generated in Word]")
    doc.add_page_break()

    # --- Introduction ---
    doc.add_heading("1. Introduction", level=1)
    doc.add_paragraph(
        "Sentinel is a high-performance Streamlit application for fraud analytics, "
        "featuring SQL RAG, knowledge-base chat, multi-model ML, agent workflows, and PDF reporting. "
        "It provides a centralized platform for investigative professionals to detect and analyze complex fraud patterns."
    )

    # --- Feature Tabs ---
    tabs = [
        {
            "name": "📁 Upload Data",
            "intro": "The mandatory entry point for all investigations. Ingest custom or demo datasets to hydrate the workbench.",
            "workflow": "1. Upload custom CSV or select from demo files. 2. Verify dataset preview. 3. System markers will confirm data availability."
        },
        {
            "name": "📈 ML Dashboard",
            "intro": "Unified dashboard for automated fraud scoring and pattern detection.",
            "workflow": "1. Run Supervised (Random Forest) models. 2. Execute Unsupervised (Isolation Forest) models. 3. Prioritize 'Top Frauds' table."
        },
        {
            "name": "🔍 SQL RAG",
            "intro": "Natural Language to SQL interface for advanced transaction querying.",
            "workflow": "1. Ask questions in natural language. 2. Sentinel translates to SQL logic. 3. Refresh prompts to synchronize with custom schemas."
        },
        {
            "name": "💬 KB Chat",
            "intro": "Context-grounded knowledge base for policy and compliance inquiries.",
            "workflow": "1. Direct Q&A via RAG logic. 2. Inspect document sources. 3. Verify compliance with internal fraud rules."
        },
        {
            "name": "🤖 Agents Console",
            "intro": "Multi-agent orchestration for deep-dive investigations and chains-of-thought.",
            "workflow": "1. Select specialized investigative workflows. 2. Watch agents (Processor, Researcher, Compliance) collaborate. 3. Review final verdict."
        },
        {
            "name": "⚖️ Model Comparison",
            "intro": "Benchmarking warroom for side-by-side performance evaluation.",
            "workflow": "1. Compare metrics across multiple models. 2. View LLM-generated performance narratives. 3. Export detailed PDF benchmarks."
        },
        {
            "name": "📐 Workflow Visualizer",
            "intro": "Graphical logic auditor for agentic workflows.",
            "workflow": "1. Visualize agent connection maps. 2. Export Mermaid source code. 3. Audit execution paths."
        }
    ]

    for i, tab in enumerate(tabs, 2):
        doc.add_heading(f"{i}. Tab: {tab['name']}", level=1)
        
        doc.add_heading("Introduction", level=2)
        doc.add_paragraph(tab['intro'])
        
        doc.add_heading("Workflow", level=2)
        doc.add_paragraph(tab['workflow'])
        
        doc.add_heading("Screen", level=2)
        doc.add_paragraph("[Screen Image Placeholder]")
        doc.add_paragraph()

    # --- Footer ---
    footer = section.footer
    f_para = footer.paragraphs[0]
    add_page_number(f_para)

    # Save
    path = "SENTINEL_BASIC_MANUAL.docx"
    doc.save(path)
    print(f"Manual saved to {path}")

def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    page_run = paragraph.add_run()
    t1 = OxmlElement('w:t')
    t1.set(qn('xml:space'), 'preserve')
    t1.text = 'Page '
    page_run._r.append(t1)

    page_num_run = paragraph.add_run()
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')
    instrText = OxmlElement('w:instrText')
    instrText.set(qn('xml:space'), 'preserve')
    instrText.text = "PAGE"
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'end')
    page_num_run._r.append(fldChar1)
    page_num_run._r.append(instrText)
    page_num_run._r.append(fldChar2)

    of_run = paragraph.add_run()
    t2 = OxmlElement('w:t')
    t2.set(qn('xml:space'), 'preserve')
    t2.text = ' of '
    of_run._r.append(t2)

    num_pages_run = paragraph.add_run()
    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'begin')
    instrText2 = OxmlElement('w:instrText')
    instrText2.set(qn('xml:space'), 'preserve')
    instrText2.text = "NUMPAGES"
    fldChar4 = OxmlElement('w:fldChar')
    fldChar4.set(qn('w:fldCharType'), 'end')
    num_pages_run._r.append(fldChar3)
    num_pages_run._r.append(instrText2)
    num_pages_run._r.append(fldChar4)

if __name__ == "__main__":
    create_manual()
