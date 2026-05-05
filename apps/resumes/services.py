import re
import io
import json
from datetime import date
from docx import Document
import fitz
from groq import Groq
from django.conf import settings


def read_any_resume(file_path):
    ext = file_path.split(".")[-1].lower()
    if ext == "pdf":
        doc = fitz.open(file_path)
        return "\n".join(page.get_text() for page in doc)
    elif ext == "docx":
        doc = Document(file_path)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    else:
        with open(file_path, "rb") as f:
            return f.read().decode("utf-8", errors="ignore")


def extract_with_groq(text):
    client = Groq(api_key=settings.GROQ_API_KEY)
    prompt = f"""
    Extract the Resume in this exact JSON format. Return ONLY valid JSON.

    {{
      "name": "",
      "location": "",
      "email": "",
      "phone": "",
      "linkedin": "",
      "github": "",
      "stackoverflow": "",
      "summary": "",
      "skills": "",
      "experience": [
        {{
          "title": "",
          "company": "",
          "dates": "",
          "location": "",
          "bullets": [""]
        }}
      ],
      "education": [
        {{"degree": "", "school": "", "year": ""}}
      ]
    }}

    Resume text:
    {text[:16000]}
    """
    chat = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=3000,
    )
    m = re.search(r"\{.*\}", chat.choices[0].message.content, re.DOTALL)
    return json.loads(m.group())


SUMMARY_LABELS = [
    "Primary Roles", "Backend", "Frontend", "API", "Database",
    "Cloud/DevOps", "DevOps", "Leadership", "Industry",
]

_MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def _safe_text(value):
    if value is None:
        return ""
    return str(value).strip()


def _set_paragraph_text(paragraph, text):
    text = _safe_text(text)
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.text = text


def _clear_list_marker(paragraph):
    p_pr = paragraph._p.pPr
    if p_pr is not None and p_pr.numPr is not None:
        p_pr.remove(p_pr.numPr)


def _tighten_paragraph_spacing(paragraph):
    from docx.shared import Pt
    pf = paragraph.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.0


def _heading_index(doc, heading):
    heading_upper = heading.upper()
    for idx, para in enumerate(doc.paragraphs):
        if para.text.strip().upper().startswith(heading_upper):
            return idx
    return None


def _fill_range(doc, start_idx, end_idx, values):
    if start_idx is None or end_idx is None or start_idx >= end_idx:
        return
    slots = list(range(start_idx, end_idx))
    for i, para_idx in enumerate(slots):
        _set_paragraph_text(doc.paragraphs[para_idx], values[i] if i < len(values) else "")


def _parse_date_part(part, default_month):
    part = _safe_text(part).lower()
    if not part:
        return None
    if re.search(r"to\s*date|present|current", part):
        today = date.today()
        return today.year, today.month
    year_match = re.search(r"(?:19|20)\d{2}", part)
    if not year_match:
        return None
    year = int(year_match.group())
    month = default_month
    for key, value in _MONTH_MAP.items():
        if re.search(rf"\b{re.escape(key)}\b", part):
            month = value
            break
    return year, month


def _date_range_to_month_span(date_text):
    raw = _safe_text(date_text).replace("–", "-").replace("—", "-")
    if not raw:
        return None
    parts = [p.strip() for p in re.split(r"\s*-\s*", raw, maxsplit=1) if p.strip()]
    if not parts:
        return None
    if len(parts) == 1:
        start = _parse_date_part(parts[0], 1)
        if not start:
            return None
        return start, start
    start = _parse_date_part(parts[0], 1)
    end = _parse_date_part(parts[1], 12)
    if not start or not end:
        return None
    if end < start:
        start, end = end, start
    return start, end


def _calculate_experience_years(experience_data):
    if not isinstance(experience_data, list):
        return 0
    min_start_idx = None
    max_end_idx = None
    for exp in experience_data:
        span = _date_range_to_month_span(exp.get("dates", ""))
        if not span:
            continue
        (sy, sm), (ey, em) = span
        start_idx = sy * 12 + (sm - 1)
        end_idx = ey * 12 + (em - 1)
        if min_start_idx is None or start_idx < min_start_idx:
            min_start_idx = start_idx
        if max_end_idx is None or end_idx > max_end_idx:
            max_end_idx = end_idx
    if min_start_idx is None or max_end_idx is None:
        return 0
    total_months = (max_end_idx - min_start_idx) + 1
    return max(0, round(total_months / 12))


