# -*- coding: utf-8 -*-
"""Данные игры: предметы, рецепты, станции крафта, лут, биомы, мобы, боссы.
Чистый Python — модуль импортируется и тестируется без pygame."""

# ------------------------------------------------------------------ предметы
# key: (название, спрайт, стак, тип, параметры)
ITEMS = {
    # ресурсы
    "log":        ("Бревно", "items/log", 99, "res", {}),
    "log_jungle": ("Бревно джунглей", "items/log_jungle", 99, "res", {}),
    "log_frozen": ("Мёрзлое бревно", "items/log_frozen", 99, "res", {}),
    "plank":      ("Доска", "items/plank", 99, "res", {}),
    "stone":      ("Камень", "items/stone", 99, "res", {}),
    "ore_copper": ("Медная руда", "items/ore_copper", 99, "res", {}),
    "ore_iron":   ("Железная руда", "items/ore_iron", 99, "res", {}),
    "ore_gold":   ("Золотая руда", "items/ore_gold", 99, "res", {}),
    "ore_diamond": ("Алмазная руда", "items/ore_diamond", 99, "res", {}),
    "ingot_copper": ("Медный слиток", "items/ingot_copper", 99, "res", {}),
    "ingot_iron": ("Железный слиток", "items/ingot_iron", 99, "res", {}),
    "ingot_gold": ("Золотой слиток", "items/ingot_gold", 99, "res", {}),
    "gem_diamond": ("Алмаз", "items/gem_diamond", 99, "res", {}),
    "gem_ruby":   ("Рубин", "items/gem_ruby", 99, "res", {}),
    "gem_sapphire": ("Сапфир", "items/gem_sapphire", 99, "res", {}),
    "gem_emerald": ("Изумруд", "items/gem_emerald", 99, "res", {}),
    "gem_amethyst": ("Аметист", "items/gem_amethyst", 99, "res", {}),
    "crystal":    ("Кристалл", "items/crystal", 99, "res", {}),
    "frost_shard": ("Осколок льда", "items/frost_shard", 99, "res", {}),
    "ember":      ("Тлеющий уголь", "items/ember", 99, "res", {}),
    "hide":       ("Шкура", "items/hide", 99, "res", {}),
    "bone":       ("Кость", "items/bone", 99, "res", {}),
    "silk":       ("Паутина", "items/silk", 99, "res", {}),
    "gel_green":  ("Зелёный гель", "items/gel_green", 99, "res", {}),
    "gel_blue":   ("Синий гель", "items/gel_blue", 99, "res", {}),
    "gel_void":   ("Гель пустоты", "items/gel_void", 99, "res", {}),
    "coin":       ("Монета", "items/coin", 999, "res", {}),
    "fertilizer": ("Удобрение", "items/fertilizer", 99, "res", {}),
    "key_shard":  ("Осколок ключа", "items/scroll", 9, "res", {}),
    "key_gold":   ("Золотой ключ", "items/key_gold", 9, "key", {"tier": "gold"}),
    "key_diamond": ("Алмазный ключ", "items/key_diamond", 9, "key", {"tier": "diamond"}),
    # еда
    "wheat":  ("Пшеница", "items/wheat", 99, "food", {"hunger": 6}),
    "carrot": ("Морковь", "items/carrot", 99, "food", {"hunger": 10}),
    "pumpkin": ("Тыква", "items/pumpkin", 99, "food", {"hunger": 16}),
    "corn":   ("Кукуруза", "items/corn", 99, "food", {"hunger": 12}),
    "tomato": ("Томат", "items/tomato", 99, "food", {"hunger": 10}),
    "cabbage": ("Капуста", "items/cabbage", 99, "food", {"hunger": 12}),
    "apple":  ("Яблоко", "items/apple", 99, "food", {"hunger": 8, "sanity": 2}),
    "egg":    ("Яйцо", "items/egg", 99, "food", {"hunger": 6}),
    "milk":   ("Молоко", "items/milk", 20, "food", {"hunger": 8, "sanity": 4}),
    "cheese": ("Сыр", "items/cheese", 40, "food", {"hunger": 18, "sanity": 4}),
    "bread":  ("Хлеб", "items/bread", 40, "food", {"hunger": 24}),
    "fish":   ("Рыба", "items/fish", 40, "food", {"hunger": 10}),
    "meat":   ("Мясо", "items/meat", 40, "food", {"hunger": 12, "sanity": -3}),
    "meat_cooked": ("Жареное мясо", "items/meat_cooked", 40, "food",
                    {"hunger": 28, "hp": 8, "sanity": 3}),
    "honey":  ("Мёд", "items/honey", 40, "food", {"hunger": 12, "hp": 6}),
    "potion_health": ("Зелье лечения", "items/potion_health", 10, "potion", {"hp": 45}),
    "potion_stamina": ("Зелье бодрости", "items/potion_stamina", 10, "potion", {"stamina": 100}),
    "potion_sanity": ("Зелье рассудка", "items/potion_sanity", 10, "potion", {"sanity": 45}),
    "potion_mana": ("Зелье маны", "items/potion_mana", 10, "potion", {"mana": 60}),
    # семена
    "seed_wheat": ("Семена пшеницы", "items/seed_wheat", 99, "seed", {"crop": "wheat"}),
    "seed_carrot": ("Семена моркови", "items/seed_carrot", 99, "seed", {"crop": "carrot"}),
    "seed_pumpkin": ("Семена тыквы", "items/seed_pumpkin", 99, "seed", {"crop": "pumpkin"}),
    "seed_corn": ("Семена кукурузы", "items/seed_corn", 99, "seed", {"crop": "corn"}),
    "seed_tomato": ("Семена томата", "items/seed_tomato", 99, "seed", {"crop": "tomato"}),
    "seed_cabbage": ("Семена капусты", "items/seed_cabbage", 99, "seed", {"crop": "cabbage"}),
    # инструменты и оружие: dmg, range, speed(атак/сек), kind
    "axe_wood":   ("Топор", "weapons/axe_wood", 1, "tool", {"dmg": 10, "range": 40, "speed": 1.6,
                                                            "tool": "axe"}),
    "axe_battle": ("Боевой топор", "weapons/axe_battle", 1, "weapon", {"dmg": 26, "range": 44,
                                                                       "speed": 1.1, "tool": "axe"}),
    "pickaxe_wood": ("Простая кирка", "weapons/pickaxe_wood", 1, "tool",
                     {"dmg": 6, "range": 38, "speed": 1.4, "tool": "pick"}),
    "pickaxe_iron": ("Кирка", "weapons/pickaxe_iron", 1, "tool", {"dmg": 8, "range": 40, "speed": 1.5,
                                                                  "tool": "pick"}),
    "pickaxe_diamond": ("Алмазная кирка", "weapons/pickaxe_diamond", 1, "tool",
                        {"dmg": 14, "range": 44, "speed": 1.9, "tool": "pick", "power": 3}),
    "hoe_iron":  ("Тяпка", "weapons/hoe_iron", 1, "tool", {"dmg": 5, "range": 36, "speed": 1.6,
                                                           "tool": "hoe"}),
    "scythe_harvest": ("Коса", "weapons/scythe_harvest", 1, "tool", {"dmg": 14, "range": 48,
                                                                     "speed": 1.5, "tool": "scythe"}),
    "hammer_smith": ("Молот", "weapons/hammer_smith", 1, "tool", {"dmg": 12, "range": 38,
                                                                  "speed": 1.1, "tool": "hammer"}),
    "watering_can": ("Лейка", "weapons/watering_can", 1, "tool", {"dmg": 2, "range": 40,
                                                                  "speed": 1.4, "tool": "water"}),
    "fishing_rod": ("Удочка", "weapons/fishing_rod", 1, "tool", {"dmg": 2, "range": 40,
                                                                 "speed": 1.0, "tool": "fish"}),
    "pitchfork": ("Вилы", "weapons/pitchfork", 1, "weapon", {"dmg": 16, "range": 52, "speed": 1.3}),
    "sword_iron": ("Железный меч", "weapons/sword_iron", 1, "weapon", {"dmg": 18, "range": 42,
                                                                       "speed": 1.8}),
    "sword_steel": ("Стальной меч", "weapons/sword_steel", 1, "weapon", {"dmg": 26, "range": 44,
                                                                          "speed": 1.8}),
    "sword_gold": ("Золотой меч", "weapons/sword_gold", 1, "weapon", {"dmg": 32, "range": 44,
                                                                      "speed": 2.0}),
    "sword_flame": ("Пламенный меч", "weapons/sword_flame", 1, "weapon", {"dmg": 38, "range": 46,
                                                                          "speed": 1.9,
                                                                          "element": "fire"}),
    "sword_frost": ("Морозный меч", "weapons/sword_frost", 1, "weapon", {"dmg": 36, "range": 46,
                                                                          "speed": 1.9,
                                                                          "element": "frost"}),
    "sword_void": ("Меч пустоты", "weapons/sword_void", 1, "weapon", {"dmg": 46, "range": 48,
                                                                      "speed": 1.8, "element": "void"}),
    "sword_diamond": ("Алмазный меч", "weapons/sword_diamond", 1, "weapon", {"dmg": 54, "range": 50,
                                                                             "speed": 2.0}),
    "greatsword": ("Двуручник", "weapons/greatsword", 1, "weapon", {"dmg": 60, "range": 56,
                                                                    "speed": 0.9}),
    "dagger_bone": ("Костяной кинжал", "weapons/dagger_bone", 1, "weapon", {"dmg": 12, "range": 32,
                                                                            "speed": 3.0}),
    "spear_iron": ("Копьё", "weapons/spear_iron", 1, "weapon", {"dmg": 22, "range": 62, "speed": 1.2}),
    "spear_jungle": ("Копьё джунглей", "weapons/spear_jungle", 1, "weapon", {"dmg": 28, "range": 64,
                                                                             "speed": 1.3}),
    "warhammer": ("Боевой молот", "weapons/warhammer", 1, "weapon", {"dmg": 52, "range": 46,
                                                                     "speed": 0.8}),
    "mace_spiked": ("Булава", "weapons/mace_spiked", 1, "weapon", {"dmg": 34, "range": 42,
                                                                   "speed": 1.2}),
    "bow_hunter": ("Лук", "weapons/bow_hunter", 1, "ranged", {"dmg": 20, "range": 260, "speed": 1.4,
                                                              "proj": "arrow", "mana": 0}),
    "crossbow": ("Арбалет", "weapons/crossbow", 1, "ranged", {"dmg": 34, "range": 300, "speed": 0.9,
                                                              "proj": "arrow", "mana": 0}),
    # ---- посохи (магия, тратят ману) ----
    "staff_apprentice": ("Посох ученика", "weapons/staff_apprentice", 1, "staff",
                         {"dmg": 14, "range": 240, "speed": 1.8, "mana": 4, "element": "arcane"}),
    "staff_fire": ("Посох огня", "weapons/staff_fire", 1, "staff",
                   {"dmg": 30, "range": 260, "speed": 1.5, "mana": 8, "element": "fire", "burn": 6}),
    "staff_frost": ("Посох мороза", "weapons/staff_frost", 1, "staff",
                    {"dmg": 26, "range": 260, "speed": 1.6, "mana": 7, "element": "frost",
                     "slow": .45}),
    "staff_nature": ("Посох природы", "weapons/staff_nature", 1, "staff",
                     {"dmg": 22, "range": 240, "speed": 1.9, "mana": 6, "element": "nature",
                      "heal": 3}),
    "staff_void": ("Посох пустоты", "weapons/staff_void", 1, "staff",
                   {"dmg": 44, "range": 280, "speed": 1.3, "mana": 12, "element": "void",
                    "pierce": 2}),
    "staff_sun": ("Посох солнца", "weapons/staff_sun", 1, "staff",
                  {"dmg": 36, "range": 270, "speed": 1.5, "mana": 10, "element": "light",
                   "sanity": 1}),
    "staff_storm": ("Посох грозы", "weapons/staff_storm", 1, "staff",
                    {"dmg": 40, "range": 300, "speed": 1.2, "mana": 11, "element": "storm",
                     "chain": 2}),
    "staff_blood": ("Посох крови", "weapons/staff_blood", 1, "staff",
                    {"dmg": 48, "range": 250, "speed": 1.4, "mana": 6, "element": "blood",
                     "cost_hp": 3, "lifesteal": 6}),
    "staff_sand": ("Посох песков", "weapons/staff_sand", 1, "staff",
                   {"dmg": 32, "range": 250, "speed": 1.7, "mana": 8, "element": "sand"}),
    "staff_bog": ("Посох топи", "weapons/staff_bog", 1, "staff",
                  {"dmg": 34, "range": 240, "speed": 1.5, "mana": 9, "element": "poison",
                   "poison": 8}),
    "staff_crystal": ("Кристальный посох", "weapons/staff_crystal", 1, "staff",
                      {"dmg": 52, "range": 290, "speed": 1.5, "mana": 12, "element": "crystal",
                       "pierce": 3}),
    "staff_archmage": ("Посох архимага", "weapons/staff_archmage", 1, "staff",
                       {"dmg": 70, "range": 320, "speed": 1.6, "mana": 16, "element": "arcane",
                        "pierce": 4, "chain": 2}),
    # ---- защита ----
    "shield_wood": ("Деревянный щит", "weapons/shield_wood", 1, "shield", {"armor": 4}),
    "shield_iron": ("Железный щит", "weapons/shield_iron", 1, "shield", {"armor": 9}),
    "shield_royal": ("Королевский щит", "weapons/shield_royal", 1, "shield", {"armor": 16}),
    "torch": ("Факел", "weapons/torch", 20, "tool", {"dmg": 6, "range": 34, "speed": 1.6,
                                                     "light": 160, "tool": "torch"}),
    "lantern_item": ("Фонарь", "items/lantern_item", 1, "tool", {"dmg": 2, "range": 30,
                                                                 "speed": 1.0, "light": 220}),
    # ---- постройки (ставятся в мир) ----
    "b_workbench": ("Верстак", "buildings/workbench", 20, "place", {"obj": "workbench"}),
    "b_anvil": ("Наковальня", "buildings/anvil", 20, "place", {"obj": "anvil"}),
    "b_alchemy": ("Алхимический стол", "buildings/alchemy_table", 20, "place", {"obj": "alchemy"}),
    "b_pot": ("Котёл", "buildings/cooking_pot", 20, "place", {"obj": "pot"}),
    "b_campfire": ("Костёр", "buildings/campfire", 20, "place", {"obj": "campfire"}),
    "b_chest": ("Сундук", "buildings/chest_wood", 20, "place", {"obj": "chest"}),
    "b_fence": ("Забор", "buildings/fence_h", 99, "place", {"obj": "fence"}),
    "b_gate": ("Калитка", "buildings/fence_gate", 20, "place", {"obj": "gate"}),
    "b_torch": ("Факельный столб", "buildings/torch_stand", 40, "place", {"obj": "torch_stand"}),
    "b_bed": ("Кровать", "buildings/bed", 5, "place", {"obj": "bed"}),
    "b_scarecrow": ("Пугало", "buildings/scarecrow", 10, "place", {"obj": "scarecrow"}),
    "b_plot": ("Грядка", "buildings/crop_plot", 99, "place", {"obj": "plot"}),
    "b_wall_wood": ("Деревянная стена", "buildings/wood_wall", 99, "place", {"obj": "wall_wood"}),
    "b_wall_stone": ("Каменная стена", "buildings/stone_wall", 99, "place", {"obj": "wall_stone"}),
    "b_sign": ("Табличка", "buildings/sign", 20, "place", {"obj": "sign"}),
    "b_trough": ("Кормушка", "buildings/trough", 20, "place", {"obj": "trough"}),
    "b_market": ("Прилавок", "buildings/market_stall", 5, "place", {"obj": "market"}),
    "b_silo": ("Силос", "buildings/silo", 5, "place", {"obj": "silo"}),
    "b_barn": ("Амбар", "buildings/barn", 5, "place", {"obj": "barn"}),
    "b_well": ("Колодец", "buildings/well", 5, "place", {"obj": "well"}),
}

