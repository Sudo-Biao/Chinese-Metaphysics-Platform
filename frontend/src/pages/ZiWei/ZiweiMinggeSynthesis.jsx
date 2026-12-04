import ReasoningSynthesisCard from '../../components/UI/ReasoningSynthesisCard'
import ZiweiConditionAnalysis from './ZiweiConditionAnalysis'

export default function ZiweiMinggeSynthesis({ data }) {
  const synthesis = data?.mingge_synthesis
  return (
    <><ReasoningSynthesisCard
      title="命盘条件综合"
      subtitle="三方守照、生克制化、落宫与成破救应"
      subject={synthesis ? `${synthesis.ming_branch}宫立命 · 亮度统计${synthesis.rating?.replace(/格$/, '') || '待核'}（非古籍品级）` : ''}
      synthesis={synthesis}
      classicalGradeStatus={synthesis?.classical_grade_status}
      scoreNote="当前数值是工程诊断分；三方守照、生克制化、落宫和救应未完备前，不得据此定古籍上中下格。"
    /><ZiweiConditionAnalysis analysis={synthesis?.condition_analysis} /></>
  )
}
