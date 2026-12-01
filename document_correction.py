"""Document correction analysis, modification engine, and export utilities."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from io import BytesIO
import json
import re
from typing import Any, Iterable

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.shared import Inches, Pt, RGBColor


@dataclass
class CorrectionIssue:
    issue_id: str
    original_text: str
    suggested_replacement: str
    category: str
    explanation: str
    source_document: str
    page_number: int | None = None
    supporting_evidence: str = ""
    correction_status: str = "Suggested correction"
    review_status: str = "Pending"  # "Pending", "Accepted", "Rejected", "Reverted", "Unresolved"
    source_kind: str = "paragraph"
    target_document_id: str = ""
    target_document_name: str = ""
    alternate_replacement: str = ""
    finding_id: str | None = None
    priority: str = "Medium"  # "High", "Medium", "Low"
    applied_at: str | None = None
    reverted_at: str | None = None
    user_notes: str = ""
    custom_replacement: str | None = None

    @property
    def effective_replacement(self) -> str:
        if self.custom_replacement is not None and self.custom_replacement.strip():
            return self.custom_replacement
        return self.suggested_replacement


@dataclass
class CorrectionAnalysis:
    issues: list[CorrectionIssue] = field(default_factory=list)
    source_document: str = ""
    limitations: list[str] = field(default_factory=list)
    applied_history: list[dict[str, Any]] = field(default_factory=list)


_COMMON_MISSPELLINGS = {
    "teh": "the",
    "recieve": "receive",
    "seperate": "separate",
    "occured": "occurred",
    "definate": "definite",
    "adress": "address",
    "enviroment": "environment",
    "publically": "publicly",
}


def _page_for_char(document, start_char: int) -> int | None:
    for page in getattr(document, "pages", []) or []:
        if getattr(page, "start_char", 0) <= start_char <= getattr(page, "start_char", 0) + len(page.text):
            return page.page_number
    return getattr(document, "pages", [{}])[0].page_number if getattr(document, "pages", []) else None


def analyze_document(document, *, other_documents: Iterable = ()) -> CorrectionAnalysis:
    """Find language, placeholder, and cross-document discrepancy issues without changing source."""
    source_name = getattr(document, "file_name", "Document")
    doc_id = getattr(document, "document_id", "")
    text = getattr(document, "extracted_text", "") or ""
    issues: list[CorrectionIssue] = []
    counter = 0

    def add(
        issue_id: str,
        original: str,
        replacement: str,
        category: str,
        explanation: str,
        page: int | None = None,
        evidence: str = "",
        correction_status: str = "Suggested correction",
        source_kind: str = "paragraph",
        priority: str = "Medium",
        alternate: str = "",
        finding_id: str | None = None,
    ) -> None:
        nonlocal counter
        counter += 1
        issues.append(
            CorrectionIssue(
                issue_id=issue_id or f"issue-{counter}",
                original_text=original,
                suggested_replacement=replacement,
                category=category,
                explanation=explanation,
                source_document=source_name,
                page_number=page,
                supporting_evidence=evidence,
                correction_status=correction_status,
                source_kind=source_kind,
                target_document_id=doc_id,
                target_document_name=source_name,
                priority=priority,
                alternate_replacement=alternate,
                finding_id=finding_id,
            )
        )

    sentences = re.split(r"(?<=[.!?])\s+", text)
    seen: dict[str, str] = {}
    for sentence in sentences:
        normalized = re.sub(r"\s+", " ", sentence.strip().casefold())
        if not normalized:
            continue
        if normalized in seen:
            add(
                f"repeat-{counter}",
                sentence.strip(),
                sentence.strip(),
                "Repeated sentence",
                "This sentence is repeated in the document.",
                priority="Low",
            )
        else:
            seen[normalized] = sentence

        if len(sentence.split()) > 45:
            add(
                f"unclear-{counter}",
                sentence.strip(),
                "",
                "Unclear wording",
                "This sentence is unusually long and may be difficult to understand.",
                priority="Low",
            )

        if re.search(r"\b(TBD|TBA|TODO|placeholder)\b", sentence, re.I):
            add(
                f"missing-{counter}",
                sentence.strip(),
                "",
                "Missing information",
                "The text contains an explicit placeholder that requires review.",
                correction_status="Unresolved",
                priority="High",
            )

    words = re.findall(r"[A-Za-z]+", text)
    for word in words:
        replacement = _COMMON_MISSPELLINGS.get(word.casefold())
        if replacement:
            add(
                f"spelling-{counter}",
                word,
                replacement,
                "Spelling mistake",
                f"'{word}' may be misspelled.",
                priority="Low",
            )

    for match in re.finditer(r"[^\n]*\b(?:deadline|due date|ends?|by)\b[^\n]*", text, re.I):
        candidate = match.group(0).strip()
        if candidate:
            add(
                f"deadline-{counter}",
                candidate,
                "",
                "Conflicting dates and deadlines",
                "The date or deadline should be checked against the authoritative document.",
                correction_status="Unresolved",
                priority="High",
            )

    for match in re.finditer(r"\b\d+\b", text):
        number = match.group(0)
        if len(number) > 12:
            add(
                f"numerical-{counter}",
                number,
                "",
                "Numerical inconsistency",
                "This unusually long number should be checked for transcription accuracy.",
                correction_status="Unresolved",
                priority="Medium",
            )

    for match in re.finditer(r"[^\n]*\bi\s+(is|are|was|were)\b[^\n]*", text, re.I):
        add(
            f"grammar-{counter}",
            match.group(0).strip(),
            "",
            "Grammar issue",
            "The subject and verb agreement should be reviewed.",
            priority="Low",
        )

    for match in re.finditer(r"\s{2,}", text):
        add(
            f"formatting-{counter}",
            match.group(0),
            " ",
            "Formatting inconsistency",
            "Extra whitespace should be normalized.",
            priority="Low",
        )

    # Cross-document discrepancy integration
    for other in other_documents:
        other_name = getattr(other, "file_name", "Another document")
        other_text = getattr(other, "extracted_text", "") or ""
        if other_text:
            dates_a = set(re.findall(r"\b\d{1,2}\s+[A-Za-z]+\s+\d{4}\b", text))
            dates_b = set(re.findall(r"\b\d{1,2}\s+[A-Za-z]+\s+\d{4}\b", other_text))
            for date in sorted(dates_a):
                if date not in dates_b and dates_b:
                    alternate_date = next(iter(dates_b))
                    add(
                        f"date-cross-{counter}",
                        date,
                        alternate_date,
                        "Conflicting dates and deadlines",
                        f"Date '{date}' differs from '{alternate_date}' in {other_name}.",
                        evidence=f"Found '{alternate_date}' in {other_name}.",
                        priority="High",
                        alternate=date,
                    )

    limitations = []
    if getattr(document, "file_format", "").lower() == "pdf":
        limitations.append(
            "PDF exports reconstruct the document layout with approved corrections and an audit trail."
        )
    return CorrectionAnalysis(issues=issues, source_document=source_name, limitations=limitations)


def create_corrections_from_findings(analysis_result, processed_documents: dict) -> list[CorrectionIssue]:
    """Convert cross-document contradiction findings into actionable, reviewable correction suggestions."""
    if not analysis_result or not getattr(analysis_result, "findings", None):
        return []

    issues: list[CorrectionIssue] = []
    seen_pairs = set()

    for finding in analysis_result.findings:
        if finding.classification not in {"Confirmed contradiction", "Likely contradiction", "Possible update"}:
            continue

        pair_key = (finding.claim_a_id, finding.claim_b_id, finding.classification)
        if pair_key in seen_pairs:
            continue
        seen_pairs.add(pair_key)

        category = finding.attribute_category or "factual"
        label = finding.attribute_label or "Factual statement"
        val_a = finding.attribute_value_a or finding.original_sentence_a
        val_b = finding.attribute_value_b or finding.original_sentence_b

        # Map category to user-friendly issue type & priority
        if category in {"event_date", "registration_deadline", "schedule_time"}:
            cat_name = "Date Inconsistencies"
            priority = "High"
        elif category == "venue":
            cat_name = "Venue and Location Conflicts"
            priority = "Medium"
        elif category in {"attendance_capacity", "prize_amount", "budget", "cost", "registration_fee"}:
            cat_name = "Numerical Inconsistencies"
            priority = "High"
        elif finding.classification == "Possible update":
            cat_name = "Changes Between Document Versions"
            priority = "Medium"
        else:
            cat_name = "Likely Contradictions"
            priority = "High"

        # Propose correction for Document A using Document B's evidence
        if finding.original_sentence_a and val_b:
            replacement_a = (
                finding.original_sentence_a.replace(val_a, val_b)
                if val_a and val_a in finding.original_sentence_a
                else finding.original_sentence_b
            )
            issues.append(
                CorrectionIssue(
                    issue_id=f"corr-{finding.finding_id}-A",
                    original_text=val_a if val_a and val_a in finding.original_sentence_a else finding.original_sentence_a,
                    suggested_replacement=val_b if val_a and val_a in finding.original_sentence_a else replacement_a,
                    category=cat_name,
                    explanation=f"Conflicts with {finding.document_b_name}: '{val_b}'. {finding.reason}",
                    source_document=finding.document_a_name,
                    page_number=finding.page_number_a,
                    supporting_evidence=f"{finding.document_b_name} (page {finding.page_number_b or 'N/A'}): \"{finding.original_sentence_b}\"",
                    correction_status="Action required",
                    review_status="Pending",
                    target_document_id=finding.document_id_a,
                    target_document_name=finding.document_a_name,
                    alternate_replacement=val_a,
                    finding_id=finding.finding_id,
                    priority=priority,
                )
            )

        # Propose correction for Document B using Document A's evidence
        if finding.original_sentence_b and val_a:
            replacement_b = (
                finding.original_sentence_b.replace(val_b, val_a)
                if val_b and val_b in finding.original_sentence_b
                else finding.original_sentence_a
            )
            issues.append(
                CorrectionIssue(
                    issue_id=f"corr-{finding.finding_id}-B",
                    original_text=val_b if val_b and val_b in finding.original_sentence_b else finding.original_sentence_b,
                    suggested_replacement=val_a if val_b and val_b in finding.original_sentence_b else replacement_b,
                    category=cat_name,
                    explanation=f"Conflicts with {finding.document_a_name}: '{val_a}'. {finding.reason}",
                    source_document=finding.document_b_name,
                    page_number=finding.page_number_b,
                    supporting_evidence=f"{finding.document_a_name} (page {finding.page_number_a or 'N/A'}): \"{finding.original_sentence_a}\"",
                    correction_status="Action required",
                    review_status="Pending",
                    target_document_id=finding.document_id_b,
                    target_document_name=finding.document_b_name,
                    alternate_replacement=val_b,
                    finding_id=finding.finding_id,
                    priority=priority,
                )
            )

    return issues


def apply_corrections_to_text(original_text: str, accepted_issues: list[CorrectionIssue]) -> str:
    """Apply accepted text modifications sequentially, ensuring original formatting is respected."""
    result = original_text
    for issue in accepted_issues:
        if issue.review_status != "Accepted":
            continue
        replacement = issue.effective_replacement
        if not replacement or not issue.original_text:
            continue
        if issue.original_text in result:
            result = result.replace(issue.original_text, replacement)
        else:
            # Fallback normalized space matching
            norm_orig = re.sub(r"\s+", " ", issue.original_text.strip())
            pattern = re.escape(norm_orig).replace(r"\ ", r"\s+")
            result = re.sub(pattern, replacement, result, count=1)
    return result


def generate_revised_docx(source_bytes: bytes, accepted_issues: list[CorrectionIssue]) -> bytes:
    """Create a new DOCX copy, replacing accepted text and adding an audit trail."""
    source = Document(BytesIO(source_bytes))
    replacements = {
        issue.original_text: issue.effective_replacement
        for issue in accepted_issues
        if issue.review_status == "Accepted" and issue.effective_replacement
    }

    def replace_in_paragraph(paragraph) -> None:
        for original, replacement in replacements.items():
            if original in paragraph.text:
                replaced = False
                for run in paragraph.runs:
                    if original in run.text:
                        run.text = run.text.replace(original, replacement)
                        run.font.highlight_color = WD_COLOR_INDEX.YELLOW
                        replaced = True
                if not replaced:
                    paragraph.text = paragraph.text.replace(original, replacement)

    for paragraph in source.paragraphs:
        replace_in_paragraph(paragraph)
    for table in source.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    replace_in_paragraph(paragraph)

    # Append formal ContradictIQ Correction History
    source.add_page_break()
    heading = source.add_heading("ContradictIQ — Correction History & Audit Trail", level=1)
    p = source.add_paragraph("The following modifications were reviewed, approved, and applied:")
    p.runs[0].font.italic = True

    table = source.add_table(rows=1, cols=6)
    table.style = "Table Grid"
    headers = ("Original Text", "Approved Replacement", "Category", "Priority", "Status", "Source Evidence")
    for index, title in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.text = title
        for run in cell.paragraphs[0].runs:
            run.font.bold = True

    for issue in accepted_issues:
        if issue.review_status != "Accepted":
            continue
        row = table.add_row().cells
        row[0].text = issue.original_text
        row[1].text = issue.effective_replacement
        row[2].text = issue.category
        row[3].text = issue.priority
        row[4].text = issue.correction_status
        row[5].text = f"{issue.source_document}" + (
            f", page {issue.page_number}" if issue.page_number is not None else ""
        )

    output = BytesIO()
    source.save(output)
    return output.getvalue()


def generate_revised_pdf(
    source_text: str,
    accepted_issues: list[CorrectionIssue],
    title: str = "Corrected Document",
) -> bytes:
    """Generate a clean, professional corrected PDF document using PyMuPDF."""
    import fitz

    corrected_text = apply_corrections_to_text(source_text, accepted_issues)
    doc = fitz.open()

    page_width = 595  # A4 width in pt
    page_height = 842  # A4 height in pt
    margin = 54  # 0.75 in
    content_width = page_width - (margin * 2)

    # Document Title & Content Pages
    lines = corrected_text.splitlines()
    paragraphs = []
    curr = []
    for line in lines:
        if not line.strip():
            if curr:
                paragraphs.append(" ".join(curr))
                curr = []
        else:
            curr.append(line.strip())
    if curr:
        paragraphs.append(" ".join(curr))

    page = doc.new_page(width=page_width, height=page_height)
    y_pos = margin

    # Header / Title banner
    page.insert_text(
        (margin, y_pos),
        f"ContradictIQ · Corrected Document: {title}",
        fontsize=14,
        fontname="helv",
        color=(0.1, 0.2, 0.45),
    )
    y_pos += 24
    page.draw_line((margin, y_pos), (page_width - margin, y_pos), color=(0.7, 0.75, 0.85), width=0.8)
    y_pos += 20

    line_height = 14
    for para in paragraphs:
        if not para.strip():
            continue
        rect = fitz.Rect(margin, y_pos, page_width - margin, page_height - margin)
        # Check if we need a new page
        if y_pos + line_height * 2 > page_height - margin:
            page = doc.new_page(width=page_width, height=page_height)
            y_pos = margin
            rect = fitz.Rect(margin, y_pos, page_width - margin, page_height - margin)

        rc = page.insert_textbox(rect, para, fontsize=10, fontname="helv", color=(0.15, 0.15, 0.2))
        # Estimate height used
        approx_lines = max(1, len(para) // 85 + 1)
        used_height = approx_lines * line_height + 8
        y_pos += used_height

    # Append Audit Trail Page
    audit_page = doc.new_page(width=page_width, height=page_height)
    y = margin
    audit_page.insert_text(
        (margin, y),
        "ContradictIQ — Correction Audit Trail",
        fontsize=16,
        fontname="helv",
        color=(0.1, 0.2, 0.45),
    )
    y += 20
    audit_page.insert_text(
        (margin, y),
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · Source: {title}",
        fontsize=9,
        fontname="helv",
        color=(0.4, 0.45, 0.55),
    )
    y += 18
    audit_page.draw_line((margin, y), (page_width - margin, y), color=(0.7, 0.75, 0.85), width=0.8)
    y += 20

    # Table Header
    headers = ["Category", "Original Text", "Approved Replacement", "Status"]
    col_widths = [110, 160, 160, 57]
    x = margin
    for col_w, hdr in zip(col_widths, headers):
        audit_page.insert_text((x, y), hdr, fontsize=9, fontname="helv", color=(0.2, 0.25, 0.35))
        x += col_w
    y += 14
    audit_page.draw_line((margin, y), (page_width - margin, y), color=(0.75, 0.75, 0.8), width=0.5)
    y += 10

    for issue in accepted_issues:
        if issue.review_status != "Accepted":
            continue
        if y + 25 > page_height - margin:
            audit_page = doc.new_page(width=page_width, height=page_height)
            y = margin

        x = margin
        orig_snippet = (issue.original_text[:35] + "...") if len(issue.original_text) > 35 else issue.original_text
        repl_snippet = (issue.effective_replacement[:35] + "...") if len(issue.effective_replacement) > 35 else issue.effective_replacement

        audit_page.insert_text((x, y), issue.category[:18], fontsize=8, fontname="helv", color=(0.3, 0.35, 0.45))
        x += col_widths[0]
        audit_page.insert_text((x, y), orig_snippet, fontsize=8, fontname="helv", color=(0.7, 0.2, 0.2))
        x += col_widths[1]
        audit_page.insert_text((x, y), repl_snippet, fontsize=8, fontname="helv", color=(0.1, 0.5, 0.2))
        x += col_widths[2]
        audit_page.insert_text((x, y), issue.review_status, fontsize=8, fontname="helv", color=(0.2, 0.6, 0.3))

        y += 16

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def generate_revised_txt(source_text: str, accepted_issues: list[CorrectionIssue]) -> bytes:
    """Generate a clean UTF-8 text document with corrections and audit summary."""
    corrected_text = apply_corrections_to_text(source_text, accepted_issues)
    audit_lines = [
        "",
        "=" * 60,
        "CONTRADICTIQ CORRECTION AUDIT TRAIL",
        "=" * 60,
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"Total Approved Corrections: {sum(1 for i in accepted_issues if i.review_status == 'Accepted')}",
        "",
    ]
    for issue in accepted_issues:
        if issue.review_status != "Accepted":
            continue
        audit_lines.extend([
            f"• [{issue.category}] (Priority: {issue.priority})",
            f"  Original:    {issue.original_text}",
            f"  Replacement: {issue.effective_replacement}",
            f"  Evidence:    {issue.supporting_evidence or issue.explanation}",
            "",
        ])

    full_output = corrected_text + "\n" + "\n".join(audit_lines)
    return full_output.encode("utf-8")


def correction_report_bytes(analysis: CorrectionAnalysis) -> bytes:
    """Generate structured JSON audit report."""
    report = {
        "source_document": analysis.source_document,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "issue_count": len(analysis.issues),
        "accepted_count": sum(1 for i in analysis.issues if i.review_status == "Accepted"),
        "rejected_count": sum(1 for i in analysis.issues if i.review_status == "Rejected"),
        "unresolved_count": sum(1 for i in analysis.issues if i.review_status in {"Pending", "Unresolved"}),
        "issues": [
            {
                "issue_id": issue.issue_id,
                "original_text": issue.original_text,
                "suggested_replacement": issue.suggested_replacement,
                "custom_replacement": issue.custom_replacement,
                "effective_replacement": issue.effective_replacement,
                "category": issue.category,
                "priority": issue.priority,
                "explanation": issue.explanation,
                "source_document": issue.source_document,
                "page_number": issue.page_number,
                "supporting_evidence": issue.supporting_evidence,
                "correction_status": issue.correction_status,
                "review_status": issue.review_status,
                "target_document_id": issue.target_document_id,
                "target_document_name": issue.target_document_name,
                "user_notes": issue.user_notes,
            }
            for issue in analysis.issues
        ],
        "applied_history": analysis.applied_history,
        "limitations": analysis.limitations,
    }
    return json.dumps(report, indent=2, ensure_ascii=False).encode("utf-8")


def generate_audit_markdown(analysis: CorrectionAnalysis) -> str:
    """Generate a clean Markdown audit report suitable for reading or downloading."""
    accepted = [i for i in analysis.issues if i.review_status == "Accepted"]
    rejected = [i for i in analysis.issues if i.review_status == "Rejected"]
    pending = [i for i in analysis.issues if i.review_status in {"Pending", "Unresolved"}]

    lines = [
        f"# ContradictIQ Correction & Audit Report",
        f"**Document:** {analysis.source_document}  ",
        f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}  ",
        f"**Summary:** {len(accepted)} Accepted · {len(rejected)} Rejected · {len(pending)} Pending / Unresolved  ",
        "",
        "---",
        "",
        "## 1. Approved & Applied Corrections",
    ]

    if not accepted:
        lines.append("*No corrections have been accepted yet.*")
    else:
        for idx, issue in enumerate(accepted, start=1):
            lines.extend([
                f"### {idx}. {issue.category} `[{issue.priority} Priority]`",
                f"- **Original Text:** `{issue.original_text}`",
                f"- **Approved Replacement:** **`{issue.effective_replacement}`**",
                f"- **Reason:** {issue.explanation}",
                f"- **Supporting Evidence:** {issue.supporting_evidence or 'User verified'}",
                f"- **Source Reference:** {issue.source_document}" + (f", Page {issue.page_number}" if issue.page_number else ""),
                "",
            ])

    if pending:
        lines.extend([
            "---",
            "## 2. Pending or Unresolved Items",
        ])
        for idx, issue in enumerate(pending, start=1):
            lines.extend([
                f"- **{issue.category}** ({issue.priority} Priority): `{issue.original_text}` — {issue.explanation}",
            ])
        lines.append("")

    return "\n".join(lines)