STATIONS = {
    "hand":      "Руками",
    "workbench": "Верстак",
    "anvil":     "Наковальня",
    "alchemy":   "Алхимический стол",
    "pot":       "Котёл",
    "campfire":  "Костёр",
}

# ------------------------------------------------------------------ рецепты
# (результат, кол-во, {ингредиент: кол-во}, станция)
RECIPES = [
    ("plank", 4, {"log": 1}, "hand"),
    ("b_campfire", 1, {"log": 2, "stone": 3}, "hand"),
    ("torch", 3, {"plank": 1, "ember": 1}, "hand"),
    ("b_workbench", 1, {"plank": 8, "log": 2}, "hand"),
    ("b_plot", 4, {"plank": 1}, "hand"),
    ("pickaxe_wood", 1, {"plank": 3, "stone": 3}, "hand"),
    ("b_sign", 1, {"plank": 4}, "workbench"),
    ("b_trough", 1, {"plank": 5}, "workbench"),
    ("b_market", 1, {"plank": 12, "log": 4}, "workbench"),
    ("axe_wood", 1, {"plank": 3, "stone": 2}, "workbench"),
    ("pickaxe_iron", 1, {"plank": 3, "ingot_iron": 2}, "workbench"),
    ("hoe_iron", 1, {"plank": 2, "ingot_iron": 1}, "workbench"),
    ("watering_can", 1, {"ingot_iron": 3}, "workbench"),
    ("fishing_rod", 1, {"plank": 3, "silk": 2}, "workbench"),
    ("scythe_harvest", 1, {"plank": 3, "ingot_iron": 3}, "workbench"),
    ("b_fence", 6, {"plank": 3}, "workbench"),
    ("b_gate", 1, {"plank": 4, "ingot_iron": 1}, "workbench"),
    ("b_chest", 1, {"plank": 8}, "workbench"),
    ("b_bed", 1, {"plank": 6, "silk": 4, "hide": 3}, "workbench"),
    ("b_torch", 1, {"plank": 2, "ember": 1}, "workbench"),
    ("b_scarecrow", 1, {"plank": 4, "wheat": 6}, "workbench"),
    ("b_wall_wood", 4, {"plank": 4}, "workbench"),
    ("b_wall_stone", 4, {"stone": 6}, "workbench"),
    ("b_silo", 1, {"plank": 12, "ingot_iron": 4}, "workbench"),
    ("b_barn", 1, {"plank": 24, "stone": 12, "ingot_iron": 6}, "workbench"),
    ("b_well", 1, {"stone": 16, "plank": 6}, "workbench"),
    ("b_anvil", 1, {"stone": 12, "ingot_iron": 6}, "workbench"),
    ("b_alchemy", 1, {"plank": 8, "gem_amethyst": 2, "stone": 6}, "workbench"),
    ("b_pot", 1, {"ingot_iron": 4, "stone": 6}, "workbench"),
    ("bow_hunter", 1, {"plank": 4, "silk": 3}, "workbench"),
    ("shield_wood", 1, {"plank": 6, "hide": 2}, "workbench"),
    ("staff_apprentice", 1, {"log": 2, "crystal": 1}, "workbench"),
    # наковальня — металл и топовое оружие
    ("ingot_copper", 1, {"ore_copper": 2}, "anvil"),
    ("ingot_iron", 1, {"ore_iron": 2}, "anvil"),
    ("ingot_gold", 1, {"ore_gold": 2}, "anvil"),
    ("gem_diamond", 1, {"ore_diamond": 2}, "anvil"),
    ("sword_iron", 1, {"ingot_iron": 4, "plank": 2}, "anvil"),
    ("sword_steel", 1, {"ingot_iron": 8, "ember": 2}, "anvil"),
    ("sword_gold", 1, {"ingot_gold": 6, "ingot_iron": 2}, "anvil"),
    ("sword_flame", 1, {"sword_steel": 1, "ember": 6, "gem_ruby": 2}, "anvil"),
    ("sword_frost", 1, {"sword_steel": 1, "frost_shard": 6, "gem_sapphire": 2}, "anvil"),
    ("sword_void", 1, {"sword_steel": 1, "gel_void": 6, "gem_amethyst": 3}, "anvil"),
    ("sword_diamond", 1, {"gem_diamond": 6, "ingot_gold": 4}, "anvil"),
    ("greatsword", 1, {"ingot_iron": 12, "bone": 6}, "anvil"),
    ("warhammer", 1, {"ingot_iron": 10, "stone": 12}, "anvil"),
    ("mace_spiked", 1, {"ingot_iron": 6, "bone": 4}, "anvil"),
    ("spear_iron", 1, {"ingot_iron": 3, "plank": 3}, "anvil"),
    ("spear_jungle", 1, {"bone": 4, "log_jungle": 3, "silk": 2}, "anvil"),
    ("dagger_bone", 1, {"bone": 5, "silk": 1}, "anvil"),
    ("axe_battle", 1, {"ingot_iron": 6, "plank": 3}, "anvil"),
    ("hammer_smith", 1, {"ingot_iron": 5, "plank": 2}, "anvil"),
    ("pickaxe_diamond", 1, {"gem_diamond": 3, "ingot_gold": 2, "plank": 2}, "anvil"),
    ("crossbow", 1, {"plank": 6, "ingot_iron": 3, "silk": 4}, "anvil"),
    ("shield_iron", 1, {"ingot_iron": 8, "hide": 2}, "anvil"),
    ("shield_royal", 1, {"ingot_gold": 8, "gem_diamond": 2, "ingot_iron": 4}, "anvil"),
    ("key_gold", 1, {"ingot_gold": 3, "coin": 25}, "anvil"),
    # АЛМАЗНЫЙ КЛЮЧ: 3 осколка с боссов + золото + алмаз
    ("key_diamond", 1, {"key_shard": 3, "ingot_gold": 2, "gem_diamond": 1}, "anvil"),
    # алхимия — посохи и зелья
    ("potion_health", 1, {"berry": 0, "honey": 1, "gem_ruby": 1}, "alchemy"),
    ("potion_stamina", 1, {"honey": 1, "wheat": 4}, "alchemy"),
    ("potion_sanity", 1, {"honey": 1, "gem_amethyst": 1}, "alchemy"),
    ("potion_mana", 1, {"crystal": 2, "gem_sapphire": 1}, "alchemy"),
    ("staff_fire", 1, {"staff_apprentice": 1, "ember": 8, "gem_ruby": 2}, "alchemy"),
    ("staff_frost", 1, {"staff_apprentice": 1, "frost_shard": 8, "gem_sapphire": 2}, "alchemy"),
    ("staff_nature", 1, {"staff_apprentice": 1, "gel_green": 6, "gem_emerald": 2}, "alchemy"),
    ("staff_sand", 1, {"staff_apprentice": 1, "stone": 10, "gem_amethyst": 1}, "alchemy"),
    ("staff_bog", 1, {"staff_apprentice": 1, "gel_green": 8, "bone": 4}, "alchemy"),
    ("staff_sun", 1, {"staff_fire": 1, "ingot_gold": 4, "gem_diamond": 1}, "alchemy"),
    ("staff_storm", 1, {"staff_frost": 1, "crystal": 6, "gem_sapphire": 3}, "alchemy"),
    ("staff_blood", 1, {"staff_apprentice": 1, "bone": 8, "gem_ruby": 3}, "alchemy"),
    ("staff_void", 1, {"staff_apprentice": 1, "gel_void": 8, "gem_amethyst": 4}, "alchemy"),
    ("staff_crystal", 1, {"staff_frost": 1, "crystal": 12, "gem_diamond": 2}, "alchemy"),
    ("staff_archmage", 1, {"staff_void": 1, "staff_crystal": 1, "gem_diamond": 4}, "alchemy"),
    ("fertilizer", 2, {"gel_green": 1, "bone": 1}, "alchemy"),
    # котёл / костёр — еда
    ("meat_cooked", 1, {"meat": 1}, "campfire"),
    ("bread", 1, {"wheat": 4}, "pot"),
    ("cheese", 1, {"milk": 2}, "pot"),
    ("potion_health", 1, {"honey": 2, "carrot": 2}, "pot"),
    ("meat_cooked", 2, {"meat": 2, "corn": 1}, "pot"),
]
# уберём ошибочный ингредиент из первого зелья (ягод как предмета нет)
RECIPES = [(r, n, {k: v for k, v in ing.items() if v > 0}, st) for (r, n, ing, st) in RECIPES]

