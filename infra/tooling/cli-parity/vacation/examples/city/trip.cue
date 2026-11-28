package city

import "example.org/vacation-planner/planner"

vacation: planner.#Vacation & {
    name: "Museum weekend"
    destination: "Mapleport"
    travelers: 2
    nights: 2
    budgetCents: 60000
    lodging: {kind: "hotel", name: "Station Inn", nightlyCents: 15000, rooms: 1}
    transport: {mode: "train", cents: 12000}
}
