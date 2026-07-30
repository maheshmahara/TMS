import csv
import io
import json
from collections import Counter
from typing import Generator

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup
from sqlalchemy.orm import Session

from .database import Base, SessionLocal, engine
from .models import WorkflowResponse

Base.metadata.create_all(bind=engine)
app = FastAPI(title="EWMS Workflow Discovery")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

def checks(name, options, title):
    html = f'<div class="check-title">{title}</div><div class="checks">'
    for option in options:
        html += f'<label><input type="checkbox" name="{name}" value="{option}">{option}</label>'
    return Markup(html + '</div>')

templates.env.globals["checks"] = checks



def db_session() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def join_values(values: list[str] | None) -> str:
    return ", ".join(values or [])


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("form.html", {"request": request})


@app.post("/submit")
def submit(
    full_name: str = Form(...), employee_id: str = Form(""), branch: str = Form(...),
    department: str = Form(...), position: str = Form(...), years_working: str = Form(""),
    reports_to: str = Form(""), manager_name: str = Form(""),
    daily_responsibilities: str = Form(""), tasks_per_day: str = Form(""),
    work_types: list[str] = Form([]), receive_channels: list[str] = Form([]),
    assigned_by_role: str = Form(""), multiple_assigners: str = Form("no"),
    completion_report_to: str = Form(""), report_channels: list[str] = Form([]),
    task_information: list[str] = Form([]), instructions_clear: str = Form(""),
    priority_known: str = Form(""), approval_required: str = Form("no"),
    approver_name: str = Form(""), approval_levels: str = Form(""),
    receiving_problems: list[str] = Form([]), completion_problems: str = Form(""),
    delay_causes: str = Form(""), delayed_consequence: str = Form(""),
    communication_platforms: list[str] = Form([]), messages_per_day: str = Form(""),
    tracking_methods: list[str] = Form([]), pending_visibility: str = Form(""),
    old_work_search: str = Form(""), centralized_system_helpful: str = Form(""),
    desired_features: list[str] = Form([]), device: str = Form(""), language: str = Form(""),
    improvement: str = Form(""), suggestions: str = Form(""),
    db: Session = Depends(db_session),
):
    record = WorkflowResponse(
        full_name=full_name.strip(), employee_id=employee_id.strip(), branch=branch,
        department=department, position=position, years_working=years_working,
        reports_to=reports_to.strip(), manager_name=manager_name.strip(),
        daily_responsibilities=daily_responsibilities.strip(), tasks_per_day=tasks_per_day,
        work_types=join_values(work_types), receive_channels=join_values(receive_channels),
        assigned_by_role=assigned_by_role, multiple_assigners=multiple_assigners == "yes",
        completion_report_to=completion_report_to, report_channels=join_values(report_channels),
        task_information=join_values(task_information), instructions_clear=instructions_clear,
        priority_known=priority_known, approval_required=approval_required == "yes",
        approver_name=approver_name.strip(), approval_levels=approval_levels,
        receiving_problems=join_values(receiving_problems), completion_problems=completion_problems.strip(),
        delay_causes=delay_causes.strip(), delayed_consequence=delayed_consequence.strip(),
        communication_platforms=join_values(communication_platforms), messages_per_day=messages_per_day,
        tracking_methods=join_values(tracking_methods), pending_visibility=pending_visibility,
        old_work_search=old_work_search, centralized_system_helpful=centralized_system_helpful,
        desired_features=join_values(desired_features), device=device, language=language,
        improvement=improvement.strip(), suggestions=suggestions.strip(),
    )
    db.add(record)
    db.commit()
    return RedirectResponse("/thank-you", status_code=303)


@app.get("/thank-you", response_class=HTMLResponse)
def thank_you(request: Request):
    return templates.TemplateResponse("thank_you.html", {"request": request})


@app.get("/admin", response_class=HTMLResponse)
def admin(request: Request, db: Session = Depends(db_session)):
    records = db.query(WorkflowResponse).order_by(WorkflowResponse.created_at.desc()).all()
    branches = Counter(r.branch for r in records)
    departments = Counter(r.department for r in records)
    return templates.TemplateResponse("admin.html", {
        "request": request, "records": records,
        "branch_data": json.dumps(branches), "department_data": json.dumps(departments),
    })


@app.get("/admin/record/{record_id}", response_class=HTMLResponse)
def record_detail(record_id: int, request: Request, db: Session = Depends(db_session)):
    record = db.get(WorkflowResponse, record_id)
    if not record:
        raise HTTPException(404, "Record not found")
    return templates.TemplateResponse("detail.html", {"request": request, "record": record})


@app.post("/admin/delete/{record_id}")
def delete_record(record_id: int, db: Session = Depends(db_session)):
    record = db.get(WorkflowResponse, record_id)
    if record:
        db.delete(record)
        db.commit()
    return RedirectResponse("/admin", status_code=303)


@app.get("/organization-chart", response_class=HTMLResponse)
def organization_chart(request: Request, db: Session = Depends(db_session)):
    records = db.query(WorkflowResponse).all()
    nodes = []
    edges = []
    seen = set()
    for r in records:
        key = r.full_name.strip()
        if not key:
            continue
        if key not in seen:
            nodes.append({"id": key, "name": key, "title": r.position, "department": r.department, "branch": r.branch})
            seen.add(key)
        parent = (r.reports_to or r.manager_name or "").strip()
        if parent:
            if parent not in seen:
                nodes.append({"id": parent, "name": parent, "title": "Reported supervisor", "department": "", "branch": r.branch})
                seen.add(parent)
            edges.append({"source": parent, "target": key})
    return templates.TemplateResponse("org_chart.html", {"request": request, "nodes": json.dumps(nodes), "edges": json.dumps(edges)})


@app.get("/workflow-diagram", response_class=HTMLResponse)
def workflow_diagram(request: Request, db: Session = Depends(db_session)):
    records = db.query(WorkflowResponse).all()
    flows = Counter()
    for r in records:
        assigner = r.assigned_by_role or "Task Assigner"
        assignee = r.position or "Staff"
        reporter = r.completion_report_to or "Supervisor"
        approver = r.approver_name or ("Approver" if r.approval_required else "Completed")
        flows[(assigner, assignee, reporter, approver)] += 1
    flow_data = [
        {"assigner": a, "assignee": b, "reporter": c, "approver": d, "count": count}
        for (a, b, c, d), count in flows.items()
    ]
    return templates.TemplateResponse("workflow.html", {"request": request, "flow_data": json.dumps(flow_data)})


@app.get("/export.csv")
def export_csv(db: Session = Depends(db_session)):
    rows = db.query(WorkflowResponse).order_by(WorkflowResponse.id).all()
    output = io.StringIO()
    writer = csv.writer(output)
    columns = [c.name for c in WorkflowResponse.__table__.columns]
    writer.writerow(columns)
    for row in rows:
        writer.writerow([getattr(row, c) for c in columns])
    output.seek(0)
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=ewms_workflow_responses.csv"})


@app.get("/health")
def health():
    return {"status": "ok"}
