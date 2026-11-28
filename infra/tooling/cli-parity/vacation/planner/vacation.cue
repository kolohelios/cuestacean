package planner

import (
    "list"
    "example.org/vacation-planner/platform"
)

#Lodging: {
    name: string & !=""
    nightlyCents: platform.#NightlyRate
    {kind: "hotel", rooms: int & >=1 & <=4} |
    {kind: "rental", bedrooms: int & >=1 & <=6}
}

#Activity: {
    day: int & >=1
    title: string & !=""
    cents: int & >=0 & <=100000
}

#Vacation: {
    name: string & !=""
    destination: string & !=""
    travelers: int & >=1 & <=8
    nights: int & >=1 & <=21
    currency: *"USD" | platform.#Currency
    budgetCents: platform.#TripBudget
    lodging: #Lodging
    transport: {
        mode: "train" | "car" | "flight"
        cents: int & >=0 & <=500000
    }

    let LastDay = nights + 1
    activities: [...(#Activity & {day: <=LastDay})]

    totalCents: lodging.nightlyCents * nights + transport.cents +
        list.Sum([for activity in activities {activity.cents}])
    totalCents: <=budgetCents
}