def _format_summary_lines(raw_summary):
    summary_map = {label: "" for label in SUMMARY_LABELS}
    raw_text = _safe_text(raw_summary)
    if raw_text:
        lines = [line.strip().lstrip("•").strip() for line in raw_text.splitlines() if line.strip()]
        for line in lines:
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = key.strip()
            value = value.strip()
            for label in SUMMARY_LABELS:
                if key.lower() == label.lower():
                    summary_map[label] = value
                    break
    return [f"{label}: {summary_map[label]}" for label in SUMMARY_LABELS]


def _format_education_line(edu):
    degree = _safe_text(edu.get("degree", ""))
    school = _safe_text(edu.get("school", ""))
    year = _safe_text(edu.get("year", ""))
    parts = [part for part in (degree, school, year) if part]
    return ", ".join(parts)


def _build_experience_lines(exp_data):
    lines = []
    if not isinstance(exp_data, list):
        return lines
    for job in exp_data:
        title = _safe_text(job.get("title", ""))
        dates = _safe_text(job.get("dates", ""))
        company = _safe_text(job.get("company", ""))
        bullets = job.get("bullets", []) if isinstance(job.get("bullets", []), list) else []
        bullets = [_safe_text(b) for b in bullets if _safe_text(b)]
        title_line = ""
        if title and dates:
            title_line = f"{title} [{dates}]"
        elif title:
            title_line = title
        elif dates:
            title_line = f"[{dates}]"
        if title_line:
            lines.append(title_line)
        lines.append(company)
        lines.extend(bullets)
    return lines


