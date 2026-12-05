í## KCD Armour & Clothing – relational database (v4)

### How to use
Each sheet is one table. Dark-grey headers = data you edit. Mid-grey headers / light-grey cells = formulas. Blue text = a hand-set value or estimate you can change.
Foreign-key columns (ending _id) have drop-down validation. A lookup showing #NOT FOUND means the ID doesn't exist in the parent table.
Price, durability, weight and the three defence values on ItemStats are FORMULAS – change the Weights, Material, MaterialThickness, DesignTier, Style or Item sheets, not ItemStats.

### Tables
BodyPart · Layer · Category · CategoryCoverage · Material · Rarity · Colour · MaterialColour · Thickness · MaterialThickness · Quality · DesignTier · Style · Item · ItemStats · ItemVariant · Weights · Calibration · Checks

### What's new in v4
Your 189-item list is imported (the item tree uses parent_item_id). Only LEAF items (those with no child items) get stats and variants: 154 leaves, 2,310 ItemStats rows, 61,485 variants. Parent items such as 'Cuirass' or 'Hauberk' are groups.
Item gained: style_id, area_m2, price_adj / durability_adj / defence_adj / weight_adj (all default 1.0), plus lookups full name, leaf?, grandparent_id.
New tables: DesignTier (Munitions < Standard < Noble < Master) and Style (Milanese, Nuremburg, … each linked to a tier). Tier factors are derived from the rank, not typed.
Material gained: price_per_kg, labour_per_m2, base_durability, def_stab / def_slash / def_bludgeon, price_quality_step, ref_area_m2. MaterialThickness gained areal_density_kg_m2 and is_reference.
Weights holds every exponent and step ratio. Calibration compares the model to your anchors; Checks counts missing rows.

### The equations
$T =$ areal density(material, thickness) / areal density(material, reference thickness)     
$Q_x =$ step<sup>(quality_id − 4)</sup>  
Tier Factor $=$ step<sup>(tier rank − default tier rank)</sup>

$mass_kg  = area^{wA} * areal density^{wD} * Q_{mass}^{wQ} * tierMass^{wT} * mass adj$

$price = (wM * weight * price/kg + wL * area * labour/m2 * T^{wTl})$
                $(material price step^{(quality − 4)})^{wQ}(tierPrice^{wT} * price adj)$

$durability = base durability * T^{wT_{d}} * Q_{dur}^{wQ} * tierDur^{wT} * \frac{area}{ref area}^{wA} * durability adj$

$defence_d  = base def d * T^{wT_{d(d)}} * Q_{def}^{wQ} * tierDef^{wT} * \frac{area}{ref area}^{wA} * defence adj$      
(d = stab, slash, bludgeon; separate thickness weight per type)

Price quality step is per material (cloth 1.34, maille 1.52, plate 1.8, leather 2.0) because crude-to-masterwork spreads differ: a gambeson ranges about 25 → 80 Gr, boots about 12 → 200 Gr.

### Calibration status
Fitted exactly: Hauberk Long-sleeved (6mm, Refined) and Noble cuirass (16 ga, Refined) on all six stats; Nuremburg cuirass 18 ga Fine on stab/slash/bludgeon; Gambeson Long Masterwork 80 Gr; Riding boots Masterwork 200 Gr.
Within your ranges: crude gambeson 15–35, crude boots 5–20, crude hauberk about 200, crude Standard-tier cuirass 200–300.
PLACEHOLDERS (no anchors yet): cloth, leather, scale and brigandine durability and defence, brigandine/scale price and weight (derived as fractions of plate), all area_m2 values, the price split between material and labour, Style → tier assignments.

### Things I noticed in your data
Items 114 and 120 are both 'Brigandine' in category Vambraces (120 has the child styles; 114 has none) – possibly a duplicate.
Item 126 'Brigandine' (Gauntlets) has material Plate but its children (130–132) are material Brigandine. 'Nuremburg' is spelled without the 'e' in Nuremberg – kept as you typed it.
Gauntlet item 124 'Maille' is a leaf with material Maille; item 61 'Plate' in category Soles is a leaf.

### Weights Sheet
First Three Values: Reference points
q_dur->t_wt: Step ratio per quality level / per design-tier rank (>1 = increases the stat as quality/tier rises)
wt_area->de_area: Weighting exponents: stat = base x factor^weight. 1 = full effect, 0 = ignore, 2 = double effect in log terms

### Assumptions
    1. Anchors use these items: Hauberk Long-sleeved (full length, full arms), Noble cuirass, Nuremburg cuirass as the munitions grade, Gambeson Long, Riding boots.
    2. Munitions is a design TIER; 18 gauge is a THICKNESS. A munitions-grade piece is a Style on the Munitions tier at whatever thickness you choose.
    3. Colour changes price only (cost_modifier); stats come from item + thickness + quality + tier.
    4. Spreadsheets can't enforce composite foreign keys; ItemVariant is generated from valid combinations and Checks counts any missing rows. Re-ask Claude to regenerate after you add items, thicknesses or colours.
