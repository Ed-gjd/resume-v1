# main.py —— 简历 API
# 核心：主从表 CRUD + 服务端 HTML→PDF 导出（weasyprint）
# 导出路径：jinja2 渲染 HTML 模板 → weasyprint 转 PDF（预览与导出同一套模板，所见即所得）
import json
import os
import io

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

from db import get_conn, init_db

app = FastAPI(title="简历生成器")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
init_db()

tpl = Environment(loader=FileSystemLoader(os.path.join(os.path.dirname(__file__), "templates")))


# ---------- 数据模型 ----------
class ResumeIn(BaseModel):
    title: str = "我的简历"
    name: str
    headline: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    summary: str = ""
    skills: list[str] = []
    template: str = "classic"


class SectionIn(BaseModel):
    company: str = ""
    school: str = ""
    name: str = ""
    role: str = ""
    degree: str = ""
    url: str = ""
    start_date: str = ""
    end_date: str = ""
    desc_text: str = ""
    sort_order: int = 0


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


def get_resume_full(conn, rid: int) -> dict | None:
    """取一份简历 + 三张从表（嵌套结构）"""
    row = conn.execute("SELECT * FROM resumes WHERE id=?", (rid,)).fetchone()
    if not row:
        return None
    r = dict(row)
    r["skills"] = json.loads(r["skills"])
    r["experiences"] = [dict(x) for x in conn.execute(
        "SELECT * FROM experiences WHERE resume_id=? ORDER BY sort_order, id", (rid,)).fetchall()]
    r["educations"] = [dict(x) for x in conn.execute(
        "SELECT * FROM educations WHERE resume_id=? ORDER BY sort_order, id", (rid,)).fetchall()]
    r["projects"] = [dict(x) for x in conn.execute(
        "SELECT * FROM projects WHERE resume_id=? ORDER BY sort_order, id", (rid,)).fetchall()]
    return r


# ---------- 主表 CRUD ----------
@app.get("/api/resumes")
def list_resumes():
    conn = get_conn()
    rows = conn.execute("SELECT id, title, name, headline, template, updated_at FROM resumes ORDER BY id").fetchall()
    conn.close()
    return {"resumes": [dict(r) for r in rows]}


@app.get("/api/resumes/{rid}")
def get_resume(rid: int):
    conn = get_conn()
    r = get_resume_full(conn, rid)
    conn.close()
    if not r:
        raise HTTPException(404, "简历不存在")
    return r


@app.post("/api/resumes")
def create_resume(body: ResumeIn):
    if not body.name.strip():
        raise HTTPException(400, "姓名不能为空")
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO resumes (title,name,headline,email,phone,location,summary,skills,template) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (body.title, body.name, body.headline, body.email, body.phone, body.location,
         body.summary, json.dumps(body.skills, ensure_ascii=False), body.template))
    conn.commit()
    conn.close()
    return {"ok": True, "id": cur.lastrowid}


@app.put("/api/resumes/{rid}")
def update_resume(rid: int, body: ResumeIn):
    conn = get_conn()
    cur = conn.execute(
        "UPDATE resumes SET title=?, name=?, headline=?, email=?, phone=?, location=?, summary=?, skills=?, template=?, "
        "updated_at=datetime('now','localtime') WHERE id=?",
        (body.title, body.name, body.headline, body.email, body.phone, body.location,
         body.summary, json.dumps(body.skills, ensure_ascii=False), body.template, rid))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(404, "简历不存在")
    return {"ok": True}