def _build_skill_matrix_lines(existing_lines, data):
    lines = list(existing_lines)
    if not lines:
        return lines
    total_years = _calculate_experience_years(data.get("experience", []))
    years_label = f"{total_years}+ years" if total_years > 0 else "0+ years"
    skills_raw = data.get("skills", "")
    if isinstance(skills_raw, list):
        skills = [_safe_text(s) for s in skills_raw if _safe_text(s)]
    elif isinstance(skills_raw, str):
        skills = [s.strip() for s in skills_raw.split(",") if s.strip()]
    else:
        skills = []

    summary_map = {label: "" for label in SUMMARY_LABELS}
    raw_text = _safe_text(data.get("summary", ""))
    if raw_text:
        for line in raw_text.splitlines():
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = key.strip()
            for label in SUMMARY_LABELS:
                if key.lower() == label.lower():
                    summary_map[label] = value.strip()
                    break

    primary_roles = _safe_text(summary_map.get("Primary Roles", ""))
    primary_roles_lower = primary_roles.lower()

    if not skills:
        for key in ("Backend", "Frontend", "API", "Database", "Cloud/DevOps", "DevOps", "Leadership", "Industry"):
            value = _safe_text(summary_map.get(key, ""))
            if value:
                skills.extend([s.strip() for s in value.split(",") if s.strip()])

    def _pick(keywords):
        out = []
        for s in skills:
            low = s.lower()
            if any(k in low for k in keywords) and s not in out:
                out.append(s)
        return out

    app_items = _pick(["product", "roadmap", "agile", "project", "business", "stakeholder", "leadership", "api", "software"])
    db_items = _pick(["data", "analytics", "kpi", "sql", "database", "etl", "report"])
    cloud_items = _pick(["cloud", "aws", "azure", "devops", "automation", "ci/cd", "docker", "kubernetes"])
    tool_items = _pick(["jira", "confluence", "figma", "sharepoint", "miro", "microsoft"])

    def _join(items, n=7):
        return ", ".join(items[:n])

    headers = [
        "Application/Software Development", "Database/SQL/Relational Database/NoSQL",
        "Cloud/AWS/DevOps", "Tools/IDE/Editors",
    ]
    header_positions = {}
    for i, line in enumerate(lines):
        if line.strip() in headers:
            header_positions[line.strip()] = i

    product_profile = any(
        key in primary_roles_lower
        for key in ("product manager", "program manager", "portfolio manager", "product ops")
    )
    first_header = "Application/Software Development"
    if product_profile and first_header in header_positions:
        result_header = "Product/Program/Portfolio Management"
        result_idx = header_positions[first_header]
        lines[result_idx] = result_header
        header_positions = {}
        for i, line in enumerate(lines):
            if line.strip() in (result_header, "Database/SQL/Relational Database/NoSQL", "Cloud/AWS/DevOps", "Tools/IDE/Editors"):
                header_positions[line.strip()] = i

    result = list(lines)

    def _replace_block(header, content_lines, position_map=None):
        pos = position_map or header_positions
        if header not in pos:
            return
        start = pos[header] + 1
        next_headers = [idx for h, idx in pos.items() if idx > pos[header]]
        end = min(next_headers) if next_headers else len(result)
        block_size = max(0, end - start)
        fill = content_lines[:block_size] + ([""] * max(0, block_size - len(content_lines)))
        for j, val in enumerate(fill):
            result[start + j] = val

    active_header = "Product/Program/Portfolio Management" if product_profile else "Application/Software Development"
    _replace_block(active_header, [
        f"{years_label} experience in product, program, and cross-functional delivery.",
        f"Primary roles: {primary_roles}" if primary_roles else "",
        f"Core capabilities: {_join(app_items)}" if app_items else "",
    ])
    _replace_block("Database/SQL/Relational Database/NoSQL", [
        f"{years_label} experience in data-driven decision support and reporting.",
        f"Data capabilities: {_join(db_items)}" if db_items else "",
    ])
    _replace_block("Cloud/AWS/DevOps", [
        f"{years_label} experience collaborating on cloud-enabled and operational improvements.",
        f"Cloud/Operations: {_join(cloud_items)}" if cloud_items else "",
    ])
    _replace_block("Tools/IDE/Editors", [
        f"Tools: {_join(tool_items)}" if tool_items else "",
    ])

    try:
        client = Groq(api_key=settings.GROQ_API_KEY)
        prompt = f"""
        Create a concise ATS resume skill matrix for this candidate.
        Return ONLY plain text in this exact structure:

        <Header 1>
        - <line>
        - <line>
        <Header 2>
        - <line>
        - <line>
        <Header 3>
        - <line>
        - <line>
        <Header 4>
        - <line>

        Requirements:
        - Make headers relevant to the profile.
        - Keep each line short and resume-ready.
        - Include this experience marker naturally where relevant: "{years_label}".
        - No markdown, no numbering, no explanations.

        Candidate roles: {primary_roles}
        Candidate skills: {", ".join(skills)}
        """
        chat = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=500,
        )
        raw = _safe_text(chat.choices[0].message.content)
        if raw:
            parsed_headers = []
            parsed_blocks = []
            current_block = []
            for ln in [x.strip() for x in raw.splitlines() if x.strip()]:
                is_bullet = ln.startswith("-")
                if not is_bullet:
                    if current_block:
                        parsed_blocks.append(current_block)
                        current_block = []
                    parsed_headers.append(ln.rstrip(":"))
                else:
                    current_block.append(ln.lstrip("- ").strip())
            if current_block:
                parsed_blocks.append(current_block)
            ordered_template_headers = sorted(header_positions.items(), key=lambda x: x[1])
            for idx, (tpl_header, _) in enumerate(ordered_template_headers[:4]):
                gen_header = parsed_headers[idx] if idx < len(parsed_headers) else tpl_header
                gen_lines = parsed_blocks[idx] if idx < len(parsed_blocks) else []
                hidx = header_positions[tpl_header]
                result[hidx] = gen_header
    except Exception:
        pass

    return [re.sub(r"\b\d+\+\s*years\b", years_label, line, flags=re.IGNORECASE) for line in result]


def _template_slot_map(doc):
    return {
        "summary_idx": _heading_index(doc, "SUMMARY"),
        "portfolio_idx": _heading_index(doc, "PORTFOLIO"),
        "auth_idx": _heading_index(doc, "WORK AUTHORIZATION"),
        "skill_idx": _heading_index(doc, "SKILL MATRIX"),
        "education_idx": _heading_index(doc, "EDUCATION"),
        "experience_idx": _heading_index(doc, "WORK EXPERIENCE"),
    }


