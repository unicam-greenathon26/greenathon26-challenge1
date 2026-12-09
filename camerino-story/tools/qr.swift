// usage: swift qr.swift <url> <out.png>   — makes a QR code PNG with macOS's built-in generator, then reads it back
import CoreImage
import AppKit

let args = CommandLine.arguments
guard args.count == 3 else { print("usage: qr.swift <url> <out.png>"); exit(1) }
let url = args[1], out = args[2]

let gen = CIFilter(name: "CIQRCodeGenerator")!
gen.setValue(url.data(using: .utf8)!, forKey: "inputMessage")
gen.setValue("Q", forKey: "inputCorrectionLevel")          // 25% of the code can be damaged or covered
let code = gen.outputImage!
let modules = code.extent.width                            // includes Apple's 1-module margin
let scale = (1600 / modules).rounded(.down)
let scaled = code.transformed(by: CGAffineTransform(scaleX: scale, y: scale))
let quiet = 3 * scale                                      // total quiet zone = 4 modules
let size = scaled.extent.width + 2 * quiet
let ctx = CIContext()
let cg = ctx.createCGImage(scaled, from: scaled.extent)!
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(size), pixelsHigh: Int(size), bitsPerSample: 8,
                           samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
let g = NSGraphicsContext.current!.cgContext
g.setFillColor(NSColor.white.cgColor); g.fill(CGRect(x: 0, y: 0, width: size, height: size))
g.interpolationQuality = .none
g.draw(cg, in: CGRect(x: quiet, y: quiet, width: scaled.extent.width, height: scaled.extent.height))
g.flush()
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: out))

// read it back
let img = CIImage(contentsOf: URL(fileURLWithPath: out))!
let det = CIDetector(ofType: CIDetectorTypeQRCode, context: nil, options: [CIDetectorAccuracy: CIDetectorAccuracyHigh])!
let found = det.features(in: img).compactMap { ($0 as? CIQRCodeFeature)?.messageString }
print("size: \(Int(size)) px, modules: \(Int(modules) - 2)")
print("decoded: \(found.first ?? "NOTHING")")
exit(found.first == url ? 0 : 2)
