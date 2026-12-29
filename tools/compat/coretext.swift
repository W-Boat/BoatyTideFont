// macOS: swift tools/compat/coretext.swift build
import Foundation
import CoreGraphics
import CoreText

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data("CoreText: \(message)\n".utf8))
    exit(1)
}

guard CommandLine.arguments.count == 2 else { fail("expected the build directory") }
let build = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
    .deletingLastPathComponent().deletingLastPathComponent()
let version = try String(contentsOf: root.appendingPathComponent("VERSION"), encoding: .utf8)
    .trimmingCharacters(in: .whitespacesAndNewlines)
let em: CGFloat = 64
let sample = "舟汐体風𠮷あアA7∑∞".unicodeScalars

func load(_ style: String) -> CTFont {
    let folder = style == "Grade" ? "Variable" : "TTF"
    let name = "BoatyTide-\(style)"
    let url = build.appendingPathComponent("\(folder)/\(name).ttf")
    guard let provider = CGDataProvider(url: url as CFURL),
          let face = CGFont(provider), let ps = face.postScriptName else {
        fail("cannot load \(url.path)")
    }
    // No process registration or family-name lookup, even for the variable font.
    let font = CTFontCreateWithGraphicsFont(face, em, nil, nil)
    guard ps as String == name,
          let revision = CTFontCopyName(font, kCTFontVersionNameKey),
          revision as String == "Version \(version)" else {
        fail("\(url.path) expected \(name) v\(version), got \(ps) \(CTFontCopyDisplayName(font))")
    }
    guard CTFontGetGlyphCount(font) >= 35000 else { fail("\(name) appears to be a subset") }
    let axes = CTFontCopyVariationAxes(font) as? [NSDictionary] ?? []
    if style == "Grade" {
        guard axes.count == 1, let axis = axes.first,
              (axis[kCTFontVariationAxisIdentifierKey] as? NSNumber)?.intValue == 0x47524144,
              (axis[kCTFontVariationAxisMinimumValueKey] as? NSNumber)?.doubleValue == -30,
              (axis[kCTFontVariationAxisDefaultValueKey] as? NSNumber)?.doubleValue == 0,
              (axis[kCTFontVariationAxisMaximumValueKey] as? NSNumber)?.doubleValue == 30 else {
            fail("\(name) expected GRAD -30/0/30, got \(axes)")
        }
    } else if !axes.isEmpty {
        fail("\(name) unexpectedly variable")
    }
    return font
}

func advances(_ font: CTFont) -> [CGSize] {
    let count = CTFontGetGlyphCount(font)
    let ids = (0..<count).map { CGGlyph($0) }
    var widths = [CGSize](repeating: .zero, count: count)
    _ = CTFontGetAdvancesForGlyphs(font, .horizontal, ids, &widths, count)
    return widths
}

func render(_ font: CTFont, _ scalar: Unicode.Scalar, _ label: String) -> Int {
    // Map one scalar at a time. Extension B occupies two UTF-16 code units.
    let units = Array(String(scalar).utf16)
    var ids = [CGGlyph](repeating: 0, count: units.count)
    _ = CTFontGetGlyphsForCharacters(font, units, &ids, units.count)
    guard let glyph = ids.first(where: { $0 != 0 }), Int(glyph) < CTFontGetGlyphCount(font) else {
        fail("\(label) missing glyph")
    }
    let width = CTFontGetAdvancesForGlyphs(font, .horizontal, [glyph], nil, 1)
    guard width > 0, scalar.value < 0x3000 || abs(width - em) < 0.01 else {
        fail("\(label) unexpected advance \(width) at \(em) pt")
    }
    guard let context = CGContext(data: nil, width: 96, height: 96, bitsPerComponent: 8,
                                  bytesPerRow: 96, space: CGColorSpaceCreateDeviceGray(),
                                  bitmapInfo: CGImageAlphaInfo.none.rawValue),
          let data = context.data else { fail("cannot create bitmap") }
    context.setFillColor(gray: 0, alpha: 1)
    context.fill(CGRect(x: 0, y: 0, width: 96, height: 96))
    context.setFillColor(gray: 1, alpha: 1)
    CTFontDrawGlyphs(font, [glyph], [CGPoint(x: 16, y: 22)], 1, context)
    let ink = withExtendedLifetime(context) {
        UnsafeRawBufferPointer(start: data, count: 96 * 96).reduce(0) { $0 + ($1 == 0 ? 0 : 1) }
    }
    guard ink >= 20 else { fail("\(label) blank rendering (\(ink) pixels)") }
    return ink
}

var regular = [CGSize]()
for style in ["Light", "Regular", "Medium", "SemiBold", "Bold", "Grade"] {
    let font = load(style)
    let count = CTFontGetGlyphCount(font)
    var ink = 0
    for scalar in sample {
        let label = String(format: "U+%04X", scalar.value)
        ink += render(font, scalar, "\(style) \(label)")
    }
    if style == "Regular" { regular = advances(font) }
    if style == "Grade" {
        guard count == regular.count else { fail("Grade glyph count differs from Regular") }
        let grade = advances(font)
        for i in regular.indices where abs(regular[i].width - grade[i].width) >= 0.01 {
            fail("Grade changed advance of glyph \(i)")
        }
        print("CoreText matched all \(count) Grade default advances to Regular")
    }
    print("CoreText BoatyTide-\(style) \(version) glyphs=\(count) drawn=\(sample.count) pixels=\(ink)")
}
