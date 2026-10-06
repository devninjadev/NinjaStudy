import Foundation
import PDFKit
import Vision
import AppKit

// Read-only PDF OCR. One page per invocation bounds memory and failure scope.
@main struct AppleDocumentOCR {
    static func region(_ value: NormalizedRegion) throws -> Any {
        value.normalizedPoints.map { [Double($0.x), Double($0.y)] }
    }
    static func container(_ value: DocumentObservation.Container) throws -> [String: Any] {
        // Container's synthesized Codable only stores region on this SDK.
        // Export content explicitly so JSON retains the recognized structure.
        return ["text": value.text.transcript, "region": try region(value.boundingRegion),
            "paragraphs": try value.paragraphs.map { ["text": $0.transcript, "region": try region($0.boundingRegion)] },
            "tables": try value.tables.map { table in
                ["region": try region(table.boundingRegion), "rows": try table.rows.map { row in
                    try row.map { cell in
                        ["row_range": [cell.rowRange.lowerBound, cell.rowRange.upperBound],
                         "column_range": [cell.columnRange.lowerBound, cell.columnRange.upperBound],
                         "text": cell.content.text.transcript,
                         "region": try region(cell.content.boundingRegion)] as [String: Any]
                    }
                }] as [String: Any]
            },
            "lists": try value.lists.map { list in
                list.items.map { item in ["marker": item.markerString, "text": item.itemString] }
            }]
    }
    static func main() async {
        do {
            let args = CommandLine.arguments
            guard args.count >= 4, let number = Int(args[2]), number > 0 else {
                throw NSError(domain: "Usage: apple-document-ocr PDF PAGE OUTPUT.json [documents|text]", code: 2)
            }
            let mode = args.count > 4 ? args[4] : "documents"
            guard ["documents", "text"].contains(mode),
                  let pdf = PDFDocument(url: URL(fileURLWithPath: args[1])),
                  let page = pdf.page(at: number - 1) else {
                throw NSError(domain: "Invalid mode, PDF or page", code: 2)
            }
            let start = Date()
            let bounds = page.bounds(for: .mediaBox)
            let scale = 300.0 / 72.0
            let size = NSSize(width: bounds.width * scale, height: bounds.height * scale)
            let bitmap = page.thumbnail(of: size, for: .mediaBox)
            var rect = CGRect(origin: .zero, size: bitmap.size)
            guard let image = bitmap.cgImage(forProposedRect: &rect, context: nil, hints: nil) else {
                throw NSError(domain: "PDF rendering failed", code: 3)
            }
            var result: [String: Any] = ["source": URL(fileURLWithPath: args[1]).standardized.path,
                "page": number, "engine": "Apple Vision " + mode, "dpi": 300,
                "os": ProcessInfo.processInfo.operatingSystemVersionString,
                "image_width": image.width, "image_height": image.height,
                "ocr_performed": true, "languages": ["ko-KR", "en-US"]]
            if mode == "documents" {
                var request = RecognizeDocumentsRequest()
                request.textRecognitionOptions.recognitionLanguages = [Locale.Language(identifier: "ko-KR"), Locale.Language(identifier: "en-US")]
                request.textRecognitionOptions.automaticallyDetectLanguage = true
                let observations = try await request.perform(on: image)
                result["text"] = observations.map { $0.document.text.transcript }.joined(separator: "\n\n")
                result["documents"] = try observations.map { try container($0.document) }
                result["supported_languages"] = request.supportedRecognitionLanguages.map { $0.minimalIdentifier }
            } else {
                let request = VNRecognizeTextRequest()
                request.recognitionLevel = .accurate
                request.recognitionLanguages = ["ko-KR", "en-US"]
                request.automaticallyDetectsLanguage = true
                try VNImageRequestHandler(cgImage: image).perform([request])
                let lines = (request.results ?? []).compactMap { observation -> [String: Any]? in
                    guard let text = observation.topCandidates(1).first else { return nil }
                    let b = observation.boundingBox
                    return ["text": text.string, "confidence": text.confidence,
                            "box": [b.minX, b.minY, b.width, b.height]]
                }
                result["text"] = lines.compactMap { $0["text"] as? String }.joined(separator: "\n")
                result["lines"] = lines
                result["supported_languages"] = try request.supportedRecognitionLanguages()
            }
            result["seconds"] = Date().timeIntervalSince(start)
            let data = try JSONSerialization.data(withJSONObject: result, options: [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes])
            try data.write(to: URL(fileURLWithPath: args[3]), options: .atomic)
            print("Saved page \(number): \(args[3])")
        } catch {
            FileHandle.standardError.write(Data("\(error)\n".utf8))
            exit(1)
        }
    }
}
