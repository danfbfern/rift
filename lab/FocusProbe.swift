// One synthetic shortcut, timed until macOS reports the expected frontmost app.
// Only navigation chords are sent, and only from a known fixture PID.
import AppKit

let args = CommandLine.arguments
guard args.count == 4, let from = Int32(args[1]), let to = Int32(args[2]),
      let key = ["left": CGKeyCode(123), "right": CGKeyCode(124),
                 "up": CGKeyCode(126), "down": CGKeyCode(125)][args[3]],
      CGPreflightPostEventAccess() else { exit(2) }

let workspace = NSWorkspace.shared
func active() -> Int32? { workspace.frontmostApplication?.processIdentifier }
guard active() == from else { exit(3) }
let events = [true, false].map { down -> CGEvent in
    let event = CGEvent(keyboardEventSource: nil, virtualKey: key, keyDown: down)!
    event.flags = down ? [.maskControl, .maskAlternate, .maskCommand] : []
    return event
}
let start = DispatchTime.now().uptimeNanoseconds
for event in events { event.post(tap: .cghidEventTap) }
while true {
    RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.0005))
    let pid = active()
    let ms = Double(DispatchTime.now().uptimeNanoseconds - start) / 1e6
    if from == to {
        if let pid, pid != from { exit(4) }
        if ms >= 160 { print("0"); break }
    } else if pid == to {
        print(ms)
        break
    }
    if ms > 700 { exit(5) }
}
