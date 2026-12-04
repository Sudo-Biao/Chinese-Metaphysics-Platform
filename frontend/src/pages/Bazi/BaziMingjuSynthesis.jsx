import ReasoningSynthesisCard from '../../components/UI/ReasoningSynthesisCard'

export default function BaziMingjuSynthesis({ data }) {
  const synthesis = data?.mingju_synthesis
  return (
    <ReasoningSynthesisCard
      title="命局条件综合"
      subtitle="旺衰、格局、调候与刑冲并列合参"
      subject={synthesis ? `${synthesis.day_master}（${synthesis.strength}）· ${synthesis.pattern}` : ''}
      synthesis={synthesis}
      scoreNote="诊断分只反映当前规则因子的合计方向，不代表人生质量、事件概率或古籍品级。"
    />
  )
}
