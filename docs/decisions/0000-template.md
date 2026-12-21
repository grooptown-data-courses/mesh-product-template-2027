# NNNN: <the decision, as a short sentence>

<!-- Copy this file to docs/decisions/0001-<slug>.md (then 0002, 0003): three records per pair (BRIEF §9), in your
pair's main repository. A decision of your pair (not a council decision: those go to decisions/ of the registry).
This file itself is not counted. COMPLETE EXAMPLE (invented pair a_energy of Mesh A):

# 0001: The output port is an hourly aggregate, not the half-hourly values

- **Date:** 2027-01-30 · **Who decided:** a_energy (both) · **Status:** accepted

Context: RTE éCO2mix gives one value every 30 minutes per region. a_air and a_health join on the hour; a 30-minute
table is twice as big (10 MB instead of 5) and every consumer would aggregate it the same way.

Options:
1. Publish the half-hourly values: no information lost; each consumer averages them, maybe wrongly (a sum of powers).
2. Publish an hourly mean with the number of values (`n_points`): what the consumers need, half the size; the
   half-hourly values stay in our staging table.

Decision: option 2, with `n_points` so that a consumer sees an incomplete hour.

Consequences: a consumer that needs 30 minutes asks for a second output port by an issue; the contract says "mean of
the half-hourly values" in `usage`; the quality rule `n_points between 1 and 2` runs in CI.
-->

- **Date:** YYYY-MM-DD · **Who decided:** <pair id> · **Status:** proposed | accepted | replaced by NNNN

Context: <what forces the decision, in this project, with numbers if you have them>

Options:
1. <option, what it gives, what it costs>
2. <the rejected alternative, why it was tempting>

Decision: <the option chosen, and the reason from this case>

Consequences: <what changes for you and your consumers, which check enforces it>
