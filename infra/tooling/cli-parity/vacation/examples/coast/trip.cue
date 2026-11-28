package coast

import "example.org/vacation-planner/planner"

vacation: planner.#Vacation & {
    name: "Coastal getaway"
    destination: "Shell Bay"
    travelers: 4
    nights: 4
    currency: "EUR"
    budgetCents: 120000
    lodging: {kind: "rental", name: "Dune Cottage", nightlyCents: 20000, bedrooms: 2}
    transport: {mode: "car", cents: 18000}
    activities: [{day: 5, title: "Harbor tour", cents: 7000}]
}
