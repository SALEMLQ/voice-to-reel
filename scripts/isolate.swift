// Runs a file through Apple's built-in voice isolation, offline.  isolate in.wav out.wav [wet 0-100]
import AudioToolbox
import AVFoundation

let args = CommandLine.arguments
guard args.count >= 3 else { print("isolate in.wav out.wav [wet 0-100]"); exit(2) }
let wet = args.count > 3 ? Float(args[3]) ?? 100 : 100
let input = try AVAudioFile(forReading: URL(fileURLWithPath: args[1]))
let format = input.processingFormat

let voiceIsolation = AudioComponentDescription(
    componentType: kAudioUnitType_Effect, componentSubType: 0x766f_6973 /* 'vois' */,
    componentManufacturer: kAudioUnitManufacturer_Apple, componentFlags: 0, componentFlagsMask: 0)
let engine = AVAudioEngine()
let player = AVAudioPlayerNode()
let effect = AVAudioUnitEffect(audioComponentDescription: voiceIsolation)
engine.attach(player)
engine.attach(effect)
engine.connect(player, to: effect, format: format)
engine.connect(effect, to: engine.mainMixerNode, format: format)
AudioUnitSetParameter(effect.audioUnit, 0, kAudioUnitScope_Global, 0, wet, 0)

let mono = AVAudioFormat(standardFormatWithSampleRate: format.sampleRate, channels: 1)!
try engine.enableManualRenderingMode(.offline, format: mono, maximumFrameCount: 4096)
try engine.start()
player.scheduleFile(input, at: nil)
player.play()

// inside a function so that the file is closed, and its header completed, before the program ends
func render() throws {
    let output = try AVAudioFile(forWriting: URL(fileURLWithPath: args[2]), settings: [
        AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: format.sampleRate, AVNumberOfChannelsKey: 1,
        AVLinearPCMBitDepthKey: 32, AVLinearPCMIsFloatKey: true,
    ])
    let buffer = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: 4096)!
    let total = input.length + AVAudioFramePosition(format.sampleRate * 0.5)
    var stalls = 0
    while engine.manualRenderingSampleTime < total {
        let frames = AVAudioFrameCount(min(4096, total - engine.manualRenderingSampleTime))
        if try engine.renderOffline(frames, to: buffer) == .success {
            try output.write(from: buffer)
            stalls = 0
        } else {
            stalls += 1
            if stalls > 5000 { print("the effect stopped answering"); exit(1) }
            usleep(1000)
        }
    }
}
try render()
