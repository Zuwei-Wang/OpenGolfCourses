import Foundation

/// Independent contract test for a scorecard consumer. Run against generated JSON in CI.
private struct Card: Decodable {
    struct Location: Decodable { let latitude, longitude: Double }
    struct Rating: Decodable { let group: String; let courseRating: Double; let slopeRating: Int }
    struct Tee: Decodable {
        let id, name: String
        let color: String?
        let yards: [Int?]
        let ratings: [Rating]
        let nineHoleRatings: [Nine]?
        struct Nine: Decodable { let group: String?; let courseRating: Double; let slopeRating: Int }
    }
    struct Route: Decodable {
        let id, name: String
        let pars, strokeIndex: [Int]
        let tees: [Tee]
    }
    let id, name, address: String
    let location: Location?
    let routes: [Route]
}

private struct SharedCourse: Decodable {
    struct Tee: Decodable {
        let tee: String
        let yards, strokeIndex: [Int]?
        let courseRating: Double?
        let slopeRating: Int?
    }
    let format, name: String
    let version: Int
    let pars, strokeIndex: [Int]
    let parConfirmed: [Bool]
    let isShortCourse: Bool?
    let tees: [Tee]
}

@main
struct CheckCatalog {
    static func main() throws {
        let pack = OpenGolfCourses(folder: URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true))
        let manifest = try pack.manifest()
        let clubs = try pack.index()
        precondition(manifest.version == 1 && !clubs.isEmpty)
        let cards = try pack.load(Card.self)
        precondition(clubs.count == cards.count)
        for (club,card) in zip(clubs,cards) {
            precondition(card.id == club.id && card.routes.count == club.routeCount)
            precondition((card.location != nil) == (club.mapPoint?.precision == "club"))
            for route in card.routes {
                precondition(route.pars.allSatisfy { (3...5).contains($0) })
                precondition(Set(route.tees.map(\.id)).count == route.tees.count)
                for tee in route.tees {
                    precondition(tee.yards.count == route.pars.count)
                    precondition(tee.yards.compactMap { $0 }.allSatisfy { (1...999).contains($0) })
                    precondition(Set(tee.ratings.map(\.group)).count == tee.ratings.count)
                    precondition(tee.ratings.allSatisfy { (50...90).contains($0.courseRating) })
                }
            }
        }
        let files = manifest.sha256.keys.filter { $0.hasSuffix(".swingcourse") }
        precondition(files.count >= clubs.reduce(0) { $0 + $1.routeCount })
        for path in files {
            let data = try Data(contentsOf: pack.folder.appendingPathComponent(path))
            let file = try JSONDecoder().decode(SharedCourse.self, from: data)
            precondition(file.version == 1 && file.format == "swingplus.course")
            precondition((1...18).contains(file.pars.count) && !file.name.isEmpty)
            precondition(file.parConfirmed.count == file.pars.count)
            precondition(Set(file.tees.map(\.tee)).count == file.tees.count)
            for tee in file.tees {
                if let yards = tee.yards { precondition(yards.count == file.pars.count) }
                if let rating = tee.courseRating {
                    precondition((file.pars.count == 9 && rating > 0 && rating < 50) || (50...90).contains(rating))
                }
            }
        }
        print("Verified \(files.count) SwingPlus course files")
        print("Decoded \(clubs.count) clubs with Swift")
    }
}
