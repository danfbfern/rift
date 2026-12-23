import AppKit
let app = NSApplication.shared
app.setActivationPolicy(.regular)
var style: NSWindow.StyleMask = [.titled, .closable, .miniaturizable]
if !CommandLine.arguments.contains("--fixed") { style.insert(.resizable) }
let window = NSWindow(contentRect: NSRect(x: 100, y: 100, width: 660, height: 480),styleMask: style,backing:.buffered,defer:false)
window.title = "Rift • Test column \(CommandLine.arguments.last!)"
window.isReleasedWhenClosed = false
window.center()
window.makeKeyAndOrderFront(nil)
app.activate(ignoringOtherApps:true)
DispatchQueue.main.asyncAfter(deadline:.now()+150) { app.terminate(nil) }
app.run()
