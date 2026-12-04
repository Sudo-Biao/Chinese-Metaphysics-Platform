import copperQingOgg from '../../assets/sanqing/copper-qing-cc0.ogg'
import copperQingMp3 from '../../assets/sanqing/copper-qing-cc0.mp3'

function playSynthesizedCopperQing() {
  const AudioContext = window.AudioContext || window.webkitAudioContext
  if (!AudioContext) return false

  const context = new AudioContext()
  const now = context.currentTime
  context.resume?.().catch(() => {})

  const duration = 10.8
  const sampleRate = context.sampleRate
  const modalRatios = [1, 1.506, 2.147, 2.684, 3.438, 4.092, 5.37, 6.79, 8.21]
  const modalLevels = [1, 0.62, 0.47, 0.34, 0.25, 0.18, 0.12, 0.078, 0.045]
  const modalDecays = [9.4, 8.1, 7.2, 6.15, 5.25, 4.35, 3.5, 2.8, 2.15]
  const fundamental = 164
  const toneBuffer = context.createBuffer(2, Math.floor(sampleRate * duration), sampleRate)
  let peak = 0

  for (let channel = 0; channel < toneBuffer.numberOfChannels; channel += 1) {
    const data = toneBuffer.getChannelData(channel)
    for (let index = 0; index < data.length; index += 1) {
      const time = index / sampleRate
      const attack = 1 - Math.exp(-time / 0.0024)
      let sample = 0
      for (let mode = 0; mode < modalRatios.length; mode += 1) {
        const frequency = fundamental * modalRatios[mode] * (1 + (channel ? 0.00046 : -0.00038))
        const initialFlex = (0.00034 + mode * 0.000025) * Math.exp(-time / 0.055)
        const phase = Math.PI * 2 * frequency * (time + initialFlex)
        const beating = 1 + 0.012 * Math.sin(Math.PI * 2 * (0.31 + mode * 0.083) * time + channel * 0.8)
        sample += Math.sin(phase + mode * 0.37) * modalLevels[mode] * beating * Math.exp(-time / modalDecays[mode])
      }
      const bronzeBreath = (Math.random() * 2 - 1) * 0.055 * Math.exp(-time / 0.016)
      const woodenContact = Math.sin(Math.PI * 2 * 760 * time) * 0.12 * Math.exp(-time / 0.012)
      data[index] = (sample * attack * 0.34) + bronzeBreath + woodenContact
      peak = Math.max(peak, Math.abs(data[index]))
    }
  }
  const normalization = peak > 0 ? 0.9 / peak : 1
  for (let channel = 0; channel < toneBuffer.numberOfChannels; channel += 1) {
    const data = toneBuffer.getChannelData(channel)
    for (let index = 0; index < data.length; index += 1) data[index] *= normalization
  }

  const source = context.createBufferSource()
  source.buffer = toneBuffer
  const highpass = context.createBiquadFilter()
  highpass.type = 'highpass'
  highpass.frequency.value = 58
  highpass.Q.value = 0.45
  const softHighs = context.createBiquadFilter()
  softHighs.type = 'lowpass'
  softHighs.frequency.value = 7200
  softHighs.Q.value = 0.22
  const compressor = context.createDynamicsCompressor()
  compressor.threshold.value = -12
  compressor.knee.value = 9
  compressor.ratio.value = 2.4
  compressor.attack.value = 0.004
  compressor.release.value = 0.42
  const master = context.createGain()
  master.gain.setValueAtTime(0.62, now)
  master.gain.setValueAtTime(0.62, now + 8.8)
  master.gain.exponentialRampToValueAtTime(0.0001, now + duration)
  source.connect(highpass)
  highpass.connect(softHighs)

  const dry = context.createGain()
  dry.gain.value = 0.86
  softHighs.connect(dry)
  dry.connect(master)

  const roomLength = Math.floor(sampleRate * 3.4)
  const roomBuffer = context.createBuffer(2, roomLength, sampleRate)
  for (let channel = 0; channel < roomBuffer.numberOfChannels; channel += 1) {
    const data = roomBuffer.getChannelData(channel)
    let filtered = 0
    for (let index = 0; index < roomLength; index += 1) {
      const time = index / sampleRate
      filtered = filtered * 0.76 + (Math.random() * 2 - 1) * 0.24
      const earlyReflection = index === Math.floor(sampleRate * (0.038 + channel * 0.007)) ? 0.72 : 0
      data[index] = (filtered * Math.exp(-time / 1.12) * 0.42) + earlyReflection
    }
  }
  const convolver = context.createConvolver()
  convolver.normalize = true
  convolver.buffer = roomBuffer
  const wet = context.createGain()
  wet.gain.value = 0.18
  softHighs.connect(convolver)
  convolver.connect(wet)
  wet.connect(master)

  master.connect(compressor)
  compressor.connect(context.destination)
  source.start(now)

  window.setTimeout(() => context.close().catch(() => {}), (duration + 0.7) * 1000)
  return true
}

let activeQingAudio = null

function trySynthesizedCopperQing() {
  try { return playSynthesizedCopperQing() } catch { return false }
}

export function chooseCopperQingRecording(audio) {
  return audio.canPlayType?.('audio/ogg; codecs="vorbis"') ? copperQingOgg : copperQingMp3
}

export function playCopperQing() {
  try {
    activeQingAudio?.pause()
    const audio = new Audio()
    audio.preload = 'auto'
    audio.src = chooseCopperQingRecording(audio)
    audio.volume = 0.68
    activeQingAudio = audio
    audio.addEventListener('ended', () => {
      if (activeQingAudio === audio) activeQingAudio = null
    }, { once: true })
    audio.play().catch(() => {
      if (activeQingAudio !== audio) return
      activeQingAudio = null
      trySynthesizedCopperQing()
    })
    return true
  } catch {
    return trySynthesizedCopperQing()
  }
}
