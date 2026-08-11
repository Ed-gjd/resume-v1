import { useEffect, useState, useCallback } from 'react'
import Preview from './components/Preview.jsx'

const empty = {
  title: '我的简历', name: '', headline: '', email: '', phone: '', location: '',
  summary: '', skills: [], template: 'classic',
  experiences: [], educations: [], projects: []
}

export default function App() {
  const [resumes, setResumes] = useState([])      // 版本列表
  const [rid, setRid] = useState(null)            // 当前简历 id
  const [r, setR] = useState(empty)               // 当前简历数据
  const [skillInput, setSkillInput] = useState('')
  const [msg, setMsg] = useState('')

  const flash = (m) => { setMsg(m); setTimeout(() => setMsg(''), 2500) }

  const loadList = useCallback(async () => {
    const d = await (await fetch('/api/resumes')).json()
    setResumes(d.resumes)
  }, [])

  const loadResume = useCallback(async (id) => {
    const d = await (await fetch(`/api/resumes/${id}`)).json()
    setR(d); setRid(id)
  }, [])

  useEffect(() => { loadList() }, [loadList])
  useEffect(() => { if (rid) loadResume(rid) }, [rid, loadResume])

  // ---- 新建 / 复制 / 删除 ----
  const create = async () => {
    const d = await (await fetch('/api/resumes', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: '新简历', title: '我的简历', template: 'classic' })
    })).json()
    await loadList(); setRid(d.id); flash('已新建简历')
  }
  const copy = async () => {
    const d = await (await fetch(`/api/resumes/${rid}/copy`, { method: 'POST' })).json()
    await loadList(); setRid(d.id); flash('已复制为新版本')
  }
  const del = async () => {
    if (!confirm('删除这份简历？')) return
    await fetch(`/api/resumes/${rid}`, { method: 'DELETE' })
    await loadList(); setR(empty); setRid(null); flash('已删除')
  }

  // ---- 主表保存 ----
  const saveMain = async () => {
    await fetch(`/api/resumes/${rid}`, {
      method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(r)
    })
    flash('已保存')
  }

  // ---- 技能（JSON 数组） ----
  const addSkill = () => {
    if (!skillInput.trim()) return
    setR({ ...r, skills: [...r.skills, skillInput.trim()] })
    setSkillInput('')
  }
  const delSkill = (i) => setR({ ...r, skills: r.skills.filter((_, idx) => idx !== i) })

  // ---- 从表操作 ----
  const addRow = async (kind, row) => {
    await fetch(`/api/resumes/${rid}/${kind}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...row, sort_order: r[kind].length })
    })
    await loadResume(rid)
  }
  const delRow = async (kind, row) => {
    const map = { experiences: 'experiences', educations: 'educations', projects: 'projects' }
    await fetch(`/api/${map[kind]}/${row.id}`, { method: 'DELETE' })
    await loadResume(rid)
  }
  const updRow = async (kind, row, patch) => {
    const map = { experiences: 'experiences', educations: 'educations', projects: 'projects' }
    await fetch(`/api/${map[kind]}/${row.id}`, {
      method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...row, ...patch })
    })
    await loadResume(rid)
  }

  // ---- 导出 ----
  const exportPdf = () => { window.open(`/api/resumes/${rid}/export?fmt=pdf`) }
  const exportMd = () => { window.open(`/api/resumes/${rid}/export?fmt=md`) }

  // ---- 从表编辑器小部件 ----
  const ExpEditor = ({ x }) => (
    <div className="border border-slate-200 rounded p-2 mb-2 bg-white">
      <div className="grid grid-cols-2 gap-2 mb-2">
        <input className="ipt" value={x.company} placeholder="公司"
          onChange={(e) => updRow('experiences', x, { company: e.target.value })} />
        <input className="ipt" value={x.role} placeholder="职位"
          onChange={(e) => updRow('experiences', x, { role: e.target.value })} />
        <input className="ipt" value={x.start_date} placeholder="开始"
          onChange={(e) => updRow('experiences', x, { start_date: e.target.value })} />
        <input className="ipt" value={x.end_date} placeholder="结束"
          onChange={(e) => updRow('experiences', x, { end_date: e.target.value })} />
      </div>
      <textarea className="ipt mb-2" rows="2" value={x.desc_text} placeholder="工作内容"
        onChange={(e) => updRow('experiences', x, { desc_text: e.target.value })} />
      <button className="text-red-500 text-xs" onClick={() => delRow('experiences', x)}>删除这段</button>
    </div>
  )
  const EduEditor = ({ x }) => (
    <div className="border border-slate-200 rounded p-2 mb-2 bg-white">
      <div className="grid grid-cols-2 gap-2 mb-2">
        <input className="ipt" value={x.school} placeholder="学校"
          onChange={(e) => updRow('educations', x, { school: e.target.value })} />
        <input className="ipt" value={x.degree} placeholder="学位/专业"
          onChange={(e) => updRow('educations', x, { degree: e.target.value })} />
        <input className="ipt" value={x.start_date} placeholder="开始"
          onChange={(e) => updRow('educations', x, { start_date: e.target.value })} />
        <input className="ipt" value={x.end_date} placeholder="结束"
          onChange={(e) => updRow('educations', x, { end_date: e.target.value })} />
      </div>
      <textarea className="ipt mb-2" rows="2" value={x.desc_text} placeholder="描述"
        onChange={(e) => updRow('educations', x, { desc_text: e.target.value })} />
      <button className="text-red-500 text-xs" onClick={() => delRow('educations', x)}>删除这段</button>
    </div>
  )
  const ProjEditor = ({ x }) => (
    <div className="border border-slate-200 rounded p-2 mb-2 bg-white">
      <div className="grid grid-cols-2 gap-2 mb-2">
        <input className="ipt" value={x.name} placeholder="项目名"
          onChange={(e) => updRow('projects', x, { name: e.target.value })} />
        <input className="ipt" value={x.url} placeholder="链接"
          onChange={(e) => updRow('projects', x, { url: e.target.value })} />
      </div>
      <textarea className="ipt mb-2" rows="2" value={x.desc_text} placeholder="项目描述"
        onChange={(e) => updRow('projects', x, { desc_text: e.target.value })} />
      <button className="text-red-500 text-xs" onClick={() => delRow('projects', x)}>删除这个</button>
    </div>
  )

  return (
    <div className="min-h-screen bg-slate-100">
      {/* 顶栏 */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center gap-4">
          <h1 className="text-lg font-bold text-slate-800">简历生成器</h1>
          <select className="ipt w-64" value={rid ?? ''} onChange={(e) => setRid(Number(e.target.value))}>
            <option value="">选择简历…</option>
            {resumes.map(x => <option key={x.id} value={x.id}>{x.title}</option>)}
          </select>
          <button className="btn" onClick={create}>＋ 新建</button>
          <button className="btn" onClick={copy} disabled={!rid}>复制版本</button>
          <button className="btn text-red-600" onClick={del} disabled={!rid}>删除</button>
          <div className="flex-1" />
          <select className="ipt w-32" value={r.template}
            onChange={(e) => { setR({ ...r, template: e.target.value }); saveMain() }}>
            <option value="classic">经典模板</option>
            <option value="modern">现代模板</option>
          </select>
          <button className="btn btn-primary" onClick={saveMain} disabled={!rid}>保存</button>
          <button className="btn btn-primary" onClick={exportPdf} disabled={!rid}>导出 PDF</button>
          <button className="btn" onClick={exportMd} disabled={!rid}>导出 MD</button>
        </div>
        {msg && <div className="bg-emerald-50 text-emerald-700 text-center text-sm py-1">{msg}</div>}
      </header>

      <div className="max-w-7xl mx-auto grid grid-cols-2 gap-6 p-4">
        {/* 左：编辑表单 */}
        <div className="bg-white rounded-lg border border-slate-200 p-4 h-[calc(100vh-90px)] overflow-y-auto">
          <h2 className="font-bold mb-3 text-slate-700">基本信息</h2>
          <div className="grid grid-cols-2 gap-2 mb-3">
            <input className="ipt" placeholder="姓名" value={r.name}
              onChange={(e) => setR({ ...r, name: e.target.value })} />
            <input className="ipt" placeholder="求职方向/头衔" value={r.headline}
              onChange={(e) => setR({ ...r, headline: e.target.value })} />
            <input className="ipt" placeholder="邮箱" value={r.email}
              onChange={(e) => setR({ ...r, email: e.target.value })} />
            <input className="ipt" placeholder="电话" value={r.phone}
              onChange={(e) => setR({ ...r, phone: e.target.value })} />
            <input className="ipt col-span-2" placeholder="城市" value={r.location}
              onChange={(e) => setR({ ...r, location: e.target.value })} />
            <textarea className="ipt col-span-2" rows="2" placeholder="个人简介"
              value={r.summary} onChange={(e) => setR({ ...r, summary: e.target.value })} />
          </div>

          <h2 className="font-bold mb-2 text-slate-700">技能</h2>
          <div className="flex gap-2 mb-2">
            <input className="ipt flex-1" placeholder="添加技能，回车" value={skillInput}
              onChange={(e) => setSkillInput(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addSkill() } }} />
            <button className="btn" onClick={addSkill}>添加</button>
          </div>
          <div className="flex flex-wrap gap-1 mb-4">
            {r.skills.map((s, i) => (
              <span key={i} className="bg-indigo-50 text-indigo-700 text-xs rounded px-2 py-1">
                {s} <button className="ml-1 text-indigo-400" onClick={() => delSkill(i)}>×</button>
              </span>
            ))}
          </div>

          <h2 className="font-bold mb-2 text-slate-700">工作经历</h2>
          {r.experiences.map(x => <ExpEditor key={x.id} x={x} />)}
          <button className="btn w-full mb-4" onClick={() => addRow('experiences', {
            company: '新公司', role: '职位', start_date: '', end_date: '', desc_text: ''
          })}>＋ 添加经历</button>

          <h2 className="font-bold mb-2 text-slate-700">教育背景</h2>
          {r.educations.map(x => <EduEditor key={x.id} x={x} />)}
          <button className="btn w-full mb-4" onClick={() => addRow('educations', {
            school: '学校', degree: '专业', start_date: '', end_date: '', desc_text: ''
          })}>＋ 添加教育</button>

          <h2 className="font-bold mb-2 text-slate-700">项目经验</h2>
          {r.projects.map(x => <ProjEditor key={x.id} x={x} />)}
          <button className="btn w-full mb-2" onClick={() => addRow('projects', {
            name: '项目名', url: '', desc_text: ''
          })}>＋ 添加项目</button>
        </div>

        {/* 右：实时预览 */}
        <div className="h-[calc(100vh-90px)] overflow-y-auto flex justify-center">
          <Preview r={r} />
        </div>
      </div>

      <style>{`
        .ipt { border:1px solid #cbd5e1; border-radius:6px; padding:6px 10px; font-size:13px; outline:none; }
        .ipt:focus { border-color:#6366f1; }
        .btn { border:1px solid #cbd5e1; border-radius:6px; padding:6px 12px; font-size:13px; background:#fff; color:#334155; cursor:pointer; }
        .btn:hover { background:#f1f5f9; }
        .btn:disabled { opacity:.4; cursor:not-allowed; }
        .btn-primary { background:#6366f1; color:#fff; border-color:#6366f1; }
        .btn-primary:hover { background:#4f46e5; }
      `}</style>
    </div>
  )
}