# ------------------------------------------------------------------ культуры
CROPS = {
    "wheat":   {"stages": 4, "time": 42.0, "yield": ("wheat", 2), "seed": "seed_wheat"},
    "carrot":  {"stages": 4, "time": 50.0, "yield": ("carrot", 2), "seed": "seed_carrot"},
    "pumpkin": {"stages": 4, "time": 75.0, "yield": ("pumpkin", 1), "seed": "seed_pumpkin"},
    "corn":    {"stages": 4, "time": 62.0, "yield": ("corn", 2), "seed": "seed_corn"},
    "tomato":  {"stages": 4, "time": 55.0, "yield": ("tomato", 3), "seed": "seed_tomato"},
    "cabbage": {"stages": 4, "time": 58.0, "yield": ("cabbage", 1), "seed": "seed_cabbage"},
}

# ------------------------------------------------------------------ биомы
BIOMES = {
    "farm":   {"name": "Ферма", "floor": ["tile_grass", "tile_grass_dark"], "music": "biome_farm",
               "tint": (255, 255, 255), "props": [("tree_oak", .010), ("bush_berry", .010),
                                                  ("grass_tuft_0", .050), ("flower_0", .012),
                                                  ("flower_1", .010), ("rock_0", .008)]},
    "forest": {"name": "Лес", "floor": ["tile_forest_floor", "tile_leaves"], "music": "biome_forest",
               "tint": (225, 240, 225), "props": [("tree_oak", .070), ("tree_pine", .050),
                                                  ("tree_apple", .010), ("bush_berry", .022),
                                                  ("grass_tuft_1", .060), ("stump", .010),
                                                  ("rock_1", .010), ("flower_2", .008)]},
    "winter": {"name": "Зимний край", "floor": ["tile_snow", "tile_ice"], "music": "biome_winter",
               "tint": (225, 238, 255), "props": [("tree_pine_snow", .075), ("tree_dead", .020),
                                                  ("bush_winter", .020), ("grass_tuft_4", .030),
                                                  ("rock_2", .012), ("flower_4", .006)]},
    "jungle": {"name": "Джунгли", "floor": ["tile_jungle_grass", "tile_jungle_mud"],
               "music": "biome_jungle",
               "tint": (225, 255, 225), "props": [("tree_jungle", .085), ("tree_palm", .030),
                                                  ("bush_jungle", .030), ("grass_tuft_2", .080),
                                                  ("tree_mushroom_giant", .012),
                                                  ("flower_3", .014)]},
    "desert": {"name": "Пустыня", "floor": ["tile_sand", "tile_sand_dunes"], "music": "biome_desert",
               "tint": (255, 245, 215), "props": [("tree_cactus", .030), ("bones_pile", .012),
                                                  ("rock_0", .020), ("grass_tuft_3", .020),
                                                  ("rock_copper", .008)]},
    "swamp":  {"name": "Болото", "floor": ["tile_swamp_mud", "tile_swamp_water"],
               "music": "biome_swamp",
               "tint": (220, 235, 220), "props": [("tree_swamp", .060), ("reed", .050),
                                                  ("bush_empty", .020), ("grass_tuft_5", .040),
                                                  ("tree_dead", .020)]},
    "beach":  {"name": "Берег", "floor": ["tile_sand", "tile_sand_dunes"],
               "music": "biome_farm",
               "tint": (255, 250, 230), "props": [("tree_palm", .012), ("rock_0", .010),
                                                  ("grass_tuft_3", .012), ("reed", .006)]},
    "cave":   {"name": "Пещеры", "floor": ["tile_cave_floor"], "music": "biome_cave",
               "tint": (170, 175, 205), "props": [("crystal_cluster", .020), ("rock_1", .030),
                                                  ("rock_iron", .020), ("rock_gold", .010),
                                                  ("rock_diamond", .005), ("rock_copper", .020),
                                                  ("bones_pile", .012),
                                                  ("crystal_cluster_void", .006),
                                                  ("tree_mushroom_giant", .010)]},
}

