// Only explicitly confirmed birth data belongs in a consultation request.
export function buildConsultRequest(question, messages, birth = null) {
  const request = {
    question: question.trim(),
    session_history: messages.filter(m => !m.error && !m.stopped && m.content).slice(-10)
      .map(({ role, content }) => ({ role, content })),
  }
  if (birth) request.context = { birth: {
    year: Number(birth.year), month: Number(birth.month), day: Number(birth.day),
    hour: Number(birth.hour), minute: Number(birth.minute ?? 0),
    gender: ['male', '男'].includes(birth.gender) ? '男' : '女',
    is_lunar: birth.is_lunar !== false,
    is_leap_month: birth.is_lunar !== false && birth.is_leap_month === true,
  } }
  return request
}
