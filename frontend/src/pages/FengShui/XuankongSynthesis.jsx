import ReasoningSynthesisCard from '../../components/UI/ReasoningSynthesisCard'

export default function XuankongSynthesis({ data }) {
  const synthesis = data?.zhaiyun_synthesis
  return (
    <ReasoningSynthesisCard
      title="宅运条件综合"
      subtitle="运盘、山向星、形势与使用空间须共同核验"
      subject={synthesis ? `三盘合参 · ${synthesis.verdict}` : ''}
      synthesis={synthesis}
      scoreNote="诊断分只描述已输入盘面因子；缺少外部形势、房间用途和实地数据时，不作现实事件断定。"
    />
  )
}