BIOME_ORDER = ["farm", "forest", "winter", "jungle", "desert", "swamp"]

# что дают ресурсные объекты: (инструмент, hp, дроп[(item, min, max, шанс)], спрайт-остаток)
HARVESTABLES = {
    "tree_oak":      ("axe", 40, [("log", 2, 4, 1.0), ("apple", 0, 1, .25),
                                  ("seed_wheat", 0, 1, .10)], "stump"),
    "tree_pine":     ("axe", 40, [("log", 2, 4, 1.0), ("ember", 0, 1, .15)], "stump"),
    "tree_pine_snow": ("axe", 45, [("log_frozen", 2, 4, 1.0), ("frost_shard", 1, 2, .5)], "stump"),
    "tree_apple":    ("axe", 40, [("log", 2, 3, 1.0), ("apple", 2, 4, 1.0)], "stump"),
    "tree_jungle":   ("axe", 55, [("log_jungle", 3, 5, 1.0), ("silk", 0, 2, .3)], "stump"),
    "tree_palm":     ("axe", 40, [("log_jungle", 2, 3, 1.0)], "stump"),
    "tree_dead":     ("axe", 25, [("log", 1, 2, 1.0), ("ember", 0, 1, .2)], None),
    "tree_swamp":    ("axe", 45, [("log", 2, 3, 1.0), ("gel_green", 0, 1, .3)], "stump"),
    "tree_cactus":   ("axe", 30, [("log", 1, 2, 1.0), ("fish", 0, 0, .0)], None),
    "tree_mushroom_giant": ("axe", 30, [("gel_green", 1, 3, 1.0), ("crystal", 0, 1, .2)], None),
    "bush_berry":    ("hand", 10, [("apple", 1, 2, 1.0), ("seed_cabbage", 0, 1, .3)], "bush_empty"),
    "bush_jungle":   ("hand", 10, [("apple", 1, 2, 1.0), ("seed_tomato", 0, 1, .3)], "bush_empty"),
    "bush_winter":   ("hand", 10, [("frost_shard", 1, 2, 1.0)], "bush_empty"),
    "grass_tuft_0":  ("hand", 4, [("wheat", 0, 1, .4), ("seed_wheat", 0, 1, .35)], None),
    "grass_tuft_1":  ("hand", 4, [("seed_carrot", 0, 1, .3), ("wheat", 0, 1, .3)], None),
    "grass_tuft_2":  ("hand", 4, [("seed_corn", 0, 1, .3), ("silk", 0, 1, .2)], None),
    "grass_tuft_3":  ("hand", 4, [("seed_pumpkin", 0, 1, .3)], None),
    "grass_tuft_4":  ("hand", 4, [("frost_shard", 0, 1, .3)], None),
    "grass_tuft_5":  ("hand", 4, [("gel_green", 0, 1, .3), ("seed_tomato", 0, 1, .2)], None),
    "reed":          ("hand", 6, [("silk", 1, 2, 1.0)], None),
    "flower_0":      ("hand", 3, [("seed_tomato", 0, 1, .5)], None),
    "flower_1":      ("hand", 3, [("seed_wheat", 0, 1, .5)], None),
    "flower_2":      ("hand", 3, [("seed_cabbage", 0, 1, .5)], None),
    "flower_3":      ("hand", 3, [("seed_corn", 0, 1, .5)], None),
    "flower_4":      ("hand", 3, [("frost_shard", 0, 1, .4)], None),
    "rock_0":        ("pick", 30, [("stone", 2, 4, 1.0)], None),
    "rock_1":        ("pick", 45, [("stone", 3, 5, 1.0), ("ore_copper", 0, 1, .2)], None),
    "rock_2":        ("pick", 60, [("stone", 4, 6, 1.0), ("ore_iron", 0, 1, .25)], None),
    "rock_copper":   ("pick", 50, [("ore_copper", 2, 4, 1.0), ("stone", 1, 2, 1.0)], None),
    "rock_iron":     ("pick", 60, [("ore_iron", 2, 4, 1.0), ("stone", 1, 2, 1.0)], None),
    "rock_gold":     ("pick", 75, [("ore_gold", 2, 3, 1.0), ("coin", 1, 4, .6)], None),
    "rock_diamond":  ("pick", 95, [("ore_diamond", 1, 2, 1.0), ("gem_diamond", 0, 1, .35)], None),
    "crystal_cluster": ("pick", 55, [("crystal", 2, 4, 1.0), ("gem_sapphire", 0, 1, .25)], None),
    "crystal_cluster_void": ("pick", 70, [("crystal", 2, 3, 1.0), ("gem_amethyst", 1, 2, .6),
                                          ("gel_void", 0, 1, .3)], None),
    "bones_pile":    ("hand", 12, [("bone", 2, 4, 1.0), ("key_shard", 0, 1, .04)], None),
    "stump":         ("axe", 20, [("log", 1, 2, 1.0)], None),
}

