import ReasoningSynthesisCard from '../../components/UI/ReasoningSynthesisCard'

export default function QimenSynthesis({ data }) {
  const synthesis = data?.yongshen_synthesis
  return (
    <ReasoningSynthesisCard
      title="用神条件综合"
      subtitle="用神、宫位、门星神仪与时空条件合参"
      subject={synthesis ? `所问${synthesis.topic} · 用神落${synthesis.yongshen_palace}` : ''}
      synthesis={synthesis}
      scoreNote="诊断分是当前盘内因子方向的工程汇总，不是事情成败的概率。"
    />
  )
}
