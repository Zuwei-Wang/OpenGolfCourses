import Foundation

/// Read the extracted package locally. A consumer can supply its own Decodable card type.
struct OpenGolfCourses {
    struct Manifest: Decodable {
        let version: Int
        let revision: String
        let sha256: [String: String]
    }

    struct Summary: Decodable, Identifiable {
        struct Point: Decodable {
            let latitude, longitude: Double
            let precision: String
        }
        let id, name, address, code, region, cityId, sha256: String
        let mapPoint: Point?
        let complete: Bool
        let routeCount: Int
    }

    let folder: URL

    func load<T: Decodable>(_ type: T.Type) throws -> [T] {
        let url = folder.appendingPathComponent("catalog.json")
        return try JSONDecoder().decode([T].self, from: Data(contentsOf: url))
    }

    func index() throws -> [Summary] {
        let url = folder.appendingPathComponent("clubs.json")
        return try JSONDecoder().decode([Summary].self, from: Data(contentsOf: url))
    }

    func manifest() throws -> Manifest {
        let url = folder.appendingPathComponent("manifest.json")
        return try JSONDecoder().decode(Manifest.self, from: Data(contentsOf: url))
    }
}
