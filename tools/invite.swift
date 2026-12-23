// Use the QR generator that ships with macOS. Two rows of modules fit in one line of terminal text.
import CoreImage
import Foundation

let filter = CIFilter(name: "CIQRCodeGenerator")!
filter.setValue(Data(CommandLine.arguments[1].utf8), forKey: "inputMessage")
let image = filter.outputImage!
let width = Int(image.extent.width)
var pixels = [UInt8](repeating: 255, count: width * width)
CIContext().render(image, toBitmap: &pixels, rowBytes: width, bounds: image.extent,
                   format: .L8, colorSpace: CGColorSpaceCreateDeviceGray())
func black(_ x: Int, _ y: Int) -> Int {
    guard (0..<width).contains(x), (0..<width).contains(y) else { return 0 }
    return pixels[y * width + x] < 128 ? 1 : 0
}
for y in stride(from: -4, to: width + 4, by: 2) {
    var row = "\u{1B}[30;47m"
    for x in -4..<(width + 4) {
        row += [" ", "▀", "▄", "█"][black(x, y) + 2 * black(x, y + 1)]
    }
    print(row + "\u{1B}[0m")
}
