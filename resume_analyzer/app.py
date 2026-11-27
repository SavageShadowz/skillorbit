import os, re, sqlite3
from flask import Flask, render_template, request, redirect, flash
import pdfplumber
import docx

app = Flask(__name__)
app.secret_key = "change-this-secret"
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ---------- Role keywords (Module 3) ----------
ROLE_KEYWORDS = {
    "Data Analyst": ["sql", "python", "excel", "power bi", "tableau", "pandas", "statistics", "visualization"],
    "Web Developer": ["html", "css", "javascript", "react", "flask", "git", "bootstrap", "api"],
    "AI Engineer": ["python", "machine learning", "tensorflow", "pytorch", "nlp", "scikit-learn", "numpy", "deep learning"],
    "Cloud Engineer": ["aws", "azure", "docker", "kubernetes", "linux", "terraform", "networking", "ci/cd"],
    "Cybersecurity Analyst": ["network security", "firewall", "penetration testing", "siem", "encryption", "linux", "incident response", "vulnerability"],
    "Software Engineer": ["java", "python", "data structures", "algorithms", "git", "oop", "sql", "testing"],
    "Civil Engineer": ["autocad", "staad pro", "structural analysis", "surveying", "estimation", "construction", "concrete", "site management"],
    "Mechanical Engineer": ["solidworks", "autocad", "cad", "thermodynamics", "manufacturing", "ansys", "design", "cnc"],
    "Electrical Engineer": ["circuit design", "matlab", "plc", "embedded systems", "power systems", "pcb", "arduino", "microcontroller"],
    "Digital Marketer": ["seo", "google analytics", "social media", "content marketing", "email marketing", "google ads", "copywriting", "campaign"],
    "HR Executive": ["recruitment", "onboarding", "payroll", "employee engagement", "talent acquisition", "interviewing", "hr policies", "communication"],
    "Financial Analyst": ["financial modeling", "excel", "budgeting", "forecasting", "accounting", "valuation", "reporting", "tally"],
    "Business Analyst": ["requirements gathering", "sql", "excel", "stakeholder", "documentation", "process improvement", "power bi", "agile"],
    "Graphic Designer": ["photoshop", "illustrator", "figma", "typography", "branding", "canva", "layout", "creative"],
    "Content Writer": ["copywriting", "seo", "editing", "proofreading", "blogging", "research", "storytelling", "wordpress"],
    "Sustainability Analyst": ["carbon footprint", "esg", "renewable energy", "environmental impact", "life cycle assessment", "sustainability reporting", "waste management", "energy audit"],
}

# ---------- Database (Module 1) ----------
def init_db():
    with sqlite3.connect("resumes.db") as db:
        db.execute("""CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT, role TEXT, text TEXT,
            score INTEGER, ats_score INTEGER)""")

# ---------- Parsing (Module 1) ----------
def extract_text(path):
    if path.lower().endswith(".pdf"):
        with pdfplumber.open(path) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    if path.lower().endswith(".docx"):
        return "\n".join(p.text for p in docx.Document(path).paragraphs)
    return ""

# ---------- Resume score (Module 2) ----------
def score_resume(text):
    t = text.lower()
    checks = {
        "Contact info": (15, bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", t)) and bool(re.search(r"\d{10}|\+\d{1,3}[\s-]?\d{8,}", t))),
        "Skills section": (25, "skills" in t),
        "Education": (15, "education" in t),
        "Projects": (25, "project" in t),
        "Completeness": (20, len(text.split()) >= 150),
    }
    score = sum(pts for pts, ok in checks.values() if ok)
    missing = [name for name, (pts, ok) in checks.items() if not ok]
    return score, missing

# ---------- ATS check (Module 3) ----------
def ats_check(text, role):
    t = text.lower()
    required = ROLE_KEYWORDS[role]
    found = [k for k in required if k in t]
    missing = [k for k in required if k not in t]
    return round(len(found) / len(required) * 100), found, missing

# ---------- Feedback (Module 4) ----------
def make_feedback(missing_sections, missing_skills, text):
    tips = []
    for s in missing_sections:
        tips.append(f"Add or improve your {s.lower()}.")
    for k in missing_skills:
        tips.append(f"Add the skill: {k.title()}.")
    t = text.lower()
    if "certif" not in t:
        tips.append("Include certifications.")
    if "intern" not in t:
        tips.append("Add internship experience.")
    return tips

# ---------- Routes (Module 5) ----------
@app.route("/")
def index():
    return render_template("index.html", roles=ROLE_KEYWORDS.keys())

@app.route("/analyze", methods=["POST"])
def analyze():
    file = request.files.get("resume")
    role = request.form.get("role")
    if not file or not file.filename.lower().endswith((".pdf", ".docx")):
        flash("Please upload a PDF or DOCX file.")
        return redirect("/")
    path = os.path.join(UPLOAD_DIR, os.path.basename(file.filename))
    file.save(path)
    text = extract_text(path)
    if not text.strip():
        flash("Could not read text from this file.")
        return redirect("/")

    score, missing_sections = score_resume(text)
    ats, found, missing_skills = ats_check(text, role)
    tips = make_feedback(missing_sections, missing_skills, text)

    with sqlite3.connect("resumes.db") as db:
        db.execute("INSERT INTO resumes (filename, role, text, score, ats_score) VALUES (?,?,?,?,?)",
                   (file.filename, role, text, score, ats))
    return render_template("result.html", role=role, score=score, ats=ats,
                           found=found, missing=missing_skills, tips=tips)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