# ------------------------------------------------------------------ мобы
# hp, dmg, speed, aggro(px), тип поведения, дроп, xp
MOBS = {
    # пассивные фермерские
    "farm_cow": (60, 0, 26, 0, "passive", [("meat", 1, 2, 1.0), ("hide", 1, 2, 1.0)], 4,
                 {"milk": "milk"}),
    "farm_pig": (45, 0, 30, 0, "passive", [("meat", 2, 3, 1.0)], 4, {}),
    "farm_sheep": (45, 0, 28, 0, "passive", [("meat", 1, 1, 1.0), ("silk", 1, 3, 1.0)], 4, {}),
    "farm_goat": (40, 4, 34, 90, "skittish", [("meat", 1, 2, 1.0), ("hide", 1, 1, 1.0)], 5,
                  {"milk": "milk"}),
    "farm_horse": (80, 0, 60, 0, "passive", [("hide", 2, 3, 1.0)], 6, {}),
    "farm_chicken": (18, 0, 34, 0, "skittish", [("meat", 1, 1, 1.0)], 2, {"egg": "egg"}),
    "farm_duck": (18, 0, 34, 0, "skittish", [("meat", 1, 1, 1.0)], 2, {"egg": "egg"}),
    "farm_bunny": (14, 0, 46, 0, "skittish", [("meat", 1, 1, 1.0), ("hide", 0, 1, .5)], 2, {}),
    "farm_cat": (20, 3, 44, 0, "passive", [], 2, {}),
    "farm_dog": (30, 6, 48, 0, "passive", [], 3, {}),
    # лес
    "forest_slime": (35, 8, 34, 190, "chase", [("gel_green", 1, 3, 1.0)], 6, {}),
    "forest_spider": (40, 12, 52, 230, "chase", [("silk", 1, 3, 1.0), ("bone", 0, 1, .3)], 8, {}),
    "forest_wolf": (65, 16, 74, 300, "pack", [("meat", 1, 2, 1.0), ("hide", 1, 2, 1.0)], 12, {}),
    "forest_boar": (85, 20, 62, 240, "charge", [("meat", 2, 3, 1.0), ("hide", 1, 2, 1.0)], 14, {}),
    "forest_treeling": (70, 14, 30, 200, "chase", [("log", 2, 4, 1.0), ("sapling", 0, 0, 0)], 10, {}),
    "forest_mushroom": (30, 10, 26, 160, "chase", [("gel_green", 1, 2, 1.0)], 6, {}),
    "forest_crow": (22, 8, 80, 210, "skittish", [("silk", 0, 1, .3)], 5, {}),
    "forest_owl": (30, 12, 70, 200, "chase", [("silk", 0, 1, .4)], 7, {}),
    # зима
    "winter_slime": (45, 12, 30, 200, "chase", [("gel_blue", 1, 3, 1.0), ("frost_shard", 1, 2, .7)],
                     9, {}),
    "winter_wolf": (80, 22, 80, 320, "pack", [("meat", 2, 3, 1.0), ("hide", 1, 3, 1.0)], 16, {}),
    "winter_bear": (150, 32, 58, 280, "charge", [("meat", 3, 5, 1.0), ("hide", 2, 4, 1.0)], 26, {}),
    "winter_bat": (28, 12, 92, 260, "chase", [("bone", 0, 1, .5)], 8, {}),
    "winter_wisp": (35, 14, 66, 240, "chase", [("frost_shard", 1, 2, 1.0), ("crystal", 0, 1, .3)],
                    10, {}),
    "winter_penguin": (35, 8, 46, 150, "skittish", [("meat", 1, 2, 1.0)], 6, {}),
    # джунгли
    "jungle_slime": (50, 14, 40, 210, "chase", [("gel_green", 2, 3, 1.0)], 10, {}),
    "jungle_spider": (55, 18, 62, 260, "chase", [("silk", 2, 4, 1.0)], 13, {}),
    "jungle_snake": (48, 20, 66, 240, "chase", [("hide", 1, 2, 1.0), ("gel_green", 0, 1, .4)], 12,
                    {}),
    "jungle_beetle": (70, 16, 44, 200, "chase", [("crystal", 0, 1, .3), ("bone", 1, 2, .6)], 12, {}),
    "jungle_monkey": (45, 14, 76, 230, "skittish", [("apple", 1, 2, 1.0)], 10, {}),
    "jungle_parrot": (28, 10, 86, 200, "skittish", [("silk", 0, 1, .4)], 7, {}),
    "jungle_mushroom": (45, 16, 30, 170, "chase", [("gel_green", 2, 3, 1.0)], 10, {}),
    # пустыня
    "desert_scorpion": (60, 22, 56, 240, "chase", [("bone", 1, 2, 1.0), ("gem_ruby", 0, 1, .1)], 14,
                        {}),
    "desert_snake": (45, 18, 70, 230, "chase", [("hide", 1, 2, 1.0)], 11, {}),
    "desert_beetle": (65, 15, 46, 200, "chase", [("ore_copper", 1, 2, .6)], 12, {}),
    "desert_mummy": (85, 24, 40, 260, "chase", [("bone", 2, 4, 1.0), ("coin", 2, 8, .7),
                                                ("key_shard", 0, 1, .03)], 18, {}),
    "desert_vulture": (35, 14, 88, 240, "chase", [("bone", 1, 2, 1.0)], 10, {}),
    # болото
    "swamp_slime": (55, 16, 34, 200, "chase", [("gel_green", 2, 4, 1.0)], 11, {}),
    "swamp_frog": (45, 14, 60, 220, "chase", [("meat", 1, 2, 1.0), ("gel_green", 1, 2, .5)], 10, {}),
    "swamp_leech": (40, 20, 58, 230, "chase", [("gel_green", 1, 2, 1.0)], 11, {}),
    "swamp_ghost": (50, 18, 62, 260, "chase", [("gel_void", 0, 1, .4), ("bone", 1, 2, .6)], 14, {}),
    "swamp_snail": (65, 10, 22, 140, "chase", [("gel_green", 1, 3, 1.0), ("silk", 0, 1, .3)], 8, {}),
    "swamp_mosquito": (22, 12, 96, 240, "chase", [("gel_green", 0, 1, .5)], 7, {}),
    # пещеры
    "cave_bat": (26, 14, 96, 260, "chase", [("bone", 0, 1, .5)], 9, {}),
    "cave_spider": (60, 22, 66, 280, "chase", [("silk", 2, 4, 1.0)], 15, {}),
    "cave_slime": (70, 24, 36, 220, "chase", [("gel_void", 1, 2, 1.0), ("crystal", 0, 1, .3)], 16,
                  {}),
    "cave_worm": (80, 26, 48, 230, "chase", [("bone", 2, 3, 1.0), ("ore_iron", 0, 1, .3)], 17, {}),
    "cave_beetle": (90, 20, 44, 210, "chase", [("ore_gold", 0, 1, .3), ("coin", 1, 5, .5)], 18, {}),
    "cave_rat": (30, 12, 78, 220, "chase", [("meat", 1, 1, 1.0)], 8, {}),
    "cave_crystal_slime": (110, 30, 34, 240, "chase", [("crystal", 2, 4, 1.0),
                                                       ("gem_diamond", 0, 1, .2),
                                                       ("key_shard", 0, 1, .05)], 26, {}),
    # вездесущие
    "beach_crab": (34, 8, 42, 130, "chase", [("meat", 1, 1, 1.0), ("bone", 0, 1, .3)], 5, {}),
    "beach_gull": (16, 6, 70, 120, "skittish", [("meat", 0, 1, .6)], 3, {}),
    "any_bee": (18, 10, 84, 150, "skittish", [("honey", 1, 2, 1.0)], 5, {}),
    "any_snail": (40, 6, 20, 120, "chase", [("gel_green", 1, 2, 1.0)], 6, {}),
    "any_ghost": (45, 16, 60, 250, "chase", [("gel_void", 0, 1, .3)], 12, {}),
    # гуманоидные враги (используют спрайты enemies/*)
    "enemy_goblin": (55, 18, 62, 280, "chase", [("coin", 2, 6, 1.0), ("plank", 0, 2, .4)], 14, {}),
    "enemy_bandit": (75, 24, 68, 300, "chase", [("coin", 4, 12, 1.0), ("ingot_iron", 0, 1, .3)], 20,
                     {}),
    "enemy_skeleton": (65, 22, 54, 280, "chase", [("bone", 2, 4, 1.0)], 18, {}),
    "enemy_cultist": (70, 26, 56, 300, "ranged", [("gel_void", 1, 2, 1.0),
                                                  ("gem_amethyst", 0, 1, .25)], 22, {}),
    "enemy_scarecrow_lord": (110, 28, 50, 280, "chase", [("wheat", 3, 6, 1.0),
                                                         ("key_shard", 0, 1, .05)], 28, {}),
    "enemy_frost_knight": (140, 34, 58, 300, "chase", [("frost_shard", 3, 5, 1.0),
                                                       ("ingot_iron", 1, 2, .5)], 32, {}),
    "enemy_jungle_hunter": (90, 28, 74, 320, "ranged", [("spear_jungle", 0, 1, .05),
                                                        ("silk", 2, 4, 1.0)], 26, {}),
    "enemy_sand_raider": (95, 30, 72, 310, "chase", [("coin", 6, 16, 1.0), ("hide", 1, 2, .6)], 28,
                          {}),
    "enemy_bog_witch": (100, 30, 52, 300, "ranged", [("gel_green", 3, 5, 1.0),
                                                     ("potion_sanity", 0, 1, .2)], 30, {}),
    "enemy_cave_dweller": (120, 32, 60, 300, "chase", [("stone", 4, 8, 1.0),
                                                       ("ore_iron", 1, 2, .5)], 30, {}),
}

