import ReasoningSynthesisCard from '../../components/UI/ReasoningSynthesisCard'

export default function DateSynthesis({ data }) {
  const synthesis = data?.zeri_synthesis
  return (
    <ReasoningSynthesisCard
      title="用事条件综合"
      subtitle="专宜与专忌优先，通用分数不得跨级抵消"
      subject={synthesis ? `首选 ${synthesis.top_date}（${synthesis.top_ganzhi}）` : ''}
      synthesis={synthesis}
      decision={synthesis?.selection_decision}
      scoreNote="先按所办之事检查专宜、专忌与高优先级否决；诊断分只用于同级候选的解释和排序。"
    />
  )
}
