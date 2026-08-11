// Preview.jsx —— 实时预览（与后端 PDF 模板同布局，所见即所得）
export default function Preview({ r }) {
  if (!r.name && !r.summary && r.experiences?.length === 0) {
    return (
      <div className="preview-sheet flex items-center justify-center text-slate-300 text-lg">
        左侧编辑，这里实时预览
      </div>
    )
  }
  const classic = r.template === 'classic'
  const meta = [r.email, r.phone, r.location].filter(Boolean).join(' · ')

  return (
    <div className={`preview-sheet p-[14mm] ${classic ? '' : 'py-[16mm] px-[20mm]'}`}>
      {!classic && (
        <div className="border border-amber-200 rounded-lg px-10 py-8 bg-white shadow-sm">
          <Header r={r} meta={meta} center />
          <Sections r={r} />
        </div>
      )}
      {classic && (
        <div className="flex gap-[8mm]">
          <div className="w-[62mm] shrink-0">
            <Header r={r} meta={meta} />
            <Summary r={r} />
            <Skills r={r} />
          </div>
          <div className="flex-1">
            <Sections r={r} skipSkills />
          </div>
        </div>
      )}
    </div>
  )
}

function Header({ r, meta, center }) {
  return (
    <div className={center ? 'text-center mb-[5mm]' : 'mb-[6mm]'}>
      <div className="text-[26px] font-bold tracking-[2px] text-slate-800">{r.name}</div>
      {r.headline && <div className="text-[14px] text-amber-700 mt-0.5">{r.headline}</div>}
      {meta && <div className="text-[12px] text-slate-500 mt-1">{meta}</div>}
    </div>
  )
}

function Summary({ r }) {
  if (!r.summary) return null
  return (
    <>
      <SecTitle>简介</SecTitle>
      <div className="text-[12px] text-slate-600">{r.summary}</div>
    </>
  )
}

function Skills({ r }) {
  if (!r.skills?.length) return null
  return (
    <>
      <SecTitle>技能</SecTitle>
      <div className="flex flex-wrap gap-1 mb-2">
        {r.skills.map((s, i) => (
          <span key={i} className="text-[12px] bg-indigo-50 text-indigo-700 rounded px-1.5 py-0.5">{s}</span>
        ))}
      </div>
    </>
  )
}

function SecTitle({ children }) {
  return <h2 className="text-[15px] font-bold text-indigo-700 border-b-2 border-indigo-700 mt-3 mb-1.5 pb-0.5">{children}</h2>
}

function Sections({ r }) {
  return (
    <>
      {r.experiences?.length > 0 && (
        <>
          <SecTitle>工作经历</SecTitle>
          {r.experiences.map(x => (
            <div key={x.id} className="mb-2">
              <div className="text-[13px] font-semibold text-slate-700">
                {x.role} · {x.company}
                <span className="float-right text-[12px] text-slate-400 font-normal">{x.start_date} - {x.end_date}</span>
              </div>
              {x.desc_text && <div className="text-[12px] text-slate-600">{x.desc_text}</div>}
            </div>
          ))}
        </>
      )}
      {r.educations?.length > 0 && (
        <>
          <SecTitle>教育背景</SecTitle>
          {r.educations.map(x => (
            <div key={x.id} className="mb-2">
              <div className="text-[13px] font-semibold text-slate-700">
                {x.degree} · {x.school}
                <span className="float-right text-[12px] text-slate-400 font-normal">{x.start_date} - {x.end_date}</span>
              </div>
              {x.desc_text && <div className="text-[12px] text-slate-600">{x.desc_text}</div>}
            </div>
          ))}
        </>
      )}
      {r.projects?.length > 0 && (
        <>
          <SecTitle>项目经验</SecTitle>
          {r.projects.map(x => (
            <div key={x.id} className="mb-2">
              <div className="text-[13px] font-semibold text-slate-700">
                {x.name}
                {x.url && <a className="text-indigo-600 font-normal" href={x.url} target="_blank">{x.url}</a>}
              </div>
              {x.desc_text && <div className="text-[12px] text-slate-600">{x.desc_text}</div>}
            </div>
          ))}
        </>
      )}
    </>
  )
}