def apply_ATS_template(template_bytes, data):
    from docx.shared import Pt
    doc = Document(io.BytesIO(template_bytes))
    slots = _template_slot_map(doc)
    summary_idx = slots["summary_idx"]
    portfolio_idx = slots["portfolio_idx"]
    auth_idx = slots["auth_idx"]
    skill_idx = slots["skill_idx"]
    education_idx = slots["education_idx"]
    experience_idx = slots["experience_idx"]

    _set_paragraph_text(doc.paragraphs[0], _safe_text(data.get("name", "")))
    contact_line = (
        f"{_safe_text(data.get('location', ''))} | "
        f"Email: {_safe_text(data.get('email', ''))} | "
        f"Phone {_safe_text(data.get('phone', ''))}"
    )
    _set_paragraph_text(doc.paragraphs[1], contact_line)

    summary_lines = _format_summary_lines(data.get("summary", ""))
    if summary_idx is not None and portfolio_idx is not None:
        _fill_range(doc, summary_idx + 1, portfolio_idx, summary_lines)

    linkedin = _safe_text(data.get("linkedin", ""))
    github = _safe_text(data.get("github", ""))
    stackoverflow = _safe_text(data.get("stackoverflow", ""))
    portfolio_lines = [
        f"LinkedIn: {linkedin}", f"GitHub: {github}", f"Stackoverflow: {stackoverflow}",
    ]
    if portfolio_idx is not None and auth_idx is not None:
        _fill_range(doc, portfolio_idx + 1, auth_idx, portfolio_lines)

    existing_skill_lines = []
    if skill_idx is not None and education_idx is not None:
        existing_skill_lines = [doc.paragraphs[i].text for i in range(skill_idx + 1, education_idx)]
    skill_lines = _build_skill_matrix_lines(existing_skill_lines, data)
    if skill_idx is not None and education_idx is not None:
        compact_skill_lines = [line for line in skill_lines if _safe_text(line)]
        _fill_range(doc, skill_idx + 1, education_idx, compact_skill_lines)
        for i in range(skill_idx + 1, education_idx):
            if _safe_text(doc.paragraphs[i].text):
                _tighten_paragraph_spacing(doc.paragraphs[i])
            else:
                _clear_list_marker(doc.paragraphs[i])

    education_lines = []
    for edu in data.get("education", []):
        line = _format_education_line(edu)
        if line:
            education_lines.append(line)
    if education_idx is not None and experience_idx is not None:
        _fill_range(doc, education_idx + 1, experience_idx, education_lines)
        for i in range(education_idx + 1, experience_idx):
            if _safe_text(doc.paragraphs[i].text):
                _tighten_paragraph_spacing(doc.paragraphs[i])
            else:
                _clear_list_marker(doc.paragraphs[i])

    if experience_idx is not None:
        if doc.paragraphs[experience_idx].runs:
            for run in doc.paragraphs[experience_idx].runs:
                run.bold = True
        exp_start = experience_idx + 1
        exp_end = len(doc.paragraphs)
        experience_lines = _build_experience_lines(data.get("experience", []))
        _fill_range(doc, exp_start, exp_end, experience_lines)
        for i in range(exp_start, exp_end):
            if _safe_text(doc.paragraphs[i].text):
                _tighten_paragraph_spacing(doc.paragraphs[i])
            else:
                _clear_list_marker(doc.paragraphs[i])

    for para in doc.paragraphs:
        if not _safe_text(para.text):
            _clear_list_marker(para)

    refreshed = _template_slot_map(doc)
    skill_idx2 = refreshed.get("skill_idx")
    education_idx2 = refreshed.get("education_idx")
    experience_idx2 = refreshed.get("experience_idx")
    if skill_idx2 is not None and education_idx2 is not None:
        i = skill_idx2 + 1
        while i < education_idx2 and i < len(doc.paragraphs):
            para = doc.paragraphs[i]
            if not _safe_text(para.text):
                para._element.getparent().remove(para._element)
                education_idx2 -= 1
                continue
            i += 1
    if education_idx2 is not None and experience_idx2 is not None:
        i = education_idx2 + 1
        while i < experience_idx2 and i < len(doc.paragraphs):
            para = doc.paragraphs[i]
            if not _safe_text(para.text):
                para._element.getparent().remove(para._element)
                experience_idx2 -= 1
                continue
            i += 1

    refreshed = _template_slot_map(doc)
    education_idx2 = refreshed.get("education_idx")
    if education_idx2 is not None and doc.paragraphs[education_idx2].runs:
        for run in doc.paragraphs[education_idx2].runs:
            run.bold = True

    while doc.paragraphs and not _safe_text(doc.paragraphs[-1].text):
        last = doc.paragraphs[-1]
        last._element.getparent().remove(last._element)

    out = io.BytesIO()
    doc.save(out)
    out.seek(0)
    return out.getvalue()
