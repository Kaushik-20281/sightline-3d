from __future__ import annotations

from sightline.domain.spatial import VenueEdge, VenueNode

VENUES: dict[str, dict[str, object]] = {
    "metro_concourse": {
        "title": "Central Metro Interchange Concourse (40m x 30m)",
        "width_m": 40.0,
        "depth_m": 30.0,
        "pixel_quad": ((180.0, 120.0), (1100.0, 120.0), (1260.0, 700.0), (20.0, 700.0)),
        "world_quad": ((-20.0, 30.0), (20.0, 30.0), (20.0, 0.0), (-20.0, 0.0)),
        "nodes": [
            VenueNode("PLATFORM_N", "North Platform", -12.0, 24.0, capacity=45),
            VenueNode("PLATFORM_E", "East Platform", 12.0, 24.0, capacity=45),
            VenueNode("CENTRAL_HUB", "Central Ticket Hall", 0.0, 15.0, capacity=60),
            VenueNode("WEST_CORRIDOR", "West Concourse", -14.0, 10.0, capacity=35),
            VenueNode("EXIT_ALPHA", "Gate Alpha (South-West)", -12.0, 2.0, capacity=80, is_exit=True),
            VenueNode("EXIT_BETA", "Gate Beta (South-East)", 12.0, 2.0, capacity=80, is_exit=True),
        ],
        "edges": [
            VenueEdge("PLATFORM_N", "CENTRAL_HUB", 15.0),
            VenueEdge("PLATFORM_N", "WEST_CORRIDOR", 14.2),
            VenueEdge("PLATFORM_E", "CENTRAL_HUB", 15.0),
            VenueEdge("CENTRAL_HUB", "WEST_CORRIDOR", 14.9),
            VenueEdge("CENTRAL_HUB", "EXIT_ALPHA", 17.7),
            VenueEdge("CENTRAL_HUB", "EXIT_BETA", 17.7),
            VenueEdge("WEST_CORRIDOR", "EXIT_ALPHA", 8.2),
        ],
    },
    "stadium_exit": {
        "title": "Arena Lower Bowl & Gate Plaza (50m x 40m)",
        "width_m": 50.0,
        "depth_m": 40.0,
        "pixel_quad": ((200.0, 100.0), (1080.0, 100.0), (1250.0, 710.0), (30.0, 710.0)),
        "world_quad": ((-25.0, 40.0), (25.0, 40.0), (25.0, 0.0), (-25.0, 0.0)),
        "nodes": [
            VenueNode("SECTOR_A", "Tier-A Tunnel", -15.0, 32.0, capacity=50),
            VenueNode("SECTOR_B", "Tier-B Tunnel", 15.0, 32.0, capacity=50),
            VenueNode("PLAZA_CORE", "Main Ring Plaza", 0.0, 20.0, capacity=70),
            VenueNode("EXIT_NORTH", "North Emergency Gate", -18.0, 5.0, capacity=90, is_exit=True),
            VenueNode("EXIT_SOUTH", "South Main Exit", 18.0, 5.0, capacity=90, is_exit=True),
        ],
        "edges": [
            VenueEdge("SECTOR_A", "PLAZA_CORE", 19.2),
            VenueEdge("SECTOR_B", "PLAZA_CORE", 19.2),
            VenueEdge("SECTOR_A", "EXIT_NORTH", 27.2),
            VenueEdge("PLAZA_CORE", "EXIT_NORTH", 23.4),
            VenueEdge("PLAZA_CORE", "EXIT_SOUTH", 23.4),
        ],
    },
}