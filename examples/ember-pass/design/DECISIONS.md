# Design decisions

Generated from `decisions.json`. Do not edit by hand.

## Current values

| Parameter | Value | Last changed | Why |
|---|---|---|---|
| lampmage_hp | 29 | 2027-01-01 (DEC-007) | lets the armor-piercing counter reach Warden before dying |
| scout_damage | 1d6+2 | 2027-01-01 (DEC-008) | small hits were almost fully absorbed by armor |
| warden_damage | 1d8+2 | 2027-01-01 (DEC-006) | Warden was 100% of an optimal field |
| warden_hp | 38 | 2027-01-01 (DEC-005) | Warden won 70% against Lampmage and 97% against Scout |

## Log

- DEC-009 2027-01-01  Random lantern upgrades for real money [rejected] - premium game; breaks pillar 1, light would no longer be the scarce thing
- DEC-008 2027-01-01  scout_damage: 1d6+1 -> 1d6+2 - small hits were almost fully absorbed by armor (source: simulation, units-v1)
- DEC-007 2027-01-01  lampmage_hp: 24 -> 29 - lets the armor-piercing counter reach Warden before dying (source: simulation, units-v1)
- DEC-006 2027-01-01  warden_damage: 1d8+3 -> 1d8+2 - Warden was 100% of an optimal field (source: simulation, units-v1)
- DEC-005 2027-01-01  warden_hp: 40 -> 38 - Warden won 70% against Lampmage and 97% against Scout (source: simulation, units-v1)
- DEC-004 2027-01-01  warden_hp: (new) -> 40 - first estimate
- DEC-003 2027-01-01  scout_damage: (new) -> 1d6+1 - first estimate
- DEC-002 2027-01-01  lampmage_hp: (new) -> 24 - first estimate
- DEC-001 2027-01-01  warden_damage: (new) -> 1d8+3 - first estimate