@app.delete("/api/resumes/{rid}")
def delete_resume(rid: int):
    conn = get_conn()
    cur = conn.execute("DELETE FROM resumes WHERE id=?", (rid,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(404, "简历不存在")
    return {"ok": True}


@app.post("/api/resumes/{rid}/copy")
def copy_resume(rid: int):
    """复制为新版本：主表深拷贝 + 从表全部复制"""
    conn = get_conn()
    src = get_resume_full(conn, rid)
    if not src:
        conn.close()
        raise HTTPException(404, "简历不存在")
    cur = conn.execute(
        "INSERT INTO resumes (title,name,headline,email,phone,location,summary,skills,template) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (src["title"] + " · 副本", src["name"], src["headline"], src["email"], src["phone"],
         src["location"], src["summary"], json.dumps(src["skills"], ensure_ascii=False), src["template"]))
    nid = cur.lastrowid
    for x in src["experiences"]:
        conn.execute("INSERT INTO experiences (resume_id,company,role,start_date,end_date,desc_text,sort_order) "
                     "VALUES (?,?,?,?,?,?,?)", (nid, x["company"], x["role"], x["start_date"], x["end_date"], x["desc_text"], x["sort_order"]))
    for x in src["educations"]:
        conn.execute("INSERT INTO educations (resume_id,school,degree,start_date,end_date,desc_text,sort_order) "
                     "VALUES (?,?,?,?,?,?,?)", (nid, x["school"], x["degree"], x["start_date"], x["end_date"], x["desc_text"], x["sort_order"]))
    for x in src["projects"]:
        conn.execute("INSERT INTO projects (resume_id,name,url,desc_text,sort_order) "
                     "VALUES (?,?,?,?,?)", (nid, x["name"], x["url"], x["desc_text"], x["sort_order"]))
    conn.commit()
    conn.close()
    return {"ok": True, "id": nid}


# ---------- 从表 CRUD（经历/教育/项目） ----------
# 统一处理：body 里带哪组字段就写哪张表。为了清晰，分三个端点。
@app.post("/api/resumes/{rid}/experiences")
def add_experience(rid: int, body: SectionIn):
    conn = get_conn()
    if not conn.execute("SELECT id FROM resumes WHERE id=?", (rid,)).fetchone():
        conn.close()
        raise HTTPException(404, "简历不存在")
    cur = conn.execute(
        "INSERT INTO experiences (resume_id,company,role,start_date,end_date,desc_text,sort_order) "
        "VALUES (?,?,?,?,?,?,?)",
        (rid, body.company, body.role, body.start_date, body.end_date, body.desc_text, body.sort_order))
    conn.commit()
    conn.close()
    return {"ok": True, "id": cur.lastrowid}


@app.put("/api/experiences/{eid}")
def update_experience(eid: int, body: SectionIn):
    conn = get_conn()
    cur = conn.execute(
        "UPDATE experiences SET company=?, role=?, start_date=?, end_date=?, desc_text=?, sort_order=? WHERE id=?",
        (body.company, body.role, body.start_date, body.end_date, body.desc_text, body.sort_order, eid))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(404, "经历不存在")
    return {"ok": True}


@app.delete("/api/experiences/{eid}")
def delete_experience(eid: int):
    conn = get_conn()
    cur = conn.execute("DELETE FROM experiences WHERE id=?", (eid,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(404, "经历不存在")
    return {"ok": True}


@app.post("/api/resumes/{rid}/educations")
def add_education(rid: int, body: SectionIn):
    conn = get_conn()
    if not conn.execute("SELECT id FROM resumes WHERE id=?", (rid,)).fetchone():
        conn.close()
        raise HTTPException(404, "简历不存在")
    cur = conn.execute(
        "INSERT INTO educations (resume_id,school,degree,start_date,end_date,desc_text,sort_order) "
        "VALUES (?,?,?,?,?,?,?)",
        (rid, body.school, body.degree, body.start_date, body.end_date, body.desc_text, body.sort_order))
    conn.commit()
    conn.close()
    return {"ok": True, "id": cur.lastrowid}


@app.put("/api/educations/{eid}")
def update_education(eid: int, body: SectionIn):
    conn = get_conn()
    cur = conn.execute(
        "UPDATE educations SET school=?, degree=?, start_date=?, end_date=?, desc_text=?, sort_order=? WHERE id=?",
        (body.school, body.degree, body.start_date, body.end_date, body.desc_text, body.sort_order, eid))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(404, "教育经历不存在")
    return {"ok": True}


@app.delete("/api/educations/{eid}")
def delete_education(eid: int):
    conn = get_conn()
    cur = conn.execute("DELETE FROM educations WHERE id=?", (eid,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(404, "教育经历不存在")
    return {"ok": True}


@app.post("/api/resumes/{rid}/projects")
def add_project(rid: int, body: SectionIn):
    conn = get_conn()
    if not conn.execute("SELECT id FROM resumes WHERE id=?", (rid,)).fetchone():
        conn.close()
        raise HTTPException(404, "简历不存在")
    cur = conn.execute("INSERT INTO projects (resume_id,name,url,desc_text,sort_order) VALUES (?,?,?,?,?)",
                       (rid, body.name, body.url, body.desc_text, body.sort_order))
    conn.commit()
    conn.close()
    return {"ok": True, "id": cur.lastrowid}


@app.put("/api/projects/{pid}")
def update_project(pid: int, body: SectionIn):
    conn = get_conn()
    cur = conn.execute("UPDATE projects SET name=?, url=?, desc_text=?, sort_order=? WHERE id=?",
                       (body.name, body.url, body.desc_text, body.sort_order, pid))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(404, "项目不存在")
    return {"ok": True}


@app.delete("/api/projects/{pid}")
def delete_project(pid: int):
    conn = get_conn()
    cur = conn.execute("DELETE FROM projects WHERE id=?", (pid,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(404, "项目不存在")
    return {"ok": True}


# ---------- 导出：PDF / Markdown ----------
def render_resume_html(resume: dict) -> str:
    """渲染简历 HTML（预览与导出共用同一模板）"""
    tmpl = tpl.get_template("resume.html")
    return tmpl.render(r=resume)


def render_resume_md(resume: dict) -> str:
    """Markdown 导出：投 ATS 系统用（纯文本可解析）"""
    lines = []
    lines.append(f"# {resume['name']}")
    if resume["headline"]:
        lines.append(f"\n**{resume['headline']}**\n")
    meta = " | ".join(x for x in [resume["email"], resume["phone"], resume["location"]] if x)
    if meta:
        lines.append(f"\n{meta}\n")
    if resume["summary"]:
        lines.append(f"\n## 简介\n\n{resume['summary']}\n")
    if resume["skills"]:
        lines.append(f"\n## 技能\n\n{', '.join(resume['skills'])}\n")
    if resume["experiences"]:
        lines.append(f"\n## 工作经历\n")
        for x in resume["experiences"]:
            lines.append(f"\n### {x['role']} · {x['company']}  ({x['start_date']} - {x['end_date']})")
            if x["desc_text"]:
                lines.append(f"\n{x['desc_text']}")
    if resume["educations"]:
        lines.append(f"\n## 教育背景\n")
        for x in resume["educations"]:
            lines.append(f"\n### {x['degree']} · {x['school']}  ({x['start_date']} - {x['end_date']})")
    if resume["projects"]:
        lines.append(f"\n## 项目经验\n")
        for x in resume["projects"]:
            lines.append(f"\n### {x['name']}" + (f" ({x['url']})" if x["url"] else ""))
            if x["desc_text"]:
                lines.append(f"\n{x['desc_text']}")
    return "\n".join(lines)


@app.get("/api/resumes/{rid}/export")
def export_resume(rid: int, fmt: str = "pdf"):
    """导出简历。fmt=pdf → weasyprint HTML→PDF；fmt=md → Markdown 纯文本"""
    conn = get_conn()
    resume = get_resume_full(conn, rid)
    conn.close()
    if not resume:
        raise HTTPException(404, "简历不存在")

    if fmt == "md":
        md = render_resume_md(resume)
        conn = get_conn()
        conn.execute("INSERT INTO versions (resume_id, format) VALUES (?, 'md')", (rid,))
        conn.commit()
        conn.close()
        return Response(md, media_type="text/plain; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="resume-{rid}.md"'})

    if fmt != "pdf":
        raise HTTPException(400, "仅支持 pdf / md")

    html = render_resume_html(resume)
    try:
        pdf = HTML(string=html).write_pdf()
    except Exception as e:
        raise HTTPException(500, f"PDF 生成失败: {e}")
    conn = get_conn()
    conn.execute("INSERT INTO versions (resume_id, format) VALUES (?, 'pdf')", (rid,))
    conn.commit()
    conn.close()
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="resume-{rid}.pdf"'})


@app.get("/api/resumes/{rid}/versions")
def list_versions(rid: int):
    conn = get_conn()
    rows = conn.execute("SELECT id, format, created_at FROM versions WHERE resume_id=? ORDER BY id DESC", (rid,)).fetchall()
    conn.close()
    return {"versions": [dict(r) for r in rows]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8092)