# кто где спавнится
BIOME_MOBS = {
    "farm":   ["farm_cow", "farm_pig", "farm_sheep", "farm_chicken", "farm_duck", "farm_bunny",
               "farm_goat", "any_bee", "enemy_scarecrow_lord"],
    "forest": ["forest_slime", "forest_spider", "forest_wolf", "forest_boar", "forest_treeling",
               "forest_mushroom", "forest_crow", "forest_owl", "enemy_goblin", "enemy_bandit",
               "any_snail"],
    "winter": ["winter_slime", "winter_wolf", "winter_bear", "winter_bat", "winter_wisp",
               "winter_penguin", "enemy_frost_knight", "any_ghost"],
    "jungle": ["jungle_slime", "jungle_spider", "jungle_snake", "jungle_beetle", "jungle_monkey",
               "jungle_parrot", "jungle_mushroom", "enemy_jungle_hunter"],
    "desert": ["desert_scorpion", "desert_snake", "desert_beetle", "desert_mummy",
               "desert_vulture", "enemy_sand_raider"],
    "swamp":  ["swamp_slime", "swamp_frog", "swamp_leech", "swamp_ghost", "swamp_snail",
               "swamp_mosquito", "enemy_bog_witch", "enemy_cultist"],
    "beach":  ["beach_crab", "beach_gull", "farm_bunny", "any_bee", "desert_scorpion"],
    "cave":   ["cave_bat", "cave_spider", "cave_slime", "cave_worm", "cave_beetle", "cave_rat",
               "cave_crystal_slime", "enemy_cave_dweller", "enemy_skeleton"],
}

ANIMAL_MOBS = set(k for k in MOBS if k.startswith("farm_"))
HUMANOID_MOBS = set(k for k in MOBS if k.startswith("enemy_"))

