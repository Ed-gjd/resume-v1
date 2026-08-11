# db.py —— 简历数据层
# 主从表：resume 主表 + experiences/educations/projects 三张从表
# 对比菜谱课：从表行要单独增删改排序 → 拆表；skills 简单数组 → JSON 列
import os
import sqlite3

DB = os.path.join(os.path.dirname(__file__), "data", "resume.db")


def get_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_conn()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS resumes (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        title       TEXT NOT NULL DEFAULT '我的简历',
        name        TEXT NOT NULL,
        headline    TEXT DEFAULT '',
        email       TEXT DEFAULT '',
        phone       TEXT DEFAULT '',
        location    TEXT DEFAULT '',
        summary     TEXT DEFAULT '',
        skills      TEXT DEFAULT '[]',       -- JSON 数组
        template    TEXT NOT NULL DEFAULT 'classic',
        created_at  TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        updated_at  TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    );
    -- 经历（工作履历）：每行单独可增删改排序
    CREATE TABLE IF NOT EXISTS experiences (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        resume_id   INTEGER NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
        company     TEXT NOT NULL,
        role        TEXT DEFAULT '',
        start_date  TEXT DEFAULT '',
        end_date    TEXT DEFAULT '',
        desc_text   TEXT DEFAULT '',
        sort_order  INTEGER DEFAULT 0
    );
    -- 教育
    CREATE TABLE IF NOT EXISTS educations (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        resume_id   INTEGER NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
        school      TEXT NOT NULL,
        degree      TEXT DEFAULT '',
        start_date  TEXT DEFAULT '',
        end_date    TEXT DEFAULT '',
        desc_text   TEXT DEFAULT '',
        sort_order  INTEGER DEFAULT 0
    );
    -- 项目
    CREATE TABLE IF NOT EXISTS projects (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        resume_id   INTEGER NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
        name        TEXT NOT NULL,
        url         TEXT DEFAULT '',
        desc_text   TEXT DEFAULT '',
        sort_order  INTEGER DEFAULT 0
    );
    -- 导出留档（PDF/MD 导出记录，可回溯投递历史）
    CREATE TABLE IF NOT EXISTS versions (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        resume_id   INTEGER NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
        format      TEXT NOT NULL,
        created_at  TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    );
    """)
    conn.commit()
    seed(conn)
    conn.close()


def seed(conn):
    if conn.execute("SELECT COUNT(*) FROM resumes").fetchone()[0] > 0:
        return
    cur = conn.execute(
        "INSERT INTO resumes (title,name,headline,email,phone,location,summary,skills,template) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        ("全栈工程师 · 张三", "张三", "全栈工程师 / 8年经验", "zhangsan@example.com",
         "138-0000-0000", "上海", "8 年全栈开发经验，主攻 Python/FastAPI 与 React 前后端分离架构。",
         '["Python","FastAPI","React","SQLite","Docker","Git"]', "classic"))
    rid = cur.lastrowid
    for c, r, s, e, d, so in [
        ("字节跳动", "高级全栈工程师", "2021-01", "至今", "负责交易中台，主导 3 个核心服务架构升级，QPS 从 2k 提到 8k。", 0),
        ("某创业公司", "全栈工程师", "2018-06", "2020-12", "独立搭建公司官网与 CRM 系统，支撑 5000+ 注册用户。", 1),
    ]:
        conn.execute("INSERT INTO experiences (resume_id,company,role,start_date,end_date,desc_text,sort_order) "
                     "VALUES (?,?,?,?,?,?,?)", (rid, c, r, s, e, d, so))
    for sch, deg, s, e, d, so in [
        ("上海交通大学", "计算机科学 · 本科", "2014-09", "2018-06", "主修数据结构/操作系统，GPA 3.7。", 0),
    ]:
        conn.execute("INSERT INTO educations (resume_id,school,degree,start_date,end_date,desc_text,sort_order) "
                     "VALUES (?,?,?,?,?,?,?)", (rid, sch, deg, s, e, d, so))
    for n, u, d, so in [
        ("商城中台重构", "https://github.com/example/shop", "订单/库存/支付服务拆分，微服务化改造。", 0),
        ("WebDev 学习项目", "", "20+ 个独立上线项目，含商城/CRM/看板/短链等。", 1),
    ]:
        conn.execute("INSERT INTO projects (resume_id,name,url,desc_text,sort_order) VALUES (?,?,?,?,?)",
                     (rid, n, u, d, so))
    conn.commit()
