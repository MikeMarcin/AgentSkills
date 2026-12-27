// Run with swift check-macos.swift ICON.icns|BUNDLE.app NEW_DIRECTORY [--dark-tile]
import AppKit
import Foundation

struct CheckError: LocalizedError {
    let message: String
    init(_ message: String) { self.message = message }
    var errorDescription: String? { message }
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(2)
}

let args = Array(CommandLine.arguments.dropFirst())
guard args.count == 2 || (args.count == 3 && args[2] == "--dark-tile") else {
    fail("Usage: swift check-macos.swift ICON.icns|BUNDLE.app NEW_DIRECTORY [--dark-tile]")
}
let files = FileManager.default
let input = URL(fileURLWithPath: args[0]).standardizedFileURL
let output = URL(fileURLWithPath: args[1]).standardizedFileURL
let scratch = files.temporaryDirectory.appendingPathComponent(UUID().uuidString)

func bundleForIcon() throws -> URL {
    if input.pathExtension == "app" {
        guard let bundle = Bundle(url: input), bundle.executableURL != nil else {
            throw CheckError("Missing app bundle or executable")
        }
        if bundle.object(forInfoDictionaryKey: "CFBundleIconName") == nil {
            guard let name = bundle.object(forInfoDictionaryKey: "CFBundleIconFile") as? String,
                  bundle.url(forResource: name, withExtension: name.hasSuffix(".icns") ? nil : "icns") != nil else {
                throw CheckError("Missing icon declaration or bundled icon")
            }
        }
        return input
    }
    guard input.pathExtension == "icns", NSImage(contentsOf: input) != nil else {
        throw CheckError("Expected a readable ICNS or macOS app")
    }
    // Resolve through Icon Services. Drawing the ICNS directly misses system backplates.
    let app = scratch.appendingPathComponent("IconTest.app")
    let contents = app.appendingPathComponent("Contents")
    try files.createDirectory(at: contents.appendingPathComponent("Resources"), withIntermediateDirectories: true)
    try files.createDirectory(at: contents.appendingPathComponent("MacOS"), withIntermediateDirectories: true)
    try files.copyItem(at: URL(fileURLWithPath: "/usr/bin/true"), to: contents.appendingPathComponent("MacOS/IconTest"))
    try files.copyItem(at: input, to: contents.appendingPathComponent("Resources/Icon.icns"))
    let info = ["CFBundleIdentifier": "local.icon-test." + UUID().uuidString,
                "CFBundleIconFile": "Icon.icns", "CFBundlePackageType": "APPL",
                "CFBundleExecutable": "IconTest", "CFBundleName": "IconTest", "CFBundleVersion": "1"]
    let data = try PropertyListSerialization.data(fromPropertyList: info, format: .xml, options: 0)
    try data.write(to: contents.appendingPathComponent("Info.plist"))
    return app
}

func export(_ source: NSImage, points: Int, scale: Int) throws -> Bool {
    let width = points * scale
    let rect = NSRect(x: 0, y: 0, width: points, height: points)
    guard let image = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: width, pixelsHigh: width,
            bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
            colorSpaceName: .deviceRGB, bytesPerRow: width * 4, bitsPerPixel: 32) else { throw CheckError("Bitmap creation failed") }
    source.size = rect.size
    image.size = rect.size
    guard let context = NSGraphicsContext(bitmapImageRep: image) else { throw CheckError("Missing drawing context") }
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = context
    source.draw(in: rect, from: .zero, operation: .copy, fraction: 1)
    NSGraphicsContext.restoreGraphicsState()
    let name = "\(points)pt@\(scale)x.png"
    guard let png = image.representation(using: .png, properties: [:]), let bytes = image.bitmapData else {
        throw CheckError("Icon render failed")
    }
    try png.write(to: output.appendingPathComponent(name))
    guard args.contains("--dark-tile") else {
        print(name)
        return false
    }
    // Check the first opaque pixel along four midlines, skipping the system shadow.
    let mid = width / 2
    var pale = 0
    for (origin, step) in [(mid * width, 1), (mid * width + width - 1, -1),
                           (mid, width), (width * (width - 1) + mid, -width)] {
        guard let pixel = (0..<mid).lazy.map({ (origin + $0 * step) * 4 }).first(where: { bytes[$0 + 3] >= 200 })
            else { throw CheckError("Missing opaque icon body in \(name)") }
        let rgb = (0...2).map { Int(bytes[pixel + $0]) }
        let low = rgb.min()!, high = rgb.max()!
        if low >= 140 && high - low < 30 { pale += 1 }
    }
    print("\(name)  \(pale)/4 pale edges")
    return pale >= 3
}

func run() throws -> Bool {
    defer { if input.pathExtension == "icns" { try? files.removeItem(at: scratch) } }
    let app = try bundleForIcon()
    try files.createDirectory(at: output, withIntermediateDirectories: false)
    let source = NSWorkspace.shared.icon(forFile: app.path)
    print(ProcessInfo.processInfo.operatingSystemVersionString, input.lastPathComponent)
    var suspect = false
    for size in [16, 18, 20, 22, 24, 28, 32, 36, 40, 48, 64, 128, 256, 512] {
        for scale in 1...2 {
            if try export(source, points: size, scale: scale) { suspect = true }
        }
    }
    return suspect
}
do {
    if try run() {
        FileHandle.standardError.write(Data("Possible system backing on a dark tile. Inspect the renders.\n".utf8))
        exit(1)
    }
} catch {
    fail(error.localizedDescription)
}