# ------------------------------------------------------------------ боссы
# hp, dmg, speed, размер, фаза-атаки, дроп, имя, музыка
BOSSES = {
    "boss_treant": dict(hp=900, dmg=30, speed=42, biome="forest", name="Древень-Патриарх",
                        drop=[("log", 20, 30, 1.0), ("sapling", 0, 0, 0), ("key_shard", 1, 1, 1.0),
                              ("gem_emerald", 2, 4, 1.0), ("staff_nature", 0, 1, .3)],
                        attack="slam", xp=200),
    "boss_frost_archmage": dict(hp=1100, dmg=38, speed=50, biome="winter", name="Ледяной Архимаг",
                                drop=[("frost_shard", 20, 30, 1.0), ("key_shard", 1, 1, 1.0),
                                      ("gem_sapphire", 3, 5, 1.0), ("staff_frost", 0, 1, .4)],
                                attack="volley", xp=260),
    "boss_spider_queen": dict(hp=1000, dmg=34, speed=64, biome="jungle", name="Королева Пауков",
                              drop=[("silk", 25, 40, 1.0), ("key_shard", 1, 1, 1.0),
                                    ("gem_amethyst", 2, 4, 1.0), ("spear_jungle", 0, 1, .3)],
                              attack="dash", xp=240),
    "boss_sand_wyrm": dict(hp=1300, dmg=42, speed=58, biome="desert", name="Песчаный Вирм",
                           drop=[("coin", 80, 160, 1.0), ("key_shard", 1, 1, 1.0),
                                 ("gem_ruby", 3, 5, 1.0), ("staff_sand", 0, 1, .35)],
                           attack="burrow", xp=300),
    "boss_bog_horror": dict(hp=1200, dmg=40, speed=44, biome="swamp", name="Ужас Топей",
                            drop=[("gel_green", 25, 40, 1.0), ("key_shard", 1, 1, 1.0),
                                  ("potion_sanity", 2, 3, 1.0), ("staff_bog", 0, 1, .35)],
                            attack="poison", xp=280),
    "boss_stone_golem": dict(hp=1600, dmg=46, speed=36, biome="cave", name="Каменный Голем",
                             drop=[("stone", 40, 60, 1.0), ("ingot_iron", 8, 14, 1.0),
                                   ("key_shard", 1, 1, 1.0), ("warhammer", 0, 1, .3)],
                             attack="slam", xp=340),
    "boss_cave_serpent": dict(hp=1800, dmg=50, speed=70, biome="cave", name="Кристальный Змей",
                              drop=[("crystal", 30, 45, 1.0), ("gem_diamond", 4, 8, 1.0),
                                    ("key_diamond", 1, 1, 1.0), ("staff_crystal", 0, 1, .4)],
                              attack="dash", xp=420),
    "boss_harvest_king": dict(hp=1500, dmg=44, speed=48, biome="farm", name="Король Урожая",
                              drop=[("pumpkin", 10, 16, 1.0), ("key_shard", 1, 1, 1.0),
                                    ("scythe_harvest", 0, 1, .5), ("coin", 60, 120, 1.0)],
                              attack="sweep", xp=320),
}

# ------------------------------------------------------------------ лут сундуков
LOOT_TABLES = {
    "wood": [("coin", 5, 20, 1.0), ("plank", 4, 10, .7), ("apple", 1, 3, .5),
             ("seed_wheat", 1, 3, .5), ("stone", 3, 8, .5), ("torch", 1, 3, .4),
             ("ingot_iron", 0, 2, .3), ("potion_health", 0, 1, .25)],
    "gold": [("coin", 40, 90, 1.0), ("ingot_gold", 2, 5, .8), ("gem_ruby", 1, 2, .5),
             ("gem_sapphire", 1, 2, .5), ("potion_health", 1, 2, .6),
             ("sword_steel", 0, 1, .25), ("staff_apprentice", 0, 1, .25),
             ("key_shard", 0, 1, .15)],
    "diamond": [("gem_diamond", 4, 9, 1.0), ("ingot_gold", 6, 12, 1.0), ("coin", 150, 300, 1.0),
                ("staff_archmage", 0, 1, .25), ("sword_diamond", 0, 1, .3),
                ("shield_royal", 0, 1, .3), ("pickaxe_diamond", 0, 1, .5),
                ("potion_health", 3, 5, 1.0), ("staff_crystal", 0, 1, .3)],
}

# ------------------------------------------------------------------ игроки
PLAYERS = {
    "player_hero":     dict(name="Кай, боец", hp=140, mana=60, spr="player_hero",
                            start=[("sword_iron", 1), ("axe_wood", 1), ("pickaxe_wood", 1),
                                   ("bread", 3), ("coin", 25)],
                            perk="+15% урон в ближнем бою", melee=1.15, magic=1.0),
    "player_heroine":  dict(name="Ирис, охотница", hp=120, mana=70, spr="player_heroine",
                            start=[("bow_hunter", 1), ("axe_wood", 1), ("pickaxe_wood", 1),
                                   ("bread", 2), ("coin", 25)],
                            perk="+20% скорость передвижения", speed=1.2, melee=1.0, magic=1.0),
    "player_farmhand": dict(name="Тим, фермер", hp=150, mana=50, spr="player_farmhand",
                            start=[("hoe_iron", 1), ("axe_wood", 1), ("pickaxe_wood", 1),
                                   ("seed_wheat", 8), ("seed_carrot", 4), ("bread", 4),
                                   ("coin", 25)],
                            perk="урожай растёт на 35% быстрее", farm=1.35, melee=1.0, magic=1.0),
    "player_druid":    dict(name="Мара, друид", hp=110, mana=120, spr="player_druid",
                            start=[("staff_apprentice", 1), ("axe_wood", 1), ("pickaxe_wood", 1),
                                   ("potion_mana", 2), ("coin", 25)],
                            perk="+35% магический урон и мана", magic=1.35, melee=.9),
}

WIZARD_NPCS = ["wizard_fire", "wizard_frost", "wizard_nature", "wizard_void", "wizard_blood",
               "wizard_storm", "wizard_sun", "wizard_sand", "wizard_bog"]
VILLAGER_NPCS = ["villager_farmer", "villager_farmwife", "villager_blacksmith", "villager_merchant",
                 "villager_herbalist", "villager_carpenter", "villager_fisher", "villager_miner",
                 "villager_elder", "villager_child", "villager_guard", "villager_mayor",
                 "villager_baker"]

NPC_LINES = {
    "villager_farmer": ["Грядки сами себя не вскопают.", "Тыквы этой осенью — как валуны!"],
    "villager_blacksmith": ["Принеси руду — скую тебе клинок.", "Наковальня стынет, работай!"],
    "villager_merchant": ["Монеты? Всегда рад монетам.", "Алмазные сундуки в пещерах, но без ключа никак."],
    "villager_herbalist": ["Гель слизней — основа зелий.", "Не ешь сырое мясо, рассудок дороже."],
    "villager_miner": ["Глубже — богаче. И опаснее.", "В пещерах кто-то дышит... большой."],
    "villager_elder": ["Осколки ключей носят стражи биомов.", "Три осколка, золото и алмаз — и дверь откроется."],
    "villager_guard": ["Ночью не отходи от костра.", "Слышал вой из леса?"],
    "villager_mayor": ["Ферма — сердце этих земель.", "Развивайся, и деревня оживёт."],
    "wizard_fire": ["Пламя слушается терпеливых.", "Уголь + рубин + посох — и ты поджигатель."],
    "wizard_frost": ["Холод — это дисциплина.", "Архимаг зимы не любит гостей."],
    "wizard_nature": ["Древень стар, но зол.", "Посади саженец — лес запомнит."],
    "wizard_void": ["Пустота смотрит и на тебя.", "Гель пустоты... не пробуй на вкус."],
    "wizard_storm": ["Гроза приходит по расписанию.", "Кристаллы поют перед бурей."],
    "wizard_sun": ["Свет лечит рассудок.", "Золото и алмаз — вот основа солнца."],
    "wizard_blood": ["Сила требует крови. Своей.", "Кости — не мусор, а материал."],
    "wizard_sand": ["Вирм спит под дюнами. Пока.", "Пустыня отдаёт золото храбрым."],
    "wizard_bog": ["Топь любит гостей. Насовсем.", "Яд — просто медленный удар."],
}


