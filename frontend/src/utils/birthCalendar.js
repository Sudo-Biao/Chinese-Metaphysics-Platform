// The project's lunar-python 1.4.8, LunarYear.fromYear(y).getMonthsInYear().
// Low nibble: leap month. Next 12 bits: ordinary months of 30 days; bit 16: 30-day leap month.
// The backend parity test checks every month in 1900–2100 against the installed engine.
const years = `
bd28 7520 ea50 b2a5 64b0 a9b0 1aa64 56a0 b590 baa2 7520 da56 b250 a4b0
1a4b5 2ad0 56b0 5b52 da90 1e927 e920 d250 d2d5 a560 2b60 1ad54 6d40 ea90
f4a2 e920 6a66 52b0 a570 19565 b5a0 6d40 17613 7490 1b137 a930 52b0 151b6
aad0 56a0 1da54 ba40 b490 d4b2 a950 aad7 5360 aad0 1aca5 5b20 da50 1ea23
d4a0 5958 a970 5560 5756 ad50 6d20 7554 ea50 64a0 64f3 a9b0 ada7 56a0
b690 bb25 b520 b250 b2b4 a4b0 aab8 2ad0 56d0 15a96 da90 d920 e954 d250
e4da a560 2b60 2f56 6d50 ea90 f525 e920 d260 52e3 a570 ad68 35a0 6d50
b695 7490 6930 a9b4 52b0 a5b0 aae2 56a0 dd57 ba40 b490 d535 a950 52d0
55d4 ab50 baa9 5d20 da50 1e8a6 d4a0 c950 a9e4 5560 ab50 ada2 6d20 7656
7250 64b0 6575 cab0 55a0 56e3 b690 f52b b520 b250 1d0b6 a4b0 4ab0 2bb5
5ad0 b6a0 daa2 d920 ea57 d250 a550 1a4d5 4b60 5b50 16d23 ec90 f928 e920
d260 15166 a570 4d60 13654 7550 7490 74b3 6930 aab7 52b0 a5b0 aba5 56a0
b650 baa4 b4a0 d958 a950 52d0 56d6 ab50 5aa0 5d54 da50 d4a0 e4d3 c960
cce7 5560 ab50 1ad25 6d20 ea50 72a4 68b0 6978 4ab0 55b0 15566 b6a0 7520
b954 b450 a8b0 a4f2 4ab0
`.trim().split(/\s+/).map(x => parseInt(x,16))

export function calendarMonth({year, month, is_lunar, is_leap_month}) {
  const y=Number(year),m=Number(month)
  if(!Number.isInteger(y)||y<1900||y>2100||!Number.isInteger(m)||m<1||m>12)return {known:false,days:0,canLeap:false}
  if(is_lunar===false)return {known:true,days:new Date(y,m,0).getDate(),canLeap:false}
  const row=years[y-1900],canLeap=(row&15)===m
  return {known:true,canLeap,days:is_leap_month&&!canLeap?0:29+((row>>(is_leap_month?16:m+3))&1)}
}

export function validBirthDate(v) {
  const {days}=calendarMonth(v),day=Number(v.day)
  return !(v.is_lunar===false && v.is_leap_month) && Number.isInteger(day)&&day>=1&&day<=days
}