# ------------------------------------------------------------------ торговля
# key NPC -> {"name": подпись, "buy": [(item, цена)], "sell": [(item, цена)]}
#   buy  — что игрок может купить за монеты
#   sell — что NPC охотно скупает (цена, которую он платит игроку)
SHOPS = {
    "villager_merchant": {"name": "Лавка торговца",
                          "buy": [("bread", 12), ("torch", 6), ("potion_health", 45),
                                  ("b_chest", 30), ("bucket", 25), ("watering_can", 35),
                                  ("key_gold", 120)],
                          "sell": [("gem_ruby", 60), ("gem_sapphire", 60), ("gem_emerald", 60),
                                   ("gem_amethyst", 55), ("gem_diamond", 180), ("hide", 8),
                                   ("silk", 10), ("bone", 4), ("crystal", 22)]},
    "villager_farmer": {"name": "Фермер: семена и урожай",
                        "buy": [("seed_wheat", 6), ("seed_carrot", 7), ("seed_pumpkin", 12),
                                ("seed_corn", 9), ("seed_tomato", 8), ("seed_cabbage", 8),
                                ("fertilizer", 14), ("b_plot", 10)],
                        "sell": [("wheat", 5), ("carrot", 6), ("pumpkin", 14), ("corn", 9),
                                 ("tomato", 8), ("cabbage", 10)]},
    "villager_farmwife": {"name": "Молочная лавка",
                          "buy": [("milk", 14), ("cheese", 26), ("egg", 9)],
                          "sell": [("milk", 7), ("egg", 5), ("meat", 8), ("honey", 12)]},
    "villager_blacksmith": {"name": "Кузница",
                            "buy": [("pickaxe_iron", 70), ("axe_wood", 30), ("sword_iron", 90),
                                    ("shield_wood", 45), ("ingot_iron", 30)],
                            "sell": [("ore_copper", 6), ("ore_iron", 9), ("ore_gold", 20),
                                     ("ingot_copper", 14), ("ingot_iron", 22), ("ingot_gold", 45),
                                     ("stone", 2)]},
    "villager_baker": {"name": "Пекарня",
                       "buy": [("bread", 10), ("cheese", 24)],
                       "sell": [("wheat", 6), ("egg", 5), ("milk", 7)]},
    "villager_herbalist": {"name": "Травница",
                           "buy": [("potion_health", 40), ("potion_mana", 40),
                                   ("potion_sanity", 40), ("potion_stamina", 30)],
                           "sell": [("gel_green", 6), ("gel_blue", 10), ("gel_void", 25),
                                    ("apple", 3), ("honey", 12)]},
    "villager_carpenter": {"name": "Столярка",
                           "buy": [("plank", 3), ("b_fence", 5), ("b_gate", 12),
                                   ("b_workbench", 40), ("b_sign", 12), ("b_wall_wood", 6)],
                           "sell": [("log", 3), ("plank", 2)]},
    "villager_fisher": {"name": "Рыбак",
                        "buy": [("fishing_rod", 40), ("fish", 8)],
                        "sell": [("fish", 6), ("silk", 8)]},
    "villager_miner": {"name": "Шахтёр",
                       "buy": [("torch", 5), ("lantern", 60), ("pickaxe_wood", 25)],
                       "sell": [("stone", 2), ("crystal", 20), ("ore_diamond", 90),
                                ("frost_shard", 8), ("ember", 8)]},
    "wizard_fire": {"name": "Огненная башня",
                    "buy": [("staff_fire", 260), ("potion_mana", 45)],
                    "sell": [("ember", 12), ("gem_ruby", 70)]},
    "wizard_frost": {"name": "Ледяная башня",
                     "buy": [("staff_frost", 260)],
                     "sell": [("frost_shard", 12), ("gem_sapphire", 70)]},
    "wizard_nature": {"name": "Роща друида",
                      "buy": [("staff_nature", 240), ("potion_health", 40)],
                      "sell": [("gel_green", 8), ("gem_emerald", 70)]},
}


# кто чем занят (для поведения NPC) и как его зовут в интерфейсе
NPC_JOBS = {
    "villager_farmer": "farm", "villager_farmwife": "dairy", "villager_baker": "bake",
    "villager_merchant": "trade", "villager_blacksmith": "smith", "villager_guard": "guard",
    "villager_carpenter": "wood", "villager_herbalist": "herb", "villager_fisher": "fish",
    "villager_miner": "mine", "villager_elder": "talk", "villager_mayor": "talk",
    "villager_child": "play",
}

NPC_TITLES = {
    "villager_farmer": "Фермер", "villager_farmwife": "Хозяйка фермы",
    "villager_blacksmith": "Кузнец", "villager_merchant": "Торговец",
    "villager_herbalist": "Травница", "villager_carpenter": "Столяр",
    "villager_fisher": "Рыбак", "villager_miner": "Шахтёр", "villager_elder": "Старейшина",
    "villager_child": "Ребёнок", "villager_guard": "Стражник", "villager_mayor": "Староста",
    "villager_baker": "Пекарь",
    "wizard_fire": "Колдун огня", "wizard_frost": "Колдун мороза",
    "wizard_nature": "Колдун природы", "wizard_void": "Колдун пустоты",
    "wizard_blood": "Колдун крови", "wizard_storm": "Колдун грозы",
    "wizard_sun": "Колдун солнца", "wizard_sand": "Колдун песков", "wizard_bog": "Колдун топи",
}

# кто умеет драться и защищать деревню от мобов
NPC_FIGHTERS = {"villager_guard": 18, "villager_blacksmith": 14, "villager_miner": 11,
                "villager_carpenter": 10, "villager_fisher": 8, "villager_farmer": 9,
                "wizard_fire": 20, "wizard_frost": 18, "wizard_nature": 16, "wizard_void": 22,
                "wizard_blood": 20, "wizard_storm": 20, "wizard_sun": 18, "wizard_sand": 17,
                "wizard_bog": 17}

# что фермер сажает на свободных грядках
NPC_CROP_SEEDS = ["seed_wheat", "seed_carrot", "seed_tomato", "seed_corn", "seed_cabbage",
                  "seed_pumpkin"]


def npc_title(key):
    return NPC_TITLES.get(key, key.split("_", 1)[-1].capitalize())


def shop_for(npc_key):
    return SHOPS.get(npc_key)


def item_name(key):
    return ITEMS[key][0] if key in ITEMS else key


def item_sprite(key):
    return ITEMS[key][1] if key in ITEMS else "items/coin"


def item_stack(key):
    return ITEMS[key][2] if key in ITEMS else 99


def item_type(key):
    return ITEMS[key][3] if key in ITEMS else "res"


def item_stats(key):
    return ITEMS[key][4] if key in ITEMS else {}


def validate():
    """Проверка целостности данных (вызывается тестами)."""
    problems = []
    for (res, n, ing, st) in RECIPES:
        if res not in ITEMS:
            problems.append("рецепт даёт неизвестный предмет: %s" % res)
        if st not in STATIONS:
            problems.append("неизвестная станция: %s" % st)
        for k in ing:
            if k not in ITEMS:
                problems.append("рецепт %s требует неизвестное: %s" % (res, k))
    for name, spec in BOSSES.items():
        for (it, a, b, ch) in spec["drop"]:
            if it not in ITEMS and ch > 0:
                problems.append("босс %s дропает неизвестное: %s" % (name, it))
    for tbl, rows in LOOT_TABLES.items():
        for (it, a, b, ch) in rows:
            if it not in ITEMS:
                problems.append("лут %s: неизвестное %s" % (tbl, it))
    for m, v in MOBS.items():
        for (it, a, b, ch) in v[5]:
            if it not in ITEMS and ch > 0:
                problems.append("моб %s дропает неизвестное: %s" % (m, it))
    for h, v in HARVESTABLES.items():
        for (it, a, b, ch) in v[2]:
            if it not in ITEMS and ch > 0:
                problems.append("объект %s дропает неизвестное: %s" % (h, it))
    for b, mobs in BIOME_MOBS.items():
        for m in mobs:
            if m not in MOBS:
                problems.append("биом %s содержит неизвестного моба %s" % (b, m))
    return problems
